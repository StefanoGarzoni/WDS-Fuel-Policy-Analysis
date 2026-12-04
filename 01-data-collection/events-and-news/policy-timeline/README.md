# Normattiva/Gazzetta policy event ledger

[Project](../../../README.md) · [Phase 01](../../README.md) · [Events, News & Geopolitical Shocks](../README.md) · **policy-timeline**

## Source and purpose

- **Official source:** [Normattiva](https://www.normattiva.it/) (act pages and Open Data API). The Gazzetta Ufficiale is the authentic text but rejects automated clients and is not used (S02 below).
- **Original temporal grain:** Event-based
- **Role in the study:** Verified primary legal event dates, scopes and amendments.

## Requirements (S01)

Defined 2026-12-03 from scope decision D4 ([category assessment](../S02_CATEGORY_ASSESSMENT_20261203.md#decisions-recorded)) and the category S01 table. Sources, URLs and reuse terms are S02 work and are not selected here; no data has been acquired.

| Item | Requirement |
| --- | --- |
| Research questions | RQ1: when did Italian law change the excise duty on road fuels, and when did each change become public versus apply? RQ2: when were the 2022 excise cut and each of its extensions published, applied and ended? RQ3: when was the 2023 obligation to display the average fuel price published and when did it apply? |
| Scope (D4) | Italian fuel-price measures only: (a) changes to excise rates on road fuels (petrol, diesel, LPG, natural gas for motor use); (b) the 2022 excise cut and its extensions; (c) the 2023 average-price display obligation. |
| Exclusions | Events already loaded into `wds.policy_events` by a Category 2 source; VAT and other taxes not specific to fuel; regional or local measures; non-road uses (heating, industrial, aviation, shipping). |
| Category 2 overlap rule | Before loading, compare every act by its Normattiva URN / Gazzetta ELI with the acts in the Category 2 `processed/*events*.csv` files. An act already loaded is not reloaded. If a fuel-excise provision sits in an act that Category 2 loaded for another article (e.g. a budget or omnibus law), it is recorded here as a distinct article-level event that cites the existing act; existing rows are never changed. Overlaps found are reported in [DISCREPANCIES.md](DISCREPANCIES.md). |
| Geography | Italy, national level. |
| Period | From 1970-01-01, subject to actual source availability, to the latest act published at acquisition. Authentic earlier acts are kept if published; no historical rows are inferred or back-filled. Coverage is not limited to the 2019-2025 study window. |
| Grain | One row per legal event (an act, or an article of an act, that sets, changes, extends or ends a measure). Never a daily-filled rate series. |
| Times | Kept separate: `event_date` (adoption/signature of the act), `published_at` (Gazzetta Ufficiale publication), `effective_date` (legal application, with its own evidence), `retrieved_at_utc` (snapshot time). Forecasting features use only `published_at`. |
| Values and wording | Excise rates and amounts in the unit stated by the act (e.g. EUR per 1,000 litres); titles and provisions in the original Italian wording. Derived values carry explicit names. |
| Natural key | Source, act identifier (URN/ELI) plus article, jurisdiction (`IT`) and event date. |
| Provenance | `source_id` `EVENTS_AND_NEWS__POLICY_TIMELINE`, `source_snapshot_sha256` of the immutable snapshot, original URL, publication date and retrieval time. |
| Deduplication | A decree-law and its conversion law are distinct, linked events; consolidated or repeated texts of the same provision are not independent events. |
| Accuracy | Dates must be read from the act itself (Gazzetta reference, entry-into-force clause), not from press or secondary summaries. Normattiva consolidated texts are not authentic: only the printed Gazzetta Ufficiale text is official ([legal notice](https://www.normattiva.it/staticPage/legal)), so rows from Normattiva are flagged as non-authentic. Measures set by ministerial decree may not be on Normattiva; S02 must find a source for them or record them as out of reach. |
| SQL target | `wds.policy_events` (Category 2, [049](../../database/schema/049_policy_events.sql)): **candidate** until S04. Open S04 item: 049's primary key is `(source_id, source_snapshot_sha256, event_code)` and it has no jurisdiction, event-date or retrieval-time column, unlike the natural key above; any change is a new additive migration. |

## Source assessment (S02)

Desk assessment 2026-12-03. Probe responses stayed outside the repository and are **not** evidence: every value used later must come from an S03 snapshot.

| Source | Use | Authority and coverage seen | Reuse terms seen | Method | Decision |
| --- | --- | --- | --- | --- | --- |
| [Normattiva](https://www.normattiva.it/) act pages (`uri-res/N2Ls?urn:nir:stato:<type>:<date>;<number>`) | Act header (title, Gazzetta reference, entry into force), article texts and versions, amendment notes | State portal (Presidency of the Council, IPZS); consolidated text, **not authentic**; "frutto di una selezione redazionale". Read 2026-12-03: DL 21/2022 page shows "(GU n.67 del 21-03-2022)", "Entrata in vigore del provvedimento: 22/03/2022", art. 1 "Riduzione delle aliquote di accisa sulla benzina e sul gasolio impiegato come carburante"; DL 5/2023 page shows GU n. 11 of 14-01-2023 (23G00007), in force 15/01/2023, converted by L. 23/2023, art. 1 on average-price display | [Legal notice](https://www.normattiva.it/staticPage/legal): reproduction allowed "purchè venga menzionata la fonte" and its "carattere non autentico e gratuito"; only the printed Gazzetta text is official | Plain HTTP, generic client name, 1 s between requests, as in `policies-and-incentives/environmental-regulations/acquire_environmental_regulations.py` | **Selected** for primary acts; rows flagged non-authentic |
| [Normattiva Open Data](https://dati.normattiva.it/) API, synchronous endpoints only (`https://api.normattiva.it/t/normattiva.api/bff-opendata/v1/api/v1/` `ricerca/semplice`, `ricerca/aggiornati`, `atto/dettaglio-atto`) | Enumeration of candidate acts; per-article JSON | Same corpus. Probes 2026-12-03T22:08Z: `ricerca/semplice` "aliquote di accisa sulla benzina" → 275 acts (110 laws, 102 decree-laws, 34 legislative decrees, 19 "DECRETO", 1 ministerial decree); "rideterminazione delle aliquote di accisa" → 243 acts; free-text hits, so every candidate must be screened by article | CC BY 4.0 from 2026-01-01, as recorded by Category 2 ([AFIR S02 IT](../../policies-and-incentives/afir-charging-mandates/S02_IT_SOURCE_ASSESSMENT.md)); to be re-snapshotted at S03 | Synchronous endpoints only, no e-mail address for asynchronous collections. `dati.normattiva.it/robots.txt` answered HTTP 409 to Category 2: stop at the first block, no retry | **Selected** for enumeration |
| [Gazzetta Ufficiale](https://www.gazzettaufficiale.it/) | Authentic text; ministerial decrees | Official gazette | Not verified: legal notice answered "Request Rejected" (Category 2, 2026-12-03) | None | **Blocked**; not bypassed |
| [Agenzia delle Dogane e dei Monopoli](https://www.adm.gov.it/) rate tables ("Aliquote di imposta vigenti nel settore delle accise", dated PDF updates, e.g. 2022-01-01, 2022-08-03, 2022-10-06, 2023-02-28, 2026-09-18, seen in a web search) | Index of excise rate changes with legal references, including changes made by ministerial decree | Excise authority; point-in-time tables, no consolidated history found | [Note legali](https://www.adm.gov.it/portale/note-legali) read 2026-12-03: contents "non possono, né totalmente né in parte, essere copiati, riprodotti, trasferiti" without "preventivo consenso scritto"; saving or printing only "unicamente per utilizzo personale" | None | **Not selectable** without written consent (decision D6) |
| [MIMIT decree page](https://www.mimit.gov.it/it/normativa/decreti-ministeriali/decreto-ministeriale-31-marzo-2023-comunicazione-prezzi-medi-carburanti) | Reference to the MIMIT decree of 31 March 2023 (average-price display) | Read 2026-12-03 (HTTP 200): no decree text or attachment on the page; "Decreto e allegato tecnico" links to the Gazzetta (blocked); states "pubblicato sulla Gazzetta Ufficiale del 22 maggio 2023 n. 118" | [MIMIT notes](https://www.mimit.gov.it/it/note): texts under CC-BY 3.0, source and page URL to be cited; third-party content excluded | Plain HTTP, snapshot at S03 | **Selected as secondary reference only** (existence and GU reference of the decree); not an authentic text |
| MEF / Dipartimento Finanze websites | Texts of the 2022 interministerial excise decrees | `https://www.mef.gov.it/note-legali.html` and `/note-legali/`: HTTP 404; `https://www.finanze.gov.it/it/Fiscalita-dellenergia-e-dei-beni-strumentali/accise/`: HTTP 404 (2026-12-03). No page with the decree texts found | Not found | None | **Not selectable**; decree texts unreachable (D6 fallback, [PT-001](DISCREPANCIES.md)) |

### Candidate acts found (to be confirmed at S03 from snapshots)

Titles seen in the probes above, not yet screened by article:

- **(b) 2022 excise cut:** DL 21/2022 (22G00032) and L. 51/2022; DL 115/2022 (22G00128); DL 144/2022 (22G00154); DL 176/2022 (22G00189) and L. 6/2023; L. 79/2022 and L. 91/2022 (conversion laws in the same hit list).
- **(c) 2023 display obligation:** DL 5/2023 (23G00007) and L. 23/2023 (23G00031).
- **(a) excise changes:** D.Lgs. 43/2025 "Revisione delle disposizioni in materia di accise" (25G00052); decree-laws of 2026 titled "prezzi petroliferi" (DL 33/2026, 63/2026 and L. 113/2026, 133/2026, 157/2026, 162/2026); budget and omnibus laws in the hit list. The base acts (D.Lgs. 504/1995 and the excise-rate mechanism of L. 244/2007, art. 1, c. 290-291) still need to be enumerated.
- **Category 2 overlap to check by article:** the hit lists include acts already loaded by Category 2 (e.g. DL 198/2022, DL 124/2019 and L. 157/2019, L. 190/2014 in `environmental-regulations`; L. 234/2021, L. 178/2020, L. 145/2018, DL 162/2019, L. 8/2020, L. 77/2020 in `ev-incentives`).

### Coverage gap and decision D6 (settled 2026-12-03)

No 2022 ministerial excise decree appeared in either Normattiva probe (2022 hits are only laws and decree-laws). D6 (owner decision, [category assessment](../S02_CATEGORY_ASSESSMENT_20261203.md#decisions-recorded)): MEF and MIMIT were assessed; neither publishes the decree texts with usable terms (rows above). Applying the D6 fallback, the dataset is **limited to acts available on Normattiva**: the 2022 interministerial decrees extending the excise cut and the text of the MIMIT decree of 31 March 2023 are recorded as unreachable ([PT-001, PT-002](DISCREPANCIES.md)). Their effects stay visible only through the decree-laws and laws that authorised or confirmed them. The MIMIT page is kept as a secondary reference for the 2023 decree. S02 is complete for the selected sources; enumeration completeness is checked at S03.

## Acquisition (S03, 2026-12-03)

Script: [acquire_policy_timeline.py](acquire_policy_timeline.py) (`acquire`, `verify`). Normattiva Open Data synchronous endpoints only; no request to the Gazzetta Ufficiale or ADM; no block was met.

| Snapshot | Manifest | Rows | Stored | Not stored |
| --- | --- | ---: | ---: | --- |
| `raw/20261203T221645Z/` | [SNAPSHOT_MANIFEST_20261203T221645Z.csv](raw/SNAPSHOT_MANIFEST_20261203T221645Z.csv) | 186 | 100 | Incomplete: transient HTTP 500s ended most acts early ([PT-003](DISCREPANCIES.md)); kept as received, superseded |
| `raw/20261203T222504Z/` | [SNAPSHOT_MANIFEST_20261203T222504Z.csv](raw/SNAPSHOT_MANIFEST_20261203T222504Z.csv) | 761 | 464: 3 terms/reference pages, 33 search-result pages (4 fixed searches, all pages), 428 article JSON files of 18 acts | 295 HTTP 404 (end-of-act probes), 1 persistent HTTP 500 ([PT-004](DISCREPANCIES.md)), 1 act not found ([PT-005](DISCREPANCIES.md)) |

- `python -I acquire_policy_timeline.py verify` (2026-12-03): **VERIFY PASS**, every stored file matches its manifest SHA-256 and byte size, no unlisted files. About 5.3 MB.
- Terms in the snapshot: Normattiva legal notice ("riproduzione ... consentita purchè venga menzionata la fonte, il carattere non autentico e gratuito"); MIMIT notes (CC-BY 3.0); MIMIT page of the 31 March 2023 decree (secondary reference). Normattiva Open Data licence (CC BY 4.0 from 2026-01-01) relies on the Category 2 snapshot `policies-and-incentives/afir-charging-mandates/gap-recovery/raw/20261203T161704Z/016_normattiva_opendata_bundle.js` (SHA-256 `903cd4e23889d0a991ff057c75b911289cdb7349cdebc24de8b466932d5ab0df`).
- Articles per act (second snapshot): D.Lgs. 504/1995 118; DL 21/2022 89; DL 115/2022 72; DL 144/2022 49; DL 176/2022 33; D.Lgs. 43/2025 11; DL 5/2023 7; 2026 decree-laws 1 to 13 each; L. 244/2007 3; conversion laws 1 each. An act ends after two consecutive missing article numbers; acts with larger numbering gaps would be cut short (not observed, not proven absent).
- Search hits are leads: 4 searches, 33 pages. Screening by article, Category 2 overlap and the historical (1970-1995) excise acts are S04 work. Texts are Normattiva consolidated texts, **not authentic**.

### Supplementary acquisition (S03, 2026-12-03/04, after the S05 coverage check P5)

S05 found 216 search hits since 1970 whose title names a fuel or excise measure, of which only 9 were acquired; the dataset went back to S03. `acquire-candidates` stores every article of each candidate act not yet acquired, in new snapshots (no earlier file rewritten):

| Snapshot | Manifest | Rows | Stored | Not stored |
| --- | --- | ---: | ---: | --- |
| `raw/20261203T232247Z/` | [SNAPSHOT_MANIFEST_20261203T232247Z.csv](raw/SNAPSHOT_MANIFEST_20261203T232247Z.csv) | 2,218 | 930 article JSON files | 1,238 HTTP 404 (end-of-act probes), 2 HTTP 500, 48 network errors during a local DNS outage 2026-12-04T00:07-00:10Z ([PT-007](DISCREPANCIES.md)) |
| `raw/20261204T084536Z/` | [SNAPSHOT_MANIFEST_20261204T084536Z.csv](raw/SNAPSHOT_MANIFEST_20261204T084536Z.csv) | 412 | 183 (the 23 acts with no stored article after the outage) | 229 HTTP 404 (end-of-act probes) |
| `raw/20261204T085545Z/` | [SNAPSHOT_MANIFEST_20261204T085545Z.csv](raw/SNAPSHOT_MANIFEST_20261204T085545Z.csv) | 22 | 10 (act `008G0132`, cut at article 4 by the outage, re-acquired in full) | 12 HTTP 404 |

- `verify` (2026-12-04): **VERIFY PASS** on all five manifests. `raw/` is about 19 MB.
- Where an article is stored twice, the profile keeps the copy of the latest snapshot (3 articles of `008G0132`).
- After this step every one of the 216 candidates has stored articles (S05 P5: acquired 216, missing 0).

## Profile and schema design (S04, 2026-12-03)

Profiler: [profile_policy_timeline.py](profile_policy_timeline.py) (offline, re-hashes every input, profiles snapshot `20261203T222504Z` only, see PT-003) → [processed/s04_article_profile.csv](processed/s04_article_profile.csv) (428 articles) and [processed/s04_search_hits.csv](processed/s04_search_hits.csv) (1,121 distinct acts). No database write.

**Profile**

| Item | Result |
| --- | --- |
| Article JSON fields | Act title and subtitle (with codice redazionale), act type and code, act date, Gazzetta number and date, article in-force-from/to, article HTML. All 428 have text and an in-force-from date; key `(codice_redazionale, idArticolo, sottoArticolo)` is unique; GU date never precedes the act date |
| Articles with fuel terms (screening aid) | 151 of 428. D.Lgs. 504/1995 81 of 118; DL 21/2022 18 of 89; DL 115/2022 12 of 72; DL 176/2022 9 of 33; D.Lgs. 43/2025 8 of 11; DL 144/2022 7 of 49; DL 5/2023 3 of 7; 2026 decree-laws 1 to 4 each; conversion laws 0 or 1 |
| **In-force-from is not entry into force** | It is the start of the consolidated version served (DL 21/2022 art. 1: 2022-05-21, after conversion by L. 51/2022; GU 2022-03-21). Entry into force is read from the act's own "Entrata in vigore" article (DL 21/2022 art. 39: "entra in vigore il giorno successivo a quello della sua pubblicazione") |
| Search hits | 1,121 distinct acts, GU dates 1864-12-08 to 2026-11-09; 758 from 1970 (1970s 109, 1980s 210, 1990s 131, 2000s 110, 2010s 114, 2020s 84). Types include 227 decree-laws, 476 laws, 109 legislative decrees, 150 presidential decrees; no 2022 ministerial excise decree (confirms PT-001) |
| Text form | Consolidated text in the current version, **not authentic**; original wording of amended provisions is not served by this endpoint |

**Mapping to `wds.policy_events` (migration 049, unchanged)**

| 049 column | Value |
| --- | --- |
| `source_id` | `EVENTS_AND_NEWS__POLICY_TIMELINE` |
| `source_snapshot_sha256` | SHA-256 of the article JSON that holds the event text |
| `event_code` | `IT:<codice_redazionale>:<idArticolo>.<sottoArticolo>` for an article-level event (e.g. `IT:22G00032:1.1`); `IT:<codice_redazionale>` for an act-level event |
| `event_type` | Measure family from S01: `excise_rate_change`, `excise_cut_2022`, `excise_cut_extension`, `price_display_obligation`, `conversion_law` |
| `event_title`, `event_url` | Act title + article heading; Normattiva URN of the act |
| `document_date`, `enacted_date` | Act date |
| `gazette_publication_date`, `public_known_date` | GU date; `public_date_basis = 'gazette_publication'` |
| `effective_date`, `effective_evidence_sha256` | From the act's entry-into-force article (or a dated application clause of the provision), never from in-force-from; evidence = SHA-256 of that article JSON |
| others | NULL |

The natural key of S01 (source, act + article, jurisdiction `IT`, event date) is carried by `event_code` and the date columns, so the S01 open item on 049's key needs **no DDL change**. Retrieval time is `wds.source_snapshots.retrieved_at`.

**Companion entity (logical, DDL at S07): `wds.fuel_excise_rates`**, one row per product rate set by a provision: `source_id`, `source_snapshot_sha256`, `event_code` (FK to the event), `product_text` as printed (e.g. "benzina", "gasolio usato come carburante"), `rate_value`, `rate_unit` as printed (e.g. "euro per mille litri"), `valid_from`, `valid_to`, `quoted_text`. Key `(source_id, source_snapshot_sha256, event_code, product_text, valid_from)`. Values are kept as printed; derived EUR/litre values get explicit names in views.

**Category 2 overlap** is checked at S05 by act (URN/codice redazionale) against Category 2 `processed/*events*.csv`, before any load.

After the supplementary S03 the profile covers all snapshots except `20261203T221645Z`: 1,548 articles of 225 acts (no empty text).

## Quality and verification (S05, 2026-12-04)

Checks: [validate_policy_timeline.py](validate_policy_timeline.py) → [processed/s05_act_checks.csv](processed/s05_act_checks.csv) (one row per act) and [processed/s05_candidate_acts.csv](processed/s05_candidate_acts.csv). Result: **HARD CHECKS: PASS**. Nothing is corrected.

| Check | Result |
| --- | --- |
| P1 integrity | Every input re-hashed against its manifest by the profiler; `verify` passes |
| P2 Gazzetta date and number, article endpoint vs search endpoint | 225 ok, 0 mismatch |
| P3 entry into force, read from the act's own "entra in vigore" article | 50 day following GU publication, 36 day of publication, 6 other wording, 133 not found ([PT-006](DISCREPANCIES.md)); never before GU publication |
| P4 Category 2 overlap (acquired acts, by type/number/year) | 0 |
| P5 coverage: hits since 1970 whose title names a fuel/excise measure | 216, all acquired |
| GU publication never before the act date | Asserted by the profiler |

Limits: 17 acts are served by Normattiva only as abrogation placeholders ("PROVVEDIMENTO ABROGATO", e.g. decree-laws merged into a conversion law such as DL 38/2022, DL 153 and 179/2022, the 2026 decree-laws 42, 89, 139, 153): their own text is not on the source ([PT-008](DISCREPANCIES.md)). Candidates come from four fixed free-text searches; an act whose title names no fuel or excise term is not a candidate.

## Normalization (S06, 2026-12-04)

Script: [normalize_policy_timeline.py](normalize_policy_timeline.py) (offline). Rerunning profile, checks and normalization gives byte-identical outputs. No correction is applied.

| Output | Rows | SHA-256 |
| --- | ---: | --- |
| [processed/policy_events.csv](processed/policy_events.csv) (049 columns) | 276 | `1446f3362cd7a10e30b1ed79785afca0b01254e2d6ecacd6199e75b249eb0102` |
| [processed/fuel_excise_rates.csv](processed/fuel_excise_rates.csv) | 380 | `d86b9b404ed727d0bee84224585fda07ab74f7fd05f61497cb90db98d3eed45b` |
| [processed/s06_article_screen.csv](processed/s06_article_screen.csv) (scope decision for every article) | 1,548 | `ea492413f0a1cae9dcb4779a1ed701fd2738faf05f2677afaf2b1093c80dee70` |

- **Scope rule (D4):** an article is an event when its text, without Normattiva's editorial "AGGIORNAMENTO" notes, names a fuel AND an excise term, or an average-price display duty. 276 of 1,548 articles from 166 acts, GU 1971-05-12 to 2026-09-17 (1970s 26, 1980s 110, 1990s 51, 2000s 53, 2010s 12, 2020s 24). Excluded: 1,097 without a fuel term, 175 without an excise or display term. 115 in-scope articles also name a non-road use (heating, agriculture, aviation...); they are kept and flagged in `s06_article_screen.csv` (`non_road_terms`), not dropped.
- **event_type:** `excise_rate_change` 218, `excise_rate_reduction` 35, `excise_base_act_provision` 19 (D.Lgs. 504/1995), `conversion_law` 3, `price_display_obligation` 1 (DL 5/2023). Keyword rules, a screening label, not a legal classification.
- **Dates:** `document_date` = `enacted_date` = act date; `gazette_publication_date` = `public_known_date` = GU date (`GAZZETTA_UFFICIALE`), the only date for forecasting joins; `effective_date` = act-level entry into force from P3 with its evidence hash, for 110 events, NULL otherwise. Provision-specific application dates stay in the text.
- **`fuel_excise_rates` (deviation from the S04 design):** product and validity period cannot be read reliably from free text, so the export keeps each rate phrase as printed: `rate_value_as_printed`, `rate_unit_as_printed`, `context_as_printed`, keyed `(source_id, source_snapshot_sha256, event_code, rate_index)`; 380 phrases in 125 events. No unit conversion, no lire/euro conversion.
- Asserts: 049 primary key unique; `CK_policy_events_effective`; GU never before the act; every rate row has its event; every article has a scope decision.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [acquire_policy_timeline.py](acquire_policy_timeline.py) | S03 acquisition and offline verification |
| [profile_policy_timeline.py](profile_policy_timeline.py) | S04 offline profile of articles and search hits |
| [validate_policy_timeline.py](validate_policy_timeline.py) | S05 quality checks |
| [normalize_policy_timeline.py](normalize_policy_timeline.py) | S06 normalized exports |
| `processed/` | S04 profiles, S05 check reports, S06 exports (`policy_events.csv`, `fuel_excise_rates.csv`, `s06_article_screen.csv`) |
| `raw/` | Immutable snapshots and their `SNAPSHOT_MANIFEST_<UTC>.csv` |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** event ID, legal source, jurisdiction, scope, announcement, enactment, effective date.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `EVENTS_AND_NEWS__POLICY_TIMELINE` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.policy_events` (049, unchanged) + `wds.fuel_excise_rates` — **logical**; normalized exports ready (S06), DDL and load at S07 |
| Natural record key | source + `event_code` `IT:<codice_redazionale>:<article>.<sub-article>` + date columns |
| Proposed fields | event ID, legal source, jurisdiction, scope, announcement, enactment, effective date. |
| Source lineage | Preserve `source_id`, `source_snapshot_sha256`, original URL and source publication time |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Maintain separate publication, real-world event and legal effective dates; never treat duplicate syndicated reports as independent events.

## Integration

Verified primary legal event dates, scopes and amendments. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
