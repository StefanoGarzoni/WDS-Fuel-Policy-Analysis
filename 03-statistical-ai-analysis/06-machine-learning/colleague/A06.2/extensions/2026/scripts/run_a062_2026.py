"""A06.2 2026 extension: interpretability of the frozen A06.1 models (fitted on <=2023) on 2026 rows, and stability against validation and 2024-2025 test.
Nothing is tuned or selected here."""
import ast, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "A06.1", "scripts"))
from data_inputs import *
import shap
from scipy.stats import spearmanr
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MAIN = os.path.abspath(os.path.join(TASK, "..", ".."))
A61 = os.path.abspath(os.path.join(MAIN, "..", "A06.1"))
cfg = pd.read_csv(os.path.join(A61, "outputs", "model_configs.csv")); cfg = cfg[cfg.selected]
ABL, IMP, SH = [], [], []

def block_importance(m, va, p0, groups, allc):
    """MAE increase when a feature group is permuted across whole months (countries move together)."""
    rng = np.random.default_rng(SEED); base = mean_absolute_error(va.target, p0); months = np.sort(va.month.unique())
    key = va.iso3 if "iso3" in va.columns else pd.Series("ITA", index=va.index); idx = {(k, mo): i for i, (k, mo) in enumerate(zip(key, va.month))}
    out = {}
    for g, cols in groups.items():
        vals = []
        for _ in range(200):
            mp = dict(zip(months, months[rng.permutation(len(months))])); src = [idx.get((k, mp[mo]), i) for i, (k, mo) in enumerate(zip(key, va.month))]
            vp = va.copy()
            for c in cols: vp[c] = va[c].values[src]
            vals.append(mean_absolute_error(va.target, m.predict(vp[allc])) - base)
        out[g] = (base, float(np.mean(vals)), float(np.std(vals)))
    return out

for label, (d, groups) in datasets().items():
    gnames = list(groups); allc = sum(groups.values(), [])
    tv = d[(d.month <= TV_END) & d.target.notna()]
    periods = {"test_2024_2025": months_of(d, TEST_LO, TEST_HI).dropna(subset=["target"]).reset_index(drop=True),
               "ext_2026": d[(d.month >= "2026-01-01") & d.target.notna()].reset_index(drop=True)}
    for kind in ["ridge", "hgb"]:
        params = ast.literal_eval(cfg[(cfg.dataset == label) & (cfg.model_kind == kind)].params.iloc[0])
        sets = {"full": allc, **{f"drop_{g}": [c for gg in gnames if gg != g for c in groups[gg]] for g in gnames}}
        for period, te in periods.items():
            res = {n: fit_predict(kind, params, c, tv, te) for n, c in sets.items()}
            full_mae = mean_absolute_error(te.target, res["full"][1])
            for n, (_, p) in res.items():
                mae = mean_absolute_error(te.target, p)
                ABL.append(dict(dataset=label, model=kind, period=period, feature_set=n, n=len(te), mae=mae, delta_mae_vs_full=mae - full_mae))
            m, p0 = res["full"]
            for g, (base, mean, sd) in block_importance(m, te, p0, groups, allc).items():
                IMP.append(dict(dataset=label, model=kind, period=period, group=g, n=len(te), base_mae=base, importance_mae_increase=mean, sd_over_repeats=sd))
    params = ast.literal_eval(cfg[(cfg.dataset == label) & (cfg.model_kind == "hgb")].params.iloc[0])
    m, _ = fit_predict("hgb", params, allc, tv, periods["ext_2026"])
    bg = tv[allc].sample(min(len(tv), 100), random_state=SEED)
    for period, te in periods.items():
        ex = shap.PermutationExplainer(lambda z: m.predict(pd.DataFrame(z, columns=allc)), bg, seed=SEED)
        sv = ex(te[allc], max_evals=4 * len(allc) + 1, silent=True).values
        for g, cols in groups.items():
            for c in cols: SH.append(dict(dataset=label, model="hgb", period=period, feature=c, group=g, mean_abs_shap=float(np.abs(sv[:, allc.index(c)]).mean()), n=len(te)))
