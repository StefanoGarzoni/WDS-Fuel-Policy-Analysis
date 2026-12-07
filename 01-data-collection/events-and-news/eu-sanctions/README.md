# EU energy-sanctions and policy communications

[Project](../../../README.md) · [Phase 01](../../README.md) · [Events, News & Geopolitical Shocks](../README.md) · **eu-sanctions**

**Post-S09 reviewed (2026-12-05):** version `eu-sanctions-S09-v1+post-s09-r1` adds 7 by-reference crude-oil provision rows (EUS-005) in `wds.sanction_energy_provisions_by_reference` (migration 076) and the EUS-G6 refined-product join (1,228 rows), verified in SQL (P06); `eu-sanctions-S09-v1` unchanged. [Post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md).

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
| Scope decisions 2026-12-04 (owner) | (1) **Corrigenda of amending acts are in scope**, not only corrigenda of the base acts: they are enumerated from Cellar `corrected_by` relations of every act in the dataset and acquired like the base-act corrigenda; where no English version exists only the language metadata is stored (EUS-001 logic). (2) **Acts related to the base acts without an `amends` link are in scope** (for example acts setting a date of application, acts that extend the application of a base act, implementing acts based on a base act); they are searched through other Cellar relations and English-title searches at S03 (EUS-006). |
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
- **Completeness is not claimed.** Enumeration depends on Publications Office relations; acts that change energy measures without a recorded `amends` link would be missed. The list is cross-checked against the consolidated-version list of each base act at S05 (check C9, 2026-12-04; deferred from S03 and S04).
- **Duplicate counting:** no act of these regimes is loaded by a Category 2 source (repository search on 2026-12-03); `policy-timeline` holds Italian acts only (decision D5).

## Acquisition (S03, 2026-12-03)

Script: [acquire_eu_sanctions.py](acquire_eu_sanctions.py) (`acquire`, `retry`, `languages`, `describe`, `day`, `meta`, `texts`, `scope`, `verify`). Method as in S02; no access restriction was bypassed.

| Snapshot | Manifest | Rows | Stored | Not stored |
| --- | --- | ---: | ---: | --- |
| `raw/20261203T221412Z/` | [SNAPSHOT_MANIFEST_20261203T221412Z.csv](raw/SNAPSHOT_MANIFEST_20261203T221412Z.csv) | 303 | 266: 7 base-act texts, 230 related-act texts (amending, repealing, repealed), 14 SPARQL queries and 14 CSV results (relations and consolidated versions per base act), 1 legal-notice response | 37 corrigenda, HTTP 404 (CELEX parentheses not URL-encoded) |
| `raw/20261203T222226Z/` | [SNAPSHOT_MANIFEST_20261203T222226Z.csv](raw/SNAPSHOT_MANIFEST_20261203T222226Z.csv) | 37 | 6 corrigenda (encoded URL) | 31 corrigenda, HTTP 404 in English ([EUS-001](DISCREPANCIES.md)) |
| `raw/20261204T100843Z/` | [SNAPSHOT_MANIFEST_20261204T100843Z.csv](raw/SNAPSHOT_MANIFEST_20261204T100843Z.csv) | 62 | 31 SPARQL queries and 31 CSV results: language versions of each of the 31 corrigenda above (`acquire_eu_sanctions.py languages`, metadata only, for EUS-001 at S05) | none |
| `raw/20261204T101728Z/` | [SNAPSHOT_MANIFEST_20261204T101728Z.csv](raw/SNAPSHOT_MANIFEST_20261204T101728Z.csv) | 16 | 8 SPARQL queries and 8 CSV results: every metadata link of the 7 consolidated versions of EUS-006 and of one explained version as control (`describe`) | none |
| `raw/20261204T101831Z/` | [SNAPSHOT_MANIFEST_20261204T101831Z.csv](raw/SNAPSHOT_MANIFEST_20261204T101831Z.csv) | 2 | 1 SPARQL query and 1 CSV result: every work dated 2016-01-16 with its English title (`day`); finds Council Decision (CFSP) 2016/37, not in the dataset ([EUS-006](DISCREPANCIES.md)) | none |
| `raw/20261204T102107Z/` | [SNAPSHOT_MANIFEST_20261204T102107Z.csv](raw/SNAPSHOT_MANIFEST_20261204T102107Z.csv) | 6 | English-title searches "restrictive measures against Iran" and "concerning the date of application" (`meta title`) | 1 query: HTTP 400, an apostrophe in the phrase "Russia's actions …" broke the query string (own error, not an access limit); rerun in the next snapshot without the apostrophe |
| `raw/20261204T102130Z/` | [SNAPSHOT_MANIFEST_20261204T102130Z.csv](raw/SNAPSHOT_MANIFEST_20261204T102130Z.csv) | 2 | English-title search "actions destabilising the situation in Ukraine" | none |
| `raw/20261204T102154Z/` | [SNAPSHOT_MANIFEST_20261204T102154Z.csv](raw/SNAPSHOT_MANIFEST_20261204T102154Z.csv) | 14 | Every Cellar link in and out of the 7 base acts (`meta describe`): relation types other than `amends` (`based_on`, `extends_application`, `extends_validity_of`, `cites`, …) | none |
| `raw/20261204T102224Z/` | [SNAPSHOT_MANIFEST_20261204T102224Z.csv](raw/SNAPSHOT_MANIFEST_20261204T102224Z.csv) | 158 | Date and English title of the 79 linked works not yet stored (`meta work`) | none |
| `raw/20261204T102428Z/` | [SNAPSHOT_MANIFEST_20261204T102428Z.csv](raw/SNAPSHOT_MANIFEST_20261204T102428Z.csv) | 512 | Relations (`amended_by`, `repealed_by`, `repeals`, `corrected_by`) of each of the 256 acts (237 stored before plus the 19 below): enumeration of the corrigenda of amending acts | none |
| `raw/20261204T102941Z/` | [SNAPSHOT_MANIFEST_20261204T102941Z.csv](raw/SNAPSHOT_MANIFEST_20261204T102941Z.csv) | 668 | Texts of **19 related acts** (6 Iran, 13 Russia) and of **46 corrigenda** of acts in the dataset; language metadata (query and result) for the 201 corrigenda with no English text | 201 corrigenda: HTTP 404 in English, no English version in Cellar (EUS-001 logic) |

