"""Shared helpers for the colleague workstream: paths, palette, figure+chart_data saving, manifests, tidy estimates."""
import hashlib, json, os, platform, subprocess, sys, time
from importlib import metadata

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))  # 03-statistical-ai-analysis
REPO = os.path.abspath(os.path.join(ROOT, ".."))
COMMON_OUT = os.path.join(ROOT, "colleague-common", "outputs")
BASE_COMMIT = "5ce2bd944d48591949607bb766cabeb0714247a3"
BACKUP_SHA = "c99e4b9c40880527672db86fe2a6bcccbca91ccbc955f7f2717287a3505993d1"
SEED = 42
COL = {"petrol": "#2e8b3d", "diesel": "#1f5fa8", "BEV": "#7b3fa0", "PHEV": "#f28c1e", "EV": "#555555",
       "ITA": "#c0392b", "DEU": "#7f8c8d", "FRA": "#95a5a6", "ESP": "#b8c2c8", "other": "#888888"}
EST_COLS = ["analysis_id", "model_id", "target", "term", "estimate", "std_error", "ci_low", "ci_high",
            "p_value", "n_obs", "unit", "window", "method", "status"]

plt.rcParams.update({"figure.dpi": 100, "savefig.dpi": 250, "axes.grid": True, "grid.alpha": 0.25,
                     "axes.spines.top": False, "axes.spines.right": False, "font.size": 9})


def panel(name):
    return pd.read_parquet(os.path.join(COMMON_OUT, name + ".parquet"))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git_commit():
    try:
        return subprocess.check_output(["git", "-C", REPO, "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def dirs(task_dir):
    out = {}
    for k in ["outputs", "outputs/chart_data", "figures", "scripts", "queries"]:
        out[k] = os.path.join(task_dir, k)
        os.makedirs(out[k], exist_ok=True)
    return out


def save_fig(fig, task_dir, fig_id, data, source="", note=""):
    """Save PNG (250 dpi) + SVG and the plotted data to outputs/chart_data/<fig_id>.csv."""
    d = dirs(task_dir)
    if note or source:
        fig.text(0.01, 0.005, " | ".join(x for x in [("Source: " + source) if source else "", note] if x),
                 fontsize=6.5, color="#555555", ha="left", va="bottom")
    fig.savefig(os.path.join(d["figures"], fig_id + ".png"), bbox_inches="tight")
    fig.savefig(os.path.join(d["figures"], fig_id + ".svg"), bbox_inches="tight")
    plt.close(fig)
    data.to_csv(os.path.join(d["outputs/chart_data"], fig_id + ".csv"), index=False)


def est_row(analysis_id, model_id, target, term, estimate, se=np.nan, lo=np.nan, hi=np.nan, p=np.nan,
            n=np.nan, unit="", window="", method="", status="ok"):
    return dict(zip(EST_COLS, [analysis_id, model_id, target, term, estimate, se, lo, hi, p, n, unit, window, method, status]))


def write_csv(df, task_dir, name):
    p = os.path.join(dirs(task_dir)["outputs"], name)
    df.to_csv(p, index=False, date_format="%Y-%m-%d")
    return p


def write_json(obj, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, default=str)


def pkg_versions():
    out = {"python": platform.python_version()}
    for p in ["pandas", "numpy", "scipy", "statsmodels", "scikit-learn", "pyarrow", "matplotlib"]:
        try: out[p] = metadata.version(p)
        except Exception: pass
    return out


def run_manifest(task_dir, analysis_id, inputs, period, definitions, n_in, n_out, t0, extra=None):
    d = dirs(task_dir)
    outs = {}
    for dp, _, fs in os.walk(d["outputs"]):
        for f in sorted(fs):
            if f == "run_manifest.json":
                continue
            p = os.path.join(dp, f)
            outs[os.path.relpath(p, d["outputs"]).replace("\\", "/")] = sha256(p)
    m = {"analysis_id": analysis_id, "code_commit": git_commit(), "base_commit": BASE_COMMIT, "backup_sha256": BACKUP_SHA,
         "inputs": {os.path.relpath(p, REPO).replace("\\", "/"): sha256(p) for p in inputs},
         "period": period, "definitions": definitions, "n_input_rows": n_in, "n_output_rows": n_out,
         "seed": SEED, "package_versions": pkg_versions(), "runtime_seconds": round(time.time() - t0, 2),
         "output_sha256": outs}
    if extra: m.update(extra)
    write_json(m, os.path.join(d["outputs"], "run_manifest.json"))


def months_idx(s):
    return s.dt.year * 12 + s.dt.month
