"""A04.2 price elasticity of fuel demand (main 2019-2025). Reads colleague-common/outputs/demand_it_monthly.parquet."""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from a042_lib import *
from statsmodels.graphics.tsaplots import plot_acf
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
src = os.path.join(COMMON_OUT, "demand_it_monthly.parquet")
d = panel("demand_it_monthly"); assert len(d) == 168 and not d.duplicated(["month", "fuel"]).any()
W = "2019-01..2025-12"
EST, SPEC, DIAG, DYN, RES = [], [], [], [], []
for f in ["petrol", "diesel"]:
    e, s, dg, dr, rs, g = fit_fuel(d, f, W)
    EST += e; SPEC += s; DIAG += dg; DYN.append(dr); RES.append(rs)
est = pd.DataFrame(EST); write_csv(est, TASK, "elasticities.csv")
write_csv(pd.DataFrame(SPEC), TASK, "model_specs.csv")
dg = pd.DataFrame(DIAG)
ur = pd.DataFrame([r for f in ["petrol", "diesel"] for r in unit_roots(d, f)])
write_csv(dg, TASK, "diagnostics.csv"); write_csv(ur, TASK, "unit_root_tests.csv")
dyn_ = pd.concat(DYN); write_csv(dyn_, TASK, "dynamic_response.csv")

# ---- robustness: key M2c / M2b / M1 terms under alternative samples, price series, controls, HAC lags
rob = []
def run(tag, d_, fuel, **kw):
    e, s, _, dr, _, _ = fit_fuel(d_, fuel, kw.pop("window", W), **kw)
    for r in e:
        if r["model_id"].startswith(("M1", "M2c")) and r["term"] in ("log_price (elasticity)", "dlog_price_t (beta0)", "sum_beta (cumulative price terms, conditional)"):
            r = dict(r); r["model_id"] = r["model_id"] + "|" + tag; rob.append(r)
    lr = dr[dr.horizon == "LR"].iloc[0]
    rob.append(est_row(AID, f"M2c_dl_ar_{fuel}|{tag}", f"dlog_consumption[{fuel}]", "long_run_cumulative_elasticity (beta sum/(1-phi))", lr.cumulative_elasticity, lr.std_error, lr.ci_low, lr.ci_high, np.nan, np.nan, "elasticity", W, "delta method", "ok" if lr.stable else "unstable_phi"))
for f in ["petrol", "diesel"]:
    for h in (3, 6, 12): run(f"HAC{h}", d, f, hac=h)
    run("MIMIT_price", d, f, price="mimit")
    # exclude Mar-Dec 2020 and the two following months of lags by blanking the outcome in months with any covid month in t..t-2 (levels: Mar-Dec 2020 only)
    run("excl_2020_03_to_12", d, f, exclude_covid=True)
    run("covid_dummy_control", d, f, covid_ctrl=True)
    run("2021_onward_only", d[d.month >= "2021-01-01"].reset_index(drop=True), f, window="2021-01..2025-12")
    run("pre_2022_only", d[d.month < "2022-01-01"].reset_index(drop=True), f, window="2019-01..2021-12")
rb = pd.DataFrame(rob); write_csv(rb, TASK, "robustness.csv")

# ---- benchmark table (values copied from study records ST016/ST007/ST050)
bench = pd.DataFrame([
 ("ST016", "Marabucci & Marchetti 2023", "Italy aggregate monthly 2002-02/2020", "BVAR recursive", "impact elasticity", "-0.22 (diesel) to -0.31", "benchmark (different method, sample, no 2020+)"),
 ("ST007", "Bardazzi & Pazienza 2024", "Italy household pseudo-panel 1997-2019", "system GMM dynamic partial adjustment", "short-run oil-price elasticity", "-0.073 petrol (s.e. 0.006), -0.143 diesel (0.010)", "benchmark (micro data; net-price proxy)"),
 ("ST050", "Bonnet et al. 2025", "France bank transactions 2021-09..2023-02", "panel IV, anticipation windows excluded", "short-run price elasticity", "-0.31 (s.e. 0.08) preferred IV; -0.19 OLS", "benchmark (identified, France, daily)"),
], columns=["study", "reference", "data", "method", "quantity", "reported_value", "relation_to_A04.2"])
write_csv(bench, TASK, "literature_benchmarks.csv")

# ---- figures
FIG = TASK
# fig01 coefficient plot
key = est[(est.term.isin(["log_price (elasticity)", "dlog_price_t (beta0)", "sum_beta (cumulative price terms, conditional)"])) & est.model_id.str.contains("M1|M2b|M2c")].copy()
key["fuel"] = key.model_id.str.split("_").str[-1]; key["label"] = key.model_id.str.replace("_petrol|_diesel", "", regex=True) + " | " + key.term.str.split(" ").str[0]
key = key.sort_values(["fuel", "label"])
fig, ax = plt.subplots(figsize=(8, 5)); yy = 0; yt = []; yl = []
for f in ["petrol", "diesel"]:
    for _, r in key[key.fuel == f].iterrows():
        ax.errorbar(r.estimate, yy, xerr=[[r.estimate - r.ci_low], [r.ci_high - r.estimate]], fmt="o", color=COL[f], capsize=3); yt.append(yy); yl.append(f"{f}: {r.label}"); yy += 1
    yy += .5
