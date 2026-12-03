# S02/S03 source assessment - EU level (afir-charging-mandates)

**Status: drafted 2026-12-01 by an AI agent under advance user approval of S02 and S03 for the EU-level scope only.** Italian national implementation is handled separately and is not covered here. This file is a proposal: it does not edit [README.md](README.md), [DISCREPANCIES.md](DISCREPANCIES.md) or `corrections.json`; the sections "Proposed README text" and "Proposed discrepancy entries" are for the owner of those files to merge.

Snapshot: `raw/20261201T224430Z/` (retrieved 2026-12-01 UTC). Manifest: [raw/SNAPSHOT_MANIFEST_EU_20261201T224430Z.csv](raw/SNAPSHOT_MANIFEST_EU_20261201T224430Z.csv) (29 rows: 27 `ok`, 2 `failed: HTTP 404`, which have no file on disk).

## Candidate sources

| Source | Official URL | Use | Authority | Reuse terms seen | Method | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| Publications Office Cellar, CELEX resource | `http://publications.europa.eu/resource/celex/<CELEX>` | Act text (XHTML, English) for acts and for consolidated versions | EU Publications Office. Act text is the OJ text; **consolidated texts are not authentic** ("meant purely as a documentation tool and has no legal effect", stated in the snapshot of 02023R1804-20260108) | [EUR-Lex legal notice](https://eur-lex.europa.eu/content/legal-notice/legal-notice.html) (snapshotted): reuse policy based on Decision 2011/833/EU; "unless otherwise specified, you can re-use the legal documents published in EUR-Lex for commercial or non-commercial purposes"; only documents published in the OJ are authentic | HTTP GET, content negotiation `Accept: application/xhtml+xml`, `Accept-Language: eng`, 1 s pause | Selected |
| Cellar SPARQL endpoint | `http://publications.europa.eu/webapi/rdf/sparql` | Document, entry-into-force, end-of-validity, in-force flag, OJ publication date; amend/repeal and `based_on` relations; consolidation list | Publications Office metadata (provider metadata, not the act) | Same notice | HTTP POST, `Accept: text/csv`; queries stored as `.rq` beside results | Selected, metadata only |
| EUR-Lex ELI landing page | `https://eur-lex.europa.eu/eli/reg/2023/1804/oj/eng` | The URL given in the dataset README; snapshotted for provenance | EUR-Lex | Same notice | HTTP GET, HTML | Snapshotted for provenance (not the parsing source; content not reviewed) |
| EUR-Lex legal notice | `https://eur-lex.europa.eu/content/legal-notice/legal-notice.html` | Reuse terms evidence | EUR-Lex | - | HTTP GET | Snapshotted |
| EUR-Lex search / OJ PDF | not used | - | - | Not assessed | None | Not acquired; a systematic enumeration was not run (see limits) |
| Press, Parliament resolutions, Commission communications | surfaced by the `based_on` query (e.g. 52025DC0260) | Leads only | Not legal acts | - | None | Not acquired, listed as excluded |

No access block was met. Pages answered 200 without challenge pages; no restriction was bypassed.

## Declared act inventory (EU)

Chosen from Cellar relations of the two base acts. `based_on` returned 27 rows; 9 are legal acts (CELEX 3xxxx), 18 are non-legislative documents (CELEX 5xxxx: EP resolutions, communications, staff papers), excluded as not legal obligations.

| CELEX | Act | Role | Snapshot file |
| --- | --- | --- | --- |
| 32014L0094 | Directive 2014/94/EU, 22 Oct 2014 | Predecessor (user decision) | `eu_32014L0094.xhtml` |
| 32018R0674 | Delegated Reg. (EU) 2018/674 | Supplements 2014/94 (L-category recharging, shore-side) | `eu_32018R0674.xhtml` |
| 32018R0732 | Implementing Reg. (EU) 2018/732 | Unit price comparison methodology | `eu_32018R0732.xhtml` |
| 32019R1745 | Delegated Reg. (EU) 2019/1745 | Supplements and amends 2014/94 | `eu_32019R1745.xhtml` |
| 32020R0858 | Implementing Reg. (EU) 2020/858 | Postpones date of application of 2018/732 | `eu_32020R0858.xhtml` |
| 32021R1444 | Delegated Reg. (EU) 2021/1444 | Standards for electric-bus recharging points | `eu_32021R1444.xhtml` |
| 32023R1804 | Regulation (EU) 2023/1804 (AFIR), 13 Sep 2023 | Base act | `eu_32023R1804.xhtml` |
| 32025R0645 | Delegated Reg. (EU) 2025/645 | Supplements AFIR (common API) | `eu_32025R0645.xhtml` |
| 32025R0655 | Implementing Reg. (EU) 2025/655 | Data availability and accessibility | `eu_32025R0655.xhtml` |
| 32025R0656 | Delegated Reg. (EU) 2025/656 | Amends AFIR (wireless, ERS, V2G, hydrogen standards) | `eu_32025R0656.xhtml` |
| 32025R0671 | Delegated Reg. (EU) 2025/671 | Amends AFIR (additional data types) | `eu_32025R0671.xhtml` |
| 02023R1804-20250414, 02023R1804-20260108 | AFIR consolidated | Documentation only, not authentic | `eu_02023R1804-<date>.xhtml` |
| 02014L0094-20200524, 02014L0094-20211112 | Directive consolidated | Documentation only, not authentic | `eu_02014L0094-<date>.xhtml` |

Cellar lists six consolidated versions in total (`eu_sparql_consolidations.csv`, 6 data rows). Two could not be retrieved: `02023R1804-20230922` and `02014L0094-20141117` returned HTTP 404 for the resource URL (blocked/unproven, recorded in the manifest as `failed`). Both coincide in date with the original act's entry into force (22 Sep 2023 is also the OJ publication date), so the base act text is the best available evidence for those dates.

**Completeness is not claimed.** The inventory depends on Cellar relations (`amends`, `repeals`, `based_on`). Not searched: Commission Implementing Decisions, standardisation requests, corrigenda, Commission reports under AFIR Art. 24, delegated acts adopted but not yet in force, and AFIR-related acts that do not cite AFIR as a legal basis. Acts after 2026-12-01 are out of the snapshot.

## Verification against the official text (snapshotted)

| Claim | Evidence in snapshot | Result |
| --- | --- | --- |
| AFIR application date | `eu_32023R1804.xhtml`, Art. 26: "This Regulation shall enter into force on the twentieth day following that of its publication in the Official Journal ... It shall apply from 13 April 2024." | **2024-04-13 confirmed.** |
| AFIR publication and entry into force | OJ L 234/1 of 22.9.2023; signed Strasbourg 13 Sep 2023; 20th day after 22 Sep 2023 is 12 Oct 2023, equal to Cellar `entry_into_force` 2023-10-12 | Entry into force 2023-10-12 (computed from the text, matches provider metadata) |
| AFIR deadlines inside the text | a provision for publicly accessible refuelling points deployed before 13 April 2024 applies "from 14 October 2024" (text; article number not confirmed here) | Other deadlines are for S04 extraction |
| Directive date | `eu_32014L0094.xhtml`: OJ L 307/1 of 28.10.2014; signed Strasbourg 22 Oct 2014; Art. 12 entry into force on the 20th day after publication (computed 2014-11-17, equal to Cellar); Art. 11 transposition by 18 Nov 2016 | Confirmed |
| Directive repeal | AFIR Art. 25(1): "Directive 2014/94/EU and Delegated Regulations (EU) 2019/1745 and (EU) 2021/1444 are repealed with effect from 13 April 2024." Cellar `end_of_validity` 2024-04-12 for all three, one day before | Consistent (Cellar stores last day of validity) |
| Directive deadlines | Art. 4(1) 31 Dec 2020 recharging points; Art. 4(2) 31 Dec 2025 (Commission assessment, not a Member State obligation); Art. 4(4) 18 Nov 2017 technical specs | For S04 |

The README statement "stated as 2024-04-13 in the draft" can be changed to verified, citing the snapshot SHA-256 of `eu_32023R1804.xhtml`.

## Coverage and history start

- **Earliest act in this scope: Directive 2014/94/EU** (signed 2014-10-22, in force 2014-11-17). No EU charging-infrastructure act earlier than that was found in the relations searched; nothing before it is claimed to exist or not exist, and no pre-2014 row is fabricated. 1970-01-01 is a requested minimum only.
- Latest in snapshot: consolidated AFIR of 2026-01-08 (provider metadata) and the four 2025 acts. OJ date for 2025/656 read from text: 18.6.2025.
- Event-driven grain, so no periodic series and no gaps in the sense of missing periods.

## Acquisition summary (S03)

- Script: ad hoc, kept in the session scratchpad, not stored in the repository (the scope allowed only raw files, the manifest and this note). It used Python `urllib`, user agent `research-data-collector`, no credentials. A reproducible acquisition script under the dataset folder remains for the S03 owner of the code.
- Files on disk: 27 (11 act texts, 4 consolidated texts, 2 web pages, 5 `.rq`, 5 SPARQL CSV). SHA-256 of each was recomputed from disk after download: **27 of 27 match the manifest hash and byte size, 0 mismatches.**
- SPARQL CSV data rows: `dates` 53, `oj` 7, `relations` 9, `based_on` 27, `consolidations` 6.
- Raw files were not edited after writing. The snapshot folder is new and separate from `20261201T224350Z/` (other scope).

## Limits and blocked items

1. Two consolidated versions return 404 (above).
2. Consolidated texts are not authentic; use only to read the amended wording, cite the authentic acts for dates.
3. Cellar `oj_publication` is missing for 32025R0645, 32025R0655, 32025R0656, 32025R0671 (4 of 11 acts queried). OJ date must be read from the text; one verified so far: 18.6.2025 for 2025/656.
4. Cellar `entry_into_force` holds more than one value for several acts (it mixes entry into force and application dates), so it cannot be loaded as `effective_date` without reading the act (see proposal D2).
5. Not verified: that the HTML/OJ PDF versions equal the XHTML. Authentic form is the OJ; XHTML is the Publications Office rendering of it.
6. Language: English only. Other language versions not acquired.

## Proposed README text (for the README owner)

> **Source assessment (S02, 2026-12-01), EU level.** Primary source: Publications Office Cellar (CELEX resources, SPARQL metadata). Reuse: Commission Decision 2011/833/EU, see the EUR-Lex legal notice in the snapshot. AFIR application date verified as 13 April 2024 (Art. 26); entry into force 12 October 2023. Directive 2014/94/EU: signed 22 Oct 2014, in force 17 Nov 2014, repealed with effect from 13 April 2024 (AFIR Art. 25). Inventory: 11 acts plus 4 non-authentic consolidated texts. **Completeness of legal coverage is not claimed.** Snapshot `20261201T224430Z`, 27 files, manifest `raw/SNAPSHOT_MANIFEST_EU_20261201T224430Z.csv`.

Proposed status: S03 · Acquired (EU scope only). The dataset status also depends on the Italian scope.

## Proposed discrepancy entries (for DISCREPANCIES.md; unverified until merged)

| Issue ID | Observation | Field | Original | Verified replacement | Evidence | Status |
| --- | --- | --- | --- | --- | --- | --- |
| AFIR-001 | CELEX 32025R0645, 32025R0655, 32025R0656, 32025R0671 | `oj_publication` | Absent from `eu_sparql_oj.csv` | 32025R0656: 2025-06-18 read from OJ header in `eu_32025R0656.xhtml`; the other three not yet read | Snapshot files | Open, no correction applied |
| AFIR-002 | 32023R1804 and others | Cellar `entry_into_force` | Two values (2023-10-12 and 2024-04-13) | Entry into force 2023-10-12; application 2024-04-13 (Art. 26). Not a data correction; a modelling note | `eu_32023R1804.xhtml` | Open for S04 |
| AFIR-003 | 02023R1804-20230922, 02014L0094-20141117 | Retrieval | Listed by Cellar | HTTP 404 on the resource URL | Manifest rows with `status` failed | Open, retry later as a new snapshot |
| AFIR-004 | AFIR README draft | Application date | "stated as 2024-04-13 in the draft" | Verified 2024-04-13 | Art. 26 in snapshot | Resolved (documentation only) |

No correction to `corrections.json` is proposed: none of these needs a value override.

## Proposed S04 mapping notes

- Entities: `act` (CELEX, type, title, OJ reference, signature date), `act_version` (consolidated texts, non-authentic flag), `act_relation` (amends, repeals, based_on, with source act and target act), `obligation` (act, article/annex provision, obligation type, road or urban scope, target value with original unit, deadline, quoted text, territory `EU`).
- `wds.policy_events` maps the act-level event with `announced_date` (null unless a proposal is acquired; no proposal COM text was acquired), `enacted_date` = signature date (2023-09-13; 2014-10-22), `effective_date` = entry into force (from the act's entry-into-force article plus OJ date), plus application date and repeal/end-of-validity as separate columns or a companion table. Application date is not the same as entry into force: AFIR enters into force 2023-10-12 and applies 2024-04-13. The known gap (target value, unit, scope) points to a companion obligations table, following the pattern of `wds.vehicle_regulation_obligations` in environmental-regulations; confirm in `database/ER.md` before proposing DDL.
- Natural keys: policy event `(source_id, celex, event_type, event_date)`; obligation `(source_id, celex, provision, territory, scope, deadline)`. Every row carries `source_id` and `source_snapshot_sha256` of the XHTML file that contains the quoted text. Metadata-derived dates carry the SPARQL CSV hash instead.
- Obligation extraction targets: the numeric and dated obligations in AFIR (charging power, distances, deadlines, payment and data provisions) and Directive 2014/94 (for example Art. 4(1) 31 Dec 2020, Art. 11(1) transposition 18 Nov 2016, both seen in the text). Article numbers and values for AFIR were not extracted in this step; S04 must read and quote them from the snapshot.
- Original units kept (kW, km, number of points); derived units named separately.
- Relations table lets forecasts at date t use only acts published on or before t (RQ4): use OJ publication date as publication time and retrieval time `2026-12-01` as separate columns.
- Directive 2014/94 obligations use "appropriate number" wording with no numeric target; they must be stored as qualitative obligations with the original text, target value null.
- Source catalog and ER: source_id `POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES` already exists; no database file was changed in this step.

## Coverage follow-up (S02, 2026-12-03)

**Status: drafted by an AI agent on 2026-12-03 after a step approval relayed by the coordinating agent; not reviewed by the dataset owner.** Assessment only: nothing was written to `raw/`; probe results were kept outside the repository.

| Route (URL, retrieval UTC) | What was seen | Decision |
| --- | --- | --- |
| Cellar SPARQL `http://publications.europa.eu/webapi/rdf/sparql`, works related to `32023R1804` by `amends`, `based_on`, `corrects`, `implements`, `repeals` or `cites` (2026-12-03T10:45:31Z) | 83 rows. Amending or based-on acts: only 32025R0645, 32025R0655, 32025R0656, 32025R0671 (all already acquired). **New: corrigendum `32023R1804R(01)` (2023-11-29), not in the inventory.** Citing legal acts not in the inventory: 32023R1805, 32023L2413, 32023R2405, 32023L2661, 32024L1275, 32024R1610, 32024R1679, 32024R1866, 32024R2754, 32025R1914, 32025L2482; plus C-series notices, staff working documents (5xxxx) and one Advocate General opinion | **Selected as the systematic enumeration route.** S03 acquires the corrigendum and the citing acts; S04 decides, per act, whether it sets a charging obligation (most cite AFIR only for definitions) and records exclusions with a reason |
| Same endpoint, consolidated versions `02023R1804*`, `02014L0094*` (2026-12-03T10:45:37Z) | Same six versions as on 2026-12-01; none newer than 02023R1804-20260108 | No new consolidated text to acquire |
| `http://publications.europa.eu/resource/celex/02023R1804-20230922` and `.../02014L0094-20141117` (2026-12-03) | HTTP 404 again | AFIR-003 stays open |
| EUR-Lex web service page `https://eur-lex.europa.eu/content/help/data-reuse/webservice.html` (2026-12-03T10:47:12Z) | HTTP 202 with an empty body for the automated client | Not assessed; no other client tried. The EUR-Lex expert search is not needed while Cellar SPARQL answers |

Limits: SPARQL relations depend on Publications Office metadata. Acts that touch charging infrastructure without citing AFIR (for example Commission implementing decisions or standardisation requests) are found only if they cite it. Completeness is still **not claimed**. The earliest EU act remains Directive 2014/94/EU; no earlier act surfaced.
