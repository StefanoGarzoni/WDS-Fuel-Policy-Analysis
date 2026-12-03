# EV tax, parking and ownership benefits

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fiscal Policies & Incentives](../README.md) · **ev-tax-benefits**

## Source and purpose

- **Status:** **S09 · Analysis Ready for a defined subset** — [certificate](CERTIFICATION.md) `ev-tax-benefits-S09-v2` (2026-12-02): Italian national ownership-tax rules 1953 → present; Piemonte 2004 → present; Valle d'Aosta 2019 → present; Trento (from 2025); Germany (current text); Spain. No France, Lombardia, Bolzano or other region, no parking. **Post-S09 reviewed (2026-12-03):** additive [`ev-tax-benefits-GR1`](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) adds Campania 2020 → present (2 rows, companion source `POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS_GAP_RECOVERY`); [recovery workspace](gap-recovery/README.md).
- **Official sources:** [Normattiva](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.del.presidente.della.repubblica:1953-02-05;39) (DPR 39/1953, L. 449/1997), [Bollettino Ufficiale Regione Piemonte](https://www.regione.piemonte.it/governo/bollettino/abbonati/2015/corrente/attach/l201531_auto.pdf) and [Arianna](http://arianna.cr.piemonte.it/iterlegcoordweb/dettaglioLegge.do?urnLegge=urn:nir:regione.piemonte:legge:2003-09-23;23), [gesetze-im-internet.de](https://www.gesetze-im-internet.de/kraftstg/__3d.html) (KraftStG § 3d), [BOE](https://www.boe.es/eli/es/rdlg/2004/03/05/2/con) (RDL 2/2004 art. 95). Assessment: [S02_SOURCE_ASSESSMENT.md](S02_SOURCE_ASSESSMENT.md). The ACI homepage formerly listed here is not a source.
- **Original temporal grain:** Event-based legal text versions with validity intervals
- **Role in the study:** Bollo exemptions, parking advantages and other purchase/ownership benefits.

## Requirements (S01)

**Status: confirmed by the dataset owner on 2026-12-02.** The questions and thresholds below are derived from the [project research focus](../../../README.md#research-focus) and the [Phase 01 contract](../../README.md). They are requirements, not claims about acquired data; no source, act or date is asserted here.

### Research questions

They refine the project question "How do fiscal and EV policies relate to prices and demand?"

1. **RQ1 — Benefit chronology:** which tax, parking and other ownership benefits for electric and other low-emission vehicles applied in each Italian jurisdiction, and when was each announced, enacted, effective and ended?
2. **RQ2 — Benefit intensity:** what exemption, reduction or monetary value applied to each vehicle type and beneficiary condition over time, and for how long after registration?
3. **RQ3 — EV adoption and fuel demand:** how are differences in benefits across regions and over time associated with EV registrations and fuel demand? Associations, identified effects and forecasts are reported as distinct claims.
4. **RQ4 — European comparison:** how do the comparable ownership-tax and parking benefits of France, Germany and Spain differ from Italy's in level and timing?
5. **RQ5 — Forecast information:** which benefit information was already public at a given forecast date?

Purchase grants belong to [ev-incentives](../ev-incentives/README.md) and charger subsidies to [charging-grants](../charging-grants/README.md); registrations and fleet belong to [Electric Mobility](../../electric-mobility/README.md). Tax-based benefits at purchase or registration are in scope here.

### Variables

| Group | Variables |
| --- | --- |
| Identity | benefit type (e.g. annual ownership-tax exemption or reduction, registration-tax benefit, parking benefit), legal act (type, title, issuing body, official URL) |
| Jurisdiction | country, jurisdiction level (national, regional, provincial, municipal) and official code |
| Eligibility | vehicle type, powertrain, beneficiary and other published conditions (e.g. years since first registration) |
| Benefit value | exemption share, reduced rate or amount, duration, in the original units and as written in the act |
| Legal time | `announced_date`, `enacted_date`, `effective_date`, `valid_from`, `valid_to`, kept separate |
| Information time | publication time and retrieval time, kept separate from legal and validity dates |
| Lineage | `source_id`, `source_snapshot_sha256` |

### Geography, period and grain

- **Geography:** Italy at the jurisdiction that sets each benefit: national rules, each region and autonomous province for the regional ownership tax, and municipalities for parking benefits. Comparators: France, Germany and Spain for the comparable benefits, at their own jurisdiction level. Benefits are never imputed to a jurisdiction from another one.
- **Period:** from 1970-01-01 through the latest published official rule at each acquisition, only where the source actually covers it. No rows are fabricated before a benefit or source exists; authentic earlier records are retained. The 2019–2025 comparison does not limit acquisition, QA or SQL.
- **Target grain:** one row per jurisdiction, benefit type, vehicle type/powertrain, beneficiary condition and validity interval, tied to the legal act that sets it; one legal-event row per act. A change is a new dated validity interval, not an overwrite.

### Required accuracy

- Values, dates and conditions match the cited official act exactly: no rounding, estimation or imputation; original units kept.
- Every value traces to an official document in an immutable snapshot with its SHA-256 and retrieval time. Legal values are checked against the primary act (national, regional or municipal); an ACI or other summary page alone is not enough where the act is available.
- A value that is not published or not verified stays null and is documented in [DISCREPANCIES.md](DISCREPANCIES.md).
- Natural keys are unique, and every act in the acquired scope is represented or listed as excluded with a reason. Coverage limits (e.g. municipalities not acquired) are stated, not hidden.

### Open items for S02 — outcome (2026-12-02)

1. Authoritative sources identified and assessed in [S02_SOURCE_ASSESSMENT.md](S02_SOURCE_ASSESSMENT.md); ACI dropped.
2. Municipal parking: no municipal subset met the selection rule in this version; **no parking rows**.
3. Comparators: Germany (KraftStG § 3d) and Spain (RDL 2/2004 art. 95.6) acquired; **France blocked** (Légifrance HTTP 403).
4. Authority, coverage, reuse terms and method recorded per source; Lombardia blocked, other regions not assessed.
5. Round 2 (S09-v2, same day): Piemonte point-in-time history, Valle d'Aosta and Trento added; Lombardia (circular only, act blocked), Bolzano (robots.txt disallow), France (403 / credentials / bulk dump), the other 16 regions and municipal parking remain outside the scope — see the [round-2 assessment](S02_SOURCE_ASSESSMENT.md#round-2--extension-for-ev-tax-benefits-s09-v2-2026-12-02-snapshot-20261202t151342z).

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [S02_SOURCE_ASSESSMENT.md](S02_SOURCE_ASSESSMENT.md) | Selected and rejected sources: authority, coverage, reuse terms, method, access blocks |
| [CERTIFICATION.md](CERTIFICATION.md) | S09 certified scope, limits and executed gates |
| `raw/` | Immutable snapshots `20261202T142812Z/` (v1) and `20261202T151342Z/` (v2 extension), each with its manifest (SHA-256, retrieval time, status per URL) |
| [acquire_ev_tax_benefits.py](acquire_ev_tax_benefits.py) | S03 acquisition (stdlib); writes a new `raw/<UTC stamp>/` per run (`--round2` for the v2 extension) |
| [normalize_ev_tax_benefits.py](normalize_ev_tax_benefits.py) | S04–S06 transcription to `processed/` and generation of the SQL loader |
| [test_ev_tax_benefits.py](test_ev_tax_benefits.py) | S05 regression tests (`python -I test_ev_tax_benefits.py -v`) |
| [corrections.json](corrections.json) | Exact-key correction manifest (empty) |
| `processed/` | `policy_benefits.csv`, `policy_events.csv`, S04/S05/S06/S08 reports and the SQL run logs (v1, v2, v3 = current; DISC-EVT-009) |
| [load_ev_tax_benefits_sqlserver.sql](load_ev_tax_benefits_sqlserver.sql) | Generated insert-only, reconciling loader |
| [validate_ev_tax_benefits_s08.sql](validate_ev_tax_benefits_s08.sql), [run_sql_validation.sh](run_sql_validation.sh) | S07/S08 in a disposable SQL Server container |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** jurisdiction, vehicle type, ownership/parking benefit, monetary value and validity.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.policy_benefits` — **DDL defined** ([058](../../database/schema/058_policy_benefits.sql), validity-basis CHECK widened by [060](../../database/schema/060_policy_benefits_validity_basis.sql)); acts in shared `wds.policy_events` ([049](../../database/schema/049_policy_events.sql)) |
| Natural record key | source, jurisdiction code, act, provision, text version and powertrain (`UQ_policy_benefits_natural`); PK adds the snapshot SHA |
| Fields | see [S04 profile](processed/S04_PROFILE.md): payable share or reduction ceiling, duration, eligibility window, cap, validity interval and basis, verbatim text, quality flag |
| Source lineage | `source_id` + `source_snapshot_sha256` → `wds.source_snapshots` on every row |
| Database state | Executed in a **disposable** SQL Server 2022 container on 2026-12-02 (current: [v3 log](processed/S07_S08_SQL_RUN_v3.log), re-run after the 058/060 renumbering; earlier: [v2](processed/S07_S08_SQL_RUN_v2.log), [v1](processed/S07_S08_SQL_RUN.log)); no persistent deployment |

The source has a distinct identifier even when its observations join other sources in the same SQL table. Its legal/reporting dates and validity intervals remain explicit.

## Integration

Bollo exemptions, parking advantages and other purchase/ownership benefits. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
