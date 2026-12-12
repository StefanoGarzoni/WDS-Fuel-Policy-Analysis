"""A06.1 baseline vs Ridge vs HistGradientBoosting, time-ordered protocol; frozen test 2024-2025 used once. Main run excludes 2026."""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from data_inputs import *
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ds_all = datasets()
CFG, FM, MET, PRED, SPL, FG = [], [], [], [], [], []
RES = {}
for label, (d, groups) in ds_all.items():
    d = d[d.month <= TEST_HI].copy()                                  # main run: nothing after 2025-12
    d.to_parquet(os.path.join(TASK, "outputs", f"ml_features_{label}.parquet"), index=False)
    r = run_protocol(d, groups, label); RES[label] = (r, d, groups)
    CFG.append(r["cfg"]); FM.append(r["folds"]); MET.append(r["metrics"]); PRED.append(r["preds"])
    for k, v in groups.items(): FG += [dict(dataset=label, group=k, feature=f, timing="lag>=1 (or deterministic calendar / law known in advance)") for f in v]
    SPL.append(dict(dataset=label, split="train/validation expanding", fold="fold1_val2022", train_range="<=2021-12 (all rows from the first available month 2019-02; missing lags imputed with train medians fit on train only)", val_range="2022-01..2022-12", whole_months_in_one_fold=True))
    SPL.append(dict(dataset=label, split="train/validation expanding", fold="fold2_val2023", train_range="<=2022-12", val_range="2023-01..2023-12", whole_months_in_one_fold=True))
    SPL.append(dict(dataset=label, split="frozen test (scored once after selection)", fold="test", train_range=f"<=2023-12 (n={len(r['tv'])})", val_range=f"2024-01..2025-12 (n={len(r['te'])})", whole_months_in_one_fold=True))
cfg = pd.concat(CFG); fm = pd.concat(FM); met = pd.concat(MET); pred = pd.concat(PRED)
cfg["selected"] = cfg.apply(lambda r: r.config_id == RES[r.dataset][0]["best"][r.model_kind].config_id, axis=1)
write_csv(cfg, TASK, "model_configs.csv"); write_csv(fm, TASK, "fold_metrics.csv"); write_csv(met, TASK, "metrics.csv"); write_csv(pred, TASK, "predictions.csv")
write_csv(pd.DataFrame(SPL), TASK, "split_manifest.csv"); write_csv(pd.DataFrame(FG), TASK, "feature_groups.csv")
# ---- figures
tm = met[met.set == "test_2024-2025"]
fig, axs = plt.subplots(1, 3, figsize=(13, 3.8))
names = {"naive_zero_change": "naive (0)", "seasonal_naive_lag12": "seasonal naive", "ridge": "Ridge", "hgb": "HistGB"}
for ax, (label, unit) in zip(axs, [("bev_share_panel", "pp (BEV share, m/m change)"), ("demand_petrol", "% (log change)"), ("demand_diesel", "% (log change)")]):
    g = tm[tm.dataset == label].set_index("model").loc[list(names)]
    ax.bar([names[i] for i in g.index], g.mae, color=["#bbbbbb", "#999999", "#4c78a8", "#f58518"]); ax.set_title(f"{label}: test MAE ({unit})", fontsize=8); ax.tick_params(axis="x", labelsize=7, rotation=20)
    for i, (m, s) in enumerate(zip(g.mae, g.skill_vs_baseline)): ax.text(i, m, f"{s:+.2f}" if not np.isnan(s) else "", ha="center", va="bottom", fontsize=7)