- `python -I acquire_eu_sanctions.py verify` (2026-12-03, rerun 2026-12-04 with the third snapshot): **VERIFY PASS**, every stored file matches its manifest SHA-256 and byte size, no unlisted files, all regenerated queries (54 up to EUS-006, 601 after the S03 rework, 11 manifests) are byte-identical to the stored `.rq` files.
- 272 files in the first two snapshots, about 64 MB; largest file 5.6 MB. All 243 act texts are `application/xhtml+xml`. The third snapshot adds 62 small metadata files.
- **Reuse-terms evidence:** the EUR-Lex legal notice response in this snapshot is a bot-challenge page, not the notice ([EUS-002](DISCREPANCIES.md)); the reuse terms rely on the Category 2 snapshot `policies-and-incentives/afir-charging-mandates/raw/20261201T224430Z/eurlex_legal_notice.html` (SHA-256 `de23f6cdd6ded4bbc607aad0d37ed85003c0c712a9d7a1f5a6263cb588c4ba54`, retrieved 2026-12-01T22:44:55Z).
- Retrieval times are per file in the manifests (`retrieved_at_utc`). Act texts are the Publications Office XHTML rendering of the OJ act; the printed OJ is authentic.
- Not done at S03: energy-relevance screening and date extraction (S04); consolidated-version cross-check (done at S05, C9).
- **S03 rework (2026-12-04, scope decisions in S01):** decision per related act or corrigendum found by the search: [processed/s03_related_acts_review.csv](processed/s03_related_acts_review.csv) (`python -I acquire_eu_sanctions.py scope`, offline; 375 rows): 19 acts acquired (related to a base act without an `amends` link: 6 found by title, among them Council Decision (CFSP) 2016/37 and 4 "amending" acts with no `amends` link; 12 that `extends_application` of a base act; 1 `based_on` 833/2014), 46 corrigenda acquired, 232 corrigenda with metadata only (no English version: 201 new plus the 31 of EUS-001), 78 excluded with a reason (33 cited only, 26 other sanctions regimes, 13 relations of the horizontal Croatia accession act 32013R0517, 6 notices or declarations). The title search also returned consolidated texts, preparatory documents and case law (sectors 0, 5, 6), not legal acts, not listed.
- Limits of the search: an act whose English title has neither phrase and that has no Cellar link to a base act is still missed. Regulation (EU) 2026/261 (phasing out Russian natural gas imports) is cited by 833/2014 but is not a restrictive-measures act (excluded; possibly relevant to another dataset).
- **S04-S06 outputs in `processed/` predate the rework** (243 texts); they are rebuilt at the next S04 step with 243 + 19 + 46 = 308 texts.

## Profile and schema design (S04, 2026-12-03; rebuilt 2026-12-04)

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

**S04 rebuild after the S03 rework (2026-12-04).** The profiler reads all 11 `raw/SNAPSHOT_MANIFEST_*.csv`: rows of kind `eu_text_base`, `eu_text_related`, `eu_text_corrigendum` with status `ok` (texts), the `eu_metadata` results of `sparql_relations_*` for the base acts (relation regimes) and of `sparql_languages_*` (corrigenda without English text), and the `query` rows to name those results. Outputs: [processed/s04_act_profile.csv](processed/s04_act_profile.csv), 308 rows, SHA-256 `6d4c8eec57d68a2f8f94d82d703a46694f9ebfe0fc276914e6930329c3633d0c` (first S04: 243 rows, `5ca1149365b3d6f4a66952039423133842e498a0af4b4aba3aad62f9dbc150a7`); [processed/s04_metadata_only_corrigenda.csv](processed/s04_metadata_only_corrigenda.csv), 232 rows, SHA-256 `43fc0a4f272dd3b90845529ab8a9acb92ee1f3159f0465a731530618115e91c1` (CELEX, regime, corrected act, languages, language-result file and SHA-256, HTTP status of the English request; no text row is created for them).

| Texts | Russia | Iran | Total |
| --- | ---: | ---: | ---: |
| Base acts | 2 | 5 | 7 |
| Related acts (amending, repealing, related without `amends` link) | 116 | 133 | 249 |
| Corrigenda with English text | 29 | 23 | 52 |
| **All texts** | **147** | **161** | **308** |
| Corrigenda, metadata only (not in the profile) | 171 | 61 | 232 |

- Filled: OJ date and OJ reference 308/308; act label 306/308 (two corrigenda without a label line); adoption date 256/308 (every non-corrigendum act, equal to the signature date in 256 of 256); entry-into-force clause 258/308; energy terms 174/308. OJ date before adoption: 0. OJ dates: Russia 2014-07-31 to 2026-11-26, Iran 2007-02-28 to 2026-07-31.
- The 243 earlier rows are unchanged field by field; the only new column is `relation_regimes`.
- **Regime of the new acts:** the regime of the act they were acquired from, followed up to a base act (`linked_from`): 6 Iran (2007/441 and 2009/680 via 423/2007; 2013/685, 2016/37, 2020/1699, 2023/2126 via 2010/413/CFSP), 13 Russia (the 12 `extends_application` acts and 2024/1673); corrigenda take the regime of the act they correct.
- `relation_regimes`: regimes of the base acts whose stored relation list names the act. Three acts are named by both regimes, 32019R1163, 32022R0595, 32024R2465, but carry `regime = RU` ([EUS-008](DISCREPANCIES.md), noted, not resolved at S04). The 19 new acts have an empty `relation_regimes` because no base act lists them (that is why they were missed).
- Caveat for S05/S06: two corrigenda have a spurious entry-into-force or signature match (32009R0680R(01): text of the OJ header; 32026R0759R(01): it quotes the corrected Article 2); corrigenda get no effective date downstream.
- **Later-stage files are not rebuilt:** `s05_act_checks.csv`, `s05_consolidation_crosscheck.csv`, `policy_events.csv`, `sanction_energy_provisions.csv`, `s06_*.csv` still reflect the 243-text profile until S05 and S06 are rerun. The profiler writes only the two S04 files. (S05 rerun 2026-12-04; S06 rerun 2026-12-04, see "S06 on the 308 texts".)
- Mapping: unchanged below; the 19 new acts map to `wds.policy_events` as `<regime>:<CELEX>` like the others; metadata-only corrigenda produce no event row.

