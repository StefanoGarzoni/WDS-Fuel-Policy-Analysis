# 2026 extension — scope and delivery

Core 2019–2025 remains the seven-complete-year reference; historical 2005–2018 remains the A02 comparator. Include available 2026 data in separate extension outputs; no full-year 2026 claim. Same-period YTD comparison and extended dynamic models, not replacement of core results.

| Source | Certified/extracted upper reference date | Rule |
|---|---|---|
| MIMIT historic | 2026-09-30 (Q3) | Jan–Sep 2025 vs 2026; weeks wholly inside each window for brands |
| MASE prices | 2026-11-09 (weekly/combined extract maximum) | Monthly common observed months, at most Jan–Oct |
| Oil Bulletin | 2026-11-16 | Match common ISO week numbers 2025/2026 |
| Brent/ECB | 2026-11-17 | Exclude incomplete November monthly aggregate; previous completed week for weekly models |
| Excise/sanction/press features | 2026-10-01 | Retain native availability and source scope |
| OPEC features | 2026-11-01 | No future information |
| Policy events | public-known date through 2026-11-26 | Event-specific windows only when post data exist |

A01 extensions: observation-weighted YTD prices, monthly trend/volatility, region/province coverage, service/brand comparisons, EU gross/net/tax and MASE fiscal composition. A02 extension: same finite distributed-lag baseline 2019–last eligible 2026 period; core and historical preserved, model-specific coverage reported. A03: prioritize 2022 and 2026 excise interventions, only comparable windows and identification-appropriate claims. A04/A05/A06: colleague should include 2026 where own sources permit, same-period comparisons, frozen vintages and temporal splits.

Store outputs under the original analysis folder `extensions/2026/`; separate manifests and chart IDs. No DB rebuild, no annualization, no filling missing source periods. This is a scope extension of existing IDs, not additional numbered research questions. Cross-branch coordination: send this scope to colleague; do not overwrite colleague branch.

## P3-S02B implementation

Reuse verified S01 and S02 archives. SQL: only 2026 national daily/native province monthly, two matched brand windows and aggregation provenance; no SA access, no schema writes. Exact eight-moment conservation. MIMIT Jan–Sep, brands ISO weeks 2–39 in both years with top 12 pooled screened labels. EU use common ISO weeks with all eight country/fuel rows present per year; MASE common months up to October with all four year/fuel combinations and price identity. Unmatched native province/brand keys retained and labelled. No annualization.

A02: core vs extended; November monthly excluded, weekly through 16 November. Recompute correlations and compare static distributed lag with ADL(1) on identical complete cases, calendar-slot Bartlett HAC (missing slots have zero score, not imputed observations), row-order HAC sensitivity, residual calendar lag correlation. Conditional distributed-lag coefficient sums are not full dynamic responses. Exploratory ADF/Engle–Granger diagnostics only on complete monthly windows; no automatic ECM or long-run claim. Asymmetry equality contrasts with calendar HAC. Baseline preserved. Runtime and scientific review pending.

A02.2 retains both Brent-EUR and separate Brent-USD / EUR-per-USD specifications. Each static/dynamic pair uses the same complete cases within its own specification. Four additional USD/FX figures. Synthetic check of the calendar HAC formula agrees with standard HAC on contiguous data (max absolute difference 1.39e-17); missing calendar slots change covariance as expected. Brand windows independently checked: exactly 38 weeks (ISO 2–39) in both years. [Preflight](market-common/evidence/p3_s02b_preflight.json). Full runner/live SQL pending.

Runtime checkpoint R1: baseline A02 56 artifacts published in c573f27; self-test PASS. Existing reader authentication rejected (28000/18456), no extraction or analysis started. R2 adds bounded interactive retries only; no password reset. [Log review](market-common/evidence/p3_s02b_r1_log_review.json). Extension remains pending.

## R2 review / R3 recovery

R2 reader and two extractions PASS; halted by overly strict daily-calendar assertion. Verified ZIP SHA/CRC and Parquet date dictionaries: 272/273 dates in each YTD, 2025-01-11 and 2026-09-05 absent; all nine 2026 months present. Source-gap cause undetermined. R3 reuses exact archived extracts, reconciles eight moments by month/fuel/service and rechecks live aggregation lineage. Only remaining brand and provenance SQL. National main YTD uses observed months; separate 271 common month-day estimate. Regional/province and service monthly comparisons retain observed months with gap disclosed, not exact matched-day estimates. Brands use 36 common complete ISO weeks (2–39 excluding 2 and 36); supersedes earlier planned 38 weeks. No fabricated data. [R2 review](market-common/evidence/p3_s02b_r2_review.json). R3 runtime pending.

## R3 completion

All nine activities RUN_PASS, 21.762 s. Verified ZIP CRC/SHA, nine manifests with 157 artifact hashes and 32 PNG/SVG/CSV triples; CSV results reviewed, PNG contact sheet inspected. 18,593,095 eligible MIMIT observations; daily/monthly moments reconcile by month/fuel/mode per runtime. 46 common EU weeks, ten MASE months; 120 models, 80 symmetry contrasts, four exploratory stationarity/cointegration diagnostics. Full independent Parquet decoding unavailable. [Global findings](RESULTS.md); exact artifact publication pending.

R3 artifact publication PASS: 167 exact imported files pushed in a5a6918 (owner log; remote head verified). Core unchanged.
