import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from a052_lib import *
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
mob = panel("mobility_country_monthly"); dem = panel("demand_it_monthly")
assert len(mob) == 336 and mob[[c for c in mob.columns if c.startswith("ob_") and "flag" not in c and "sha" not in c]].notna().all().all()
P = italy_panel(mob, dem); assert len(P) == 84
W = "2019-01..2025-12"
pe = mob[["iso3", "month", "bev_share_pct", "phev_share_pct", "ev_share_pct", "ob_petrol_with_tax_eur_l", "ob_diesel_with_tax_eur_l", "ob_petrol_without_tax_eur_l", "ob_diesel_without_tax_eur_l", "ob_n_weeks", "ob_flag_lt4_weeks"]]
pe = pe.merge(P[["month", "mase_petrol_eur_l", "mase_diesel_eur_l", "mimit_petrol_eur_l", "mimit_diesel_eur_l"]].assign(iso3="ITA"), on=["iso3", "month"], how="left", validate="one_to_one")
write_csv(pe, TASK, "price_ev_panel.csv")
# ---- Italy baseline (Oil Bulletin with tax = main common-source price)
est, dg, lc = [], [], []
for f in ["petrol", "diesel"]:
    e, d_, _ = fit_all(P, f, W); est.append(e); dg.append(d_); lc += lagcorr(P, f, W)
# ---- comparative panel
cest, var = [], []
for f in ["petrol", "diesel"]:
    e, v = fit_comp(mob, f, W); cest.append(e); var.append(v)
    for iso in ["ITA", "DEU", "FRA", "ESP"]:
        e2, v2 = fit_comp(mob, f, W, tag=f"|LOO_{iso}", drop=iso); cest.append(e2); var.append(v2)
    e3, _ = fit_comp(mob, f, W, tag="|excl_2020_03_12", exclude_covid=True); cest.append(e3)
est = pd.concat(est + cest); write_csv(est, TASK, "coefficients.csv"); write_csv(pd.concat(dg), TASK, "model_diagnostics.csv")
write_csv(pd.DataFrame(var), TASK, "panel_identifying_variation.csv")
# ---- lag correlations: Italy, each country, pooled (cross-country month-demeaned = removes common month shocks)
for f in ["petrol", "diesel"]:
    d = comp_panel(mob, f)
    for kk in range(4):
        d[f"x{kk}"] = d.groupby("iso3").dp.shift(kk)
    for k in ["bev", "phev"]:
        y = f"d_{k}_share_pp"
        for iso, g in list(d.groupby("iso3")) + [("POOLED_countries_month_demeaned", None)]:
            for kk in range(4):
                if g is None:
                    z = d.dropna(subset=[y, f"x{kk}"]).copy(); z["yy"] = z[y] - z.groupby("ym")[y].transform("mean"); z["xx"] = z[f"x{kk}"] - z.groupby("ym")[f"x{kk}"].transform("mean")
                else:
                    z = g.dropna(subset=[y, f"x{kk}"]).assign(yy=lambda s: s[y], xx=lambda s: s[f"x{kk}"])
                if iso == "ITA" and False: continue
                r, p = stats.pearsonr(z.yy, z.xx); lc.append(dict(fuel=f, target=y, lag_k_months=kk, n=len(z), pearson=r, p_value=p, spearman=stats.spearmanr(z.yy, z.xx)[0], window=W, scope=iso))
lc = pd.DataFrame(lc)
lc["scope"] = lc.scope.fillna("ITA_baseline_OilBulletin"); write_csv(lc, TASK, "lag_correlations.csv")
# ---- Italy robustness (price source, window, HAC, flagged months)
rob = []
for f in ["petrol", "diesel"]:
    for tag, kw, w in [("MASE_price", dict(pcol="mase_{fuel}_eur_l"), W), ("MIMIT_price", dict(pcol="mimit_{fuel}_eur_l"), W), ("OB_without_tax", dict(pcol="ob_{fuel}_without_tax_eur_l"), W), ("excl_2020_03_12", dict(exclude_covid=True), W)]:
        e, _, _ = fit_all(P, f, w, tag="|" + tag, **kw); rob.append(e)
    e, _, _ = fit_all(P[~P.ob_flag_lt4_weeks].reset_index(drop=True), f, W, tag="|excl_months_lt4_weeks_AS_SPARSE_SAMPLE_gaps_not_differenced_across"); 
    for tag, lo in [("2022_onward", "2022-01-01"), ("2021_onward", "2021-01-01")]:
        e, _, _ = fit_all(P[P.month >= lo].reset_index(drop=True), f, f"{lo[:7]}..2025-12", tag="|" + tag); rob.append(e)
    for h in (6, 12):
        e, _, _ = fit_all(P, f, W, tag=f"|HAC{h}", hac=h); rob.append(e)