abl, imp, shp = pd.DataFrame(ABL), pd.DataFrame(IMP), pd.DataFrame(SH)
# stability: permutation importance on validation comes from the main A06.2 run
val = pd.read_csv(os.path.join(MAIN, "outputs", "feature_importance.csv"))
STAB = []
for (label, kind), g in imp.groupby(["dataset", "model"]):
    w = g.pivot(index="group", columns="period", values="importance_mae_increase")
    w["validation"] = val[(val.dataset == label) & (val.model == kind)].set_index("group").importance_mean
    for x, y in [("validation", "ext_2026"), ("test_2024_2025", "ext_2026"), ("validation", "test_2024_2025")]:
        STAB.append(dict(dataset=label, model=kind, measure="group permutation importance", a=x, b=y, spearman=spearmanr(w[x], w[y]).statistic, n_items=len(w), top_a=w[x].idxmax(), top_b=w[y].idxmax()))
for label, g in shp.groupby("dataset"):
    w = g.pivot(index="feature", columns="period", values="mean_abs_shap")
    STAB.append(dict(dataset=label, model="hgb", measure="feature mean |SHAP|", a="test_2024_2025", b="ext_2026", spearman=spearmanr(w.test_2024_2025, w.ext_2026).statistic, n_items=len(w), top_a=w.test_2024_2025.idxmax(), top_b=w.ext_2026.idxmax()))
stab = pd.DataFrame(STAB)
for t, n in [(abl, "ablation_2026.csv"), (imp, "feature_importance_2026.csv"), (shp, "shap_importance_2026.csv"), (stab, "stability.csv")]: write_csv(t, TASK, n)
fig, axs = plt.subplots(2, 3, figsize=(14, 6.5))
for j, label in enumerate(["bev_share_panel", "demand_petrol", "demand_diesel"]):
    for i, kind in enumerate(["ridge", "hgb"]):
        w = imp[(imp.dataset == label) & (imp.model == kind)].pivot(index="group", columns="period", values="importance_mae_increase")
        w["validation"] = val[(val.dataset == label) & (val.model == kind)].set_index("group").importance_mean
        ax = axs[i, j]; w[["validation", "test_2024_2025", "ext_2026"]].plot.barh(ax=ax, color=["#bbbbbb", "#4c78a8", "#f58518"], legend=(i + j == 0))
        ax.axvline(0, color="k", lw=.5); ax.set_title(f"{label} {kind}", fontsize=8); ax.tick_params(axis="y", labelsize=6); ax.set_ylabel("")
save_fig(fig, TASK, "A06.2x26_fig01_importance_stability", imp, "WDS panels (2026 preliminary demand)", "MAE increase when a group is permuted. Frozen models; 2026 has 10 months.")
write_json({"tuning": "none", "n_2026": {l: int(abl[(abl.dataset == l) & (abl.period == "ext_2026")].n.iloc[0]) for l in abl.dataset.unique()}, "shap": shap.__version__}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A06.2-ext2026", [os.path.join(A61, "outputs", "model_configs.csv"), os.path.join(COMMON_OUT, "demand_it_monthly_2026.parquet"), os.path.join(COMMON_OUT, "mobility_country_monthly_2026.parquet"), os.path.join(MAIN, "outputs", "feature_importance.csv")],
             "2026-01..2026-10 against 2024-2025", "frozen models; group permutation, drop-one ablation, SHAP", len(shp), len(abl), t0)
pd.set_option("display.width", 250)
print(abl.pivot_table(index=["dataset", "model", "feature_set"], columns="period", values=["mae", "delta_mae_vs_full"]).round(3).to_string())
print(imp.pivot_table(index=["dataset", "model", "group"], columns="period", values="importance_mae_increase").round(3).to_string()); print(stab.round(2).to_string())
top = shp.sort_values("mean_abs_shap", ascending=False).groupby(["dataset", "period"]).head(3); print(top.sort_values(["dataset", "period"]).round(3).to_string())
