"""A05.1 2026 extension [D]: Jan-Oct shares (ratio of sums) 2019-2026, same months every year; Ember vs UNRAE for 2026."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
a = panel("mobility_country_monthly"); b = panel("mobility_country_monthly_2026")
assert (a.ember_snapshot_sha256.iloc[0] == b.ember_snapshot_sha256.iloc[0])
m = pd.concat([a[b.columns.intersection(a.columns)], b[b.columns.intersection(a.columns)]], ignore_index=True)
m = m[m.month.dt.month <= 10]; assert not m.duplicated(["iso3", "month"]).any()
m["year"] = m.month.dt.year
g = m.groupby(["iso3", "year"]).agg(n_months=("month", "nunique"), all_registrations=("all_registrations", "sum"), bev_registrations=("bev_registrations", "sum"), phev_registrations=("phev_registrations", "sum"), ev_registrations=("ev_registrations", "sum")).reset_index()
assert (g.n_months == 10).all()
for k in ["bev", "phev", "ev"]:
    g[f"{k}_share_pct"] = 100 * g[f"{k}_registrations"] / g.all_registrations
    g[f"{k}_share_change_pp_vs_prev_year_jan_oct"] = g.groupby("iso3")[f"{k}_share_pct"].diff()
g["all_registrations_yoy_pct_jan_oct"] = g.groupby("iso3").all_registrations.pct_change() * 100
g["bev_registrations_yoy_pct_jan_oct"] = g.groupby("iso3").bev_registrations.pct_change() * 100
write_csv(g, TASK, "registrations_jan_oct.csv")
p = g.pivot(index="year", columns="iso3", values="bev_share_pct")
gap = pd.concat([p["ITA"] - p[c] for c in ["DEU", "FRA", "ESP"]], axis=1, keys=["ITA-DEU", "ITA-FRA", "ITA-ESP"]).reset_index().melt("year", var_name="pair", value_name="bev_gap_pp")
write_csv(gap, TASK, "country_gap_jan_oct.csv")
# UNRAE vs Ember, Italy 2026 (Jan-Oct)
u = pd.read_parquet(os.path.join(COMMON_OUT, "extracts", "unrae_monthly_ev_counts.parquet")); u["month"] = pd.to_datetime(u.period_start)
u = u[(u.month >= "2026-01-01") & (u.month <= "2026-10-01")]
assert (u.groupby(["month", "drivetrain"]).registrations.nunique() == 1).all()
uw = u.drop_duplicates(["month", "drivetrain"]).pivot(index="month", columns="drivetrain", values="registrations")
it = m[(m.iso3 == "ITA") & (m.year == 2026)].set_index("month")
rc = pd.DataFrame({"ember_all": it.all_registrations, "unrae_all": uw["All drivetrains"], "ember_bev": it.bev_registrations, "unrae_bev": uw["Battery electric"], "ember_phev": it.phev_registrations, "unrae_phev": uw["Plug-in hybrid"]}).reset_index()
for k in ["all", "bev", "phev"]: rc[f"diff_{k}"] = rc[f"ember_{k}"] - rc[f"unrae_{k}"]
write_csv(rc, TASK, "source_reconciliation_2026.csv")
cs = {"ITA": COL["ITA"], "DEU": "#555555", "FRA": "#2a7fb8", "ESP": "#d4a017"}
fig, axs = plt.subplots(1, 3, figsize=(13, 3.8))
for ax, k in zip(axs, ["bev", "phev", "ev"]):
    q = g.pivot(index="year", columns="iso3", values=f"{k}_share_pct")[["ITA", "DEU", "FRA", "ESP"]]
    q.plot(kind="bar", ax=ax, color=[cs[c] for c in q.columns], width=.8, legend=(k == "bev")); ax.set_title(f"{k.upper()} share, Jan-Oct (%)"); ax.set_xlabel("")
save_fig(fig, TASK, "A05.1x26_fig01_jan_oct_shares", g[["iso3", "year", "bev_share_pct", "phev_share_pct", "ev_share_pct", "all_registrations", "n_months"]], "Ember vintage 901e40e7", "Jan-Oct of each year (2026 data end Oct for all four countries); no annualisation.")
fig, ax = plt.subplots(figsize=(7, 3.8))
for c in ["DEU", "FRA", "ESP"]:
    x = gap[gap.pair == f"ITA-{c}"]; ax.plot(x.year, x.bev_gap_pp, marker="o", color=cs[c], label=f"ITA - {c}")
ax.axhline(0, color="k", lw=.6); ax.legend(frameon=False); ax.set_ylabel("pp"); ax.set_title("BEV share gap Italy minus comparator, Jan-Oct")
save_fig(fig, TASK, "A05.1x26_fig02_gap_jan_oct", gap, "Ember", "Percentage points.")
write_json({"months_per_year": 10, "ember_vintage": a.ember_snapshot_sha256.iloc[0], "unrae_2026_months": int(uw.shape[0]), "ember_unrae_all_diff_zero": bool((rc.diff_all == 0).all()), "ember_unrae_bev_diff_zero": bool((rc.diff_bev == 0).all()), "ember_unrae_phev_diff_zero": bool((rc.diff_phev == 0).all())}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A05.1-ext2026", [os.path.join(COMMON_OUT, "mobility_country_monthly.parquet"), os.path.join(COMMON_OUT, "mobility_country_monthly_2026.parquet")], "Jan-Oct 2019..2026", "ratio of sums; equal months", len(m), len(g), t0)
pd.set_option("display.width", 250)
print(g[["iso3", "year", "all_registrations", "bev_share_pct", "phev_share_pct", "ev_share_pct", "bev_share_change_pp_vs_prev_year_jan_oct", "all_registrations_yoy_pct_jan_oct"]][g.year >= 2024].round(2).to_string()); print(rc.to_string()); print(gap[gap.year>=2024].round(2))