**Mapping to `wds.policy_events` (migration 049, unchanged; one row per act)**

| 049 column | Value | Source |
| --- | --- | --- |
| `source_id` | `EVENTS_AND_NEWS__EU_SANCTIONS` | registry |
| `source_snapshot_sha256` | SHA-256 of the act's XHTML | manifest |
| `event_code` | `<regime>:<CELEX>`, e.g. `RU:32014R0833`, `IR:32012R0267` (regime = target country; jurisdiction is the EU) | profile |
| `event_type` | `regulation`, `implementing_regulation`, `cfsp_decision`, `common_position`, `corrigendum` from the act label | text |
| `event_title`, `event_url` | Act label and title line; Cellar URL of the act | text, manifest |
| `document_date`, `enacted_date` | Adoption (= signature) date | text |
| `gazette_publication_date`, `public_known_date` | OJ date; `public_date_basis = 'OFFICIAL_JOURNAL'` (value used by the S06 export; Category 2 sources use both `OFFICIAL_JOURNAL` and `oj_publication`) | text |
| `effective_date`, `effective_evidence_sha256` | Entry into force derived from the clause (publication day, +1 day, +20 days, adoption date, or explicit date); NULL when conditional; evidence = act SHA-256 | text |
| `announced_date`, `site_publication_date`, `mimit_list_date`, `program_code` | NULL | not applicable |

Retrieval time is `wds.source_snapshots.retrieved_at` (manifest `retrieved_at_utc`); event, publication, effective and retrieval times stay separate as S01 requires. Natural key `(source_id, CELEX)` is carried by `event_code`; 049's primary key `(source_id, source_snapshot_sha256, event_code)` keeps one row per act and snapshot, so the S01 open item needs **no DDL change**.

**Companion entity (logical, DDL at S07): `wds.sanction_energy_provisions`**, one row per dated provision touching energy trade: `source_id`, `source_snapshot_sha256`, `event_code` (FK to the act event), `provision_ref` (article/paragraph as printed), `measure_type` (import ban, export ban, price cap, services, investment, transport/insurance), `product_text` and `cn_codes` as printed, `application_date`, `transition_end_date`, `quoted_text`. Key `(source_id, source_snapshot_sha256, event_code, provision_ref)`. Rows are extracted at S06 only from the quoted text; S05 screens acts, S06 decides relevance per provision, with exclusions listed. **Status 2026-12-04:** both date columns are in the S06 export since the second S06 step, each with the verbatim phrase it was read from (`application_date_phrase`, `transition_end_date_phrase`); `product_text` is exported as `product_terms` and `dated_phrases` is kept (see S06 below).

## Quality and verification (S05, 2026-12-04)

Checks: [validate_eu_sanctions.py](validate_eu_sanctions.py) (offline; exit code 1 on a hard failure) → [processed/s05_act_checks.csv](processed/s05_act_checks.csv), one row per act with derived effective date, publication lag and energy screen, and [processed/s05_consolidation_crosscheck.csv](processed/s05_consolidation_crosscheck.csv) (C9). First run 2026-12-04: **HARD CHECKS: PASS**; C8 hardened and C9 added the same day (results below). Nothing was corrected.

| Check | Result |
| --- | --- |
| C1 duplicates | 0 duplicate CELEX among 243 texts |
| C2 coverage vs Cellar relation lists | 272 legal acts listed; 241 stored; 31 not retrievable (EUS-001); 0 unaccounted |
| C3 adoption date, text vs Cellar `work_date_document` (independent provider metadata) | 235 compared, 1 mismatch: 32022D1313 text "Done at Brussels, 25 July 2022", Cellar 2022-07-26 ([EUS-003](DISCREPANCIES.md)); the text date is used |
| C4 OJ publication lag after adoption | median 1 day, max 28 days (32013R0517); none above 60 days |
| C5 effective date from the clause | 147 day after publication, 73 day of publication, 14 date of adoption, 2 explicit date; 1 conditional without date (32013R0517, [EUS-004](DISCREPANCIES.md)); no effective date before adoption |
| C6 energy screen (act level, text terms incl. whole words oil/gas/energy) | 161 candidates (58 Russia, 103 Iran), 76 excluded with reason `excluded_no_energy_term`; all 7 base acts are candidates. Provision-level relevance is decided at S06 from the quoted provision |
| C7 gaps between OJ dates | Russia max 207 days (2020-12-18 to 2021-07-13), Iran max 388 days (2019-05-28 to 2020-06-19): periods without amending acts, not missing data |
| C8 Category 2 overlap | 0 shared CELEX with any Category 2 events file (rerun 2026-12-04: 12 events files, 70 CELEX read). Since 2026-12-04 the check fails hard when no Category 2 events file is found, so a missing folder cannot pass as "no overlap" (negative check: run on a copy without the Category 2 folder → hard failure) |
| C9 completeness vs consolidated versions (added 2026-12-04) | [processed/s05_consolidation_crosscheck.csv](processed/s05_consolidation_crosscheck.csv), one row per consolidated version (200 in the 7 stored lists). The version date (suffix of the consolidated CELEX, equal to Cellar `work_date_document` in 200 of 200) is matched to a stored act of the same regime: 186 equal an act's derived effective date, 7 equal a date in a dated phrase ("from/until/… d Month yyyy") of a stored act text, **7 unexplained** ([EUS-006](DISCREPANCIES.md)). No act is added or corrected. Follow-up 2026-12-04 (Cellar metadata): all 7 are explained, and one in-scope legal act is missing, **Council Decision (CFSP) 2016/37 (32016D0037)**, which sets the date of application of Decision (CFSP) 2015/1863 and has no `amends` link; the act list is therefore incomplete and the dataset goes back to S03 for it ([EUS-006](DISCREPANCIES.md), [EUS-008](DISCREPANCIES.md)) |
| EUS-001 language check (added 2026-12-04) | Snapshot `raw/20261204T100843Z/`: none of the 31 corrigenda not stored has an English language version in Cellar; each exists in 1 to 6 other languages ([EUS-001](DISCREPANCIES.md)) |

