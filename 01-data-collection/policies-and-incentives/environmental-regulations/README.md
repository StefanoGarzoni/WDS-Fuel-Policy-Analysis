# Italian/European vehicle restrictions

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fiscal Policies & Incentives](../README.md) · **environmental-regulations**

**Stage: S09 · Analysis Ready for a defined subset only** (63 of 65 obligation wordings, 35 legal events), stating what the cited texts say, **not which rules apply today**. Read [CERTIFICATION.md](CERTIFICATION.md) before use; completeness is not claimed. **Post-S09 reviewed (P01-P07, 2026-12-03):** additive certificate [environmental-regulations-GR1](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) adds 14 events and 33 obligations under a companion source (EU amending acts with obligations from 1975, Regulation 692/2008 PM dates, authentic D.Lgs. 187/2021 shares); not committed yet.

## Source and purpose

- **Official sources:** [Normattiva](https://www.normattiva.it/) (Italian acts) and the [EU Publications Office](https://publications.europa.eu/) (EU acts); see the source assessment
- **Original temporal grain:** Event-driven
- **Role in the study:** National vehicle policy acts, chronology and applicability.

## Requirements (S01)

**Status: drafted by an AI agent on 2026-12-01 under the dataset owner's blanket authorization to proceed through all stages; not individually reviewed or confirmed by the owner.** The questions derive from the [project research focus](../../../README.md#research-focus) and the [Phase 01 contract](../../README.md). They are requirements, not claims about acquired data.

### Research questions

1. **RQ1 - Chronology:** which EU and Italian national acts imposed environmental obligations or restrictions on road vehicles in Italy, and when was each adopted, published, in force and, where applicable, repealed?
2. **RQ2 - Obligation:** which vehicle categories did each obligation cover, what did it require (type approval, first registration or sale, circulation, public procurement) and from which date?
3. **RQ3 - Exposure:** how are these dated obligations associated with registrations, fleet composition and fuel demand? Associations, identified effects and forecasts are reported as distinct claims.
4. **RQ4 - Forecast information:** which obligations, including later postponements, were public at a given date?

### Scope and boundaries

- **Included:** EU acts applicable to Italy and Italian national (State) acts that set pollutant-emission standards for road vehicles, prohibit or limit sale, registration or circulation on environmental grounds, require regions to adopt such limits, or set clean-vehicle procurement obligations.
- **Excluded, owned elsewhere:** city and regional ZTL/LEZ measures ([local-emission-zones](../local-emission-zones/README.md)); purchase and scrappage grants ([ev-incentives](../ev-incentives/README.md)); EU fleet CO2 targets ([eu-co2-standards](../eu-co2-standards/README.md)); charging deployment ([afir-charging-mandates](../afir-charging-mandates/README.md)); tax and ownership benefits ([ev-tax-benefits](../ev-tax-benefits/README.md)); charging grants ([charging-grants](../charging-grants/README.md)). Fuel taxes are out of scope.
- A national act that orders regions to restrict circulation belongs here; the regional or municipal measure that implements it does not.

### Variables

| Group | Variables |
| --- | --- |
| Identity | act identifier (CELEX or Italian type, date and number), title, official URL |
| Jurisdiction | `EU` or `IT`; any territorial limit stated by the act, kept as written |
| Applicability | vehicle category, emission class, obligation type, obligation text quoted from the act |
| Legal time | `announced_date`, `enacted_date` (adoption or signature), `effective_date` (entry into force), application date of each obligation, expiry or repeal date, kept separate |
| Information time | official publication date and retrieval time, kept separate from legal dates |
| Lineage | `source_id`, `source_snapshot_sha256` |

### Geography, period and grain

- **Geography:** Italy, through EU acts applicable to it and Italian national acts. No France, Germany or Spain national acts.
- **Period:** from 1970-01-01 through the latest official publication accessible at each acquisition. No rows are fabricated; authentic earlier records are retained. The 2019-2025 comparison window does not limit acquisition, QA or SQL.
- **Grain:** one legal event per act; one obligation per act, article provision, vehicle scope and application date. A later change is a new row from the amending act, never an overwrite.

### Required accuracy

- Every date and obligation matches an official primary text or official publisher metadata in an immutable snapshot with SHA-256. No estimation or imputation.
- Each obligation carries a quote that must occur in its cited snapshot. A consolidated, non-authentic text is labelled as such.
- An unpublished or unverified value stays null and is documented in [DISCREPANCIES.md](DISCREPANCIES.md).
- Natural keys are unique. Every act in the declared inventory is represented or listed as excluded with a reason. **Completeness of legal coverage is not claimed unless a systematic official enumeration demonstrates it.**

## Source assessment (S02, 2026-12-01)

| Source | Use | Authority and coverage seen | Reuse terms seen | Method | Decision |
| --- | --- | --- | --- | --- | --- |
| [Publications Office Cellar](https://publications.europa.eu/resource/celex/32007R0715) and [SPARQL endpoint](http://publications.europa.eu/webapi/rdf/sparql) | EU act texts; document, publication, entry-into-force and end-of-validity dates; amend and repeal relations | EU Publications Office. All 15 base acts probed answered, from Directive 70/220/EEC on; the 8 acts before 2005 have HTML but no XHTML. These renditions are not the signed Official Journal | [Commission Decision 2011/833/EU](https://publications.europa.eu/resource/celex/32011D0833) on reuse of Commission documents (snapshotted). Terms specific to Parliament and Council acts were not separately verified | Documented machine interfaces; `robots.txt` allows the paths used. The EUR-Lex website was not queried | Selected |
| [Normattiva](https://www.normattiva.it/) | Italian act headers, article-version history, official amendment notes | State portal (Presidency of the Council and IPZS); consolidated texts, expressly **not authentic**; editorial selection | [Legal notice](https://www.normattiva.it/staticPage/legal): reproduction allowed citing the source and its non-authentic, free nature | HTTP in one session; `robots.txt` disallows only search paths, which are not used | Selected, labelled non-authentic |
| [Gazzetta Ufficiale](https://www.gazzettaufficiale.it/) | Authentic Italian text | Official gazette | Not verified (the [ev-incentives assessment](../ev-incentives/README.md#source-assessment-s02-2026-12-01) records rejected legal-notice requests) | None | Not acquired; see ENV-001 |
| Chamber dossiers, press and trade sites seen in a web search | Leads only | Not primary for this dataset | Not assessed | None | Never used as evidence of a value |
| Regional and municipal portals | Implementing measures | Out of scope | - | None | Owned by [local-emission-zones](../local-emission-zones/README.md) |

### Declared act inventory

- **EU base acts (15):** Directives 70/220/EEC, 88/77/EEC, 91/441/EEC, 91/542/EEC, 94/12/EC, 97/24/EC, 98/69/EC, 1999/96/EC, 2005/55/EC, 2009/33/EC and (EU) 2019/1161; Regulations (EC) 715/2007, (EC) 595/2009, (EU) 168/2013 and (EU) 2024/1257.
- **EU related acts:** every act that the snapshotted Cellar query records as amending or repealing a base act. Those that are not base acts are listed in the processed act inventory as not extracted.
- **Italian acts:** Law 190/2014 art. 1 c. 232; Decree-Law 121/2021 art. 4 c. 3-bis; Decree-Law 121/2023 art. 1; Legislative Decree 187/2021; Decree-Law 167/2026 and its conversion Law 210/2026. Other acts named by the snapshotted amendment notes are listed in the same inventory.

The base acts were chosen by the curator. **No systematic search of EU or Italian legislation was performed, so completeness of legal coverage is not claimed.** The Cellar relations are provider metadata, not proof that every amendment is recorded.

## Acquisition (S03)

- 2026-12-01, first run: 72 files, 0 failed, [manifest](raw/SNAPSHOT_MANIFEST_20261201T171649Z.csv) with URL, referrer, retrieval time, SHA-256 and size.
- 2026-12-01, second run: Regulations (EU) 2026/1214 and 2026/1216, 0 failed, [manifest](raw/SNAPSHOT_MANIFEST_20261201T171929Z.csv).
- Script: [acquire_environmental_regulations.py](acquire_environmental_regulations.py); each run writes a new folder. A second vintage of the same document makes the normalizer stop until a vintage is chosen explicitly.
- The files are local until committed; the [storage contract](../../README.md#large-immutable-source-archives) requires the GitHub repository.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Requirements, source assessment, mapping and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md), [corrections.json](corrections.json) | Issues and decisions; no source value overridden |
| [CERTIFICATION.md](CERTIFICATION.md) | S09 version, certified rows and limits |
| [normalize_environmental_regulations.py](normalize_environmental_regulations.py) | Builds `processed/` and the SQL loader from `raw/` |
| [test_environmental_regulations.py](test_environmental_regulations.py) | S05/S06 checks; `--report` writes the QA JSON |
| [run_sql_validation.sh](run_sql_validation.sh), [S08 queries](validate_environmental_regulations_s08.sql) | S07/S08 in a disposable SQL Server 2022 container |
| `raw/` | Immutable snapshots and manifests; `ACQUISITION_ATTEMPTS_*.csv` logs every post-S09 request |
| [gap-recovery/](gap-recovery/README.md) | Post-S09 P01-P07: baseline, search log, acquisition, additive rows, SQL gate, [additive certificate](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) |
| [processed/](processed/) | Events, obligations, act inventory, certified row IDs and stage reports |

## Data fields and processing

**Core fields:** law identifier, jurisdiction, vehicle scope, adopted/effective/expiry dates, obligation.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Table | Rows from this source | Natural key | DDL |
| --- | ---: | --- | --- |
| `wds.policy_events` (shared) | 35 | source, snapshot, event code | [049](../../database/schema/049_policy_events.sql), unchanged |
| `wds.vehicle_regulation_obligations` | 65 | source, act, provision, obligation type, scope, emission class, period, setting event | [053](../../database/schema/053_vehicle_regulation_obligations.sql) |
| `wds.vehicle_regulation_obligations_known_at(@as_of)` | function | latest wording published by the date | 053 |

- Source ID `POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS` ([registry](../../database/source_catalog.csv)). Column mapping: [S04 profile](processed/S04_PROFILE.md).
- **Do not count rows as policy shocks:** the 2005/55/EC rows restate 1999/96/EC dates, and one provision yields several rows by vehicle class. Keep one wording per obligation (use the function).
- `application_date` is the date a published text states, including future ones. Check `act_repeal_date` for acts later repealed, and `quality_flag` and `condition_note` for derogations that are not encoded.
- A national mandate on regions (D.L. 121/2023) is not a local ban: implementing measures belong to [local-emission-zones](../local-emission-zones/README.md).
- **Database state:** verified only in a disposable SQL Server 2022 container on 2026-12-01; no persistent deployment is claimed. Companion source `POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY` (14 events, 33 obligations) verified the same way on 2026-12-03; filter by `source_id` (ENV-017).

## Integration

National vehicle policy acts, chronology and applicability. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
