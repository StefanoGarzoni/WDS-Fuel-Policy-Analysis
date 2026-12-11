"""A05.4 charging points vs BEV adoption, quarterly 2020Q1-2025Q4 [D]/[A]. Stock (EAFO, quarter end) and flow (Ember, summed over 3 months) kept as separate objects."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
import statsmodels.formula.api as smf
AID = "A05.4"
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
q = panel("mobility_country_quarterly"); assert not q.duplicated(["quarter", "iso3"]).any()
q = q[(q.quarter >= "2020-01-01")].sort_values(["iso3", "quarter"]).reset_index(drop=True)
# ---- charging quarterly (stock) with anomaly flags
c = q[["iso3", "quarter", "charging_ac_points", "charging_dc_points", "charging_total_points", "charging_dc_share_pct", "eafo_document_id", "eafo_snapshot_sha256"]].copy()
g = c.groupby("iso3")
c["delta_total_points"] = g.charging_total_points.diff(); c["growth_total_pct"] = 100 * g.charging_total_points.pct_change(fill_method=None)
c["delta_ac_points"] = g.charging_ac_points.diff(); c["delta_dc_points"] = g.charging_dc_points.diff()
c["anomaly_negative_delta"] = c.delta_total_points < 0
write_csv(c, TASK, "charging_quarterly.csv")
# ---- panel with adoption flow
p = q[["iso3", "quarter", "bev_registrations", "phev_registrations", "all_registrations", "bev_share_pct", "phev_share_pct"]].join(c[["charging_total_points", "charging_dc_share_pct", "anomaly_negative_delta"]])
p["log_points"] = np.log(p.charging_total_points); gp = p.groupby("iso3")
p["dlog_points"] = gp.log_points.diff(); p["dlog_points_l1"] = gp.dlog_points.shift(1)
p["d_dc_share_pp"] = gp.charging_dc_share_pct.diff()
p["d_bev_share_pp"] = gp.bev_share_pct.diff(); p["d_phev_share_pp"] = gp.phev_share_pct.diff()
p["points_l1_total"] = gp.charging_total_points.shift(1)
p["anomaly_window"] = p.anomaly_negative_delta | gp.anomaly_negative_delta.shift(1, fill_value=False)
p["qoy"] = p.quarter.dt.quarter
p["year_q"] = p.quarter.dt.strftime("%Y-Q") + p.qoy.astype(str)
write_csv(p.drop(columns=["year_q"]), TASK, "charging_ev_panel.csv")
# ---- country comparison
rows = []
for iso, s in q.groupby("iso3"):
    s = s.dropna(subset=["charging_total_points"]); a, b = s.iloc[0], s.iloc[-1]
    rows.append(dict(iso3=iso, first_quarter=a.quarter.date(), last_quarter=b.quarter.date(), points_first=a.charging_total_points, points_last=b.charging_total_points,
                     growth_pct=100 * (b.charging_total_points / a.charging_total_points - 1), dc_share_first_pct=a.charging_dc_share_pct, dc_share_last_pct=b.charging_dc_share_pct,
                     dc_share_change_pp=b.charging_dc_share_pct - a.charging_dc_share_pct,
                     bev_share_first_pct=a.bev_share_pct, bev_share_last_pct=b.bev_share_pct, bev_share_change_pp=b.bev_share_pct - a.bev_share_pct, n_quarters=len(s),
                     n_negative_quarter_changes=int((s.charging_total_points.diff() < 0).sum())))
cc = pd.DataFrame(rows); write_csv(cc, TASK, "charging_country_comparison.csv")
# ---- regressions
est = []
def fit(mid, f, z, cov, window, method, tgt, terms, status="ok", **ck):
    r = smf.ols(f, z).fit(cov_type=cov, cov_kwds=ck)
    for tname, nm, unit in terms:
        ci = r.conf_int().loc[nm]; est.append(est_row(AID, mid, tgt, tname, r.params[nm], r.bse[nm], ci[0], ci[1], r.pvalues[nm], int(r.nobs), unit, window, method, status))
    return r
W = "2020Q2..2025Q4"; zc = p.dropna(subset=["d_bev_share_pp", "dlog_points"])
T0 = [("dlog_points (pp BEV share per +1 log pt of points; x0.1 = +10%)", "dlog_points", "pp per log point")]
r_ = fit("P1_countryFE_qoy_dl0", "d_bev_share_pp ~ dlog_points + C(iso3) + C(qoy)", zc, "cluster", W, "OLS panel, country FE, quarter-of-year, cluster by quarter", "d_bev_share_pp", T0, groups=zc.quarter.factorize()[0])
zl = p.dropna(subset=["d_bev_share_pp", "dlog_points_l1"])
fit("P2_countryFE_qoy_lag1", "d_bev_share_pp ~ dlog_points_l1 + C(iso3) + C(qoy)", zl, "cluster", W, "lag 1 sensitivity", "d_bev_share_pp", [("dlog_points_t-1", "dlog_points_l1", "pp per log point")], groups=zl.quarter.factorize()[0])
zq = zc.assign(qf=zc.quarter.astype(str))
fit("P3_countryFE_quarterFE_dl0", "d_bev_share_pp ~ dlog_points + C(iso3) + C(qf)", zq, "HC1", W, "country FE + quarter FE (exploratory; 4 countries, HC1)", "d_bev_share_pp", T0)
zn = zc[~zc.anomaly_window]
fit("P4_excl_anomaly_quarters", "d_bev_share_pp ~ dlog_points + C(iso3) + C(qoy)", zn, "cluster", W, "excl. quarters with EAFO stock declines and the next quarter", "d_bev_share_pp", T0, groups=zn.quarter.factorize()[0])
zd = zc.dropna(subset=["d_dc_share_pp"])
fit("P5_quantity_and_DCshare", "d_bev_share_pp ~ dlog_points + d_dc_share_pp + C(iso3) + C(qoy)", zd, "cluster", W, "adds DC-share change (technology proxy)", "d_bev_share_pp", T0 + [("d_dc_share_pp (pp BEV per pp DC share)", "d_dc_share_pp", "pp per pp")], groups=zd.quarter.factorize()[0])
for iso in ["DEU", "ESP", "FRA", "ITA"]:
    z = zc[zc.iso3 != iso]; fit(f"P6_leave_out_{iso}", "d_bev_share_pp ~ dlog_points + C(iso3) + C(qoy)", z, "cluster", W, f"leave-one-country-out ({iso})", "d_bev_share_pp", T0, groups=z.quarter.factorize()[0])
zi = zc[zc.iso3 == "ITA"]
fit("I1_Italy_dl0", "d_bev_share_pp ~ dlog_points + C(qoy)", zi, "HAC", "2020Q2..2025Q4 ITA", "Italy only, HAC(2)", "d_bev_share_pp", T0, maxlags=2)
fit("I2_Italy_lag1", "d_bev_share_pp ~ dlog_points_l1 + C(qoy)", zi.dropna(subset=["dlog_points_l1"]), "HAC", "2020Q3..2025Q4 ITA", "Italy only lag 1, HAC(2)", "d_bev_share_pp", [("dlog_points_t-1", "dlog_points_l1", "pp per log point")], maxlags=2)
fit("P7_PHEV_countryFE", "d_phev_share_pp ~ dlog_points + C(iso3) + C(qoy)", zc, "cluster", W, "PHEV outcome", "d_phev_share_pp", T0, groups=zc.quarter.factorize()[0])
est = pd.DataFrame(est); write_csv(est, TASK, "coefficients.csv")
corr = zc[["d_bev_share_pp", "dlog_points", "dlog_points_l1"]].corr()
# ---- figures
cs = {"ITA": COL["ITA"], "DEU": "#555555", "FRA": "#2a7fb8", "ESP": "#d4a017"}
fig, axs = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
for iso in cs:
    s = p[p.iso3 == iso]; axs[0].plot(s.quarter, s.charging_total_points / 1e3, color=cs[iso], lw=2.6 if iso == "ITA" else 1.2, label=iso); axs[1].plot(s.quarter, s.bev_share_pct, color=cs[iso], lw=2.6 if iso == "ITA" else 1.2)
axs[0].set_ylabel("public charging points (thousand), quarter end"); axs[1].set_ylabel("BEV share of quarterly registrations (%)"); axs[0].legend(frameon=False, ncol=4)
axs[0].set_title("Charging stock (top) and BEV share (bottom), 2020Q1-2025Q4; EAFO stock declines are source revisions/definition effects")
save_fig(fig, TASK, "A05.4_fig01_points_and_bev_share", p[["iso3", "quarter", "charging_total_points", "bev_share_pct"]], "EAFO (AFIR quarterly); Ember", "Stock vs flow: shares are ratios of quarterly sums, points are quarter-end stocks. FRA starts 2021Q2.")
fig, ax = plt.subplots(figsize=(9, 4)); piv = c.pivot(index="quarter", columns="iso3", values="charging_dc_share_pct")
for iso in cs: ax.plot(piv.index, piv[iso], color=cs[iso], lw=2.6 if iso == "ITA" else 1.2, label=iso)
ax.set_ylabel("DC share of public points (%)"); ax.legend(frameon=False); ax.set_title("DC share of public charging points (technology proxy, not average power)")
save_fig(fig, TASK, "A05.4_fig02_dc_share", c[["iso3", "quarter", "charging_ac_points", "charging_dc_points", "charging_dc_share_pct"]], "EAFO", "Not average power.")
fig, ax = plt.subplots(figsize=(8, 4)); s = c[c.iso3 == "ITA"]
ax.bar(s.quarter, s.charging_ac_points / 1e3, width=60, color="#8fa8c8", label="AC"); ax.bar(s.quarter, s.charging_dc_points / 1e3, width=60, bottom=s.charging_ac_points / 1e3, color="#1f3f66", label="DC")
ax.legend(frameon=False); ax.set_ylabel("thousand points"); ax.set_title("Italy: public charging points, AC/DC stacked (disjoint)")
save_fig(fig, TASK, "A05.4_fig03_italy_ac_dc", s[["quarter", "charging_ac_points", "charging_dc_points"]], "EAFO", "A Q1 2022 decline of 487 points is in the source series.")
fig, ax = plt.subplots(figsize=(6, 4.2))
for iso in cs:
    s = zc[zc.iso3 == iso]; ax.scatter(s.dlog_points * 100, s.d_bev_share_pp, s=18, color=cs[iso], label=iso, alpha=.8)
ax.axhline(0, color="k", lw=.5); ax.axvline(0, color="k", lw=.5); ax.set_xlabel("QoQ growth of public points (log %)"); ax.set_ylabel("QoQ change of BEV share (pp)"); ax.legend(frameon=False, fontsize=7)
ax.set_title("Quarterly changes (contemporaneous)")
save_fig(fig, TASK, "A05.4_fig04_scatter", zc[["iso3", "quarter", "dlog_points", "d_bev_share_pp"]], "EAFO; Ember", "Association, bidirectional causality possible.")
k = est[est.model_id.str.startswith(("P1", "P2", "P3", "P4", "P6", "I1", "I2", "P7")) & est.term.str.startswith("dlog_points")]
fig, ax = plt.subplots(figsize=(8, 4.2)); k = k.reset_index(drop=True)
ax.errorbar(k.estimate / 10, range(len(k)), xerr=[(k.estimate - k.ci_low) / 10, (k.ci_high - k.estimate) / 10], fmt="o", color=COL["BEV"], capsize=3)
ax.set_yticks(range(len(k))); ax.set_yticklabels(k.model_id, fontsize=7); ax.axvline(0, color="k", lw=.6); ax.set_xlabel("pp of BEV share per +10% points (95% CI)"); ax.set_title("A05.4 coefficient plot (association)")
save_fig(fig, TASK, "A05.4_fig05_coefficients", k, "EAFO; Ember", "Cluster by quarter / HC1 / HAC as labelled; four countries only.")
write_json({"panel_rows": len(p), "keys_unique": bool(not p.duplicated(["iso3", "quarter"]).any()), "n_obs_P1": int(zc.shape[0]), "negative_stock_changes": int(c.anomaly_negative_delta.sum()), "france_first_valid_quarter": "2021-07-01",
            "population_denominator": "not used (ACI stock not extracted; new registrations are not a stock denominator)", "power_kw_AFIR_excluded": True}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A05.4", [os.path.join(COMMON_OUT, "mobility_country_quarterly.parquet")], "2020Q1..2025Q4", "dBEVshare_pp on dlog(points); country FE; quarter-of-year", len(q), len(est), t0)
pd.set_option("display.width", 250, "display.max_colwidth", 70)
print(est[["model_id", "term", "estimate", "std_error", "ci_low", "ci_high", "p_value", "n_obs"]].round(3).to_string()); print(cc.round(1).to_string()); print(corr.round(3))