# joint two-fuel collinearity check (Italy, OB)
Pj = P.copy()
for f in ["petrol", "diesel"]: Pj[f"dp_{f}"] = Pj[f"ob_{f}_with_tax_eur_l"].diff() / SCALE
Pj["d_bev"] = Pj.bev_share_pct.diff(); zj = Pj.dropna(subset=["d_bev", "dp_petrol", "dp_diesel"])
rj = ols("d_bev ~ dp_petrol + dp_diesel + C(moy)", zj, 3)
joint = [row("S3_joint_bev", "d_bev_share_pp", f"dprice_{f}_t (pp per +0.10 EUR/l)", rj, f"dp_{f}", len(zj), "pp per +0.10 EUR/l", W, "OLS differences both fuels, month FE, HAC(3)") for f in ["petrol", "diesel"]]
corr_pd = float(zj[["dp_petrol", "dp_diesel"]].corr().iloc[0, 1])
rob = pd.concat(rob + [pd.DataFrame(joint)]); rob = rob[rob.term.str.contains("sum lags|dprice_t \\(|dprice_petrol|dprice_diesel") | rob.model_id.str.startswith("S3")]
write_csv(rob, TASK, "robustness.csv")
# ---- figures
cs = {"ITA": COL["ITA"], "DEU": "#555555", "FRA": "#2a7fb8", "ESP": "#d4a017"}
fig, axs = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
for ax, f in zip(axs[:2], ["petrol", "diesel"]):
    for iso in cs:
        g = mob[mob.iso3 == iso]; ax.plot(g.month, g[f"ob_{f}_with_tax_eur_l"], color=cs[iso], lw=2.6 if iso == "ITA" else 1.1, label=iso)
    ax.set_ylabel(f"{f} (EUR/l, with tax)"); 
axs[0].legend(frameon=False, ncol=4); axs[0].set_title("EU Oil Bulletin prices (monthly mean of weekly) and BEV share of new registrations")
for iso in cs:
    g = mob[mob.iso3 == iso]; axs[2].plot(g.month, g.bev_share_pct, color=cs[iso], lw=2.6 if iso == "ITA" else 1.1)
axs[2].set_ylabel("BEV share (%)")
save_fig(fig, TASK, "A05.2_fig01_prices_and_shares", mob[["iso3", "month", "ob_petrol_with_tax_eur_l", "ob_diesel_with_tax_eur_l", "bev_share_pct", "phev_share_pct"]], "EU Oil Bulletin; Ember (vintage 901e40e7)", "Aligned panels, no dual axis. Monthly price = mean of weekly Monday observations.")
fig, axs = plt.subplots(2, 2, figsize=(11, 6.5), sharey=True)
for i, f in enumerate(["petrol", "diesel"]):
    for j, scope in enumerate(["ITA_baseline_OilBulletin", "POOLED_countries_month_demeaned"]):
        ax = axs[i, j]
        for k, off, c in [("d_bev_share_pp", -.15, COL["BEV"]), ("d_phev_share_pp", .15, COL["PHEV"])]:
            g = lc[(lc.fuel == f) & (lc.target == k) & (lc.scope == scope)]; ax.bar(g.lag_k_months + off, g.pearson, width=.3, color=c, label=k.split("_")[1].upper())
        ax.axhline(0, color="k", lw=.6); ax.set_title(f"{f}: {scope.split('_')[0]}", fontsize=9); ax.set_xlabel("k (months): price change t-k")
