# EU energy-sanctions and policy communications

[Project](../../../README.md) · [Phase 01](../../README.md) · [Events, News & Geopolitical Shocks](../README.md) · **eu-sanctions**

## Source and purpose

- **Official source:** Publications Office of the EU, EUR-Lex / Cellar (authentic OJ acts), e.g. [Reg. (EU) No 833/2014](https://eur-lex.europa.eu/eli/reg/2014/833/oj/eng). The Council sanctions timeline (catalogued earlier) is not used: HTTP 403, see S02 below.
- **Original temporal grain:** Event-based
- **Role in the study:** EU-wide restrictions on Russian and Iranian energy trade, dates and scope.

## S01 requirements (2026-12-03)

Scope settled by the project owner as decision D5 in the [category assessment](../S02_CATEGORY_ASSESSMENT_20261203.md#decisions-recorded); common category requirements are in the same file (S01 table).

| Item | Requirement |
| --- | --- |
| Research question | When did EU restrictive measures on Russian and Iranian crude oil, petroleum products and related services become public, enter into force and apply, and do these dates align with movements in Brent, refined-product and Italian pump prices? |
| Regimes in scope | **Russia:** Council Regulation (EU) No 833/2014, Council Decision 2014/512/CFSP and every act that amends them. **Iran:** Council Regulation (EU) No 267/2012, its predecessor regulations and CFSP acts, every act that amends them, and the related CFSP decisions. Predecessors and amending acts are enumerated at S02 from Publications Office metadata and confirmed from the act text; none is assumed here. |
| Out of scope | Italian implementing acts (they belong to [`policy-timeline`](../policy-timeline/README.md)); other EU regimes (for example Syria, Belarus, Venezuela); asset-freeze and listing regulations that do not amend the base acts (for example Reg. (EU) No 269/2014); press releases and Council web pages as event sources (Council site returns HTTP 403, not bypassed). Exclusions are listed with a reason, not dropped silently. |
| Unit of observation | One legal act (CELEX number) = one act-level event; within an act, one row per dated provision that touches energy trade (crude oil, petroleum products, oil and gas sector investment, transport, insurance, price cap). Every amending act is acquired; energy relevance is decided at S04 from the quoted provision, never assumed. |
| Variables | CELEX, act type, title, regime (`RU` or `IR`), base act amended, signature date, Official Journal reference and publication date, entry-into-force date, application date(s) and wind-down or transition end dates per provision, repeal or end-of-validity date, measure type, product scope (CN codes and wording as in the text), quoted provision text. |
| Time fields | Kept separate: `event_date` (signature/adoption), `published_at` (OJ publication), `effective_date` (entry into force), application dates per provision, `retrieved_at_utc`. Forecasting features use only `published_at`. |
| Geography | Measures adopted by the EU and applying across the EU Member States at the act's date, as stated in the text; target country Russia or Iran as stated in the act. |
| Period | Full available history of both regimes: requested minimum 1970-01-01, actual start = earliest act found in each regime; upper bound = latest act in the OJ at acquisition. No back-casting and no rows before the first act. |
| Accuracy | Day-level dates read from the authentic OJ text (XHTML rendering of the OJ act). Consolidated texts are documentation only and never the date source. Provider metadata dates are cross-checks; a mismatch is a discrepancy, not a correction. |
| Deduplication | One event per legal act and provision; the same act seen via EUR-Lex, Cellar or a consolidated text is one event. Corrigenda are linked to the act they correct, not counted as new measures. |
| Provenance | Every row carries `source_id`, `source_snapshot_sha256` of the file that contains the quoted text, the original URL and the retrieval time. |
| Original wording | Keep the original English text, units and CN codes; derived classifications are named separately. |
| SQL boundary | Act-level events map to `wds.policy_events` (Category 2, migration 049): rows are added under this `source_id` only, existing rows are never altered. No act of these regimes is loaded by a Category 2 source (repository search for `32014R0833`, `32014D0512`, `833/2014`, `2014/512` on 2026-12-03 found none); recheck before S07. |

## Source assessment (S02, 2026-12-03)

Assessment only: nothing was written to `raw/`; the relation lists below come from read-only Cellar queries (about 22:12 UTC) kept outside the repository, so they are leads, not evidence, until S03 stores them as snapshots.

| Source | Official URL | Use | Reuse terms | Method | Decision |
| --- | --- | --- | --- | --- | --- |
| Cellar CELEX resource | `http://publications.europa.eu/resource/celex/<CELEX>` | Act text (XHTML, English) of base, predecessor, amending and corrigendum acts | EUR-Lex legal notice, Decision 2011/833/EU: legal documents may be reused; only OJ-published texts are authentic (evidenced in [AFIR S02](../../policies-and-incentives/afir-charging-mandates/S02_EU_SOURCE_ASSESSMENT.md); this dataset snapshots the notice again at S03) | HTTP GET, `Accept: application/xhtml+xml`, `Accept-Language: eng`, user agent `research-data-collector`, 1 s pause | Selected |
| Cellar SPARQL | `http://publications.europa.eu/webapi/rdf/sparql` | Enumeration (`amends`, `repeals`, `corrects`) and provider dates (cross-check only) | Same notice | HTTP POST, `Accept: text/csv`, **one base act per query** (multi-act queries timed out on 2026-12-03); queries stored as `.rq` beside results | Selected, metadata only |
| EUR-Lex legal notice | `https://eur-lex.europa.eu/content/legal-notice/legal-notice.html` | Reuse-terms evidence | - | HTTP GET | Snapshot at S03 |
| Council sanctions pages | `https://www.consilium.europa.eu/en/policies/sanctions-against-russia/` (and timeline) | Secondary index | Not read | HTTP 403 to the automated client | Not used; not bypassed |
| Consolidated texts (`0xxxx`) | Cellar | Reading amended wording | Not authentic | As above | Documentation only, never a date source |

**Inventory leads (Cellar relations, one query per base act):**

| Regime | Base and predecessor acts | Amending acts (unique CELEX) | Amending-act document dates | Corrigenda |
| --- | --- | --- | --- | --- |
| Russia | 32014R0833 (Reg. 833/2014), 32014D0512 (Decision 2014/512/CFSP) | 103 (43 amend the Regulation, 60 the Decision) | 2014-09-08 to 2026-11-25 | 13 |
| Iran | 32007E0140 (Common Position 2007/140/CFSP) → repealed by 32010D0413 (Decision 2010/413/CFSP); 32007R0423 (Reg. 423/2007) → repealed by 32010R0961 (Reg. 961/2010) → repealed by 32012R0267 (Reg. 267/2012) | 130 | 2007-04-23 to 2026-07-30 | 26 (2 are C-series notices, not legal acts) |

- **History start:** Russia 2014-07-31 (base acts); Iran 2007-02-27 (Common Position 2007/140/CFSP), confirmed from the repeal chain above. Nothing earlier is claimed; no rows before the first act.
- **Energy relevance is not decided here.** Many Iran and Russia amending acts change only the lists of persons and entities; S04 decides per act and provision from the quoted text and lists exclusions with a reason.
- **Excluded regimes stay excluded** (S01): Reg. (EU) No 269/2014 and Decision 2014/145/CFSP (asset freezes), Reg. (EU) No 692/2014 (Crimea/Sevastopol), Iran human-rights Reg. (EU) No 359/2011, other countries.
- **Completeness is not claimed.** Enumeration depends on Publications Office relations; acts that change energy measures without a recorded `amends` link would be missed. S03 cross-checks the list against the consolidated-version list of each base act.
- **Duplicate counting:** no act of these regimes is loaded by a Category 2 source (repository search on 2026-12-03); `policy-timeline` holds Italian acts only (decision D5).

## Acquisition (S03, 2026-12-03)

Script: [acquire_eu_sanctions.py](acquire_eu_sanctions.py) (`acquire`, `retry`, `verify`). Method as in S02; no access restriction was bypassed.

| Snapshot | Manifest | Rows | Stored | Not stored |
| --- | --- | ---: | ---: | --- |
| `raw/20261203T221412Z/` | [SNAPSHOT_MANIFEST_20261203T221412Z.csv](raw/SNAPSHOT_MANIFEST_20261203T221412Z.csv) | 303 | 266: 7 base-act texts, 230 related-act texts (amending, repealing, repealed), 14 SPARQL queries and 14 CSV results (relations and consolidated versions per base act), 1 legal-notice response | 37 corrigenda, HTTP 404 (CELEX parentheses not URL-encoded) |
| `raw/20261203T222226Z/` | [SNAPSHOT_MANIFEST_20261203T222226Z.csv](raw/SNAPSHOT_MANIFEST_20261203T222226Z.csv) | 37 | 6 corrigenda (encoded URL) | 31 corrigenda, HTTP 404 in English ([EUS-001](DISCREPANCIES.md)) |

- `python -I acquire_eu_sanctions.py verify` (2026-12-03): **VERIFY PASS**, every stored file matches its manifest SHA-256 and byte size, no unlisted files, the 14 regenerated queries are byte-identical to the stored `.rq` files.
- 272 files, about 64 MB; largest file 5.6 MB. All 243 act texts are `application/xhtml+xml`.
- **Reuse-terms evidence:** the EUR-Lex legal notice response in this snapshot is a bot-challenge page, not the notice ([EUS-002](DISCREPANCIES.md)); the reuse terms rely on the Category 2 snapshot `policies-and-incentives/afir-charging-mandates/raw/20261201T224430Z/eurlex_legal_notice.html` (SHA-256 `de23f6cdd6ded4bbc607aad0d37ed85003c0c712a9d7a1f5a6263cb588c4ba54`, retrieved 2026-12-01T22:44:55Z).
- Retrieval times are per file in the manifests (`retrieved_at_utc`). Act texts are the Publications Office XHTML rendering of the OJ act; the printed OJ is authentic.
- Not done at S03: energy-relevance screening, date extraction and consolidated-version cross-check (S04).

## Profile and schema design (S04, 2026-12-03)

Profiler: [profile_eu_sanctions.py](profile_eu_sanctions.py) (offline, re-hashes every input) → [processed/s04_act_profile.csv](processed/s04_act_profile.csv), one row per stored act text (243). No database write.

**Profile (243 texts: 107 Russia, 136 Iran; 6 of them corrigenda)**

| Field read from the text | Filled | Note |
| --- | ---: | --- |
| OJ publication date (header) | 243 | Russia 2014-07-31 to 2026-11-26; Iran 2007-02-28 to 2026-07-31 |
| OJ reference | 243 | Three layouts: `L 229/1`, `LI 42/74` (OJ L I, 2022), act-by-act `L 2023/2121` (from October 2023, no page) |
| Act label (type and number) | 242 | One corrigendum has no label line |
| Adoption date ("of 31 July 2014") | 237 | All non-corrigenda; equals the signature date ("Done at …") in 237 of 237 |
| Entry-into-force clause | 237 | 130 "day following publication", 73 "day of publication", 14 "date of adoption", 20 other (explicit date such as "on 1 December 2015", or conditional, e.g. 32013R0517 on Croatia's accession) |
| Energy terms (screening aid) | 117 | 52 Russia, 65 Iran; most frequent: crude oil 72, insurance 64, petroleum products 58 |

Checks in the profiler: one text per CELEX, every act traced to a base act, OJ date never before the adoption date (0 violations).

**Mapping to `wds.policy_events` (migration 049, unchanged; one row per act)**

| 049 column | Value | Source |
| --- | --- | --- |
| `source_id` | `EVENTS_AND_NEWS__EU_SANCTIONS` | registry |
| `source_snapshot_sha256` | SHA-256 of the act's XHTML | manifest |
| `event_code` | `<regime>:<CELEX>`, e.g. `RU:32014R0833`, `IR:32012R0267` (regime = target country; jurisdiction is the EU) | profile |
| `event_type` | `regulation`, `implementing_regulation`, `cfsp_decision`, `common_position`, `corrigendum` from the act label | text |
| `event_title`, `event_url` | Act label and title line; Cellar URL of the act | text, manifest |
| `document_date`, `enacted_date` | Adoption (= signature) date | text |
| `gazette_publication_date`, `public_known_date` | OJ date; `public_date_basis = 'oj_publication'` | text |
| `effective_date`, `effective_evidence_sha256` | Entry into force derived from the clause (publication day, +1 day, +20 days, adoption date, or explicit date); NULL when conditional; evidence = act SHA-256 | text |
| `announced_date`, `site_publication_date`, `mimit_list_date`, `program_code` | NULL | not applicable |

Retrieval time is `wds.source_snapshots.retrieved_at` (manifest `retrieved_at_utc`); event, publication, effective and retrieval times stay separate as S01 requires. Natural key `(source_id, CELEX)` is carried by `event_code`; 049's primary key `(source_id, source_snapshot_sha256, event_code)` keeps one row per act and snapshot, so the S01 open item needs **no DDL change**.

**Companion entity (logical, DDL at S07): `wds.sanction_energy_provisions`**, one row per dated provision touching energy trade: `source_id`, `source_snapshot_sha256`, `event_code` (FK to the act event), `provision_ref` (article/paragraph as printed), `measure_type` (import ban, export ban, price cap, services, investment, transport/insurance), `product_text` and `cn_codes` as printed, `application_date`, `transition_end_date`, `quoted_text`. Key `(source_id, source_snapshot_sha256, event_code, provision_ref)`. Rows are extracted at S06 only from the quoted text; S05 screens acts, S06 decides relevance per provision, with exclusions listed.

## Quality and verification (S05, 2026-12-04)

Checks: [validate_eu_sanctions.py](validate_eu_sanctions.py) (offline; exit code 1 on a hard failure) → [processed/s05_act_checks.csv](processed/s05_act_checks.csv), one row per act with derived effective date, publication lag and energy screen. Run 2026-12-04: **HARD CHECKS: PASS**. Nothing was corrected.

| Check | Result |
| --- | --- |
| C1 duplicates | 0 duplicate CELEX among 243 texts |
| C2 coverage vs Cellar relation lists | 272 legal acts listed; 241 stored; 31 not retrievable (EUS-001); 0 unaccounted |
| C3 adoption date, text vs Cellar `work_date_document` (independent provider metadata) | 235 compared, 1 mismatch: 32022D1313 text "Done at Brussels, 25 July 2022", Cellar 2022-07-26 ([EUS-003](DISCREPANCIES.md)); the text date is used |
| C4 OJ publication lag after adoption | median 1 day, max 28 days (32013R0517); none above 60 days |
| C5 effective date from the clause | 147 day after publication, 73 day of publication, 14 date of adoption, 2 explicit date; 1 conditional without date (32013R0517, [EUS-004](DISCREPANCIES.md)); no effective date before adoption |
| C6 energy screen (act level, text terms incl. whole words oil/gas/energy) | 161 candidates (58 Russia, 103 Iran), 76 excluded with reason `excluded_no_energy_term`; all 7 base acts are candidates. Provision-level relevance is decided at S06 from the quoted provision |
| C7 gaps between OJ dates | Russia max 207 days (2020-12-18 to 2021-07-13), Iran max 388 days (2019-05-28 to 2020-06-19): periods without amending acts, not missing data |
| C8 Category 2 overlap | 0 shared CELEX with any Category 2 events file |

Leakage rule for S08: `public_known_date` is the OJ date; CFSP decisions that take effect on adoption (14) apply before publication, so forecasting joins must use the OJ date, never `effective_date`.

## Normalization (S06, 2026-12-04)

Script: [normalize_eu_sanctions.py](normalize_eu_sanctions.py) (offline; chain `profile` → `validate` → `normalize`, outputs byte-identical on a second run). **No correction applied**: no discrepancy needed a value override, so there is no `corrections.json`.

| Output | Rows | SHA-256 | Content |
| --- | ---: | --- | --- |
| [processed/policy_events.csv](processed/policy_events.csv) | 243 | `bb1f2bdb6c230fb7fa2b7608d017af059054b08669cc32b3412f9cad2f3efb5b` | 049 columns, one row per act: 117 CFSP decisions, 61 regulations, 48 implementing regulations, 4 implementing decisions, 4 common positions, 3 Commission regulations, 6 corrigenda; 236 with effective date (evidence = act SHA-256); title in the original wording |
| [processed/sanction_energy_provisions.csv](processed/sanction_energy_provisions.csv) | 464 | `80ad9beec3651a4419bf057fd7d0c3054b307ecb7b6e86d9ea1663b025be3cd1` | One row per ELI unit with an energy term (article, annex, or numbered amendment point `art_N.pnt_K`), from 144 of 161 candidate acts; Russia 324, Iran 140; full quoted text; CN codes as printed (93 rows); dated phrases verbatim (162 rows); measure type by keyword (import 249, transport 172, services 158, export 127, investment 89, price cap 20, other 90; a row can have several) |
| [processed/s06_review_acts.csv](processed/s06_review_acts.csv) | 17 | `e9ecc77b7159edc33dd3c37786e9eff0d577374a5ea8be168f2ee5b1369213db` | Candidate acts with no energy term inside an article or annex ([EUS-005](DISCREPANCIES.md)) |

Integrity assertions in the script (all pass): 049 primary key unique; effective date only with evidence (`CK_policy_events_effective`); OJ date and title on every event; every provision references an event; provision key `(sha, event_code, provision_ref)` unique (a repeated ELI annex id in 5 acts gets `#2`); every provision quotes its text.

Design change from S04: `application_date` and `transition_end_date` are **not** derived; provisions keep `dated_phrases` verbatim (e.g. "from 5 December 2022"), because the date a phrase governs depends on the sentence and is not extracted without reading it. Structured dates stay a later, reviewed step.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [acquire_eu_sanctions.py](acquire_eu_sanctions.py) | S03 acquisition, retry and offline verification |
| [profile_eu_sanctions.py](profile_eu_sanctions.py) | S04 offline profile of every act text |
| [validate_eu_sanctions.py](validate_eu_sanctions.py) | S05 quality checks |
| [normalize_eu_sanctions.py](normalize_eu_sanctions.py) | S06 SQL-ready exports |
| `processed/` | [s04_act_profile.csv](processed/s04_act_profile.csv), [s05_act_checks.csv](processed/s05_act_checks.csv), [policy_events.csv](processed/policy_events.csv), [sanction_energy_provisions.csv](processed/sanction_energy_provisions.csv), [s06_review_acts.csv](processed/s06_review_acts.csv) |
| `raw/` | Immutable snapshots and their `SNAPSHOT_MANIFEST_<UTC>.csv` |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** EU legal measure, announcement/effective date, commodities and sanction scope.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `EVENTS_AND_NEWS__EU_SANCTIONS` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.policy_events` (049, unchanged) + `wds.sanction_energy_provisions` — **logical** (S04) |
| Natural record key | act: source + CELEX (`event_code` `<regime>:<CELEX>`); provision: + provision reference |
| Proposed fields | EU legal measure, announcement/effective date, commodities and sanction scope. |
| Source lineage | Preserve `source_id`, `source_snapshot_sha256`, original URL and source publication time |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Maintain separate publication, real-world event and legal effective dates; never treat duplicate syndicated reports as independent events.

## Integration

EU-wide restrictions on Russian and Iranian energy trade, dates and scope. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
