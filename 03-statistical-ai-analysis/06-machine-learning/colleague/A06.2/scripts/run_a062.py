"""A06.2 ablation by feature groups (predeclared), block permutation importance, standardized Ridge coefficients, partial dependence (HGB). SHAP (PermutationExplainer, selected HGB, test rows, descriptive)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "A06.1", "scripts"))
from data_inputs import *
from sklearn.inspection import partial_dependence
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
A61 = os.path.abspath(os.path.join(TASK, "..", "A06.1"))
cfg = pd.read_csv(os.path.join(A61, "outputs", "model_configs.csv")); cfg = cfg[cfg.selected]
import ast
rng_seed = SEED
ABL, IMP, COEF, PD, SH = [], [], [], [], []
ds_all = datasets()
for label, (d, groups) in ds_all.items():
    d = d[d.month <= TEST_HI].copy(); gnames = list(groups); allc = sum(groups.values(), [])
    tv = d[(d.month <= TV_END) & d.target.notna()]; te = months_of(d, TEST_LO, TEST_HI).dropna(subset=["target"])
    for kind in ["ridge", "hgb"]:
        row = cfg[(cfg.dataset == label) & (cfg.model_kind == kind)].iloc[0]; params = ast.literal_eval(row.params)
        sets = {f"cum_{'+'.join(g[0] for g in gnames[:i+1])}": sum([groups[g] for g in gnames[:i+1]], []) for i in range(len(gnames))}
        sets.update({f"drop_{g}": [c for gg in gnames if gg != g for c in groups[gg]] for g in gnames[1:]})
        res = {}
        for name, cols in sets.items():
            v = validate(d, cols, kind, params); m, p = fit_predict(kind, params, cols, tv, te); t = metrics(te.target, p, te.base_naive)
            res[name] = dict(val_mae=v.mae.mean(), val_mae_fold1=v.mae.iloc[0], val_mae_fold2=v.mae.iloc[1], test_mae=t["mae"], test_skill=t["skill_vs_baseline"], n_features=len(cols))
        ref_cum = res[list(res)[0]]; full = res[list(res)[len(gnames) - 1]]
        for name, r in res.items():
            if name.startswith("cum_"): ref = ref_cum; ref_name = "A only"
            else: ref = full; ref_name = "full model"
            ABL.append(dict(dataset=label, model=kind, config_id=row.config_id, feature_set=name, reference=ref_name, **r, delta_val_mae_vs_ref=r["val_mae"] - ref["val_mae"], delta_test_mae_vs_ref=r["test_mae"] - ref["test_mae"]))
        # ---- block permutation importance on validation folds (full model); whole months permuted jointly across countries
        rng = np.random.default_rng(rng_seed)
        for fname, lo, hi in FOLDS:
            tr = d[(d.month < lo) & d.target.notna()]; va = months_of(d, lo, hi).dropna(subset=["target"]).reset_index(drop=True)
            m, p0 = fit_predict(kind, params, allc, tr, va); base = mean_absolute_error(va.target, p0)
            months = np.sort(va.month.unique()); key = va.iso3 if "iso3" in va.columns else pd.Series("ITA", index=va.index)
            for g in gnames:
                imps = []
                for rep in range(20):
                    perm = rng.permutation(len(months)); mp = dict(zip(months, months[perm])); vp = va.copy()
                    idx = {(k, mo): i for i, (k, mo) in enumerate(zip(key, va.month))}
                    src = [idx.get((k, mp[mo]), i) for i, (k, mo) in enumerate(zip(key, va.month))]
                    for c in groups[g]: vp[c] = va[c].values[src]
                    imps.append(mean_absolute_error(va.target, m.predict(vp[allc])) - base)
                IMP.append(dict(dataset=label, model=kind, fold=fname, group=g, base_val_mae=base, importance_mae_increase_mean=float(np.mean(imps)), importance_sd_over_repeats=float(np.std(imps)), n_repeats=20))
        # ---- coefficients and partial dependence on the model fitted on <=2023
        m, _ = fit_predict(kind, params, allc, tv, te)
        if kind == "ridge":
            names = list(m[0].get_feature_names_out(allc)); co = m[-1].coef_
            for n, c in zip(names, co): COEF.append(dict(dataset=label, feature=n, standardized_coefficient=float(c), unit="target units per 1 SD of feature (train)"))
    # PD from the selected HGB, top-2 individual features by drop in test... use validation-permutation group ranking: top group's first two features
    imp_d = pd.DataFrame([r for r in IMP if r["dataset"] == label and r["model"] == "hgb"]).groupby("group").importance_mae_increase_mean.mean().sort_values(ascending=False)
    row = cfg[(cfg.dataset == label) & (cfg.model_kind == "hgb")].iloc[0]; params = ast.literal_eval(row.params)
    m, _ = fit_predict("hgb", params, allc, tv, te); feats = [c for c in groups[imp_d.index[0]] if tv[c].notna().sum() > 10 and tv[c].nunique() > 3][:2]
    for f in feats:
        X = tv[allc].sample(min(len(tv), 1000), random_state=SEED)
        pdp = partial_dependence(m, X, [f], grid_resolution=15, kind="average")
        for gv, av in zip(pdp["grid_values"][0], pdp["average"][0]): PD.append(dict(dataset=label, model="hgb", feature=f, group=imp_d.index[0], grid_value=float(gv), partial_dependence=float(av), n_background=len(X), note="association, not causal; sample = training rows"))
    # ---- SHAP on the selected HGB (fit <=2023): background = <=100 training rows, explained rows = test 2024-2025; descriptive, not used for any decision
    import shap
    bg = tv[allc].sample(min(len(tv), 100), random_state=SEED); xt = te[allc]
    ex = shap.PermutationExplainer(lambda z: m.predict(pd.DataFrame(z, columns=allc)), bg, seed=SEED); sv = ex(xt, max_evals=4 * len(allc) + 1, silent=True).values
    gof = {c: g for g, cs in groups.items() for c in cs}
    for c, a in zip(allc, np.abs(sv).mean(axis=0)): SH.append(dict(dataset=label, model='hgb', feature=c, group=gof[c], mean_abs_shap=float(a), n_explained=len(xt), n_background=len(bg), note='descriptive on test rows; association, not causal'))
abl = pd.DataFrame(ABL); imp = pd.DataFrame(IMP); coef = pd.DataFrame(COEF); pdf = pd.DataFrame(PD); shp = pd.DataFrame(SH)
write_csv(abl, TASK, "ablation.csv")
fi = imp.groupby(["dataset", "model", "group"]).agg(importance_mean=("importance_mae_increase_mean", "mean"), importance_sd_between_folds=("importance_mae_increase_mean", "std"), mean_sd_over_repeats=("importance_sd_over_repeats", "mean"), n_folds=("fold", "nunique")).reset_index()
write_csv(fi, TASK, "feature_importance.csv"); write_csv(shp, TASK, "shap_importance.csv")
interp = pd.concat([coef.assign(kind="ridge_standardized_coefficient", model="ridge").rename(columns={"standardized_coefficient": "value"}), pdf.assign(kind="hgb_partial_dependence").rename(columns={"partial_dependence": "value"})], ignore_index=True)
write_csv(interp, TASK, "interpretation.csv")
# ---- figures
c = abl[(abl.feature_set.str.startswith("cum_")) & (abl.model == "ridge") | (abl.feature_set.str.startswith("cum_") & (abl.model == "hgb"))].copy()
fig, axs = plt.subplots(2, 3, figsize=(14, 6.5))
for j, label in enumerate(["bev_share_panel", "demand_petrol", "demand_diesel"]):
    for i, kind in enumerate(["ridge", "hgb"]):
        g = c[(c.dataset == label) & (c.model == kind)]; ax = axs[i, j]; x = np.arange(len(g)); ax.bar(x - .2, g.delta_val_mae_vs_ref, .4, color="#4c78a8", label="validation (2022-23)"); ax.bar(x + .2, g.delta_test_mae_vs_ref, .4, color="#f58518", label="test (reported, not used)")
        ax.set_xticks(x); ax.set_xticklabels([s.replace("cum_", "") for s in g.feature_set], fontsize=6, rotation=20); ax.axhline(0, color="k", lw=.5); ax.set_title(f"{label} {kind}", fontsize=8)
axs[0, 0].legend(frameon=False, fontsize=6); axs[0, 0].set_ylabel("delta MAE vs group A (negative = better)")
save_fig(fig, TASK, "A06.2_fig01_ablation", c, "WDS panels", "Cumulative groups A, +B, ... Differences are small relative to MAE; do not read as robust gains unless consistent on validation and test.")
fig, axs = plt.subplots(2, 3, figsize=(14, 6.5))
for j, label in enumerate(["bev_share_panel", "demand_petrol", "demand_diesel"]):
    for i, kind in enumerate(["ridge", "hgb"]):
        g = fi[(fi.dataset == label) & (fi.model == kind)].sort_values("importance_mean"); ax = axs[i, j]; ax.barh(g.group, g.importance_mean, xerr=g.importance_sd_between_folds.fillna(0), color="#4c78a8" if kind == "ridge" else "#f58518"); ax.axvline(0, color="k", lw=.5); ax.set_title(f"{label} {kind}", fontsize=8); ax.tick_params(axis="y", labelsize=6)
axs[0, 0].set_xlabel("MAE increase when group is block-permuted (validation)")
save_fig(fig, TASK, "A06.2_fig02_permutation_importance", fi, "WDS panels", "Whole months permuted jointly (20 repeats); bars = mean over 2 validation folds, whiskers = SD between folds. Correlated features share importance.")
cf = coef[coef.dataset == "bev_share_panel"].sort_values("standardized_coefficient")
fig, axs = plt.subplots(1, 3, figsize=(14, 5))
for ax, label in zip(axs, ["bev_share_panel", "demand_petrol", "demand_diesel"]):
    g = coef[coef.dataset == label].sort_values("standardized_coefficient"); ax.barh(g.feature, g.standardized_coefficient, color="#4c78a8"); ax.tick_params(axis="y", labelsize=6); ax.set_title(f"{label}: Ridge standardized coefficients", fontsize=8)
save_fig(fig, TASK, "A06.2_fig03_ridge_coefficients", coef, "WDS panels", "Fitted on <=2023; coefficient per SD of feature; associative.")
if len(pdf):
    keys = pdf[["dataset", "feature"]].drop_duplicates().values.tolist(); fig, axs = plt.subplots(1, len(keys), figsize=(4 * len(keys), 3.4)); axs = np.atleast_1d(axs)
    for ax, (ds_, f) in zip(axs, keys):
        g = pdf[(pdf.dataset == ds_) & (pdf.feature == f)]; ax.plot(g.grid_value, g.partial_dependence, "o-", color="#f58518"); ax.set_title(f"{ds_}\n{f}", fontsize=7); ax.set_ylabel("partial dependence")
    save_fig(fig, TASK, "A06.2_fig04_partial_dependence", pdf, "WDS panels", "HistGB fitted on <=2023, training-row background (<= 1000 rows); not causal.")
write_json({"ablation_rows": len(abl), "importance_rows": len(imp), "shap": "RUN: PermutationExplainer, selected HGB, shap " + __import__("shap").__version__, "test_used_for_decisions": False, "protocol": "groups and configs fixed from A06.1 selection before ablation"}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A06.2", [os.path.join(A61, "outputs", "model_configs.csv")], "2020-2025 (train/val <=2023, test 2024-2025)", "cumulative group ablation, drop-one, block permutation", len(abl), len(imp), t0)
pd.set_option("display.width", 250, "display.max_colwidth", 50)
print(abl[abl.feature_set.str.startswith("cum_")][["dataset", "model", "feature_set", "val_mae", "test_mae", "delta_val_mae_vs_ref", "delta_test_mae_vs_ref"]].round(3).to_string()); print(fi.round(3).to_string())
