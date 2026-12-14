# UNRAE Italian registration reports

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**Current status: S09 and P01–P07 closed for selected scope.** 65,720 structured cells (65,465 domestic, 255 European), 241 contributing reports and 10,879 separate native PDF tokens under 067. Indexed coverage now through November 2026. Monthly view 468. [Current certificate](gap-recovery/CERTIFICATION_POST_S09.md). The base and intermediate certificates document earlier coverage.

**S09 · Analysis Ready, defined national-registration and selected R3–R16 scopes.** [Base certificate](CERTIFICATION.md) · [Latest additive certificate](gap-recovery/CERTIFICATION_R16.md) · [Latest SQL evidence](gap-recovery/recovery_20261130/r16/sql_integration_evidence.json) · [Gap recovery](gap-recovery/README.md).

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

**Archive and replay preservation:** [GitHub-first storage contract](../ARCHIVE.md) · [GitHub artifact manifest](processed/github_archive_manifest.json) · [Fresh retrieval evidence](../archive_retrieval_evidence.json). 6/6 additional pinned entries verified from a fresh GitHub clone or Release download. Local copies are caches/backup only. Original certified data scope unchanged; full normalization replay and integrated SQL audit remain separate gates.
