# UNRAE profiling review — 2026-11-26

**Historical S04 checkpoint.** Superseded for selected-corpus normalization by [NORMALIZATION_REVIEW.md](NORMALIZATION_REVIEW.md); original profiling results retained below.

## Indexed monthly corpus

| Check | Count |
| --- | ---: |
| Publication months with powertrain section | 167/167 |
| Geometric table boundaries | 276 |
| Whole market or scope requiring review | 177 |
| Excluding rental | 99 |
| Rotated pages | 16 |
| Table rows | 3,806 |
| Candidate positions | 36,675 |
| Numeric / dash / blank / source error | 35,944 / 401 / 329 / 1 |
| Exact market component reconciliations | 1,062 (1,037 complete, 25 with nonnumeric components) |
| Share checks / exceptions | 14,324 / 222 |
| YoY checks / exceptions | 6,940 / 4 |

No blank/dash interpreted as zero; the 25 partial sums simply reconcile known numeric components. 2021 comparison pages include 2019 rather than the prior year. Keep report identity, scope, comparison date, row/column geometry and nested powertrain hierarchy. Printed #DIV/0! remains an explicit source error. Review rounding exceptions before S06.

## Annual tables

18 statistical PDF vintages (2009–2025, two 2012 variants), ten-year tables spanning 2000–2025. Candidate positions 8,830 (8,433 numeric, 397 blank), 883 rows. 540/540 arithmetic checks passed: 180 monthly-to-annual, 180 cross-table totals, 180 annual component sums. These are consolidated vintage-dependent values, not substitutes for original monthly publication data. The 2025 statistical summary PDF (SHA prefix 81c153ba, PDF page 16) contains national annual passenger-car totals 1928–2025 with 1943–1945 printed collectively missing. Historical table identified, full vintage extraction pending.

## Ember cross-source reconciliation

Jan–Oct 2026: all 40 monthly counts match (BEV, PHEV, EV aggregate, total market). Ember YTD equals cumulative sum of monthly published counts. UNRAE YTD differs due to revision of cumulative data; PHEV Ember minus UNRAE monthly cumulative deltas: 0, 146, 81, 2, 3148, 3150, 3094, 3092, 3088, 3080. The administrative origin of revisions remains unverified. No correction to either source.

## Working evidence

Local preliminary scripts and QA reports archived as `WDS_UNRAE_S04_WORKING.zip`, SHA-256 `e4f72bf1498592944067b5b7449d929ece4655e3b55875d6cbf01faa9a51fa9f`. Package contains replay scripts and QA, no original PDFs or complete extracted tables. Local Python replay of monthly and annual extraction passed. Repository publication of final extraction code, schema, normalized facts and reproducible SQL evidence pending. Originals remain local pending rights review. No persistent database; no SQL test executed.

Next: [legacy probe](recover_unrae_legacy.py), source-cell review, historical series extraction, source-specific evidence fact design and compatible analytical views.

Follow-up: [Normalization review](NORMALIZATION_REVIEW.md) records completed legacy and historical extraction, exact token review and reproduced local exports; SQL gate remains pending.
