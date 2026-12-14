"""A05.1 BEV/PHEV evolution, Italy vs DE/FR/ES, Ember vs UNRAE reconciliation [D]."""
import os, sys, time, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
src = [os.path.join(COMMON_OUT, "mobility_country_monthly.parquet"), os.path.join(COMMON_OUT, "extracts", "unrae_monthly_ev_counts.parquet")]
m = panel("mobility_country_monthly").sort_values(["iso3", "month"]).reset_index(drop=True)
assert not m.duplicated(["iso3", "month"]).any() and len(m) == 336

# ---- monthly
mm = m[["iso3", "month", "all_registrations", "bev_registrations", "phev_registrations", "ev_registrations", "bev_share_pct", "phev_share_pct", "ev_share_pct"]].copy()
mm["other_registrations"] = mm.all_registrations - mm.ev_registrations
assert (mm.other_registrations >= 0).all()
for k in ["bev", "phev", "ev"]:
    mm[f"{k}_share_yoy_change_pp"] = mm.groupby("iso3")[f"{k}_share_pct"].diff(12)
write_csv(mm, TASK, "registrations_monthly.csv")

# ---- annual (ratio of sums, 12 complete months)
def annual(df, by):
    a = df.groupby(["iso3", by]).agg(n_months=("month", "nunique"), all_registrations=("all_registrations", "sum"), bev_registrations=("bev_registrations", "sum"),
                                     phev_registrations=("phev_registrations", "sum"), ev_registrations=("ev_registrations", "sum")).reset_index()
    for k in ["bev", "phev", "ev"]: a[f"{k}_share_pct"] = 100 * a[f"{k}_registrations"] / a.all_registrations
    return a
mm["year"] = mm.month.dt.year
an = annual(mm, "year"); assert (an.n_months == 12).all()
for k in ["bev", "phev", "ev"]:
    an[f"{k}_share_change_pp"] = an.groupby("iso3")[f"{k}_share_pct"].diff()
an["all_registrations_yoy_pct"] = an.groupby("iso3").all_registrations.pct_change() * 100
an["bev_registrations_yoy_pct"] = an.groupby("iso3").bev_registrations.pct_change() * 100
write_csv(an, TASK, "registrations_annual.csv")

# ---- country gap Italy minus comparators (annual, pp)
rows = []
for k in ["bev", "phev", "ev"]:
    w = an.pivot(index="year", columns="iso3", values=f"{k}_share_pct")
    for c in ["DEU", "FRA", "ESP"]:
        for y in w.index: rows.append(dict(year=y, measure=f"{k}_share_pct", comparator=c, italy_pct=w.loc[y, "ITA"], comparator_pct=w.loc[y, c], gap_ita_minus_comparator_pp=w.loc[y, "ITA"] - w.loc[y, c]))
gap = pd.DataFrame(rows); write_csv(gap, TASK, "country_gap.csv")

# ---- Ember vs UNRAE (Italy, monthly)
u = pd.read_parquet(src[1]); u["month"] = pd.to_datetime(u.period_start)
u = u[(u.month >= "2019-01-01") & (u.month < "2026-01-01")]
dup = u.groupby(["month", "drivetrain"]).registrations.nunique()
assert (dup == 1).all(), "UNRAE duplicates (PDF pages) must carry identical counts"
n_dup = int(u.duplicated(["month", "drivetrain"]).sum())
uw = u.drop_duplicates(["month", "drivetrain"]).pivot(index="month", columns="drivetrain", values="registrations").rename(columns={"All drivetrains": "unrae_all", "Battery electric": "unrae_bev", "Plug-in hybrid": "unrae_phev", "Electric vehicle (BEV+PHEV)": "unrae_ev"})
it = mm[mm.iso3 == "ITA"].set_index("month")[["all_registrations", "bev_registrations", "phev_registrations", "ev_registrations"]].rename(columns=lambda c: "ember_" + c.replace("_registrations", ""))
rc = it.join(uw, how="left", validate="one_to_one").reset_index()
for k in ["all", "bev", "phev", "ev"]:
    rc[f"diff_{k}_ember_minus_unrae"] = rc[f"ember_{k}"] - rc[f"unrae_{k}"]
    rc[f"diff_{k}_pct_of_unrae"] = 100 * rc[f"diff_{k}_ember_minus_unrae"] / rc[f"unrae_{k}"]
for k in ["bev", "phev", "ev"]:
    rc[f"ember_{k}_share_pct"] = 100 * rc[f"ember_{k}"] / rc.ember_all; rc[f"unrae_{k}_share_pct"] = 100 * rc[f"unrae_{k}"] / rc.unrae_all
    rc[f"share_diff_{k}_pp"] = rc[f"ember_{k}_share_pct"] - rc[f"unrae_{k}_share_pct"]
write_csv(rc, TASK, "source_reconciliation.csv")
sm = {}
for k in ["all", "bev", "phev", "ev"]:
    z = rc[f"diff_{k}_ember_minus_unrae"].dropna()
    sm[k] = dict(n_months=len(z), n_identical=int((z == 0).sum()), mean_abs_diff=float(z.abs().mean()), max_abs_diff=float(z.abs().max()), max_abs_pct=float(rc[f"diff_{k}_pct_of_unrae"].abs().max()))
for k in ["bev", "phev", "ev"]:
    z = rc[f"share_diff_{k}_pp"].dropna(); sm[f"{k}_share_pp"] = dict(n=len(z), mean_abs_pp=float(z.abs().mean()), max_abs_pp=float(z.abs().max()))
