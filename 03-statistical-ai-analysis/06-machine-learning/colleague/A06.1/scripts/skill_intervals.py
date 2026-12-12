"""Uncertainty of the A06.1 comparisons: moving-block bootstrap (whole months, block 3) of the MAE difference, model minus baseline,
on the saved test and 2026 predictions. Negative = model better. Offline; run after run_a061.py and run_a061_2026.py."""
import os
import numpy as np, pandas as pd
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
rows = []
for path in ["outputs/predictions.csv", "extensions/2026/outputs/predictions_2026.csv"]:
    p = pd.read_csv(os.path.join(TASK, path), parse_dates=["month"])
    p = p[p.set.str.startswith(("test", "ext"))]
    for (period, ds, model), g in p.groupby(["set", "dataset", "model"]):
        for baseline, col in [("naive_zero_change", "base_naive"), ("seasonal_naive_lag12", "base_seasonal")]:
            d = (g.target - g.pred).abs() - (g.target - g[col]).abs()
            assert d.notna().all()
            m = d.groupby(g.month).agg(["sum", "count"]); n = len(m); rng = np.random.default_rng(42)
            boot = []
            for _ in range(5000):
                idx = np.concatenate([(np.arange(s, s + 3)) % n for s in rng.integers(0, n, size=-(-n // 3))])[:n]
                boot.append(m["sum"].values[idx].sum() / m["count"].values[idx].sum())
            lo, hi = np.quantile(boot, [.025, .975])
            rows.append(dict(period=period, dataset=ds, model=model, baseline=baseline, mae_difference=d.mean(), ci_low=lo, ci_high=hi, n_obs=len(d), n_months=n))
pd.DataFrame(rows).to_csv(os.path.join(TASK, "outputs", "skill_intervals.csv"), index=False, lineterminator="\n")
