# UNRAE Italian registration reports

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S09 · Analysis Ready (2026-11-30), defined national-registration and selected R3–R9 scopes.** [Base certificate](CERTIFICATION.md) · [Latest additive certificate](gap-recovery/CERTIFICATION_R9.md) · [Latest SQL evidence](gap-recovery/recovery_20261130/r9/sql_integration_evidence.json) · [Gap recovery](gap-recovery/README.md).

## Sources and coverage

| Series | Frozen coverage |
| --- | --- |
| [Monthly market structure](https://www.unrae.it/dati-statistici/immatricolazioni) | 167 consecutive report months 2012-12–2026-10; 14 additional legacy reports, comparisons from 2009-03 |
| [Annual summaries](https://www.unrae.it/pubblicazioni/sintesi-statistica) | 18 vintages, national monthly totals and annual powertrain counts/shares 2000–2025 |
| Historical national market tables | 18 vintages, 1928–2025; grouped missing interval 1943–1945 |

[Official historical archive](https://www.unrae.it/pubblicazioni/sintesi-statistica/5108/dati-storici) · [Acquisition history](ACQUISITION_REVIEW.md). Baseline: four owner-acquired original ZIPs (221 PDFs, 3,715 pages) pinned by SHA-256; 199 PDFs/326 pages contribute selected tables. 22 unused PDFs screened and classified as complementary; not a certificate of all UNRAE tables. Nine pre-index powertrain observation months remain missing in 2010–2012; publication dates unknown for 22 used PDFs. [Scope, limitations and recovery](gap-recovery/README.md).

## Reproduction and files

| Artifact | Purpose |
| --- | --- |
| [acquire_unrae.py](acquire_unrae.py) / [recovery workspace](gap-recovery/README.md) | Original download, immutable manifests, targeted gaps |
| [prepare_unrae.py](prepare_unrae.py) | Orchestrates [monthly profile](profile_unrae.py), [cells](unrae_cells.py), [annual](unrae_annual.py), [legacy](legacy_profile.py), [historical](historical_profile.py), [physical QA](check_source_cells.py); writes local CSVs |
| [run_unrae_sql_local.py](run_unrae_sql_local.py) / [requirements](requirements-unrae.txt) | Real SQL Server 2022 loader, replay and integration tests |
| [Normalization summary](processed/normalization_summary.json) / [SQL proof](processed/sql_integration_evidence.json) / [independent review](processed/s09_review.json) | Versioned aggregate evidence and export hashes |
| [Discrepancies](DISCREPANCIES.md) / [normalization review](NORMALIZATION_REVIEW.md) | Source anomalies and exact decisions |

From repository root, use Python 3.11 virtual environment and requirements; run `python 01-data-collection/electric-mobility/italy-registrations/run_unrae_sql_local.py --archives <base.zip> <recovery.zip> <final-recovery.zip> <legacy.zip> --out <new-local-directory>`. Archive names/order and hashes in [gap-recovery](gap-recovery/README.md). Docker Linux context, SQL Server 2022 Developer and ODBC 18 required for real SQL; `--preflight-only` for Python, `--use-normalized` for verified previous replay. Keep output outside Git. No open redistribution license established; four original archives and both exact normalized exports now available within the private GitHub repository, indexed in the artifact manifest. No public redistribution right inferred. Code and aggregate evidence are versioned. No persistent deployment.

## SQL and interpretation

Source ID `ELECTRIC_MOBILITY__ITALY_REGISTRATIONS`; existing `wds.data_sources` and `wds.source_snapshots` reused. [035 source cells and report metadata](../../database/schema/035_unrae_registration_observations.sql), [036 exact-label view](../../database/schema/036_unrae_registration_views.sql), [047 European companion](../../database/schema/047_unrae_european_market_observations.sql), [ER](../../database/ER.md), [registry](../../database/source_catalog.csv).

50,755 printed cell positions (49,541 numeric, 469 dash, 744 blank, 1 source error), 199 PDF metadata rows. Grain preserves PDF/page/table/row/column, metric, scope, time, original tokens and quality flags; no arbitrary correction, no collapsing revisions or overlapping categories. 464 view rows: restricted exact-label mapping only, not all earlier BEV/PHEV observations. 40 monthly Ember matches and 80 MASE retrospective pairs (certified CSVs in temporary SQL tables). Use report publication date for as-of analysis; unknown dates are not valid prospective evidence. Use compatible denominators and explicit vintage selection. Additional selected Book/chart and territorial tables are certified in R3–R5; unselected material is not certified.

**Archive and replay preservation:** [GitHub-first storage contract](../ARCHIVE.md) · [GitHub artifact manifest](processed/github_archive_manifest.json) · [Fresh retrieval evidence](../archive_retrieval_evidence.json). 6/6 additional pinned entries verified from a fresh GitHub clone or Release download on 2026-11-30. Local copies are caches/backup only. Original certified data scope unchanged; full normalization replay and integrated SQL audit remain separate gates.

**Recovery R3 (2026-11-30):** [Historical research](gap-recovery/HISTORICAL_GAP_RECOVERY_20261130.md). Nine observation months and 21 publication hints remain open. Owner page census passed, two Pocket originals acquired, selected tables certified; other supplementary extraction remains open.

**R3 S09 checkpoint (2026-11-30):** 50,755 original + 930 R3 cells = 51,685, 206 source PDFs, 223 acquired PDFs. [Additive certificate](gap-recovery/CERTIFICATION_R3.md) · [Review archive Release manifest](gap-recovery/recovery_20261130/r3/github_review_archive_manifest.json). Real SQL passed with no schema change, original 464 monthly view rows unchanged. 24 contributing PDFs with unknown dates (22 base, two Pocket). 17 unused PDFs, nine monthly gaps and 21 publication hints remain open; further supplementary extraction pending.

**R4 S09 checkpoint (2026-11-30):** 53,320 physical cells (50,755 base + 930 R3 + 1,635 R4), 211 contributing PDFs / 223 acquired. [R4 certificate](gap-recovery/CERTIFICATION_R4.md). Real SQL and 464-row view regression PASS; no new schema. 12 unused PDFs, 25 unverified contributing publication dates, nine monthly gaps and 21 publication hints remain open.

**R5 S09 checkpoint (2026-11-30):** 58,518 physical cells (50,755 base + 930 R3 + 1,635 R4 + 5,198 R5), 211 contributing PDFs / 223 acquired, 3,719 pages acquired. [R5 certificate and replay commands](gap-recovery/CERTIFICATION_R5.md) · [SQL proof](gap-recovery/recovery_20261130/r5/sql_integration_evidence.json). 4,320 MIT owner-residence/brand + 792 commercial/industrial fuel + 86 printed CO2 positions; nine reused snapshots, no schema change, full 464-row view regression PASS. 12 unused PDFs, 25 unknown contributing dates, nine monthly gaps and 21 publication hints remain open; 15/43 textless pages require base originals, 28 screened by topic only.

**R6 historical candidate freeze:** [fuel demand, mileage and historical CO2 review](gap-recovery/R6_FUEL_DEMAND_MILEAGE_CO2_20261130.md) · [Frozen contract](gap-recovery/recovery_20261130/r6_contract.json). 176 additional exact printed positions, expected 58,694/211, no new schema or snapshot. At freeze, real SQL was pending; superseded by the R6 certificate below.

**R6 S09 checkpoint (2026-11-30):** 58,694 cells / 211 contributing PDFs (176 added R6, no new snapshots or DDL). [R6 certificate and replay](gap-recovery/CERTIFICATION_R6.md) · [SQL evidence](gap-recovery/recovery_20261130/r6/sql_integration_evidence.json) · [Textless page disposition](gap-recovery/TEXTLESS_BASE_REVIEW_20261130.md). All 15 previously inaccessible baseline textless pages reviewed: 14 white pages and one cover, no quantitative tables; other 28 pages screened by topic only. Nine monthly gaps, 21 publication hints, 12 unused PDFs, 25 unverified dates, further unselected tables and full baseline/integrated replay remain open.

**R7 historical S06 freeze:** [regional CO2 and emission-band review](gap-recovery/R7_REGIONAL_CO2_BANDS_20261130.md) · [Frozen contract](gap-recovery/recovery_20261130/r7_contract.json). 1,617 additional physical positions (1,616 numeric, one blank), six existing baseline snapshots, expected 60,311 / 211. No new DDL. SQL and candidate publication were pending at freeze; superseded by R7 S09 below.

**R7 S09 checkpoint (2026-11-30):** 60,311 selected cells / 211 contributing PDFs, including 1,617 R7 positions (one original blank), six reused baseline snapshots. [R7 certificate](gap-recovery/CERTIFICATION_R7.md) · [SQL evidence](gap-recovery/recovery_20261130/r7/sql_integration_evidence.json) · [Independent review](gap-recovery/recovery_20261130/r7/s09_review.json). No new DDL. Nine monthly gaps, 21 publication hints, 12 unused PDFs, 25 unverified dates, 28 topic-screened textless pages and additional quantitative material remain open. European tables require separate geographic semantics; no full baseline replay or integrated deployment yet.

**R8 historical S06 freeze:** [European market review](gap-recovery/R8_EUROPEAN_MARKET_20261130.md) · [Frozen contract](gap-recovery/recovery_20261130/r8_contract.json). 255 new positions (240 countries, 15 four-market comparator), nine reused snapshots, separate proposed 047 companion table. Italian 035/036 and 60,311 R7 cells unchanged; expected total across both tables 60,566 / 211. SQL and canonical migration publication were pending at freeze; superseded by R8 S09 below. Twelve unused PDF identities (453 pages) re-inventoried, 28 image-only panels re-screened; 18 observed quantitative panels still need extraction.

**R8 S09 checkpoint (2026-11-30):** 60,566 cells / 211 contributing PDFs (60,311 domestic + 255 comparative, including 240 country and 15 four-market comparator positions). [R8 certificate](gap-recovery/CERTIFICATION_R8.md) · [SQL proof](gap-recovery/recovery_20261130/r8/sql_integration_evidence.json) · [Independent review](gap-recovery/recovery_20261130/r8/s09_review.json). Canonical 047 added; 035/036 unchanged. Nine monthly gaps, 21 publication hints, 12 unused PDFs, 25 unverified dates, 18 quantitative image-only panels and further material remain open. Full baseline replay and integrated build/restore pending.

**R9 historical S06 freeze:** [press CO2 and market tables](gap-recovery/R9_PRESS_CO2_MARKET_20261130.md) · [Frozen contract](gap-recovery/recovery_20261130/r9_contract.json). 484 native positions from four previously unused, already archived PDFs; four additional report snapshots (all with verified publication dates). Expected 60,795 domestic + 255 comparative = 61,050 / 215. Reuse 035/036/047 unchanged. At freeze R8 was the certified scope; superseded by R9 S09 below. Unselected material in the four newly contributing PDFs remains open.

**Current S09 scope (2026-11-30):** 61,050 cells / 215 contributing PDFs (60,795 domestic + 255 comparative). [R9 certificate](gap-recovery/CERTIFICATION_R9.md) · [SQL evidence](gap-recovery/recovery_20261130/r9/sql_integration_evidence.json) · [Independent review](gap-recovery/recovery_20261130/r9/s09_review.json). Four newly contributing archived press PDFs, all with verified publication dates. No new DDL. Eight unused PDFs, 18 quantitative image-only panels, nine missing monthly observations, 21 publication hints, 25 unknown publication dates and further unselected content remain open. Full baseline replay and integrated build/restore pending.

**R10 selected S06 candidate:** [historical EV/hybrid printed chart labels](gap-recovery/R10_HISTORICAL_RASTER_EV_HYBRID_20261130.md) · [Frozen contract](gap-recovery/recovery_20261130/r10_contract.json). 278 visually transcribed positions, 14 charts from seven previously unused archived Book PDFs, 2010–2018. Seven additional snapshots with known publication dates. Expected 61,073 domestic + 255 comparative = 61,328 / 222. Reuse 035/036/047 unchanged. Chart-region bbox, manual transcription and identical 2013 chart variants explicitly flagged. R9 remains certified until real SQL and independent review. One unused PDF expected after certification; unselected content remains open.