write_json(sm, os.path.join(TASK, "outputs", "reconciliation_summary.json"))

# ---- figures
cs = {"ITA": COL["ITA"], "DEU": "#555555", "FRA": "#2a7fb8", "ESP": "#d4a017"}
fig, axs = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for ax, k, t in zip(axs, ["bev", "phev"], ["BEV share of new registrations (%)", "PHEV share of new registrations (%)"]):
    for c in cs:
        g = mm[mm.iso3 == c]; ax.plot(g.month, g[f"{k}_share_pct"], color=cs[c], lw=2.6 if c == "ITA" else 1.2, label=c)
    ax.set_title(t); ax.set_ylabel("% of all new registrations (0-100)")
axs[0].legend(frameon=False)
save_fig(fig, TASK, "A05.1_fig01_bev_phev_share", mm[["iso3", "month", "bev_share_pct", "phev_share_pct"]].assign(unit="pct"), "Ember (vintage 901e40e7)", "Flow shares (new registrations), not fleet shares. Italy highlighted.")
fig, ax = plt.subplots(figsize=(8, 4)); g = mm[mm.iso3 == "ITA"]
ax.stackplot(g.month, g.bev_share_pct, g.phev_share_pct, 100 - g.ev_share_pct, colors=[COL["BEV"], COL["PHEV"], "#dddddd"], labels=["BEV", "PHEV", "non-plug-in (ICE, HEV, other)"])
ax.set_ylim(0, 100); ax.legend(loc="upper left", frameon=False); ax.set_ylabel("% of new registrations"); ax.set_title("Italy: composition of new registrations (disjoint, exhaustive categories)")
save_fig(fig, TASK, "A05.1_fig02_italy_stacked", g[["month", "bev_share_pct", "phev_share_pct"]].assign(other_share_pct=100 - g.ev_share_pct), "Ember", "Other = All - (BEV+PHEV).")
fig, axs = plt.subplots(1, 3, figsize=(13, 3.8), sharey=False)
for ax, k in zip(axs, ["bev", "phev", "ev"]):
    p = an.pivot(index="year", columns="iso3", values=f"{k}_share_pct")[["ITA", "DEU", "FRA", "ESP"]]
    p.plot(kind="bar", ax=ax, color=[cs[c] for c in p.columns], width=.8, legend=(k == "bev")); ax.set_title(f"{k.upper()} annual share (ratio of sums, %)"); ax.set_xlabel("")
save_fig(fig, TASK, "A05.1_fig03_annual_shares", an[["iso3", "year", "bev_share_pct", "phev_share_pct", "ev_share_pct", "all_registrations", "n_months"]], "Ember", "Annual share = 100 x sum(BEV)/sum(All).")
fig, axs = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
for k, c in [("bev", COL["BEV"]), ("phev", COL["PHEV"])]:
    axs[0].plot(rc.month, rc[f"ember_{k}_share_pct"], color=c, label=f"Ember {k.upper()}"); axs[0].plot(rc.month, rc[f"unrae_{k}_share_pct"], color=c, ls="--", label=f"UNRAE {k.upper()}")
    axs[1].plot(rc.month, rc[f"share_diff_{k}_pp"], color=c, label=k.upper())
axs[0].legend(frameon=False, ncol=2); axs[0].set_ylabel("% share"); axs[1].axhline(0, color="k", lw=.6); axs[1].set_ylabel("Ember - UNRAE (pp)")
axs[0].set_title("Italy: Ember vs UNRAE (UNRAE BEV available from 2020-07)")
save_fig(fig, TASK, "A05.1_fig04_ember_vs_unrae", rc[["month"] + [c for c in rc.columns if c.endswith("_pct") or c.endswith("_pp") or c.startswith(("ember_", "unrae_"))]], "Ember; UNRAE (wds.v_unrae_monthly_ev_counts)", "UNRAE rows deduplicated across PDF pages (identical counts verified).")
fig, ax = plt.subplots(figsize=(8, 4))
gg = gap[gap.measure == "bev_share_pct"]
for c in ["DEU", "FRA", "ESP"]:
    x = gg[gg.comparator == c]; ax.plot(x.year, x.gap_ita_minus_comparator_pp, marker="o", color=cs[c], label=f"ITA - {c}")
ax.axhline(0, color="k", lw=.6); ax.legend(frameon=False); ax.set_ylabel("pp of BEV share"); ax.set_title("Italy minus comparator: annual BEV share gap (percentage points)")
save_fig(fig, TASK, "A05.1_fig05_bev_gap_pp", gg, "Ember", "Percentage points, not relative %.")
write_json({"rows_monthly": len(mm), "keys_unique": True, "annual_rows": len(an), "unrae_duplicate_page_rows_removed": n_dup, "bev_plus_phev_eq_ev": bool((mm.ev_registrations == mm.bev_registrations + mm.phev_registrations).all()),
            "share_range_pct": [float(mm.ev_share_pct.min()), float(mm.ev_share_pct.max())]}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A05.1", src, "2019-01..2025-12", "shares=100*count/All; annual=ratio of sums; EV=BEV+PHEV; Ember main vintage 901e40e7", len(m), len(mm), t0)
pd.set_option("display.width", 250)
print(an[an.iso3.isin(["ITA", "DEU", "FRA", "ESP"])][["iso3", "year", "all_registrations", "bev_share_pct", "phev_share_pct", "ev_share_pct"]].round(2).to_string())
print(json.dumps(sm, indent=1) if False else open(os.path.join(TASK, "outputs", "reconciliation_summary.json")).read())
