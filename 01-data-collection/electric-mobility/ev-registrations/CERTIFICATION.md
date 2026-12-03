# Ember monthly EV sales and fleet impact — S09 Certification

**Status: S09 · Analysis Ready (2026-11-26)** for all rows of the two acquired Ember CSVs and their accompanying October 2026 methodology. Cite: Monthly EV sales data, Ember, CC BY 4.0.

## Scope and evidence

[Provider](https://ember-energy.org/data/monthly-ev-sales-data/) · [Methodology](raw/ember_ev_sales_methodology.pdf) · [Original sales](raw/monthly_ev_sales.csv) · [Original fleet impact](raw/monthly_ev_fleet_impact.csv). Coverage: 59 countries/economies plus EU and World, 2005-01–2026-10; area-specific periods. Canada and South Africa quarterly only. Fleet impact is a latest-area modelled snapshot, not historical observed stock.

| Original or normalized artifact | SHA-256 |
| --- | --- |
| Sales CSV | `3b118fc2f7c5c9016057d7a7d8b80378c2fc43cbf4ef13a87a4e1b77bf0dcad2` |
| Impact CSV | `1c790f2b3330643666e91ca981a38d15e3151149a79e8d1a8d027bbabb686ac5` |
| Methodology PDF | `529973b02b488b19812f16c8942d25713fdedb6fe3ab804e99e2156610433827` |
| [Sales export gzip](processed/ev_registrations_all.csv.gz) | `3d124fcecf250eddc64d9784e031a43ad2c6db7ecd8122070d3d8ef9ddc5d303` |
| [Impact export gzip](processed/ev_fleet_impact_all.csv.gz) | `c3c2899bf7f660f7029df69d916e73c45e31ba1214c22ea39a9ed1a9a3b657ad` |

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| S01–S03 | Defined adoption and modelled impacts; official owner-acquired complete originals and methodology archived unchanged |
| S04–S05 | [Full QA](processed/source_quality.json): 47,014 sales rows (46,626 monthly, 388 quarterly), 61 impact rows; totals, EV sums, shares, YoY and complete consecutive monthly windows checked; [discrepancies](DISCREPANCIES.md) retained |
| S06 | Deterministic [parser](prepare_ember.py); replay matches both published gzip exports; independent field-by-field source comparison (24 sales and 9 impact columns); no corrections |
| S07 | SQL Server 2022 Developer 16.0.4325.4: provenance and three DDL files executed; 47,014 + 61 inserts |
| S08 | Full-field equality twice, 47,075 lineage matches, zero second inserts, mutation rollback for both tables, 6,355 view rows, 61 latest-date matches, 188 same-month MASE pairs |
| S09 | [Owner SQL evidence](processed/sql_integration_evidence.json) verified against handoff and [candidate commit](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/af00a739bfb314d6b37030b4ddfb8fc159dfe8c5); [independent review](processed/s09_review.json); parent documentation and ER/registry synchronized |

## Interpretation constraints

- Source-defined sales/registration scopes, drivetrain definitions, aggregates, missing values and provider-filled zeros preserved. Do not mix quarterly and monthly observations or sum totals with components.
- World is an estimate; EU may carry forward small markets. Fleet impacts are annualized gross model estimates, not measured fuel consumption or observed stock.
- Italy October 2026 counts match UNRAE; Jan–Oct cumulative differences remain documented (BEV −29, PHEV +3,080, EV +3,051, all −1,321). No unsupported adjustment; revisit on UNRAE acquisition. External validation does not cover every underlying national publication.
- MASE join uses 740 certified monthly CSV rows in a temporary SQL table; 188 retrospective pairs. Historical first-publication times unknown. No future-feature availability implied.
- [Canonical 032](../../database/schema/032_ev_registrations.sql), [033](../../database/schema/033_ev_fleet_impact.sql) and [034](../../database/schema/034_ev_registrations_view.sql) are byte-identical to tested local DDL. Tested base `88dcb9c34df93bbcb4b776bf1cc389a3567c11c6` plus handoff files; SQL evidence is immutable and its pending-review label is historical. No persistent database or new hosted CI.

New source vintages require separate acquisition, revision comparison, SQL verification and recertification.

## Current supplementary disposition — 2026-12-03

93,625 physical rows across two vintages (93,503 registrations + 122 fleet estimates); Italy through November 2026, other focus countries October. Keep source snapshot in joins and do not sum overlapping vintages. [Post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md). Integrated B01–B06 pending.
