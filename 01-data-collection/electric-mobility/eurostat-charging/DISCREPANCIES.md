# Discrepancy Register — Eurostat charging

Frozen unfiltered JSON-stat snapshots acquired 2026-11-29; SQL and S09 review complete for the frozen national scope. Exact keys and residuals in [source QA](processed/source_quality.json) and [reconciliation](processed/reconciliation.json). **No source values corrected.**

| ID | Finding | Disposition |
| --- | --- | --- |
| EC-01 | TSV HTTP 400 for both initial requests | Resolved: both alternate official TSVs acquired and independently matched (1,669 numeric/flagged keys; zero differences); canonical JSON-stat retained |
| EC-02 | 2,603 absent numeric positions, including 2 CH flagged `m`; 129 genuine zeros | Retain every cube position; no zero imputation; distinguish flagged missing and absent |
| EC-03 | 128 `i` values; 2 `b` values | Preserve flags; methodology notes EAFO imputation; not independent corroboration in every case |
| EC-04 | 22 fractional NR positions, all CH (3 + 19) | Preserve exact decimals; no rounding; flag via QA |
| EC-05 | 20 TOTAL/AC+DC, 4 AC/class, 4 DC/class residuals | Retain reported totals and subcategories independently; exclude affected decompositions from additive analysis unless resolved |
| EC-06 | 158/158 comparable totals across both Eurostat tables identical | Duplicate analytical series, not two independent observations |
| EC-07 | Italy only 2024–2025 point totals; AC >22 kW rises from 737 to 18,457 | Preserve original classifications; no inferred correction or backfill |
| EC-08 | Different counts from Motus-E and EAFO (2024/2025) | Compare as separate definitions/vintages; no overwrite or forced agreement |
| EC-09 | No pre-2019 national source period; first-publication dates absent | Official methodology establishes 2019 collection start; no fabricated history or forecasting-time availability |
| EC-10 | Original power category labels have ambiguous boundary wording | Preserve provider codes and labels; no reinterpretation of thresholds; consult AFIR definitions separately |

The official [methodology](https://ec.europa.eu/eurostat/cache/metadata/en/road_if_esms.htm) documents voluntary collection, imputation, comparability and potential confusion between pools/stations/points/connectors. No exact-key independent correction evidence has been established. The regional statistics under development use a separate methodology and are not used to fill national series.

EC-07/09 post-S09: nine focus country-year gaps across IT/DE/FR/ES, both original cubes agree on available total series. Preserve existing source residuals/flags; bounded refresh and regional experimental charging/vehicle-stock acquisition pending, not equivalent national fill. [Review](gap-recovery/POST_S09_REVIEW_20261202.md).

EC-07/09 post-S09 acquisition: both national refreshes byte-identical; nine missing country-years retained. Five territorial cubes recovered; seven request 404s include successful EV alias fallback and shared metadata coverage. Travel-time table historically limited to BE/NL/SK 2021, deferred. Preserve NUTS vintage, nested geography and flags; no national substitution. [Candidate evidence](gap-recovery/REGIONAL_CANDIDATE_20261202.md).

EC-07/09 disposition: selected regional addition S09 verified; nine missing national country-years and EV stock 2011 axis gap retained, travel-time deferred. No new national correction. [Certificate](gap-recovery/CERTIFICATION_POST_S09.md).
