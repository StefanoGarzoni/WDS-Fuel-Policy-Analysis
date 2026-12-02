# Discrepancy Register — IEA Global EV Trends

Frozen November 2026 owner acquisition; S09 review complete for the defined trend scope. No corrections applied. Full exact-key details and checks in local `source_quality.json` and `analytical_quality.json`, pinned by [manifest](processed/sql_candidate_manifest.json).

| ID | Finding | Decision |
| --- | --- | --- |
| IEA-01 | Initial unfiltered and category-only requests failed; explicit years recover historical and both 2035 scenarios | Preserve original successful API responses, probes and errors. No response for 1970–2009, 2026 historical, 2026–2034 projections in targeted API probes. |
| IEA-02 | 49,360 common keys; 43,006 exact numeric, 6,354 unequal decimal representations but identical Float32; 3,425 API-only price-sales keys | Retain exact native tokens, workbook canonical for trend analysis; no numerical repair. |
| IEA-03 | 15 identical UAE duplicate keys in both formats (2021–2025, three charging metrics) | Keep physical occurrences; deduplicate analytically by full key within workbook snapshot. |
| IEA-04 | Five UAE van EV sales shares 200, 280, 310, 290, 210 percent (2021–2025), both formats | Retain exact source values and flag `share_out_of_range`; exclude from valid historical view. |
| IEA-05 | 2020 price series absent in both formats; separate 2020 API request exactly matches 1,960 historical rows | No imputation; investigate in affordability scope. |
| IEA-06 | Legacy 6,699 cells incl. 3,084 blanks; 335 numeric pre-2010; 710 complete component checks, 240 nonzero residuals all within displayed rounding | Keep blanks and native units; 579 overlapping country comparisons, 310 unequal printed values; preserve separate editions and definitions. |
| IEA-07 | 2026 workbook notes specify two significant figures, version 2 and revisions | Do not treat rounded values as exact national counts. First release dates unknown. |
| IEA-08 | IEA vs Ember/EAFO/Motus/Eurostat differences; provider dependencies and charging class definitions | Compare only explicitly scoped indicators; no forced agreement, no aggregate double counting. |
| IEA-09 | Policy PDF and prices outside trend fact scope; report bodies/other editions/monthly 2026 not fully surveyed | Keep originals local; separate recovery scopes and category ownership. No complete historical or redistribution-rights claim. |

IEA-01/06/09 post-S09 review: [bounded acquisition](gap-recovery/POST_S09_REVIEW_20261202.md). Historical edition, 2025 workbook and July 2026 update candidates; no correction or new source coverage claimed. Price scope remains separate.

IEA-01/06/09 first batch: annual refresh unchanged, 2026 annual empty. 2025 workbook 12 identical duplicate occurrences; legacy Italy/Spain aggregated in Others. Signed chart oil displacement and mixed units retained. [Review](gap-recovery/FIRST_BATCH_REVIEW_20261202.md).

IEA-01/06/09 cumulative candidate: 10,904 exact cross-vintage keys, 2,152 different values (276 focus); no forced revision. 25 explicit ragged positions, seven text/range tokens and chart plotting signs retained. 2023 presentation and report distinct; 2026 H1 selected claims and estimates separated. [Review](gap-recovery/CUMULATIVE_CANDIDATE_20261202.md).

IEA-01/06/09 selected recovery closed: 2025/26 revisions, native historical/projection labels, missing/zero and chart signs preserved; annual 2026 empty, no complete monthly series; selected PDF values only. [Certificate](gap-recovery/CERTIFICATION_POST_S09.md).
