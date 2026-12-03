# AFIR charging infrastructure obligations

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fiscal Policies & Incentives](../README.md) · **afir-charging-mandates**

## Source and purpose

- **Official source:** [AFIR charging infrastructure obligations](https://eur-lex.europa.eu/eli/reg/2023/1804/oj/eng)
- **Original temporal grain:** Event-driven
- **Role in the study:** EU public charging deployment obligations and national implementation.

## Requirements (S01)

**Status: drafted 2026-12-01 by an AI agent; scope decisions confirmed by the user.** The user confirmed that Directive 2014/94/EU and national implementation are in scope. The remaining text has not been reviewed by the dataset owner. These are requirements derived from the [project research focus](../../../README.md#research-focus), the [Phase 01 contract](../../README.md) and the [category analysis convention](../README.md#relationship-to-other-categories), not claims about what the sources publish. Source coverage is unverified until assessment (S02).

### Research questions

They refine the project question "How do fiscal and EV policies relate to prices and demand?" Purchase incentives belong to [ev-incentives](../ev-incentives/README.md); this dataset covers charging-infrastructure obligations.

1. **RQ1 - Obligations:** which charging deployment obligations (power targets, distances, coverage) apply to which road or urban scope, from which dates?
2. **RQ2 - Implementation:** how do the national implementation measures, in particular for Italy, relate to the EU obligations and to their deadlines?
3. **RQ3 - Infrastructure:** how do obligation dates relate to charging-point growth ([Electric Mobility](../../electric-mobility/README.md))? Associations, identified effects and forecasts are reported as distinct claims.
4. **RQ4 - Forecast information:** which obligations were already public at a given forecast date?

### Scope decisions

- **In scope:** Regulation (EU) 2023/1804 (AFIR); its predecessor Directive 2014/94/EU, to keep the full available legal history (decided by the user); national implementation measures, with Italy required and other member states only where an official source is assessed at S02.
- **Decided at S02 (2026-12-01):** no member state other than Italy is acquired; no official source for another member state was assessed. Italy is covered through Normattiva (see [Source assessment](#source-assessment-s02-2026-12-01)). The delegated and implementing acts under AFIR and the Directive found through Publications Office relations are in the EU inventory; technical-standard acts are catalogued as events only (S04 decides which carry extractable obligations).

### Variables

| Group | Variables |
| --- | --- |
| Identity | act, provision, territory, obligation type, road or urban scope |
| Obligation | target value with its original unit (for example kW of power, km of distance) and deadline |
| Legal time | `announced_date`, `enacted_date`, `effective_date`, kept separate; deadline is a separate field |
| Time | publication time and retrieval time, kept separate from legal dates |
| Lineage | `source_id`, `source_snapshot_sha256` |

### Geography, period and grain

- **Geography:** EU level plus member-state implementation, with Italy required.
- **Period:** from 1970-01-01 through the latest published official observation at each acquisition, only where the sources actually cover it. No rows are fabricated before the first act; the legal history starts with the earliest acquired act. The 2019-2025 scientific comparison does not limit acquisition, QA or SQL. The AFIR application date of 2024-04-13 was verified against Article 26 of the acquired text (see [Source assessment](#source-assessment-s02-2026-12-01)); entry into force (2023-10-12) is a separate date.
- **Target grain (provisional until S04):** one row per source, act, provision, territory, scope and deadline. The mapping to `wds.policy_events` has a known gap: that table has no columns for target value, unit or scope. Resolved at S04 (possibly with a companion obligations table).
- **Versions:** a later amendment is a new dated row, not an overwrite. Original wording and units are kept.

### Required accuracy

- Values, units, labels and dates match the original act exactly: no rounding, estimation or imputation. Converted fields have explicit names.
- Every value traces to an immutable snapshot with its SHA-256 and retrieval time.
- A date or value that is not stated or not verified stays null; gaps and anomalies are documented in [DISCREPANCIES.md](DISCREPANCIES.md). Entry into force is not inferred from publication.
- Natural keys are unique, and every obligation in the acquired scope is either represented or listed as excluded with a reason.

## Source assessment (S02, 2026-12-01)

**Status: drafted by an AI agent from two assessments, not reviewed by the dataset owner.** Full notes: [EU](S02_EU_SOURCE_ASSESSMENT.md) and [Italy](S02_IT_SOURCE_ASSESSMENT.md). Completeness of legal coverage is **not claimed** for either scope.

| Scope | Selected source | Authority and reuse | Method | Decision |
| --- | --- | --- | --- | --- |
| EU acts | Publications Office Cellar, CELEX resources (English XHTML) and SPARQL metadata | Act texts are the OJ text; consolidated texts are **not authentic**. Reuse under Commission Decision 2011/833/EU, see the EUR-Lex legal notice (snapshotted) | HTTP GET with content negotiation, SPARQL POST for metadata; queries stored as `.rq` | Selected |
| EU landing page and legal notice | `eur-lex.europa.eu` | Provenance and reuse evidence only | HTTP GET | Snapshotted |
| Italy, national acts | Normattiva (`uri-res/N2Ls?urn:nir:stato:...`): act pages, every article version, amendment notes | Consolidated text, **not authentic**; reproduction allowed citing the source (legal notice snapshotted). robots.txt disallows only the search paths, which are not used | Plain HTTP, one request per second, search paths unused | Selected; every Italian row carries the flag `NON_AUTHENTIC_CONSOLIDATED_TEXT` |
| Italy, PNIRE landing page | MIT page `mit.gov.it/node/2762` | Ministry page, CC-BY 3.0 unless stated (legal notice snapshotted); carries no plan file | HTTP GET | Selected as context only |
| Italy, Gazzetta Ufficiale | `gazzettaufficiale.it` | Authentic text and the PNIRE DPCM texts, but the legal-notice page answered "Request Rejected" to the automated client; reuse terms unverified | none | **Blocked**; nothing stored, no bypass attempted |
| Third-party copies of the PNIRE, regional or municipal rules, ARERA tariffs, MASE/MIT PNRR calls | - | Not official or out of scope (grants: [charging-grants](../charging-grants/README.md); tariffs: Electric Mobility) | none | Not acquired |

**Verified from the acquired texts:** AFIR enters into force on 2023-10-12 and applies from 2024-04-13 (Art. 26); Directive 2014/94/EU was signed on 2014-10-22, entered into force on 2014-11-17 and is repealed with effect from 2024-04-13 (AFIR Art. 25(1)). The earliest act in the acquired scope is Directive 2014/94/EU at EU level and Decree-Law 83/2012 (Gazzetta 2012-06-26) at national level; nothing earlier was assessed and no earlier row is fabricated.

**Blocks and unproven items:** two EU consolidated versions (02023R1804-20230922, 02014L0094-20141117) return HTTP 404, and a retry on 2026-12-01 as a new snapshot returned 404 again ([AFIR-003](DISCREPANCIES.md)); Gazzetta Ufficiale not acquired; PNIRE DPCM texts of 2014 and 2016 not acquired ([AFIR-IT-002](DISCREPANCIES.md)); no Italian act implementing Regulation (EU) 2023/1804 was found, which is **not proven** ([AFIR-IT-003](DISCREPANCIES.md)).

**Coverage follow-up (S02, 2026-12-03; not reviewed by the owner).** Assessment only, nothing added to `raw/`; details, URLs and retrieval times in the [EU](S02_EU_SOURCE_ASSESSMENT.md#coverage-follow-up-s02-2026-12-03) and [Italy](S02_IT_SOURCE_ASSESSMENT.md#coverage-follow-up-s02-2026-12-03) notes.

- **Enumeration routes selected:** Cellar SPARQL relations for EU acts; the Normattiva Open Data API (`dati.normattiva.it`, CC BY 4.0 from 2026-01-01, synchronous endpoints only) for Italy. EUR-Lex web service not assessed (HTTP 202, empty body).
- **EU candidates for S03:** the AFIR corrigendum `32023R1804R(01)` and 11 legal acts that cite AFIR; no new amending act or consolidated version after 2026-01-08.
- **Italian candidates for S03:** articles mentioning "2023/1804" in D.Lgs. 5/2026, D.Lgs. 199/2021 (current text) and D.Lgs. 187/2025 (preamble), screened for charging obligations; D.Lgs. 10/2026 and 81/2025 (tax) to be excluded unless they state one. The absence of an implementing act is still unproven.
- **D.Lgs. 257/2016:** Normattiva still shows its last update as 11/12/2021, so no later version is to be acquired. S03 confirms this with the update search.
- **Gazzetta Ufficiale:** the legal notice was rejected again on 2026-12-03 ("Request Rejected"); the source stays blocked and no bypass was tried. The open-data host also rejected a `robots.txt` request, so S03 must stop at the first rejection.

## Acquisition (S03, 2026-12-01)

Immutable snapshots under `raw/`, each with a manifest (`snapshot_file, source_url, kind, linked_from, retrieved_at_utc, sha256, bytes, content_type, status`). Retrieval time is taken immediately before each request.

| Manifest | Folder | Rows | OK | Failed |
| --- | --- | ---: | ---: | ---: |
| [SNAPSHOT_MANIFEST_EU_20261201T224430Z.csv](raw/SNAPSHOT_MANIFEST_EU_20261201T224430Z.csv) | `raw/20261201T224430Z/` | 29 | 27 | 2 (HTTP 404) |
| [SNAPSHOT_MANIFEST_EU_20261201T225100Z.csv](raw/SNAPSHOT_MANIFEST_EU_20261201T225100Z.csv) | none (retry) | 2 | 0 | 2 (HTTP 404 again) |
| [SNAPSHOT_MANIFEST_IT_20261201T224350Z.csv](raw/SNAPSHOT_MANIFEST_IT_20261201T224350Z.csv) | `raw/20261201T224350Z/` | 67 | 67 | 0 |
| [SNAPSHOT_MANIFEST_IT_20261201T224622Z.csv](raw/SNAPSHOT_MANIFEST_IT_20261201T224622Z.csv) | `raw/20261201T224622Z/` | 41 | 40 | 1 (Gazzetta legal notice rejected) |

Reproduction: [acquire_afir_charging_mandates.py](acquire_afir_charging_mandates.py) was reassembled from the two acquisition scripts the earlier agents kept in a session scratchpad. `python acquire_afir_charging_mandates.py verify` re-hashes every file against its manifest and rebuilds, offline from the stored act and article pages, the exact set of URLs each manifest records (and the SPARQL query text byte for byte). Running `eu`, `it1`, `it2` or `eu-retry` creates a **new** snapshot and never overwrites `raw/`.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Requirements, source assessment, acquisition, pipeline and navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, evidence and decisions (no source corrections) |
| [CERTIFICATION.md](CERTIFICATION.md) | S09 certificate for the defined scope, limits and SHA-256 fingerprints |
| [gap-recovery/](gap-recovery/README.md) | Post-S09 P01-P07 workspace: additive snapshots, companion rows, P06 SQL log and [additive certificate](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) |
| [S02_EU_SOURCE_ASSESSMENT.md](S02_EU_SOURCE_ASSESSMENT.md), [S02_IT_SOURCE_ASSESSMENT.md](S02_IT_SOURCE_ASSESSMENT.md) | Source assessments |
| `raw/` | 3 immutable snapshot folders (134 files) and 4 manifests; the fourth manifest records the retry, which stored no file and has no folder |
| [acquire_afir_charging_mandates.py](acquire_afir_charging_mandates.py) | Acquisition and offline `verify` of manifests and request URLs |
| [normalize_afir_charging_mandates.py](normalize_afir_charging_mandates.py) | Builds `processed/` and the loader from `raw/` |
| [test_afir_charging_mandates.py](test_afir_charging_mandates.py) | 16 tests (S05) |
| [load_afir_charging_mandates_sqlserver.sql](load_afir_charging_mandates_sqlserver.sql), [validate_afir_charging_mandates_s08.sql](validate_afir_charging_mandates_s08.sql), [run_sql_validation.sh](run_sql_validation.sh) | Loader, S08 checks, disposable-container runner |
| [corrections.json](corrections.json) | Empty: no source value was corrected |
| `processed/` | [S04 profile](processed/S04_PROFILE.md), [S05 QA](processed/S05_QA_REPORT.md), [S06 notes](processed/S06_NORMALIZATION_NOTES.md), [S07-S08 report](processed/S08_INTEGRATION_VALIDATION.md) and [run log](processed/S07_S08_SQL_RUN.log), events, obligations, inventory and certified-row CSVs |

## Data fields and processing

**Core fields:** regulation, charging deployment target, road/urban scope, deadline and obligation.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.policy_events` (17 acts) and `wds.charging_obligations` ([055](../../database/schema/055_charging_obligations.sql), 87 rows) |
| Natural record key | source, act, provision, obligation type, scope, metric, period and setting event (see [S04](processed/S04_PROFILE.md)) |
| Proposed fields | regulation, charging deployment target, road/urban scope, deadline and obligation. |
| Source lineage | Preserve `source_id` and the immutable `source_snapshot_sha256` with the normalized record |
| Database state | Verified only in disposable SQL Server 2022 containers ([S07-S08](processed/S08_INTEGRATION_VALIDATION.md)); no persistent deployment; see [ER inventory](../../database/ER.md) |

The source has a distinct identifier even when its observations join other sources in the same SQL table. Its legal/reporting dates and validity intervals remain explicit.

## Integration

EU public charging deployment obligations and national implementation. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

## Status (2026-12-01)

**S09 for the defined scope only** ([CERTIFICATION.md](CERTIFICATION.md)): 17 legal events and 87 obligation rows from the EU texts as adopted and acquired non-authentic Normattiva versions. No independent human review; the owner did not review the S01 text. Open: AFIR-003, AFIR-005, AFIR-006, AFIR-IT-001 to AFIR-IT-004 and AFIR-IT-006 in [DISCREPANCIES.md](DISCREPANCIES.md).

**Post-S09 (2026-12-03): P01-P07 reviewed, additive S09 `afir-charging-mandates-GR1`** ([certificate](gap-recovery/CERTIFICATION_GAP_RECOVERY.md)): companion source `POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES_GAP_RECOVERY` adds 1 event and 4 obligation rows from TEN-T Regulation (EU) 2024/1679 (HDV recharging at freight terminals, bus recharging at urban-node hubs, both by 2030-12-31; redefinition of AFIR network references). Real SQL in a disposable SQL Server 2022 container. AFIR-006 is resolved as a condition of use, not in SQL; AFIR-008 is resolved; AFIR-007 is resolved locally. Still open: AFIR-003, -005, -IT-001 to -IT-004, -IT-006, -009 (owner decisions), -010. Filter by `source_id`.