ax.axvline(0, color="k", lw=.6); ax.set_yticks(yt); ax.set_yticklabels(yl, fontsize=7); ax.invert_yaxis(); ax.set_xlabel("elasticity (% change in consumption per +1% price), 95% CI (HAC 3)")
ax.set_title("A04.2 price elasticity estimates, 2019-2025 (associative [A])")
save_fig(fig, TASK, "A04.2_fig01_coefficient_plot", key[["model_id", "term", "estimate", "ci_low", "ci_high", "n_obs", "unit"]], "MASE consumption and prices", "Levels spec (M1) is trend-prone; differenced specs preferred. Not causal.")
# fig02 dynamic response
fig, ax = plt.subplots(figsize=(7, 4))
dd = dyn_[dyn_.horizon != "LR"].copy(); dd["horizon"] = dd.horizon.astype(int)
for f in ["petrol", "diesel"]:
    g = dd[dd.fuel == f]; ax.plot(g.horizon, g.cumulative_elasticity, "o-", color=COL[f], label=f); ax.fill_between(g.horizon, g.ci_low, g.ci_high, color=COL[f], alpha=.15)
ax.axhline(0, color="k", lw=.6); ax.set_xlabel("months after a permanent +1% price change"); ax.set_ylabel("cumulative response of consumption (%)"); ax.legend(frameon=False)
ax.set_title("Dynamic multipliers from M2c (delta-method 95% CI)")
save_fig(fig, TASK, "A04.2_fig02_dynamic_response", dyn_.assign(horizon=dyn_.horizon.astype(str)), "MASE", "Conditional on model; interpretation as elasticities is associative.")
# fig03 residual ACF
rs = pd.concat(RES); fig, axs = plt.subplots(2, 2, figsize=(9, 5)); cd = []
for i, f in enumerate(["petrol", "diesel"]):
    for j, m in enumerate(["M1_loglog_levels", "M2c_dl_ar"]):
        x = rs[rs.model_id == f"{m}_{f}"].resid; plot_acf(x, lags=18, ax=axs[i, j], color=COL[f], title=f"{m} {f}")
        from statsmodels.tsa.stattools import acf
        a = acf(x, nlags=18); cd += [dict(model_id=f"{m}_{f}", lag=k, acf=a[k]) for k in range(19)]
fig.suptitle("Residual ACF: levels model leaves strong autocorrelation, differenced model mostly white")
save_fig(fig, TASK, "A04.2_fig03_residual_acf", pd.DataFrame(cd), "MASE", "Shaded band = 95% under white noise.")
# fig04 robustness
rr = rb[rb.term.isin(["sum_beta (cumulative price terms, conditional)", "long_run_cumulative_elasticity (beta sum/(1-phi))"]) & rb.model_id.str.startswith("M2c")].copy()
rr["tag"] = rr.model_id.str.split("|").str[1]; rr["fuel"] = rr.model_id.str.split("|").str[0].str.split("_").str[-1]
fig, axs = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for ax, f in zip(axs, ["petrol", "diesel"]):
    g = rr[(rr.fuel == f) & (rr.term.str.startswith("sum_beta"))]
    ax.errorbar(g.estimate, range(len(g)), xerr=[g.estimate - g.ci_low, g.ci_high - g.estimate], fmt="o", color=COL[f], capsize=3)
    ax.set_yticks(range(len(g))); ax.set_yticklabels(g.tag, fontsize=7); ax.axvline(0, color="k", lw=.6); ax.set_title(f"{f}: sum of price terms (M2c)"); ax.set_xlabel("elasticity")
save_fig(fig, TASK, "A04.2_fig04_robustness", rr, "MASE/MIMIT", "Sub-samples have few observations; wide intervals are informative.")
# QA + manifest
qa = {"rows_in": len(d), "keys_unique": True, "n_obs_levels": int(dg[dg.model_id.str.startswith("M1")].n_obs.iloc[0]), "n_obs_diff": int(dg[dg.model_id.str.startswith("M2")].n_obs.iloc[0]),
      "estimates_rows": len(est), "robustness_rows": len(rb), "stable_phi_all": bool(dyn_.stable.all()), "no_nan_estimates": bool(est.estimate.notna().all())}
write_json(qa, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A04.2", [src], W, "log-log levels (month FE+trend) and differenced distributed lag with lagged dependent; HAC lag 3 (6, 12 sens.); price = MASE retail, MIMIT sens.", len(d), len(est), t0)
pd.set_option("display.width", 250, "display.max_colwidth", 60)
print(est[["model_id", "term", "estimate", "std_error", "ci_low", "ci_high", "p_value", "n_obs"]].round(3).to_string())
print(dyn_.round(3).to_string()); print(dg.round(3).to_string()); print(ur.round(3).to_string())
print(rb[["model_id", "term", "estimate", "ci_low", "ci_high", "n_obs"]].round(3).to_string())
