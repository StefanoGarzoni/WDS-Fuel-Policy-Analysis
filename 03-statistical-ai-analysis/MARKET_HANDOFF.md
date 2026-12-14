# Market and policy evidence

## Status
15/15 market scientific analyses reviewed at scoped baseline/extension level, plus A00. All six evidence archives published and committed-byte verification PASS at `2e217045e9ea921d0042c39ffabdf4eccec75fab`. S05 accepted archive `576dc8035b2b0568c27f4eddb068f1eedd246397af92e548d427d664e6c72a50` imported (85 files, 79 manifest artifacts). Market scoped execution and evidence delivery complete. No SQL writes or DB rebuild. 125 figure triples, 198 econometric specifications (not independent experiments), 60 ML held-out evaluations, 450 validation evaluations.

## Main findings
- 2026 matched 271 day comparison: petrol +6.08%, diesel +19.67%; all 20 regions increase in observed-month comparison.
- Brent net price association; ADL improves weekly residual lag-one dependence; gasoline impact asymmetry nominal only, no cumulative evidence.
- Refined CIF MED improves adjusted R² in all six same-sample pairs; margins descriptive.
- 2022 fiscal cut observed first-week declines, 2023 restoration rises; 2026 sign sensitive to pre-window and country/pretrend. No identified pass-through.
- Monthly sanctions/OPEC counts not significant in baseline; daily OPEC returns heterogeneous and small sample.
- Temporal ML holdout: all ten validation-selected models beat both naive baselines; Italian gradient boosting lowers MAE 22.2–26.8%. Oil group strongest in 9/10; ablation worsens all ten. Not live forecasting.
- NLP rule-label macro F1 .5865 vs .3227 majority; energy recall .05. Independent validation of semantic labels is unavailable.

## Explicit limits
No causal policy identification, long-run elasticity or prospective point-in-time forecasting claim. No independent semantic gold for NLP. Supply covariates omitted from targeted quote models. Native province boundaries not harmonized; observation weights not sales weights. Partial 2026 remains source-specific. Reviewer independently checked CSVs, archive hashes and plotted figures; full independent Parquet decoding unavailable.

The four [additional exploratory analyses](08-advanced-discovery/README.md) are reported separately.
