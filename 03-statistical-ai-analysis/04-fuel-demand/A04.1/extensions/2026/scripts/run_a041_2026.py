"""A04.1 2026 extension [D]: Jan-Oct equal-period comparison. 2026 consumption = PRELIMINARY workbook, never mixed into the definitive main series."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
s_main = os.path.join(COMMON_OUT, "demand_it_monthly.parquet"); s26 = os.path.join(COMMON_OUT, "demand_it_monthly_2026.parquet")
a = panel("demand_it_monthly"); b = panel("demand_it_monthly_2026")
a["series"] = "definitive"; b["series"] = "preliminary_2026"
d = pd.concat([a, b], ignore_index=True)
d = d[d.month.dt.month <= 10]                                    # equal period: Jan-Oct of every year (Oct 2026 is the last complete month)
assert not d.duplicated(["month", "fuel"]).any()
rows = []
for f, g in d.groupby("fuel"):
    g = g.assign(year=g.month.dt.year)
    for y, s in g.groupby("year"):
        assert len(s) == 10
        rows.append(dict(fuel=f, year=y, n_months=10, period="Jan-Oct", series=s.series.iloc[0], tonnes_jan_oct=s.consumption_tonnes.sum(),
                         price_consumption_weighted_eur_l=(s.mase_retail_price_eur_l * s.consumption_tonnes).sum() / s.consumption_tonnes.sum()))
ep = pd.DataFrame(rows).sort_values(["fuel", "year"])
ep["yoy_pct_same_months"] = ep.groupby("fuel").tonnes_jan_oct.pct_change() * 100
ep["index_2019_100_same_months"] = ep.groupby("fuel").tonnes_jan_oct.transform(lambda x: 100 * x / x.iloc[0])
ep["price_change_eur_l_vs_prev_year"] = ep.groupby("fuel").price_consumption_weighted_eur_l.diff()
write_csv(ep, TASK, "equal_period_comparison.csv")
mm = d[d.month >= "2025-01-01"].copy()
mm = mm.assign(moy=mm.month.dt.month, yr=mm.month.dt.year); w = mm.pivot(index="moy", columns=["fuel", "yr"], values="consumption_tonnes")
yo = []
for f in ["petrol", "diesel"]:
    for m in range(1, 11):
        yo.append(dict(fuel=f, month_of_year=m, tonnes_2025_definitive=w[(f, 2025)][m], tonnes_2026_preliminary=w[(f, 2026)][m], yoy_pct=100 * (w[(f, 2026)][m] / w[(f, 2025)][m] - 1)))
yo = pd.DataFrame(yo); write_csv(yo, TASK, "monthly_yoy_2026.csv")
# fig: Jan-Oct tonnes by year
fig, axs = plt.subplots(1, 2, figsize=(10, 3.8))
for ax, f in zip(axs, ["petrol", "diesel"]):
    g = ep[ep.fuel == f]
    ax.bar(g.year.astype(str), g.tonnes_jan_oct / 1e6, color=[COL[f] if s == "definitive" else "white" for s in g.series], edgecolor=COL[f], hatch=["" if s == "definitive" else "//" for s in g.series])
    ax.set_title(f"{f}: Jan-Oct total (Mt)"); ax.set_ylabel("million tonnes, Jan-Oct")
save_fig(fig, TASK, "A04.1x26_fig01_jan_oct_totals", ep, "MASE definitive 2019-2025; 2026 = preliminary workbook (hatched)", "Same 10 months every year; 2026 not annualised; preliminary vs definitive may be revised.")
fig, ax = plt.subplots(figsize=(8, 3.6))
for f in ["petrol", "diesel"]:
    g = yo[yo.fuel == f]; ax.plot(g.month_of_year, g.yoy_pct, marker="o", color=COL[f], label=f)
ax.axhline(0, color="k", lw=.6); ax.set_xlabel("month of 2026"); ax.set_ylabel("% vs same month 2025"); ax.legend(frameon=False)
ax.set_title("2026 (preliminary) vs 2025 (definitive), monthly YoY %")
save_fig(fig, TASK, "A04.1x26_fig02_monthly_yoy_2026", yo, "MASE", "Cross-vintage comparison: preliminary 2026 vs definitive 2025.")
write_json({"rows_equal_period": len(ep), "months_per_year": 10, "series_roles": "2019-2025 definitive, 2026 preliminary", "no_annualisation": True}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A04.1-ext2026", [s_main, s26], "Jan-Oct 2019..2026", "equal-period totals; price = consumption-weighted MASE retail", 188, len(ep), t0)
print(ep.round(2).to_string()); print(yo.round(1).to_string())