Run 2026-12-04 (`python -I validate_eu_sanctions.py`, exit code 0): **HARD CHECKS: PASS**; `s05_act_checks.csv` unchanged (SHA-256 `c5107e829ece5220475c7c403d838f4eac48039b434383701ca9b14de7e3d30c`); `s05_consolidation_crosscheck.csv` 200 rows, SHA-256 `2d59a1b9091ffdfb91420ee1c65ed552ce6c8ffa637a9838c288431556c5c2c2`. A replay of `profile` → `validate` → `normalize` gives the same S06 outputs byte for byte.

**S05 rerun on the 308 texts (2026-12-04, after the S03 rework and the S04 rebuild).** `python -I validate_eu_sanctions.py`, exit code 0, **HARD CHECKS: PASS**. Outputs: `s05_act_checks.csv` 308 rows, SHA-256 `d89725afbcdceca00e6cf115c4bb6a96974d920edff0121dbc1521da585947c7` (new column `relation_regimes`); `s05_consolidation_crosscheck.csv` 200 rows, SHA-256 `8dc9686b930c7802bb8bb4c35a7a8353e9300d2fc799b010339f21a7bedd149b`. No correction applied.

| Check | Result on 308 texts |
| --- | --- |
| C1 duplicates | 0 |
| C2 coverage vs every stored Cellar relation list | 532 legal acts or corrigenda listed: 287 stored, 232 without English text (EUS-001), 13 excluded at S03 (relations of 32013R0517); 0 unaccounted. The check now reads `processed/s03_related_acts_review.csv` |
| C3 adoption date vs Cellar date | 256 compared (dates of the 19 new acts come from the stored `work` and title-search results), 1 mismatch: 32022D1313 (EUS-003) |
| C4 publication lag | median 1 day, max 28 (32013R0517), none above 60 |
| C5 effective date | 162 day following, 76 day of publication, 14 adoption, 3 explicit date, 1 conditional (32013R0517, EUS-004). One effective date before adoption: 32009R0680 "shall enter into force on 1 July 2009", adopted 27 July 2009, read in the text ([EUS-009](DISCREPANCIES.md)); allowed by exact key in the script, not corrected |
| C6 energy screen | 163 candidates (58 Russia, 105 Iran), 93 excluded with reason; of the 19 new acts 2 are candidates (32007R0441, 32013D0685) |
| C7 gaps | Russia max 207 days, Iran max 388 days; periods without acts |
| C8 Category 2 overlap | 0 of the 308 CELEX (12 events files, 70 CELEX) |
| C9 consolidated versions | 200 of 200 explained: 192 effective date, 6 dated phrase, 2 day after an "until" date (02012R0267-20161023, 02010D0413-20161023: 2016/603 and 2016/609 "shall apply until 22 October 2016"). Acts now count for their principal regime and for every regime in `relation_regimes`. The 7 versions of EUS-006 are explained by 32016D0037, 32019R1163, 32022R0595, 32024R2465 and the "until" rule; EUS-006 is closed |
| C10 corrigendum identity (new) | 52 corrigenda: 1 corrects another act than Cellar says (32023R2465R(02), [EUS-010](DISCREPANCIES.md)); 4 labels without the act number, read in the text and benign (32010D0413R(01) title without number, 32014R0833R(06) and 32022R0328R(04) label line starts with "to Council Regulation …", 32024D3187R(01) number garbled in the source XHTML) |

**Spot check (2026-12-04):** 15 texts drawn at random (seed 5) from the 65 new ones (3 acts, 12 corrigenda), 36 fields read against the text: OJ reference and OJ date for all 15, adoption date, entry-into-force clause and derived effective date for the 3 acts (for example 32023D0190 L 26/43, 30.1.2023, "of 27 January 2023", "on the day following that of its publication" → 2023-01-31; 32025R0395R(01) L 2025/90213, 5.3.2025). All match.

**Owner decision EUS-008 (2026-12-04), option a:** one event per act; the key keeps the principal regime (`event_code` `<regime>:<CELEX>`, the regime of the base act the act was acquired from); every regime whose base-act relation list names the act is in `relation_regimes` (`IR;RU` for 32019R1163, 32022R0595, 32024R2465). No duplicate event per regime. `relation_regimes` is in `s04_act_profile.csv` and `s05_act_checks.csv`; it reaches the S06 exports at S06. 049 has no such column, so its place in SQL (companion table or migration 070) is decided at S06/S07.

Leakage rule for S08: `public_known_date` is the OJ date; CFSP decisions that take effect on adoption (14) apply before publication, so forecasting joins must use the OJ date, never `effective_date`.

## Normalization (S06, 2026-12-04)

Script: [normalize_eu_sanctions.py](normalize_eu_sanctions.py) (offline; chain `profile` → `validate` → `normalize`, outputs byte-identical on a second run). **No correction applied**: no discrepancy needed a value override, so there is no `corrections.json`.

| Output | Rows | SHA-256 | Content |
| --- | ---: | --- | --- |
| [processed/policy_events.csv](processed/policy_events.csv) | 243 | `bb1f2bdb6c230fb7fa2b7608d017af059054b08669cc32b3412f9cad2f3efb5b` | 049 columns, one row per act: 117 CFSP decisions, 61 regulations, 48 implementing regulations, 4 implementing decisions, 4 common positions, 3 Commission regulations, 6 corrigenda; 236 with effective date (evidence = act SHA-256); title in the original wording |
| [processed/sanction_energy_provisions.csv](processed/sanction_energy_provisions.csv) | 464 | `41f9ef88c782f20814992ae04d869a2eac54397c2c586b484bb43117c90a8f40` (first S06 export: `80ad9beec3651a4419bf057fd7d0c3054b307ecb7b6e86d9ea1663b025be3cd1`) | One row per ELI unit with an energy term (article, annex, or numbered amendment point `art_N.pnt_K`), from 144 of 161 candidate acts; Russia 324, Iran 140; full quoted text; CN codes as printed (93 rows); dated phrases verbatim (162 rows); measure type by keyword (import 249, transport 172, services 158, export 127, investment 89, price cap 20, other 90; a row can have several); `application_date` 23 rows, `transition_end_date` 45 rows (2 rows have both), each with its source phrase |
| [processed/s06_date_extraction_log.csv](processed/s06_date_extraction_log.csv) | 928 | `a34683bcbe04c0b71b5f957479a280e957fa65b3cb1ed98b282bfa86d58f5674` | One row per provision and date column: status `extracted`, `null_no_phrase` or `null_multiple_dates`, with every candidate phrase found |
| [processed/s06_review_acts.csv](processed/s06_review_acts.csv) | 17 | `e9ecc77b7159edc33dd3c37786e9eff0d577374a5ea8be168f2ee5b1369213db` | Candidate acts with no energy term inside an article or annex ([EUS-005](DISCREPANCIES.md)) |

