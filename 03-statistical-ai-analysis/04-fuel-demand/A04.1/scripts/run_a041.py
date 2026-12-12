"""A04.1 consumption evolution and seasonality (descriptive [D]) from colleague-common/outputs/demand_it_monthly.parquet."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
from scipy import stats

t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
src = os.path.join(COMMON_OUT, "demand_it_monthly.parquet")
d = panel("demand_it_monthly").sort_values(["fuel", "month"]).reset_index(drop=True)
assert not d.duplicated(["month", "fuel"]).any() and len(d) == 168 and (d.consumption_tonnes > 0).all()

# ---- monthly trends
parts = []
for f, g in d.groupby("fuel"):
    g = g.set_index("month").copy()
    q = g.consumption_tonnes
    g["yoy_pct"] = 100 * (q / q.shift(12) - 1)                       # same month previous year, denominator > 0
    g["roll12_mean_tonnes"] = q.rolling(12).mean()
    g["index_2019_100"] = 100 * q / q[q.index.year == 2019].mean()   # base: mean monthly tonnes in 2019
    g["mase_price_yoy_pct"] = 100 * (g.mase_retail_price_eur_l / g.mase_retail_price_eur_l.shift(12) - 1)
    parts.append(g.reset_index())
mt = pd.concat(parts)
mt = mt[["month", "fuel", "consumption_tonnes", "yoy_pct", "roll12_mean_tonnes", "index_2019_100", "mase_retail_price_eur_l", "mimit_price_eur_l", "mase_price_yoy_pct"]]
write_csv(mt, TASK, "monthly_trends.csv")

# ---- annual totals (12 complete months each)
a = d.assign(year=d.month.dt.year).groupby(["fuel", "year"]).agg(total_tonnes=("consumption_tonnes", "sum"), n_months=("consumption_tonnes", "size")).reset_index()
assert (a.n_months == 12).all()
a["yoy_pct"] = a.groupby("fuel").total_tonnes.pct_change() * 100
a["index_2019_100"] = a.groupby("fuel").total_tonnes.transform(lambda s: 100 * s / s.iloc[0])
a["share_of_petrol_plus_diesel_pct"] = 100 * a.total_tonnes / a.groupby("year").total_tonnes.transform("sum")
write_csv(a, TASK, "annual_totals.csv")

# ---- seasonality: ratio to centred 12-month moving average, averaged by calendar month
rows = []
for f, g in d.groupby("fuel"):
    q = g.set_index("month").consumption_tonnes
    cma = q.rolling(12, center=True).mean().rolling(2).mean().shift(-1)   # 2x12 centred MA
    r = (q / cma).dropna()
    for m, s in r.groupby(r.index.month):
        rows.append(dict(fuel=f, month_of_year=m, seasonal_ratio=s.mean(), sd=s.std(), n_years=len(s), min=s.min(), max=s.max()))
se = pd.DataFrame(rows)
se["seasonal_ratio_normalised"] = se.seasonal_ratio / se.groupby("fuel").seasonal_ratio.transform("mean")
se["rank_high_to_low"] = se.groupby("fuel").seasonal_ratio_normalised.rank(ascending=False).astype(int)
write_csv(se, TASK, "seasonality.csv")

# ---- lag correlations: price at t-k vs consumption at t, k=0..3, on log differences
wide = d.pivot(index="month", columns="fuel", values=["consumption_tonnes", "mase_retail_price_eur_l", "mimit_price_eur_l"])
lc = []
for f in ["petrol", "diesel"]:
    lq = np.log(wide[("consumption_tonnes", f)]); lp = np.log(wide[("mase_retail_price_eur_l", f)]); lm = np.log(wide[("mimit_price_eur_l", f)])
    dq = lq.diff(); dp = lp.diff(); dm_ = lm.diff()
    dq_sa = dq - dq.groupby(dq.index.month).transform("mean")   # remove calendar-month mean of the growth rate
    yq = lq.diff(12); yp = lp.diff(12)
    specs = {"dlog_mom_consumption_deseason_vs_dlog_mom_price": (dq_sa, dp), "dlog_mom_vs_dlog_mom_mimit_price": (dq_sa, dm_),
             "dlog_yoy_vs_dlog_yoy_price": (yq, yp), "level_log_vs_log_price_NOT_DETRENDED": (lq, lp)}
    for name, (y, x) in specs.items():
        for excl in [False, True]:
            for k in range(4):
                z = pd.concat([y, x.shift(k)], axis=1, keys=["y", "x"]).dropna()
                if excl: z = z[(z.index < "2020-03-01") | (z.index > "2020-12-01")]
                n = len(z); r = z.corr().iloc[0, 1]; rs = stats.spearmanr(z.y, z.x)[0]
                zz = np.arctanh(r); se_ = 1 / np.sqrt(max(n - 3, 1))
                lc.append(dict(fuel=f, spec=name, excl_2020_03_12=excl, lag_k_months=k, n=n, pearson=r, spearman=rs,
                               ci_low_naive=np.tanh(zz - 1.96 * se_), ci_high_naive=np.tanh(zz + 1.96 * se_)))
lc = pd.DataFrame(lc)
write_csv(lc, TASK, "lag_correlations.csv")

# ---- figures
def fuelcolor(f): return COL[f]
# fig01 monthly with rolling 12
fig, axs = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
for ax, f in zip(axs, ["petrol", "diesel"]):
    g = mt[mt.fuel == f]
    ax.plot(g.month, g.consumption_tonnes / 1e3, color=fuelcolor(f), lw=1, alpha=.6, label="monthly")
    ax.plot(g.month, g.roll12_mean_tonnes / 1e3, color=fuelcolor(f), lw=2.2, label="rolling 12-month mean")
    ax.set_ylabel(f"{f} (kt/month)"); ax.legend(loc="upper right", frameon=False)
axs[0].set_title("Italy monthly fuel consumption (MASE definitive), 2019-2025, thousand tonnes")
save_fig(fig, TASK, "A04.1_fig01_monthly_trends", mt[["month", "fuel", "consumption_tonnes", "roll12_mean_tonnes"]].assign(unit="tonnes", n_obs=84), "MASE (SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION)", "Rolling mean needs 12 months so starts Dec 2019. Description only.")
# fig02 index
fig, ax = plt.subplots(figsize=(9, 4))
for f in ["petrol", "diesel"]:
    g = mt[mt.fuel == f]; ax.plot(g.month, g.index_2019_100, color=fuelcolor(f), label=f)
ax.axhline(100, color="k", lw=.6); ax.set_ylabel("index, 2019 monthly mean = 100"); ax.legend(frameon=False)
ax.set_title("Consumption index (2019 = 100): the 2020 trough and the diesel/petrol divergence")
save_fig(fig, TASK, "A04.1_fig02_index_2019", mt[["month", "fuel", "index_2019_100"]].assign(unit="index"), "MASE", "Index against the 2019 average of monthly tonnes; seasonal pattern not removed.")
# fig03 heatmaps YoY
fig, axs = plt.subplots(1, 2, figsize=(11, 3.8))
hm = []
for ax, f in zip(axs, ["petrol", "diesel"]):
    g = mt[(mt.fuel == f) & mt.yoy_pct.notna()].copy(); g["year"] = g.month.dt.year; g["moy"] = g.month.dt.month
    p = g.pivot(index="year", columns="moy", values="yoy_pct")
    im = ax.imshow(p.values, aspect="auto", cmap="RdBu", vmin=-40, vmax=40)
    ax.set_xticks(range(12)); ax.set_xticklabels(range(1, 13)); ax.set_yticks(range(len(p))); ax.set_yticklabels(p.index)
    for i in range(p.shape[0]):
        for j in range(p.shape[1]):
            if not np.isnan(p.values[i, j]): ax.text(j, i, f"{p.values[i,j]:.0f}", ha="center", va="center", fontsize=6)
    ax.set_title(f"{f}: YoY change (%)"); ax.grid(False)
    hm.append(g[["month", "fuel", "yoy_pct"]])
fig.colorbar(im, ax=axs, shrink=.8, label="% vs same month previous year")
save_fig(fig, TASK, "A04.1_fig03_yoy_heatmap", pd.concat(hm).assign(unit="pct"), "MASE", "Relative % change (not pp). 2021 reflects the 2020 base effect.")
# fig04 lag correlations
fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
w = lc[(lc.spec == "dlog_mom_consumption_deseason_vs_dlog_mom_price") & (~lc.excl_2020_03_12)]
for ax, f in zip(axs, ["petrol", "diesel"]):
    g = w[w.fuel == f]
    ax.bar(g.lag_k_months, g.pearson, color=fuelcolor(f), yerr=[g.pearson - g.ci_low_naive, g.ci_high_naive - g.pearson], capsize=3)
    for _, r in g.iterrows(): ax.text(r.lag_k_months, 0.02, f"n={int(r.n)}", ha="center", fontsize=7)
    ax.axhline(0, color="k", lw=.6); ax.set_xlabel("k: price at t-k vs consumption at t (months)"); ax.set_title(f)
axs[0].set_ylabel("Pearson r (log MoM changes, consumption deseasonalised)")
fig.suptitle("Lagged price-consumption correlations (naive 95% CI, ignores autocorrelation)")
save_fig(fig, TASK, "A04.1_fig04_lag_correlations", w, "MASE", "Association only: common causes (activity, season, shocks) drive both series.")
# fig05 scatter
fig, axs = plt.subplots(1, 2, figsize=(9, 4))
sc = []
for ax, f in zip(axs, ["petrol", "diesel"]):
    lq = np.log(wide[("consumption_tonnes", f)]); lp = np.log(wide[("mase_retail_price_eur_l", f)])
    z = pd.concat([lq.diff(12), lp.diff(12)], axis=1, keys=["dlog_yoy_consumption", "dlog_yoy_price"]).dropna()
    ax.scatter(z.dlog_yoy_price * 100, z.dlog_yoy_consumption * 100, s=14, color=fuelcolor(f), alpha=.7)
    ax.set_xlabel("YoY log change of price (%)"); ax.set_ylabel("YoY log change of consumption (%)"); ax.set_title(f"{f} (n={len(z)})")
    sc.append(z.reset_index().assign(fuel=f))
save_fig(fig, TASK, "A04.1_fig05_scatter_yoy", pd.concat(sc), "MASE", "YoY changes overlap (autocorrelated); 2020-21 dominate the cloud.")
# fig06 seasonality
fig, ax = plt.subplots(figsize=(8, 3.8))
for f in ["petrol", "diesel"]:
    g = se[se.fuel == f]; ax.errorbar(g.month_of_year, g.seasonal_ratio_normalised, yerr=g["sd"], color=fuelcolor(f), marker="o", capsize=2, label=f)
ax.axhline(1, color="k", lw=.6); ax.set_xticks(range(1, 13)); ax.set_xlabel("month of year"); ax.set_ylabel("seasonal ratio (mean = 1)"); ax.legend(frameon=False)
ax.set_title("Seasonal profile: ratio to centred 12-month moving average (bars = SD over years)")
save_fig(fig, TASK, "A04.1_fig06_seasonality", se, "MASE", "Calendar effects (working days, holidays) are not separated.")

# ---- qa + manifest
qa = {"rows_in": len(d), "keys_unique": True, "months": int(d.month.nunique()), "annual_n_months_all_12": True,
      "yoy_defined_rows": int(mt.yoy_pct.notna().sum()), "yoy_expected": 2 * (84 - 12), "lag_corr_rows": len(lc),
      "consumption_range_tonnes": [float(d.consumption_tonnes.min()), float(d.consumption_tonnes.max())]}
write_json(qa, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A04.1", [src], "2019-01-01..2025-12-01", "YoY=Q_t/Q_{t-12}-1; index base 2019 mean; lag convention price(t-k) vs consumption(t); seasonality=ratio to 2x12 centred MA",
             len(d), len(mt), t0)
print(a.to_string()); print(se[se.rank_high_to_low.isin([1, 12])].to_string())
print(lc[(lc.excl_2020_03_12 == False)].pivot_table(index=["fuel", "spec"], columns="lag_k_months", values="pearson").round(3).to_string())