save_fig(fig, TASK, "A06.1_fig01_test_metrics", tm, "WDS panels", "Label above bar = skill 1-MAE/MAE_naive on the frozen test 2024-2025; negative = worse than naive.")
for label, ttl in [("bev_share_panel", "BEV share change (pp)"), ("demand_petrol", "petrol consumption change (%)"), ("demand_diesel", "diesel consumption change (%)")]:
    p = pred[(pred.dataset == label) & (pred.set == "test_2024-2025")]
    if label == "bev_share_panel":
        fig, axs = plt.subplots(2, 2, figsize=(11, 6), sharex=True); axs = axs.ravel()
        for ax, iso in zip(axs, ["ITA", "DEU", "FRA", "ESP"]):
            for mod, c in [("ridge", "#4c78a8"), ("hgb", "#f58518")]:
                s = p[(p.iso3 == iso) & (p.model == mod)].sort_values("month"); ax.plot(s.month, s.pred, color=c, label=mod)
            s = p[(p.iso3 == iso) & (p.model == "ridge")].sort_values("month"); ax.plot(s.month, s.target, "k-", label="observed"); ax.axhline(0, color="gray", lw=.5, label="naive 0"); ax.set_title(iso, fontsize=9)
        axs[0].legend(frameon=False, fontsize=7); fig.suptitle(f"A06.1 test 2024-2025: observed vs model, {ttl}")
    else:
        fig, ax = plt.subplots(figsize=(9, 3.6))
        for mod, c in [("ridge", "#4c78a8"), ("hgb", "#f58518")]:
            s = p[p.model == mod].sort_values("month"); ax.plot(s.month, s.pred, color=c, label=mod)
        ax.plot(s.month, s.target, "k-", label="observed"); ax.plot(s.month, s.base_seasonal, color="gray", ls=":", label="seasonal naive"); ax.axhline(0, color="gray", lw=.5); ax.legend(frameon=False, fontsize=7); ax.set_title(f"A06.1 test 2024-2025: observed vs model, {ttl}")
    save_fig(fig, TASK, f"A06.1_fig02_observed_vs_pred_{label}", p, "WDS panels", "One-step protocol with observed lags; frozen models fitted on <=2023.")
fig, axs = plt.subplots(1, 3, figsize=(13, 3.6))
for ax, label in zip(axs, ["bev_share_panel", "demand_petrol", "demand_diesel"]):
    for mod, c in [("ridge", "#4c78a8"), ("hgb", "#f58518")]:
        p = pred[(pred.dataset == label) & (pred.set == "test_2024-2025") & (pred.model == mod)]; ax.scatter(p.pred, p.target - p.pred, s=12, color=c, alpha=.6, label=mod)
    ax.axhline(0, color="k", lw=.5); ax.set_xlabel("predicted"); ax.set_ylabel("residual"); ax.set_title(label, fontsize=8)
axs[0].legend(frameon=False, fontsize=7)
save_fig(fig, TASK, "A06.1_fig03_residuals", pred[pred.set == "test_2024-2025"], "WDS panels", "Test-set residuals.")
fig, ax = plt.subplots(figsize=(8, 3.6)); pb = pred[(pred.dataset == "bev_share_panel") & (pred.set == "test_2024-2025") & (pred.model == "ridge")].copy(); pb["ae_model"] = (pb.target - pb.pred).abs(); pb["ae_naive"] = pb.target.abs()
e = pb.groupby("iso3")[["ae_model", "ae_naive"]].mean(); e.plot(kind="bar", ax=ax, color=["#4c78a8", "#bbbbbb"]); ax.set_ylabel("MAE (pp)"); ax.set_title("BEV share change test MAE by country: Ridge vs naive")
save_fig(fig, TASK, "A06.1_fig04_error_by_country", e.reset_index(), "WDS panels", "Test 2024-2025.")
qa = {"datasets": {k: dict(rows=len(v[1]), train_val_rows=len(RES[k][0]["tv"]), test_rows=len(RES[k][0]["te"]), max_train_month=str(RES[k][0]["tv"].month.max().date()), min_test_month=str(RES[k][0]["te"].month.min().date())) for k, v in RES.items()},
      "n_configs_per_dataset": int(len(configs())), "seed": SEED, "threads": os.environ.get("OMP_NUM_THREADS"), "no_2026_in_main": bool(all(v[1].month.max() <= TEST_HI for v in RES.values())), "shap": "not installed; not run"}
write_json(qa, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A06.1", [os.path.join(COMMON_OUT, n) for n in ["mobility_country_monthly.parquet", "demand_it_monthly.parquet", "mobility_country_quarterly.parquet"]], "2019-01..2025-12 (train/val 2020-2023, test 2024-2025)", "target: m/m change of BEV share (pp) / m/m log change of consumption (%); features lag>=1; fit preprocessing on train only", sum(len(v[1]) for v in RES.values()), len(met), t0, extra={"best_configs": {k: {m: v[0]["best"][m].config_id for m in ["ridge", "hgb"]} for k, v in RES.items()}})
pd.set_option("display.width", 250); print(cfg[cfg.selected][["dataset", "config_id", "val_mae_mean", "val_skill_mean"]].round(3).to_string()); print(met[met.set != "train_2020-2023"][["dataset", "model", "config_id", "set", "n", "mae", "rmse", "r2", "mae_baseline", "skill_vs_baseline"]].round(3).to_string())