axs[0, 0].legend(frameon=False); axs[0, 0].set_ylabel("Pearson r (MoM changes)")
save_fig(fig, TASK, "A05.2_fig02_lag_correlations", lc[lc.scope.isin(["ITA_baseline_OilBulletin", "POOLED_countries_month_demeaned"])], "Oil Bulletin; Ember", "Pooled = month-demeaned across countries (removes common shocks); n=80-83 (Italy) / 320-336 (pooled, not independent).")
k_ = est[est.term.str.startswith("sum lags") & est.model_id.str.contains(r"S1_|P1_|P2_") & ~est.model_id.str.contains("LOO|excl")].copy()
fig, ax = plt.subplots(figsize=(8, 5))
for i, (_, r) in enumerate(k_.iterrows()):
    ax.errorbar(r.estimate, i, xerr=[[r.estimate - r.ci_low], [r.ci_high - r.estimate]], fmt="o", color=COL["petrol"] if "petrol" in r.model_id else COL["diesel"], capsize=3)
ax.set_yticks(range(len(k_))); ax.set_yticklabels(k_.model_id, fontsize=6.5); ax.axvline(0, color="k", lw=.6); ax.invert_yaxis()
ax.set_xlabel("pp change of share per +0.10 EUR/l, sum of lags 0-3 (95% CI)"); ax.set_title("A05.2: Italy baseline (S1) and 4-country panels (P1, P2)")
save_fig(fig, TASK, "A05.2_fig03_coefficient_plot", k_, "Oil Bulletin; Ember", "Associative. P1 cluster by month; P2 HC1 with month-year FE (identification from cross-country differences only).")
fig, axs = plt.subplots(1, 2, figsize=(9, 3.8)); sc = []
for ax, f in zip(axs, ["petrol", "diesel"]):
    z = comp_panel(mob, f).dropna(subset=["d_bev_share_pp", "dp"])
    for iso in cs: s = z[z.iso3 == iso]; ax.scatter(s.dp, s.d_bev_share_pp, s=10, color=cs[iso], alpha=.6, label=iso)
    ax.set_xlabel("price change (units of 0.10 EUR/l)"); ax.set_ylabel("change in BEV share (pp)"); ax.set_title(f"{f} (n={len(z)}, countries not independent)"); sc.append(z[["iso3", "month", "dp", "d_bev_share_pp"]].assign(fuel=f))
axs[0].legend(frameon=False, fontsize=7)
save_fig(fig, TASK, "A05.2_fig04_scatter_changes", pd.concat(sc), "Oil Bulletin; Ember", "Month-over-month changes, no adjustment; countries move together.")
write_json({"rows_panel": len(pe), "keys_unique": bool(not pe.duplicated(["iso3", "month"]).any()), "n_obs_S1_italy": int(est[est.model_id.str.startswith("S1_")].n_obs.max()), "n_obs_panel_P1": int(est[est.model_id.str.startswith("P1_")].n_obs.max()),
            "corr_dprice_petrol_diesel_italy": corr_pd, "price_source_main": "EU Oil Bulletin with tax, monthly mean of weekly Monday observations", "ob_months_lt4_weeks": int(pe.ob_flag_lt4_weeks.sum()), "status": "RUN_PASS comparative panel included"}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A05.2", [os.path.join(COMMON_OUT, "mobility_country_monthly.parquet"), os.path.join(COMMON_OUT, "demand_it_monthly.parquet")], W, "dshare_pp on dprice (0.10 EUR/l units) lags 0-3, month FE (Italy) / country FE + month-year FE (panel), HAC3 / cluster-month / HC1", len(pe), len(est), t0, extra={"price_snapshot_sha256": mob.ob_snapshot_sha256.iloc[0]})
pd.set_option("display.width", 250, "display.max_colwidth", 70)
print(est[est.term.str.startswith("sum lags") & ~est.model_id.str.contains("excl|LOO")][["model_id", "estimate", "std_error", "ci_low", "ci_high", "p_value", "n_obs"]].round(3).to_string())
print(est[est.term.str.startswith("sum lags") & est.model_id.str.contains("LOO|excl")][["model_id", "estimate", "ci_low", "ci_high", "n_obs"]].round(2).to_string())
print(pd.DataFrame(var).round(3).to_string()); print(lc[(lc.lag_k_months.isin([0, 1])) & lc.scope.isin(["ITA_baseline_OilBulletin", "POOLED_countries_month_demeaned"])].round(3).to_string()); print("corr", corr_pd)
print(rob[rob.term.str.startswith("sum lags")][["model_id", "estimate", "ci_low", "ci_high", "n_obs"]].round(2).to_string())
print(est[est.model_id.str.contains("S2_levels_lag0")][["model_id", "estimate", "ci_low", "ci_high"]].round(3))
