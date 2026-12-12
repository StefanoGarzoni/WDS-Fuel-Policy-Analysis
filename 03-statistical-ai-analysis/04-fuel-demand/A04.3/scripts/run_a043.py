"""A04.3 main run 2019-2025: tax vs market sensitivity of Italian fuel consumption. Reads colleague-common/outputs/demand_it_monthly.parquet."""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from a043_lib import *
t0 = time.time(); TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
src = os.path.join(COMMON_OUT, "demand_it_monthly.parquet")
d = panel("demand_it_monthly"); assert len(d) == 168 and not d.duplicated(["month", "fuel"]).any()
W = "2019-01..2025-12"; COL = {"petrol": "#4c78a8", "diesel": "#f58518"}
EST, DG, G = [], [], []
for f in ["petrol", "diesel"]:
    e, dg, g = fit(d, f, W); EST += e; DG += dg; G.append(g.assign(fuel=f))
    for tag, kw in [("HAC6", dict(hac=6)), ("excl_2020", dict(excl_covid=True)), ("covid_dummy", dict(covid_ctrl=True)), ("excl_energy_shock_2022-02_2023-03", dict(drop=MASK_2022))]:
        e, dg, _ = fit(d, f, W, tag=tag, **kw); EST += e; DG += dg
est = pd.DataFrame(EST); write_csv(est, TASK, "coefficients.csv"); write_csv(pd.DataFrame(DG), TASK, "diagnostics.csv")
s = pd.concat(G).reset_index()[["month", "fuel", "consumption_tonnes", "dlq", "dN", "dE", "mase_net_price_eur_l", "mase_excise_eur_l", "mase_vat_eur_l", "mase_retail_price_eur_l"]]
os.makedirs(os.path.join(TASK, "outputs"), exist_ok=True); s.to_parquet(os.path.join(TASK, "outputs", "tax_market_sample.parquet"), index=False)
ev = s[s.dE.abs() > 1e-6][["month", "fuel", "dE", "dN", "dlq"]]; write_csv(ev, TASK, "excise_change_months.csv")
k = est[(est.model_id.str.startswith("T1")) & est.term.str.startswith(("sum_market", "sum_excise"))].copy()
k["tag"] = k.model_id.str.split("|").str[1].fillna("main"); k["fuel"] = k.model_id.str.split("|").str[0].str.split("_").str[-1]; k["kind"] = k.term.str.split(" ").str[0]
fig, axs = plt.subplots(1, 2, figsize=(11, 4), sharex=True)
for ax, f in zip(axs, ["petrol", "diesel"]):
    g = k[k.fuel == f].reset_index(drop=True)
    for i, r in g.iterrows():
        ax.errorbar(r.estimate, i, xerr=[[r.estimate - r.ci_low], [r.ci_high - r.estimate]], fmt="o" if r.kind == "sum_market" else "s", color=COL[f] if r.kind == "sum_market" else "#444", capsize=3)
    ax.set_yticks(range(len(g))); ax.set_yticklabels([f"{r.kind} | {r.tag}" for _, r in g.iterrows()], fontsize=6); ax.axvline(0, color="k", lw=.6); ax.invert_yaxis(); ax.set_title(f"{f}: cumulative effect, lags 0-2"); ax.set_xlabel("% consumption per 1% of retail price from the component (95% CI, HAC)")
save_fig(fig, TASK, "A04.3_fig01_tax_vs_market_coefficients", k[["fuel", "tag", "kind", "estimate", "ci_low", "ci_high", "n_obs"]], "MASE consumption and price components", "Circles: market (net price); squares: excise. Excise changes in 6 months only; wide intervals reflect this. Not causal.")
fig, ax = plt.subplots(figsize=(8, 3.5)); e_ = s[s.fuel == "petrol"]
ax.bar(e_.month, e_.dE * 100, width=20, color="#444", label="excise component"); ax.plot(e_.month, e_.dN * 100, color=COL["petrol"], lw=1, label="net-price component")
ax.set_ylabel("% of last month's retail price"); ax.legend(frameon=False, fontsize=7); ax.set_title("Monthly price-change components (petrol); diesel excise moves on the same dates")
save_fig(fig, TASK, "A04.3_fig02_component_changes", e_[["month", "dE", "dN"]], "MASE", "Excise varies in 6 months, mostly the March 2022 cut and its 2022-12/2023-01 reversal.")
qa = {"rows_in": len(d), "estimates": len(est), "no_nan": bool(est.estimate.notna().all()), "excise_change_months_per_fuel": ev.groupby("fuel").size().to_dict()}
write_json(qa, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A04.3", [src], W, "differenced distributed lag (0-2) of consumption on VAT-inclusive net-price and excise components, lagged dependent, month FE, HAC(3); tests sum_market=sum_excise", len(d), len(est), t0)
pd.set_option("display.width", 250); print(est[est.model_id.str.count(r"\|") == 0][["model_id", "term", "estimate", "std_error", "ci_low", "ci_high", "p_value", "n_obs"]].round(3).to_string()); print(pd.DataFrame(DG).round(3).head(8).to_string()); print(ev.round(4).to_string())
