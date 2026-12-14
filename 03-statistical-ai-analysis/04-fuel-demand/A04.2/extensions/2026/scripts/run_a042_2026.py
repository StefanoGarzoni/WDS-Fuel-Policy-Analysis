"""A04.2 2026 extension: re-estimate on 2019-01..2026-10 (2026 = preliminary consumption, flagged with a level dummy; the Dec-2025 -> Jan-2026
cross-vintage difference is dropped). The main 2019-2025 estimate is recomputed alongside for comparison."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "scripts"))
from a042_lib import *
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
a = panel("demand_it_monthly"); b = panel("demand_it_monthly_2026")
d = pd.concat([a, b], ignore_index=True).sort_values(["fuel", "month"]).reset_index(drop=True)
assert not d.duplicated(["month", "fuel"]).any()
# MIMIT NaN in Oct 2026 stays NaN: MIMIT sensitivity uses 2019-01..2026-09
Wm, We = "2019-01..2025-12", "2019-01..2026-10"
rows, dyns = [], []
for f in ["petrol", "diesel"]:
    for tag, dd, w, kw in [("main_2019_2025", d[d.month < "2026-01-01"], Wm, {}), ("extended_2019_2026_10", d, We, {"prelim_from": pd.Timestamp("2026-01-01")}),
                           ("extended_excl_2020", d, We, {"prelim_from": pd.Timestamp("2026-01-01"), "exclude_covid": True}),
                           ("extended_MIMIT_to_2026_09", d[d.month <= "2026-09-01"], "2019-01..2026-09", {"prelim_from": pd.Timestamp("2026-01-01"), "price": "mimit"}),
                           ("only_2022_2026", d[d.month >= "2022-01-01"], "2022-01..2026-10", {"prelim_from": pd.Timestamp("2026-01-01")})]:
        e, s, dg, dr, _, _ = fit_fuel(dd.reset_index(drop=True), f, w, **kw)
        for r in e:
            if r["model_id"].startswith(("M1", "M2c")):
                r = dict(r); r["model_id"] += "|" + tag; rows.append(r)
        dr = dr.assign(spec=tag); dyns.append(dr)
est = pd.DataFrame(rows); write_csv(est, TASK, "elasticities_extended.csv")
dn = pd.concat(dyns); write_csv(dn, TASK, "dynamic_response_extended.csv")
cmp_ = est[est.term.isin(["log_price (elasticity)", "dlog_price_t (beta0)", "sum_beta (cumulative price terms, conditional)"])].copy()
cmp_["spec"] = cmp_.model_id.str.split("|").str[1]; cmp_["fuel"] = cmp_.model_id.str.split("|").str[0].str.split("_").str[-1]; cmp_["model"] = cmp_.model_id.str.split("|").str[0].str.rsplit("_", n=1).str[0]
write_csv(cmp_[["fuel", "model", "spec", "term", "estimate", "std_error", "ci_low", "ci_high", "n_obs", "window"]], TASK, "main_vs_extended.csv")
fig, axs = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
c2 = cmp_[(cmp_.term == "sum_beta (cumulative price terms, conditional)")]
for ax, f in zip(axs, ["petrol", "diesel"]):
    g = c2[c2.fuel == f]
    ax.errorbar(g.estimate, range(len(g)), xerr=[g.estimate - g.ci_low, g.ci_high - g.estimate], fmt="o", color=COL[f], capsize=3)
    ax.set_yticks(range(len(g))); ax.set_yticklabels(g.spec, fontsize=7); ax.axvline(0, color="k", lw=.6); ax.set_title(f"{f}: sum of price terms (M2c), HAC 3"); ax.set_xlabel("elasticity")
save_fig(fig, TASK, "A04.2x26_fig01_main_vs_extended", c2[["fuel", "spec", "estimate", "ci_low", "ci_high", "n_obs"]], "MASE; 2026 consumption preliminary", "Level dummy for preliminary series; Dec-25/Jan-26 difference dropped.")
write_json({"rows": len(est), "n_obs_extended_M2c": int(est[est.model_id.str.contains("extended_2019_2026_10")].n_obs.max()), "preliminary_dummy": True}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A04.2-ext2026", [os.path.join(COMMON_OUT, "demand_it_monthly.parquet"), os.path.join(COMMON_OUT, "demand_it_monthly_2026.parquet")], We, "same specs as main; prelim dummy; HAC 3", len(d), len(est), t0)
pd.set_option("display.width", 250, "display.max_colwidth", 60)
print(cmp_[["fuel", "model", "spec", "term", "estimate", "ci_low", "ci_high", "n_obs"]].round(3).to_string())
