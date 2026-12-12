"""A04.3 2026 extension: 2019-01..2026-10 (2026 consumption preliminary, flagged by a level dummy; Dec-2025 -> Jan-2026 cross-vintage difference dropped).
The 2019-2025 estimate is recomputed alongside. Same specification as the main run."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "scripts"))
from a043_lib import *
t0 = time.time(); TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
a = panel("demand_it_monthly"); b = panel("demand_it_monthly_2026")
d = pd.concat([a, b], ignore_index=True).sort_values(["fuel", "month"]).reset_index(drop=True); assert not d.duplicated(["month", "fuel"]).any()
P = pd.Timestamp("2026-01-01"); rows, dgs, EV = [], [], []
for f in ["petrol", "diesel"]:
    for tag, dd, w, kw in [("main_2019_2025", d[d.month < "2026-01-01"], "2019-01..2025-12", {}), ("extended_2019_2026_10", d, "2019-01..2026-10", {"prelim_from": P}),
                           ("extended_excl_2020", d, "2019-01..2026-10", {"prelim_from": P, "excl_covid": True})]:
        e, dg, g = fit(dd.reset_index(drop=True), f, w, tag=tag, **kw); rows += e; dgs += dg
        if tag == "extended_2019_2026_10": EV.append(g[g.dE.abs() > 1e-6][["dE"]].assign(fuel=f).reset_index())
ev = pd.concat(EV); est = pd.DataFrame(rows); write_csv(est, TASK, "coefficients_extended.csv"); write_csv(pd.DataFrame(dgs), TASK, "diagnostics_extended.csv"); write_csv(ev, TASK, "excise_change_months_extended.csv")
k = est[est.model_id.str.startswith("T1") & est.term.str.startswith(("sum_market", "sum_excise"))].copy()
k["spec"] = k.model_id.str.split("|").str[1]; k["fuel"] = k.model_id.str.split("|").str[0].str.split("_").str[-1]; k["kind"] = k.term.str.split(" ").str[0]
write_csv(k[["fuel", "spec", "kind", "estimate", "std_error", "ci_low", "ci_high", "n_obs", "window"]], TASK, "main_vs_extended.csv")
fig, axs = plt.subplots(1, 2, figsize=(10, 3.5), sharex=True)
for ax, f in zip(axs, ["petrol", "diesel"]):
    g = k[k.fuel == f].reset_index(drop=True)
    for i, r in g.iterrows(): ax.errorbar(r.estimate, i, xerr=[[r.estimate - r.ci_low], [r.ci_high - r.estimate]], fmt="o" if r.kind == "sum_market" else "s", color="#4c78a8" if r.kind == "sum_market" else "#444", capsize=3)
    ax.set_yticks(range(len(g))); ax.set_yticklabels([f"{r.kind} | {r.spec}" for _, r in g.iterrows()], fontsize=6); ax.axvline(0, color="k", lw=.6); ax.invert_yaxis(); ax.set_title(f); ax.set_xlabel("cumulative effect, lags 0-2 (95% CI, HAC 3)")
save_fig(fig, TASK, "A04.3_ext2026_fig01_main_vs_extended", k[["fuel", "spec", "kind", "estimate", "ci_low", "ci_high", "n_obs"]], "MASE and preliminary 2026 consumption", "2026 consumption is preliminary; 2026 adds several excise changes (excise_change_months_extended.csv), so excise is identified from more months than in the main run.")
run_manifest(TASK, "A04.3-2026", [os.path.join(COMMON_OUT, "demand_it_monthly.parquet"), os.path.join(COMMON_OUT, "demand_it_monthly_2026.parquet")], "2019-01..2026-10", "A04.3 spec on main, extended and extended excl. 2020", len(d), len(est), t0)
pd.set_option("display.width", 250); print(k[["fuel", "spec", "kind", "estimate", "ci_low", "ci_high", "n_obs"]].round(2).to_string()); print(ev.to_string())
