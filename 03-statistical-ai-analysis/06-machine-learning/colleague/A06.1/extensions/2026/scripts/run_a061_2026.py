"""A06.1 2026 extension: SEPARATE evaluation of the frozen models (fitted on <=2023, selected on 2022/2023 validation) on Jan-Oct 2026. Never used for tuning."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "scripts"))
from data_inputs import *
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MAIN = os.path.abspath(os.path.join(TASK, "..", ".."))
main_cfg = pd.read_csv(os.path.join(MAIN, "outputs", "model_configs.csv")); main_cfg = main_cfg[main_cfg.selected]
MET, PRED = [], []
for label, (d, groups) in datasets().items():
    r = run_protocol(d, groups, label)
    for kind in ["ridge", "hgb"]:
        assert r["best"][kind].config_id == main_cfg[(main_cfg.dataset == label) & (main_cfg.model_kind == kind)].config_id.iloc[0], "selection changed -> 2026 leaked into selection"
    MET.append(r["metrics"][r["metrics"].set == "ext_2026_separate"]); PRED.append(r["preds"][r["preds"].set == "ext_2026_separate"])
met = pd.concat(MET); pred = pd.concat(PRED); write_csv(met, TASK, "metrics_2026.csv"); write_csv(pred, TASK, "predictions_2026.csv")
fig, axs = plt.subplots(1, 3, figsize=(13, 3.8)); names = {"naive_zero_change": "naive (0)", "seasonal_naive_lag12": "seasonal naive", "ridge": "Ridge", "hgb": "HistGB"}
for ax, label in zip(axs, ["bev_share_panel", "demand_petrol", "demand_diesel"]):
    g = met[met.dataset == label].set_index("model").loc[list(names)]; ax.bar([names[i] for i in g.index], g.mae, color=["#bbbbbb", "#999999", "#4c78a8", "#f58518"]); ax.set_title(f"{label}: 2026 MAE (n={int(g.n.iloc[0])})", fontsize=8); ax.tick_params(axis="x", labelsize=7, rotation=20)
    for i, s in enumerate(g.skill_vs_baseline): ax.text(i, g.mae.iloc[i], f"{s:+.2f}", ha="center", va="bottom", fontsize=7)
save_fig(fig, TASK, "A06.1x26_fig01_metrics_2026", met, "WDS panels (2026 preliminary demand)", "Separate evaluation Jan-Oct 2026; models frozen on <=2023; label = skill vs naive.")
write_json({"selection_unchanged_vs_main": True, "months": "2026-01..2026-10 (demand 2026-01 excluded: cross-vintage difference)", "charging_features_2026": "EAFO 2026 excluded -> missing (imputed in Ridge)"}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A06.1-ext2026", [os.path.join(COMMON_OUT, "demand_it_monthly_2026.parquet"), os.path.join(COMMON_OUT, "mobility_country_monthly_2026.parquet")], "2026-01..2026-10", "frozen models, separate evaluation", len(pred), len(met), t0)
pd.set_option("display.width", 250); print(met[["dataset", "model", "config_id", "n", "mae", "rmse", "r2", "skill_vs_baseline"]].round(3).to_string())