Integrity assertions in the script (all pass): 049 primary key unique; effective date only with evidence (`CK_policy_events_effective`); OJ date and title on every event; every provision references an event; provision key `(sha, event_code, provision_ref)` unique (a repeated ELI annex id in 5 acts gets `#2`); every provision quotes its text. Added in the second S06 step: a date column is set only together with its phrase; the phrase occurs verbatim in `quoted_text` and ends with the printed date, which equals the column value; one log row per provision and date column, and the log agrees with the export; the date columns are not in `policy_events`.

First S06 step: `application_date` and `transition_end_date` were not derived; provisions kept `dated_phrases` verbatim (e.g. "from 5 December 2022").

**Owner decision (2026-12-04):** `application_date` and `transition_end_date` are extracted into columns of `sanction_energy_provisions`, as S01 requires (Variables, Time fields).

**Structured dates (second S06 step, 2026-12-04).** Only the provision's own stored text is read; no date is imputed. Phrase rules (`DATE_RULES` in the script):

| Column | Phrase read | Extracted | NULL, no phrase | NULL, several different dates |
| --- | --- | ---: | ---: | ---: |
| `application_date` | "apply/applies (only) from / as from / as of", "with effect from", "prohibited as of", "starting as of" + date | 23 | 439 | 2 |
| `transition_end_date` | "execution / performance / termination / wind-down … until/by" + date (within the sentence), "shall/do/does not apply until" + date | 45 | 397 | 22 |

- A provision with two or more different dates for one column gets NULL; the candidates are in the log (reason `null_multiple_dates`), never a choice between them.
- The date governs the clause quoted in the phrase, which may be one part of the provision (for example a Member State derogation or one annex amendment), not necessarily the whole provision. Read the phrase before using the date.
- 96 provisions have dated phrases but neither column: their dates are reference dates (for example "contracts concluded before …") or forms outside the rules; they stay in `dated_phrases` only.
- These dates are legal application dates, kept apart from `document_date`, OJ publication (`public_known_date`), `effective_date` and retrieval time; forecasting joins still use only the OJ date.
- Audit: 14 extracted dates drawn at random (seed 20261204) were read in context; all 14 match the printed date and mean an application start or a wind-down/derogation end.

The table and counts above describe the 243-text exports and are kept as history; the current exports are below.

### S06 on the 308 texts (2026-12-04)

Run `python -I profile_eu_sanctions.py` → `validate_eu_sanctions.py` (HARD CHECKS: PASS; S04/S05 files unchanged, SHA-256 `6d4c8eec…633d0c` and `d89725af…5947c7`) → `normalize_eu_sanctions.py` (**ALL ASSERTIONS PASS**). A second full replay gives every `processed/` file byte for byte (diff of SHA-256 lists empty); `acquire_eu_sanctions.py verify` passes. No network, no database.

**Owner decision (2026-12-04), SQL placement of `relation_regimes` (EUS-008), option a:** a linked table `wds.sanction_act_regimes` (one row per event and regime), created in migration **070** at S07 together with `wds.sanction_energy_provisions`; migration 049 and `wds.policy_events` stay unchanged.

