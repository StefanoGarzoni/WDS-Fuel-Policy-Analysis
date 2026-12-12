# Demand and mobility review

[Decision P3-D46](../DECISIONS.md) accepts the findings in the [central register](../RESULTS.md) for the uses below. Local RUN_PASS labels preserve the status of the underlying executions. The review concerns the evidence in the repository. It does not certify collection from the original providers or identify household-level policy effects.

| Scope | Checks and interpretation |
|---|---|
| A04.1–3 | Recalculated annual changes and inspected the elasticity and tax contrasts. Six excise-change months per fuel include four during the energy shock and two in 2025. The intervals include zero. |
| A05.1–2 | Recomputed registration shares and checked the Italian cumulative petrol coefficient and interval. A monthly association does not identify reasons for switching. |
| A05.3 | Checked three openings against the event calendar and separated balances from exhaustion dates. Only 2024 has a documented sell-out. The extra 2020 balance is dated 14 December. |
| A05.4–5 | Checked the 86-observation charging panel, the provisional 94-observation sensitivity and the energy-cost comparison. The latter excludes acquisition and ownership costs. |
| A05.6 | Recomputed 160 region-year-basis observations from tracked ACI fuel counts, checked income aggregation, rank correlations, national totals and 14 grouped comparisons. F2 excludes two fleet regions. The website uses the 20-region series. |
| A06.1–2 | Recomputed 24 paired intervals from saved predictions using 5,000 circular three-month block resamples. Checked the fuel-price ablation in both periods. Publication lags and preliminary inputs limit forward-looking claims. |

## Reproduce the checks

Run `python 03-statistical-ai-analysis/07-scientific-synthesis/scripts/check_findings.py` from the repository root with Python, NumPy, pandas and SciPy. Leave Python assertions enabled. [Scope of the 32-script replay](../colleague-common/outputs/reproducibility_check.json) · [Analysis review](../colleague-common/REVIEW.md)

The original replay excluded extraction from the ACI release asset and the later skill-interval script. The central checks start from the tracked regional inputs and predictions. They also verify the registered output digests. They do not rerun SQL, fetch the ACI asset or retrain models. The A05.3 and A06.1 manifests retain the previous QA digests and record the metadata corrections. The source figures and model estimates are unchanged.
