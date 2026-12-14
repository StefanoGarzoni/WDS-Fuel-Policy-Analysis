# Review evidence: A04, A05, A06.1-A06.2

The table documents the original self-review. The [central review](../07-scientific-synthesis/REVIEW.md) and [decision P3-D46](../DECISIONS.md) cover the findings used in the synthesis.

## Checks applied to all
- **Reproducibility:** 32 of 32 scripts re-run cleanly. The compared tables agreed within tolerance. The ACI archive extraction and subsequent skill intervals were outside that run ([record](outputs/reproducibility_check.json)).
- **Causality:** every estimate is labelled descriptive or associative; no causal or forecast claim.
- **Leakage (A06):** expanding time-ordered folds, preprocessing fitted on training rows only, whole months kept in one fold, selection on 2022-2023 validation, test and 2026 never used for choices. One small look-ahead: electricity and charging are dated by reference period, not release date.
- **Multiplicity:** lag correlations, event windows and regional correlations are exploratory; no correction is applied and no isolated p-value is used as a finding.

## By analysis
| ID | Proposed decision | Main reason for caution |
|---|---|---|
| A04.1 | Accept, descriptive | 2026 is preliminary; no trading-day adjustment |
| A04.2 | Accept as inconclusive | Simultaneity, no activity control; positive signs driven by 2020; negative 2022-2026 window is post hoc |
| A04.3 | Accept as inconclusive | Six months of excise changes per fuel, four in the shock window and two in 2025 |
| A05.1 | Accept, descriptive | Ember and UNRAE are the same numbers, not two confirmations |
| A05.2 | Accept null | Four countries, common shocks; month-year fixed-effect sign depends on the country set |
| A05.3 | Accept, descriptive | No control group; fund availability rests on press reports |
| A05.4 | Accept, no detectable association | Four countries; EAFO revisions; 2026 quarters provisional |
| A05.5 | Accept as scenarios | Declared consumption figures; not total cost of ownership |
| A05.6 | Descriptive, see central checks | Ecological correlations, n=20; owner-basis distortion; regional sheets read from the release asset, not the database |
| A06.1 | Accept | 24 test months; only the BEV Ridge gain is distinguishable from zero |
| A06.2 | Accept | Importance describes the model, not the world |

## Corrections made in this review
- A05.6 was wrongly blocked: regional income is in the database and ACI publishes electric cars by region. The analysis is now complete.
- A05.3: the extra 2020 fund had a balance on 14 December, 2022 closed with unused funds and the 2024 allocation ran out on opening day.
- A06.1: added block-bootstrap intervals for every skill comparison.
- A05.2: removed an attribution of adoption to factors the models do not measure.
