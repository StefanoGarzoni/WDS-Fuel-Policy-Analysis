# Ember monthly EV sales

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**Current status (2026-12-03): S09 and P01–P07 closed for selected scope.** 93,625 physical rows across two vintages (93,503 registrations + 122 fleet estimates); Italy through November 2026, other focus countries October. Keep source snapshot in joins and do not sum overlapping vintages. [Current certificate](gap-recovery/CERTIFICATION_POST_S09.md). Prior scope details and dated checkpoints below are historical.

**S09 · Analysis Ready (2026-11-26)** for the complete acquired Ember sales and latest-area impact snapshot. [Certification](CERTIFICATION.md) · [SQL evidence](processed/sql_integration_evidence.json) · [independent review](processed/s09_review.json).

## Scope

[Official source](https://ember-energy.org/data/monthly-ev-sales-data/); cite Monthly EV sales data, Ember, CC BY 4.0. Original files received from project owner; exact bytes pinned. All published rows retained: 47,014 sales/registration rows, 61 fleet-impact estimates, 59 countries/economies plus EU and World, 2005-01–2026-10. Country ranges differ; Canada and South Africa quarterly (388 rows), source date at first day of last month of quarter, derived period_start at quarter start. 46,626 monthly rows. No fabricated pre-source values.

| Artifact | Purpose |
| --- | --- |
| [Original sales](raw/monthly_ev_sales.csv) | 24 source columns |
| [Original impact](raw/monthly_ev_fleet_impact.csv) | 9 source columns; model estimates at latest date per area |
| [Methodology](raw/ember_ev_sales_methodology.pdf) | Definitions, source-specific limitations, assumptions and CC BY 4.0 |
| [Sales export](processed/ev_registrations_all.csv.gz) / [impact export](processed/ev_fleet_impact_all.csv.gz) | SQL-compatible typed fields, full source rows and provenance |
| [QA](processed/source_quality.json) / [discrepancies](DISCREPANCIES.md) | Coverage, exact checks, external UNRAE comparison and caveats |
| [Parser](prepare_ember.py) / [SQL runner](run_ember_sql_local.py) | Deterministic replay and disposable SQL Server integration |

## SQL contract (real SQL Server 2022 verified)

Source ID `ELECTRIC_MOBILITY__EV_REGISTRATIONS`; FK `(source_id,source_snapshot_sha256)` to `wds.source_snapshots`. Original CSV row number retained. Original strings and exact numeric tokens remain in raw files; blank numeric/boolean values become NULL, published zeros retained. Sales grain: source vintage × area/type × frequency × date × drivetrain. [Sales DDL](ev_registrations.sql) uses `wds.ev_registrations`; [impact DDL](ev_fleet_impact.sql) uses `wds.ev_fleet_impact`, separate from observed fleet stocks. [View](ev_registrations_view.sql) joins EV and All drivetrains for the same monthly vintage, never sums aggregate with components. UNRAE/IEA may reuse compatible sales facts after separate semantic design, not by forcing Ember-specific columns/definitions.

The 61 fleet estimates are latest-area snapshots, not a historical panel. Oil units are thousand barrels crude oil equivalent/year, value USD million/year, electricity GWh/year. World is modelled; EU may carry forward small markets. Sales scope differs by country. No first-release timestamps; retrospective MASE join only. See original methodology section 9 and discrepancy register.

Canonical [032 sales](../../database/schema/032_ev_registrations.sql), [033 impact](../../database/schema/033_ev_fleet_impact.sql) and [034 view](../../database/schema/034_ev_registrations_view.sql) are byte-identical copies of the source-local DDL tested on SQL Server. 47,075 rows verified twice; second loads zero; 6,355 view rows, 61 latest-date links, 188 retrospective MASE pairs and rollback passed. [ER](../../database/ER.md) · [source catalog](../../database/source_catalog.csv).

## Reproduction

From repository root, `python 01-data-collection/electric-mobility/ev-registrations/prepare_ember.py`, then `python 01-data-collection/electric-mobility/ev-registrations/run_ember_sql_local.py` (Linux Docker, ODBC 18, pyodbc). Real SQL proof is recorded in [processed/sql_integration_evidence.json](processed/sql_integration_evidence.json). No permanent database or hosted CI.

**Archive and replay preservation:** [GitHub-first storage contract](../ARCHIVE.md) · [GitHub artifact manifest](processed/github_archive_manifest.json) · [Fresh retrieval evidence](../archive_retrieval_evidence.json). 1/1 additional pinned entries verified from a fresh GitHub clone or Release download on 2026-11-30. Local copies are caches/backup only. Original certified data scope unchanged; full normalization replay and integrated SQL audit remain separate gates.

**Post-S09 combined review:** [plan](../gap-recovery/FINAL_THREE_REVIEW_20261202.md). Full refresh and exact native-key revision comparison staged; existing 47,075 rows unchanged.

**Post-S09 P05 candidate:** [review](../gap-recovery/FINAL_THREE_CANDIDATE_20261202.md). 46,550 new rows; Brazil scope changed, 655 removed keys in new vintage retained in previous one. Italy November 2026 added. SQL pending.
