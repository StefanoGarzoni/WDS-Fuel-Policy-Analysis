"""A05.2 2026 extension: Italy sample 2019-01..2026-10 (Ember Jan-Oct 2026 + Oil Bulletin prices (main); MASE/MIMIT sensitivities in main A05.2); main 2019-2025 re-run for comparison."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "scripts"))
from a052_lib import *
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
mob = pd.concat([panel("mobility_country_monthly"), panel("mobility_country_monthly_2026")], ignore_index=True)
dem = pd.concat([panel("demand_it_monthly"), panel("demand_it_monthly_2026")], ignore_index=True)
P = italy_panel(mob, dem); assert len(P) == 94
rows = []
for f in ["petrol", "diesel"]:
    for tag, sub, w, kw in [("main_2019_2025", P[P.month < "2026-01-01"], "2019-01..2025-12", {}), ("extended_2019_2026_10", P, "2019-01..2026-10", {}),
                            ("extended_excl_2020", P, "2019-01..2026-10", {"exclude_covid": True}), ("only_2022_2026_10", P[P.month >= "2022-01-01"], "2022-01..2026-10", {})]:
        e, _, _ = fit_all(sub.reset_index(drop=True), f, w, tag="|" + tag, **kw); rows.append(e)
crow = []
for f in ["petrol", "diesel"]:
    for tag, sub, w in [("main_2019_2025", mob[mob.month < "2026-01-01"], "2019-01..2025-12"), ("extended_2019_2026_10", mob, "2019-01..2026-10"), ("only_2022_2026_10", mob[mob.month >= "2022-01-01"], "2022-01..2026-10")]:
        e, v = fit_comp(sub, f, w, tag="|panel_" + tag); crow.append(e)
        for iso in ["ITA", "DEU", "FRA", "ESP"]:
            if tag == "extended_2019_2026_10": e2, _ = fit_comp(sub, f, w, tag=f"|panel_{tag}|LOO_{iso}", drop=iso); crow.append(e2)
cest = pd.concat(crow); write_csv(cest, TASK, "coefficients_panel_extended.csv")
est = pd.concat(rows); write_csv(est, TASK, "coefficients_extended.csv")
key = est[est.term.str.startswith("sum lags") | est.model_id.str.contains("single_lag0_|S2_levels_lag0")].copy()
key["spec"] = key.model_id.str.split("|").str[1]; write_csv(key, TASK, "main_vs_extended.csv")
s = key[key.term.str.startswith("sum lags")]
fig, axs = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for ax, k in zip(axs, ["bev", "phev"]):
    g = s[s.model_id.str.contains(f"_{k}_")]
    ax.errorbar(g.estimate, range(len(g)), xerr=[g.estimate - g.ci_low, g.ci_high - g.estimate], fmt="o", color=COL[k.upper()], capsize=3)
    ax.set_yticks(range(len(g))); ax.set_yticklabels([m.replace("S1_dl0-3_", "") for m in g.model_id], fontsize=6.5); ax.axvline(0, color="k", lw=.6); ax.set_title(f"{k.upper()}: sum of lags 0-3"); ax.set_xlabel("pp per +0.10 EUR/l")
save_fig(fig, TASK, "A05.2x26_fig01_main_vs_extended", s[["model_id", "spec", "estimate", "ci_low", "ci_high", "n_obs"]], "MASE; Ember (vintage 901e40e7)", "2026: Jan-Oct only; associative.")
write_json({"panel_rows": len(P), "last_month": str(P.month.max().date()), "n_obs_S1_extended": int(est[est.model_id.str.contains("S1_dl0-3_bev_petrol\\|extended_2019_2026_10")].n_obs.iloc[0]), "comparative_panel": "included (EU Oil Bulletin, 4 countries, Jan-Oct 2026), see coefficients_panel_extended.csv", "panel_rows_all_countries": len(mob), "status": "RUN_PASS"}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A05.2-ext2026", [os.path.join(COMMON_OUT, "mobility_country_monthly_2026.parquet"), os.path.join(COMMON_OUT, "demand_it_monthly_2026.parquet")], "2019-01..2026-10", "as main", len(P), len(est), t0)
pd.set_option("display.width", 250, "display.max_colwidth", 60)
print(cest[cest.term.str.startswith("sum lags")][["model_id", "estimate", "ci_low", "ci_high", "n_obs"]].round(2).to_string())
print(s[["model_id", "estimate", "ci_low", "ci_high", "n_obs"]].round(3).to_string())
print(key[key.model_id.str.contains("S2_levels_lag0")][["model_id", "estimate", "ci_low", "ci_high", "n_obs"]].round(3).to_string())