**Correction applied:** [corrections.json](corrections.json) excludes the exact key `32023R2465R(02)` + snapshot SHA-256 `774663b9…782a2368` ([EUS-010](DISCREPANCIES.md): the corrigendum's own text corrects Delegated Regulation 2023/2465 on egg marketing standards, not 32024R2465). The script asserts that the key exists as stored before dropping it. This replaces the statement above that no correction was applied.

| Output | Rows | SHA-256 | Content |
| --- | ---: | --- | --- |
| [processed/policy_events.csv](processed/policy_events.csv) | 307 | `14f7b919145c7b59d2e6ff8220ce9ffae3e0a9ccd58a5e6abc8b391e16e1a9c4` | 049 columns, one row per text (308 − 1 excluded): 127 CFSP decisions, 62 regulations, 55 implementing regulations, 4 implementing decisions, 4 common positions, 4 Commission regulations, 51 corrigenda; 255 with effective date |
| [processed/sanction_act_regimes.csv](processed/sanction_act_regimes.csv) | 310 | `e262bef06c2d67d503bba06f973657193363681d37f4dcb3c8a7932938bc9d40` | Shape of `wds.sanction_act_regimes`: `source_id`, `source_snapshot_sha256`, `event_code`, `regime`, `is_principal`, `basis` (`principal` or `base_act_relation_list`); 307 principal rows + 3 `IR` rows for RU:32019R1163, RU:32022R0595, RU:32024R2465. Asserted: one principal regime per event, (event, regime) unique |
| [processed/sanction_energy_provisions.csv](processed/sanction_energy_provisions.csv) | 466 | `864c650b8235a6d8f3d4d57e173b5835bdf5b98993e2122415c5c37148dc6cd8` | From 146 of 163 candidate acts; Russia 324, Iran 142; CN codes 93 rows; dated phrases 162 rows; measure type import 249, transport 173, services 158, export 127, investment 89, price cap 20, other 91; `application_date` 31 rows, `transition_end_date` 62 rows (10 rows both, 83 rows at least one) |
| [processed/s06_date_extraction_log.csv](processed/s06_date_extraction_log.csv) | 932 | `db3ef720e164b36d23464a4cc5408e95f667f6328395711173d591dcf4ead455` | One row per provision and date column |
| [processed/s06_date_review.csv](processed/s06_date_review.csv) | 404 | `5661963bfc3c44ff1919b916fa3ffc591d6cdeb0c8ede81bc42adcdce292c97a` | Every dated phrase of the 79 provisions that have dated phrases but no structured date: `event_code`, `provision_ref`, `dated_phrase`, `classification`, `reason`, `context` (text around the phrase) |
| [processed/s06_review_acts.csv](processed/s06_review_acts.csv) | 17 | `e9ecc77b7159edc33dd3c37786e9eff0d577374a5ea8be168f2ee5b1369213db` | Unchanged ([EUS-005](DISCREPANCIES.md)) |

**Date review.** The 96 provisions with unclassified dated phrases from the 243-text run were recounted on the 308 texts (96 again before the review). Every phrase was read in context, grouped by its leading words. Rules were added only for phrasings that recur and are unambiguous; no value is set by hand:

| Column | Rule added | Example (printed) |
| --- | --- | --- |
| `application_date` | "prohibited(,) as of / as from" + date | "It shall be prohibited, as of 24 July 2023, to provide access to ports" |
| `application_date` | "As from" + date + ", it shall be prohibited" | "As from 5 February 2023, it shall be prohibited to transfer" |
| `application_date` | "shall apply … as of" + date (same sentence) | "shall apply in respect of entry number 1 … as of 25 January 2027" |
| `transition_end_date` | "shall not apply … until" + date (same sentence) | "shall not apply to goods already in the Union on 25 February 2025 until 26 May 2025" |
| `transition_end_date` | "may authorise … until" + date (end of a derogation window) | "may authorise the continuation of the provision of services listed therein until 31 March 2024" |

The rule "starting as of" + date (from the second S06 step) was **removed**: the spot check showed that all 4 of its hits start a 22-week price-cap calculation period (32025R1494, 32025D1495, 32026R1848, 32026D1849), not an application date. They are now `reference_date` in the review file.

Result: 79 provisions still have dated phrases but no structured date. Their 404 phrases are classified as follows:

| Class | Phrases | Meaning |
| --- | ---: | --- |
| `reference_date` | 244 | Delimits which contracts, goods, instruments or periods are concerned (e.g. "contracts concluded before 26 February 2022"), the place and date of signature of an agreement, a date of birth, residence, ownership or location, the start of a calculation period, or a report deadline |
| `transition_end, several different dates` | 44 | Matches a transition rule, but the provision has more than one different date ([EUS-007](DISCREPANCIES.md)) |
| `application, several different dates` | 16 | Same for application (EUS-007) |
| `application, per product` | 25 | Application date of one product only (crude oil 5 December 2022, petroleum products 5 February 2023); the column has one date per provision, so it stays NULL (EUS-007) |
| `ambiguous` | 75 | No rule; the role of the date depends on the sentence (e.g. loans "after 26 February 2022", Croatia accession dates in 32013R0517, the coal exemption "until 10 August 2022"). Kept in `dated_phrases` only |

EUS-007 multiple-date cases: 30 (24 `transition_end_date`, 6 `application_date`). No rule resolves them clause by clause without choosing one date among several printed ones, so none was resolved.

**Spot check (2026-12-04).** First sample, 16 extracted dates (seed 20261204): 14 correct and 2 wrong ("starting as of", see above; the rule was then removed). Second sample after the change, 16 extracted dates (seed 4), each read in the quoted text and searched in the flattened raw XHTML: all 16 are found verbatim in the raw file and match the printed date. Each means an application start (3: 32023D0434, 32023R2878, 32022D2478) or a contract-execution or derogation end (13; for example IR:32012R0267 art_12 "the execution until 1 July 2012", RU:32025D0394 art_1.pnt_17 "from 26 February 2026 until 31 December 2026").

**Owner decision (2026-12-04), meaning of `transition_end_date`:** it includes the end of derogation windows ("may authorise … until" + date) as well as the end of contract-execution and wind-down periods. Read the phrase in `transition_end_date_phrase` to tell them apart.

Added assertions: the correction key exists with its stored SHA-256; events = profiled texts − exclusions; one principal regime per event; (event, regime) unique.

## Database integration (S07, 2026-12-04)

Owner decisions of 2026-12-04: migration number **070** for this dataset (069 is policy-timeline); `relation_regimes` in a linked table `wds.sanction_act_regimes` (EUS-008, option a). `schema/` ended at 069 with no duplicate number before 070 was written.

- **DDL:** [070_sanction_energy_provisions.sql](../../database/schema/070_sanction_energy_provisions.sql) (SHA-256 at S07 `f6e9d78b…0406`; since S08, with the as-of functions and join views folded in as policy-timeline did in 069: `b422a8c1baaa691546bf95503970903d1351099ffd088e708e373a0c87858318`), additive; 049 and its existing rows are not changed.
  - `wds.sanction_energy_provisions`: key (source, snapshot SHA-256, event_code, provision_ref); FKs to `wds.source_snapshots` and to the act in `wds.policy_events`; `quoted_text nvarchar(max)`; CHECKs: each structured date only with its phrase, non-empty text and product terms.
  - `wds.sanction_act_regimes`: key (source, snapshot SHA-256, event_code, regime); FK to `wds.policy_events`; CHECK `is_principal` ⇔ `basis='principal'`; filtered unique index `UX_sanction_act_regimes_principal` (one principal regime per event).
  - `initialize_schema.py` plans 001-070 as contiguous: PLAN_ONLY, 70 migrations, 125 batches at S07 (069 gave 122); 130 batches after the S08 objects (070: 8 batches). Checked on a throwaway local clone with 069 and 070 committed there, because the plan reads only from Git commits; nothing was committed in this repository.
- **Loader:** [build_loader_eu_sanctions.py](build_loader_eu_sanctions.py) generates `load_eu_sanctions_sqlserver.sql` (SHA-256 `525e59a33454595498b5768d884752cfff8ec7fc9a1192df1fa2dd61b5bdad54`, about 10 MB, not committed: see [.gitignore](.gitignore); rebuild with the script). Same pattern as policy-timeline. In one transaction it:
  - registers the source and the 307 referenced snapshots, checking that each stored raw file still has its SHA-256;
  - inserts the missing rows for this source only;
  - compares every stored row with the CSV (binary collation, NULL-safe, plus `DATALENGTH` of text columns);
  - checks the counts 307 / 307 / 466 / 310, and stops with an error on any difference.

  The 049 columns `program_code`, `site_publication_date`, `mimit_list_date` and `announced_date` are NULL: there is no evidence for them in this source.
- **Run:** [run_sql_validation.sh](run_sql_validation.sh), disposable SQL Server 2022 (RTM-CU28) container. The sa password is read only from `MSSQL_SA_PASSWORD` and passed by variable name; it does not appear in the log ([S07_SQL_RUN.log](processed/S07_SQL_RUN.log), exit 0; first S07 log SHA-256 `0a8a8aa4…42dd80`, **re-proven 2026-12-04 after the S08 objects** with the same results: `98bca031…036433`). Results:
  - 70 migrations applied.
  - Baseline: 16 Category 2 loaders and the policy-timeline 069 loader. The 19 Category 2 validators gave exactly the 8 allowed failures listed in B03D; 12 of 12 policy-timeline S07 checks pass.
  - **Overlap check before loading:** 487 events of other sources (Category 2 and policy-timeline) compared by CELEX and ELI (type, year, number): 0 shared acts.
  - Loader pass 1 inserted 307 snapshots, 307 events, 466 provisions, 310 regime rows; **pass 2 inserted 0 / 0 / 0 / 0**.
  - **14 of 14 S07 checks PASS** ([validate_eu_sanctions_s07.sql](validate_eu_sanctions_s07.sql)): counts; event_code unique; `CK_policy_events_effective`; all FKs and CHECKs trusted; 070 constraints present (6 + 4 + filtered index); every provision and regime row joins its event; one principal regime per event, equal to the event_code prefix; the relation rows are exactly the three EUS-008 acts; `OFFICIAL_JOURNAL` basis with `public_known_date` = OJ date ≥ document date; unexported 049 columns NULL; every evidence hash registered; 31 / 62 structured dates, each phrase found in its stored text; the EUS-010 key absent; no CELEX shared with another source.
  - After the load, the Category 2 validator results, the policy-timeline S07 results, the row checksums of Category 2 (`data_sources` 15, `source_snapshots` 268, `policy_events` 211) and of policy-timeline (1 / 340 / 276 / 380 rates), the 051 objects (`v_incentive_terms` 209, `incentive_terms_known_at('2026-12-04')` 197) and `policy_timeline_events_known_at('2026-12-04')` (276) were all unchanged.
  - B03D fingerprint: the 16 Category 2 loaders were run again after the load, and the eu-sanctions rows (checksums of the four tables) were unchanged. This source is not part of the B03 integrated load.
  - Round-trip sample of 12 rows (5 fixed events by title hash, 5 random provisions by text hash and dates, 2 regime rows) equal to the CSVs.
  - Negative checks: a stored provision text with one trailing space makes the loader fail and roll back; a date without its phrase is rejected by `CK_sanction_energy_provisions_application`; a second principal regime is rejected by the filtered unique index; a provision without its event is rejected by the FK.
- **First attempt (same day) failed** at negative check 1: SQL Server string equality ignores trailing spaces, so the loader accepted a text altered by one trailing space. The loader now also compares `DATALENGTH`; the rerun above passes. The same comparison pattern exists in the policy-timeline loader (not changed here; reported).

## Integration and analytical validation (S08, 2026-12-04)

The as-of objects are inside migration 070 (uncommitted, so no 071; same approach as policy-timeline in 069). S07 was re-proven with the new 070 (see above).

**Publication-safe reads.** Visibility is the OJ publication date (`public_known_date`) only, never `effective_date`: 15 acts are in force before publication (CFSP decisions applying on adoption, EUS-009).
- `wds.sanction_events_known_at(@as_of)`: separate columns `act_date`, `signature_date`, `published_date`, `effective_date`, `retrieved_at_utc` (provenance, never a filter), and the principal regime.
- `wds.sanction_energy_provisions_known_at(@as_of)`: adds `application_date` and `transition_end_date` with their phrases, which can lie before or after publication.
- `wds.sanction_act_regimes_known_at(@as_of)`.

**Join partners.** The research question (S01) names Brent, refined-product and Italian pump prices.
- **Brent** (`FUEL_MARKET__BRENT_CRUDE`, S09, table 012): `wds.v_sanction_events_brent` gives each act the last EIA quote dated strictly before its OJ date and the first quote on or after it; no interpolation. This is descriptive event alignment, not a forecasting feature table: EIA quote dates are not release times (Brent certification).
- **MASE monthly pump prices** (`MASE_MONTHLY_FUEL_PRICES`, S09): `wds.v_sanction_monthly_mase` gives, per MASE month and fuel, the acts published before the month starts (all, and those with energy provision rows; usable as features), the last such publication date, and the acts published within the month (same-month description only).
- **Refined products** (`refined-wholesale`, CIF Med): not joined. Its certified loader needs pyodbc and ODBC Driver 18, which are not installed here, and there is no SQL-only path; writing one for this source is outside this step. No other partner is invented.
- The partner rows come from [build_partner_s08_loader.py](build_partner_s08_loader.py): the certified CSVs read from Git HEAD and pinned (Brent blob `bdc10ae7…`, 9,132 rows, raw `099cc50c…`; MASE blob `0bba4a43…`, 740 rows, raw `272950f3…`). It is an S08 test loader only; the generated `partner_s08_loader.sql` (SHA-256 `bbe7528a…e028`) is not committed.

**Run:** `run_sql_validation.sh s08`, disposable SQL Server 2022 (RTM-CU28), 2026-12-04 ([S08_SQL_RUN.log](processed/S08_SQL_RUN.log), SHA-256 `deff7d20b4c56339ba5787bc5bba8b33ea62fac8563c132acc120589e56f4729`, exit 0). It runs the whole S07 proof, then:
- partner loader twice: 9,132 / 740 rows, second pass 0 / 0;
- **10 of 10 S08 checks PASS** ([validate_eu_sanctions_s08.sql](validate_eu_sanctions_s08.sql)): no leakage at each of the 179 publication dates for events, provisions and regimes (nothing published on or after d is visible on d-1; on d exactly the rows published up to d); bounds 0 before the first date, 307 / 466 / 310 at the last; only this source returned; the 15 acts in force before publication are not visible on their effective date; times separate and ordered; Brent view one row per act with the nearest quotes; MASE view one row per month with no later publication;
- **full view comparison** with values computed in Python from the certified CSVs (Git HEAD bytes): `v_sanction_events_brent` equal for all 307 acts (2 acts published after the last Brent quote of 2026-11-17 have no quote on or after: RU:32026D2622, RU:32026R2632); `v_sanction_monthly_mase` equal for all 740 MASE rows (472 with at least one act published before the month);
- Category 2 validator results, policy-timeline S07 results, row checksums and the 051 views unchanged after S08 as well as after S07;
- the four negative checks pass afterwards.

First S08 attempts failed and were fixed before the run above (logs kept outside the repository): an aggregate over a subquery in the MASE view (SQL error 130, migration did not apply) and a boolean comparison in a check (syntax). The runner now prints a failing migration's error.

**Open cases reviewed as far as the analysis needs them** ([review_s08_open_cases.py](review_s08_open_cases.py) → [processed/s08_open_case_review.csv](processed/s08_open_case_review.csv), 47 rows, SHA-256 `c3dec6fd51fd53eca44730b44d928e93fc1de68a8077ce7e3d0e42fcb23e8480`). No value was set and no correction made:
- **EUS-005** (17 acts, articles read): 7 are needed for a crude-oil and petroleum analysis. 5 Iran acts extend the end date of the crude-oil contract derogation in another act's article (for example 32015R0229 "the words 'until 31 December 2014' are replaced by the words 'until 30 June 2015'"). 32012R1067 inserts Article 28a of 267/2012. 32024D2026 renews Decision 2014/512/CFSP until 31 January 2025. Their energy term is only in the recitals, so they have no provision row; the act events are visible through `sanction_events_known_at`. Extracting them as provisions would be an S06 rule change. The other 10 are not needed (listing criteria, IAEA recitals, humanitarian exemptions, securities).
- **EUS-007** (30 multi-date cases): 11 concern crude oil or petroleum products. All 30 keep a NULL column, because the printed dates are different deadlines for different contracts, products or Member States; the verbatim candidate phrases per clause are in the review file and in the S06 log.

## Certification (S09, 2026-12-04)

**S09 · Analysis Ready, version `eu-sanctions-S09-v1`**, for 307 events, 466 provisions and 310 regime rows, with the restrictions and limits in [CERTIFICATION.md](CERTIFICATION.md).

Regression rerun on 2026-12-04:
- `acquire_eu_sanctions.py verify`: VERIFY PASS on all 11 manifests.
- `profile` → `validate` (HARD CHECKS: PASS) → `normalize` (ALL ASSERTIONS PASS), then `review_s08_open_cases.py`: every `processed/*.csv` is byte-identical to the S06/S08 outputs above.
- `run_sql_validation.sh s07` and `s08`, each in a fresh disposable SQL Server 2022 (RTM-CU28) container. Both exit 0 with ALL CHECKS PASSED, and the password does not appear in either log.
  - The baseline is now the current policy-timeline loader (290 events, 421 rates).
  - 0 acts are shared with 501 other-source events.
  - Loader pass 2 inserted 0 rows.
  - 14/14 S07 checks and 10/10 S08 checks pass, and so do the 4 negative checks.
  - New logs: [S07](processed/S07_SQL_RUN.log) `817343cb…5fdc92`, [S08](processed/S08_SQL_RUN.log) `a36efe84…c483a883`. They replace the logs with the 276-event baseline.
- The generated loader is rebuilt with the same SHA-256 (`525e59a3…ad54`).

The discrepancy decisions EUS-001 to EUS-010 were reviewed. The open items stay as restrictions on columns or acts; no row is excluded beyond the EUS-010 correction.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [CERTIFICATION.md](CERTIFICATION.md) | S09 certification: certified scope, restrictions, executed gates and version fingerprints |
| [acquire_eu_sanctions.py](acquire_eu_sanctions.py) | S03 acquisition, retry, metadata queries for EUS-001 and EUS-006 (`languages`, `describe`, `day`) and offline verification |
| [profile_eu_sanctions.py](profile_eu_sanctions.py) | S04 offline profile of every act text and list of metadata-only corrigenda |
| [validate_eu_sanctions.py](validate_eu_sanctions.py) | S05 quality checks C1-C10 |
| [normalize_eu_sanctions.py](normalize_eu_sanctions.py) | S06 SQL-ready exports |
| [build_loader_eu_sanctions.py](build_loader_eu_sanctions.py), [validate_eu_sanctions_s07.sql](validate_eu_sanctions_s07.sql), [run_sql_validation.sh](run_sql_validation.sh) | S07 loader generator, S07 checks, disposable SQL Server run (log: [processed/S07_SQL_RUN.log](processed/S07_SQL_RUN.log)) |
| [build_partner_s08_loader.py](build_partner_s08_loader.py), [validate_eu_sanctions_s08.sql](validate_eu_sanctions_s08.sql), [review_s08_open_cases.py](review_s08_open_cases.py) | S08 test loader of the certified Brent and MASE CSVs, S08 checks, EUS-005/EUS-007 review (log: [processed/S08_SQL_RUN.log](processed/S08_SQL_RUN.log)) |
| [corrections.json](corrections.json) | Exact-key corrections applied at S06 (EUS-010) |
| `processed/` | [s04_act_profile.csv](processed/s04_act_profile.csv), [s04_metadata_only_corrigenda.csv](processed/s04_metadata_only_corrigenda.csv), [s05_act_checks.csv](processed/s05_act_checks.csv), [s05_consolidation_crosscheck.csv](processed/s05_consolidation_crosscheck.csv), [policy_events.csv](processed/policy_events.csv), [sanction_energy_provisions.csv](processed/sanction_energy_provisions.csv), [s06_review_acts.csv](processed/s06_review_acts.csv), [s06_date_extraction_log.csv](processed/s06_date_extraction_log.csv), [s06_date_review.csv](processed/s06_date_review.csv), [sanction_act_regimes.csv](processed/sanction_act_regimes.csv) |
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
| SQL destination | `wds.policy_events` (049, unchanged) + `wds.sanction_energy_provisions` + `wds.sanction_act_regimes` ([070](../../database/schema/070_sanction_energy_provisions.sql)) — **DDL defined, real SQL verified** in a disposable container (S07) |
| Natural record key | act: source + CELEX (`event_code` `<regime>:<CELEX>`); provision: + provision reference |
| Proposed fields | EU legal measure, announcement/effective date, commodities and sanction scope. |
| Source lineage | Preserve `source_id`, `source_snapshot_sha256`, original URL and source publication time |
| Database state | S07-S08 verified in a disposable SQL Server 2022 container and **S09 certified** (2026-12-04, [CERTIFICATION.md](CERTIFICATION.md)); **no persistent deployment**; see [ER inventory](../../database/ER.md) |

Maintain separate publication, real-world event and legal effective dates; never treat duplicate syndicated reports as independent events.

## Integration

EU-wide restrictions on Russian and Iranian energy trade, dates and scope. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
