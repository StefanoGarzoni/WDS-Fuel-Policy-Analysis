# MIMIT press releases

[Project](../../../README.md) · [Phase 01](../../README.md) · [Events, News & Geopolitical Shocks](../README.md) · **official-press**

**Post-S09 reviewed (2026-12-05):** no additions; `official-press-S09-v1` unchanged and re-verified in SQL (P06). The one item published after the v1 listing read is not relevant and not loaded (its raw upload was declined, D24). [Post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md).

## Source and purpose

- **Official source:** [MIMIT press archive](https://www.mimit.gov.it/it/notizie-stampa) (Ministero delle Imprese e del Made in Italy); MIMIT only (D8, D9)
- **Original temporal grain:** Publication date
- **Role in the study:** Announcements, official statements, press conferences, legislative explanations.

## S01 requirements (2026-12-04)

Defined from the category S01 table and the S02 findings for this dataset ([category assessment](../S02_CATEGORY_ASSESSMENT_20261203.md), rows S01 and `official-press`). When S01 was written no source bytes had been acquired, so nothing in this section is evidence of coverage or content (acquisition: see "Acquisition (S03, 2026-12-04)"). All scope decisions are settled by the owner (2026-12-04, [S01 decisions](../S01_DECISIONS_OFFICIAL_PRESS_GDELT_20261204.md)): D3 (a), D8 (a), D9 (a), D10 (a). S01 is complete.

| Item | Requirement |
| --- | --- |
| Research questions | RQ1: when did the Italian government publicly announce or explain measures on road-fuel prices (excise changes, the 2022 excise cut and its extensions, the 2023 average-price display obligation, price monitoring)? How does that publication time compare with the publication and application dates of the legal acts in [`policy-timeline`](../policy-timeline/README.md)? RQ2: do official announcements come before, with or after movements in Italian pump prices? Only the publication time may be used for this. RQ3: which official statements on fuel supply or energy-market shocks (for example sanctions, OPEC decisions, supply disruptions) were issued, and when? They serve as dated information-shock controls. These questions do not assume that such releases exist; S03/S04 show what the archive holds. |
| Scope (defined) | Press items published by the Ministero delle Imprese e del Made in Italy (MIMIT) in its press archive [`/it/notizie-stampa`](https://www.mimit.gov.it/it/notizie-stampa), from the earliest item in the archive (2022-10-22 in the S02 desk read; to be confirmed from an S03 snapshot) to the latest item at acquisition. |
| Scope: earlier history (D3, settled: option a) | The documented source scope starts at the earliest MIMIT archive item. MISE releases before it are **not covered by this source**: the archived MISE site is not searched and no pre-2022 row is inferred ([S01 decisions](../S01_DECISIONS_OFFICIAL_PRESS_GDELT_20261204.md)). |
| Scope: EU press (D8, settled: option a) | MIMIT only. Commission and Council press are not acquired; EU legal acts stay in [`eu-sanctions`](../eu-sanctions/README.md). The dataset is retitled "MIMIT press releases" ([S01 decisions](../S01_DECISIONS_OFFICIAL_PRESS_GDELT_20261204.md)). |
| Scope: other Italian publishers (D9, settled: option a) | MIMIT only; releases of MEF, MASE, the Presidency of the Council or other bodies are not acquired ([S01 decisions](../S01_DECISIONS_OFFICIAL_PRESS_GDELT_20261204.md)). |
| Scope: topical filter (D10, settled: option a) | Every archive item is acquired (listing and item pages). Fuel and energy relevance is decided at S04 from the item text, with every exclusion listed with a reason ([S01 decisions](../S01_DECISIONS_OFFICIAL_PRESS_GDELT_20261204.md)). |
| Exclusions | Images, logos and other third-party content (outside the CC-BY 3.0 grant, S02); audio and video of press conferences (only their text page, if any, is kept); reports of these releases by news agencies or newspapers (they belong to [`gdelt-news`](../gdelt-news/README.md) or are out of scope); legal acts as event sources (they belong to `policy-timeline` and `eu-sanctions`). Exclusions are listed with a reason, not dropped silently. |
| Geography | Publisher jurisdiction Italy (`IT`), national level. The geography a release is about is recorded as stated in its text, never inferred. |
| Period | Requested minimum 1970-01-01, subject to actual availability. The actual start is the earliest archived item (D3: earlier MISE releases are not covered), and the upper bound is the latest item published at acquisition. Coverage is not limited to the 2019-2025 study window. No back-casting and no rows before the first item. |
| Grain | One row per press item (one archive entry with its own page). Never a day-filled series. |
| Variables | Publisher; item type as labelled by the site; title and body text in the original Italian; publication date (and time, only if the page shows one); item URL; tags or categories as shown; links to attachments and to the legal acts the text cites, as quoted strings; retrieval time; snapshot SHA-256. Derived fields (relevance class, topic, link to a `policy-timeline` or `eu-sanctions` event) are named separately and never overwrite source fields. |
| Time fields | Kept separate: `event_date` (the real-world event the release reports, such as a meeting or signature, only when the text states it; otherwise null); `published_at` (release date and time as shown by the source; date-only precision is flagged, and no time of day is invented); `effective_date` (only for legal measures, taken from the act in `policy-timeline`/`eu-sanctions`, never from the press text); `retrieved_at_utc`. Forecasting features use only `published_at`. A date-only release is usable from the next calendar day (Europe/Rome) unless S08 proves a safer rule. |
| Original wording | Titles, text, figures and units stay as published (Italian, EUR, EUR/l and so on). A press statement is the publisher's claim: it is stored as a statement, not as a confirmed event (category analysis convention). |
| Natural key | `source_id`, publisher, canonical item URL, `published_at` (date, plus time where shown). |
| Provenance | `source_id` `EVENTS_AND_NEWS__OFFICIAL_PRESS` ([registry](../../database/source_catalog.csv)); `source_snapshot_sha256` of the immutable file that holds the item; original URL; retrieval time. The MIMIT legal notice ([note](https://www.mimit.gov.it/it/note), CC-BY 3.0, cite source and page URL) is snapshotted again at S03. |
| Deduplication | Syndicated or repeated releases are not independent events. The same release under several URLs, archive sections or listing pages is one row; the other URLs are kept as aliases. A re-issued or updated text is linked to the first publication and keeps the first `published_at`. A newer download is a new snapshot, never a rewrite. Several releases about the same measure stay distinct rows, linked by a derived measure key, and are not counted as separate measures. |
| Accuracy | Day-level publication date read from the stored item page and cross-checked against the archive listing; a mismatch is a discrepancy, not a correction. Dates of legal effect are never taken from a press release. Text is stored as retrieved; no summarisation replaces it. |
| Acquisition limits | Plain HTTP with a generic client name and a pause between requests. Stop at the first refusal; no other user agent, proxy or mirror. |
| SQL target | `wds.news_events`: **candidate only** ([ER](../../database/ER.md)), no DDL, shared with `gdelt-news` as written at S01. `gdelt-news` was closed by [D13](../S03_GDELT_CLOSURE_DECISION_20261204.md), so the table now serves this dataset only (logical design: S04 section below). `wds.policy_events` (Category 2, migration 049) is not used: press items are not legal acts. |

## Acquisition (S03, 2026-12-04)

Script: [acquire_official_press.py](acquire_official_press.py) (`acquire`, `complete <stamp>`, `verify`, `selftest`). Plain HTTP, generic user agent `research-data-collector`, 1 s pause between requests, no credentials, proxy, mirror or web archive. robots.txt is stored first and every URL is checked against it (the archive and item paths are allowed). Retries only on HTTP 5xx and network errors; the run stops at the first refusal (HTTP 403/409/429 or a bot-challenge page). Whole archive, no topical filter (D10). Images, video and attachments are not downloaded; attachment links are recorded as manifest rows `attachment_link`, status `not downloaded (S01 exclusion)`. Each manifest row is appended and flushed as it is recorded (since OP-002). `retrieved_at_utc` is the time of the first attempt of each request.

| Snapshot | Manifest | Rows | Stored | Status |
| --- | --- | ---: | ---: | --- |
| `raw/20261204T144645Z/` | [SNAPSHOT_MANIFEST_20261204T144645Z.csv](raw/SNAPSHOT_MANIFEST_20261204T144645Z.csv) | 2 | 1 (robots.txt) | Stopped by a false challenge detection on the legal notice ([OP-001](DISCREPANCIES.md)); superseded |
| `raw/20261204T144724Z/` | none | — | 593 files, not verified | Run killed before its manifest was written ([OP-002](DISCREPANCIES.md)); superseded orphan, not used by any stage; `verify` reports it by name |
| `raw/20261204T152704Z/` | [SNAPSHOT_MANIFEST_20261204T152704Z.csv](raw/SNAPSHOT_MANIFEST_20261204T152704Z.csv) | 1,030 | 979: robots.txt, legal notice, 90 listing pages, 887 item pages (158,450,468 bytes) | **Valid, first part** ([OP-003](DISCREPANCIES.md)): run stopped from outside (PC hibernated about 17:00 UTC) after item 888 of 1,799; 1 item failed (DNS error), 911 not attempted; 50 attachment links recorded, not downloaded. Every request answered HTTP 200; no block |
| `raw/20261204T192141Z/` | [SNAPSHOT_MANIFEST_20261204T192141Z.csv](raw/SNAPSHOT_MANIFEST_20261204T192141Z.csv) | 981 | 913: robots.txt, 912 item pages (145,910,543 bytes) | **Valid, second part** ([OP-004](DISCREPANCIES.md)): `complete 20261204T152704Z`, i.e. the 912 item URLs of the first part's listing pages without an ok row there (the failed one included); manifest row `completes_snapshot` names the snapshot it completes; 67 attachment links recorded, not downloaded. Every request answered HTTP 200; no block; retrieved 19:21:41Z-19:51:53Z |

- `python -I acquire_official_press.py verify` (2026-12-04, after both runs): **VERIFY PASS**: `20261204T144645Z` rows=2 ok=1; `20261204T152704Z` rows=1030 ok=979 not_ok=51; `20261204T192141Z` rows=981 ok=913 not_ok=68; no missing or unlisted file; `completes 20261204T152704Z: item URLs of its listings still without an ok row in either manifest: 0`; `KNOWN SUPERSEDED ORPHAN 20261204T144724Z (593 files, not verified, not used)`. `selftest`: **SELFTEST PASS** (OP-001 reCAPTCHA case, incremental manifest write, `pending()` of a completing run).
- **Archive extent (from the 90 stored listing pages):** 90 pages, 1,799 entries, 1,799 distinct item URLs, all inside `/it/notizie-stampa/`. Listing dates run from **2022-10-22** (earliest, item `/it/notizie-stampa/adolfo-urso-e-il-nuovo-ministro`) to **2026-12-04**: the S02 desk read of 2022-10-22 is confirmed (D3). These are listing dates; the date on each item page is checked at S04.
- **Item pages stored:** **1,799 of 1,799**, each exactly once: 887 in `20261204T152704Z` (listing dates 2026-12-04 back to 2025-02-14) and 912 in `20261204T192141Z` (the rest, back to 2022-10-22); overlap 0, missing 0. The item list is the one of the first part's listings (15:27Z); items published after it are not in this acquisition and need a later snapshot. Total HTTP answers in the two manifested parts: 1,892, all HTTP 200; no 4xx/5xx and no challenge page. 117 attachment links recorded, not downloaded.
- **Reuse terms in the snapshot:** `20261204T152704Z/0002_note_legal_notice.html` (SHA-256 `b4c87d45a621a76cde3e7e1c03d54e8ac9073bd6b56f139fa07f8cd54ace61ca`): texts published "con licenza CC-BY 3.0"; source and page URL to be cited; images, logos and third-party content are excluded. robots.txt (SHA-256 `6c8019e43925c81f15b7549567b0af79d8efc8bd4d3f7d16924ec057fdd8f5d9`) is byte-identical in all three manifested snapshots.
- **Size:** 304,361,011 bytes in the two parts (plus 93 MB in the orphan folder). Whether these bytes go in Git or in GitHub Release assets ([Phase 01 archive rule](../../README.md#large-immutable-source-archives)) is not decided yet; nothing has been committed or uploaded. *(Later settled by [D14](../S03_OFFICIAL_PRESS_STORAGE_DECISION_20261204.md): GitHub Release assets. Uploaded and verified on 2026-12-04, release `official-press-raw-20261204`, four assets with GitHub digest = local SHA-256; asset IDs in [manifest/github_release_assets.json](manifest/github_release_assets.json). The Phase 01 archive rule is met; `package_release_assets.py verify` PASS, re-run at S06.)*

## Profile and schema design (S04, 2026-12-04)

Profiler: [profile_official_press.py](profile_official_press.py) (`profile`, `selftest`; run with `python -I`, offline). It reads the ok rows of the manifests of `20261204T152704Z` (90 listing pages, 887 items) and `20261204T192141Z` (912 items), re-hashes every input against its manifest row and parses the pages as untrusted data (regular expressions only, no link followed). The orphan folder `20261204T144724Z` (OP-002) is not read. No database write; `raw/` is not modified. Two runs give byte-identical outputs.

| Output | Rows | SHA-256 |
| --- | ---: | --- |
| [processed/s04_items.csv](processed/s04_items.csv): one row per item; source fields verbatim (trimmed), snapshot file + SHA-256 + retrieval time, listing page + SHA-256 + position; parsed dates and `date_check` are derived columns | 1,799 | `ef86611839784b30d9eab1471ab948e64fd692fa8e9dc4bc3166199fd30d26dd` |
| [processed/s04_act_citations.csv](processed/s04_act_citations.csv): legal-act mentions as quoted strings, derived `act_key`, `match_basis`, and the event codes already loaded with that key | 233 | `6e6561c2bed5929c0e793ff7f1a5441f91fb88a88a44d27fdffda3bae5da3cb5` |
| [processed/s04_relevance.csv](processed/s04_relevance.csv): D10 class, matched terms, where matched, exclusion reason, rule version | 1,799 | `12aa2fb48596c0c1a8d6dba9520959c3502d2b9cc58f802e58e294cda7c0ec0f` |
| [processed/s04_relevance_review_sample.csv](processed/s04_relevance_review_sample.csv): stratified sample for owner review (empty `owner_class`, `owner_note`) | 20 | `c3f02621fd2ba80516238f721705efef05566f3d7ce9b03ee5a43bd552586986` |
| [processed/s04_date_mismatches.csv](processed/s04_date_mismatches.csv): every date disagreement (header only: none found) | 0 | `ad7bf8779be191d26452a6cb29bb53e7a2d93ad8993420b6aa178f73c3e79f8b` |
| [processed/s04_profile.json](processed/s04_profile.json): counts, fill rates, ranges, duplicates, encoding, overlaps, output hashes | — | `b16415b62edfc116efc028b691b3697f657cc885fde89f17569f509b4af3d5c2` |

`selftest`: **SELFTEST PASS**. It covers Italian dates with all twelve month names, `1°`, upper case, "Ultima modifica:" and an invalid calendar date; one inline item-page fixture (title, og:url, section, published/modified blocks, tags, article id, attachment and legal links, body end); act keys for decree-laws, laws, legislative decrees, dated ministerial decrees, EU regulations/directives/CFSP decisions and Normattiva/EUR-Lex URLs; and the relevance rule.

**Profile (1,799 items, 90 listing pages)**

| Field | Filled | Result |
| --- | ---: | --- |
| Listing entry (href, date text, title) | 1,799 | 1,799 distinct URLs = the 1,799 stored item URLs |
| Title (`h1` headline) | 1,799 | Equal to the listing title and the HTML `<title>` in 1,799; equal to `og:title` in 1,695, the other 104 differ only by trailing whitespace in `og:title` |
| Publication date, visible text (`<time>` text, e.g. "02 Dicembre 2026") | 1,799 | 2022-10-22 to 2026-12-04; per year 2022: 52, 2023: 339, 2024: 458, 2025: 499, 2026: 451 |
| Publication `datetime` attribute (markup only, not displayed) | 1,799 | Date + time to the second + offset (`+01:00` 765, `+02:00` 1,034, matching Europe/Rome winter/summer time); never `00:00:00`. See [OP-006](DISCREPANCIES.md) |
| Date checks | 1,799 | Listing date = item visible date in 1,799 (also as text, case-insensitive); visible date = local date of the attribute in 1,799. **0 mismatches** |
| "Ultima modifica" (last update) block | 30 | 2023-01-04 to 2026-10-01, never before the publication date ([OP-007](DISCREPANCIES.md)) |
| Section / item type | 1,799 | Breadcrumb `Home > Notizie` for all; the site shows no other item type; the `article-info-term` block is empty in all |
| Tags ("Argomenti") | 986 | 35 distinct, e.g. Impresa 328, Imprese in difficoltà 288, Incentivi alle imprese 157, Allerta prezzi 20 |
| Joomla article id (`content_vote_<id>`) | 1,799 | Unique; source identifier, kept as an attribute |
| Canonical URL (`og:url`) | 1,799 | Equal to the requested item URL in 1,799; no `rel="canonical"`; **no URL alias found** |
| Body text (`articleBody`, tags stripped) | 1,799 | 283 to 20,189 characters, median 2,839 |
| Attachment links in the body | 84 items | 117 links, equal to the 117 `attachment_link` rows of the S03 manifests (not downloaded, S01 exclusion) |
| Links to Gazzetta / EUR-Lex / Normattiva | 13 items | 14 links |
| Encoding | 1,798 valid UTF-8 | 1 page has an invalid byte in its body ([OP-005](DISCREPANCIES.md)); no mojibake pattern found |

**Duplicates and re-issues.** No duplicate URL, `og:url`, article id, page SHA-256 or body text. Two titles occur twice, each time on distinct items (different date, article id and text): the Commissione allerta rapida on RC auto (2024-02-14 and 2024-06-27) and the Torrevaldaliga plant (2024-05-09 and 2024-05-31). They are distinct rows ([OP-008](DISCREPANCIES.md)). The 30 updated items keep their first publication date; no item was found under a second URL.

**Legal acts cited (derived).** 233 mention rows in 163 items, 220 with an `act_key` (145 distinct): `type+number+year` 75 rows, CELEX 18, `type+date only` 119 (ministerial, directorial and DPCM decrees cited by date), number without year 8 (not matched), legal URLs without a parsable act 13. Matches with acts already exported for `wds.policy_events`:
- `policy-timeline`: 1 item (`mimit-riunita-commissione-allerta-rapida-prezzi-su-carburanti-e-inflazione...`, "DL 33/2026" → `IT:26G00052:2.1`).
- `eu-sanctions`: 0 items.
- Category 2: 9 items; 3 rows by type+number+year (DL 34/2019, L. 178/2020, L. 234/2021: `ev-incentives`), 8 rows by date only (`ev-incentives`, `charging-grants`). Date-only matches are leads, not links: at least one is a different decree on the same day ([OP-009](DISCREPANCIES.md)).
- No loaded event has a press-item URL as `event_url`.
Nothing is loaded and `wds.policy_events` is not touched: press items are statements, not legal acts.

**D10 relevance (derived; a keyword rule, not a human judgement).** Rule file [relevance_rules_v1.json](relevance_rules_v1.json) (SHA-256 `2d0bb7a940d9cf97355045ccf173de7ef3244531de611f985b8afe7f4ab3b42b`): regular expressions on title + body, `fuel` before `energy`, otherwise `not_relevant` with the reason "no fuel or energy pattern of relevance_rules_v1 in title or body". The matched terms and their place (title/body) are recorded per item.

| Class | Items | Matched in the title | By year (2022/23/24/25/26) |
| --- | ---: | ---: | --- |
| `fuel` | 74 | 36 | 2 / 12 / 13 / 17 / 30 |
| `energy` | 436 | 39 | 11 / 79 / 107 / 131 / 108 |
| `not_relevant` (excluded, reason listed per item) | 1,289 | — | — |

The rule favours recall: `energy` is driven by generic words in the body (energia 220 items, energetica 186, rinnovabili 74), so many `energy/body` items are industrial-policy news that mention energy in passing, and some `fuel/body` items only mention biofuels. The 20-item sample (4 each of `fuel/title`, `fuel/body`, `energy/title`, `energy/body`, `not_relevant`, chosen by URL hash) is for the owner to mark; the class is not final until that review.

**Logical design for `wds.news_events` (S04; DDL at S07).** After D13 the table serves `official-press` only. No DDL file is written at S04 (the eu-sanctions/policy-timeline convention); the next free migration number today is 071.

| Column | Type | Source |
| --- | --- | --- |
| `source_id` | varchar(64) | `EVENTS_AND_NEWS__OFFICIAL_PRESS` |
| `source_snapshot_sha256` | char(64) | SHA-256 of the item page (FK with `source_id` to `wds.source_snapshots`; page SHA-256 is unique per item) |
| `publisher` | nvarchar(128) | `Ministero delle Imprese e del Made in Italy` (constant, D8/D9) |
| `item_url` | nvarchar(1024) | requested URL = `og:url` (max 253 characters) |
| `source_item_id` | int | Joomla article id |
| `title` | nvarchar(1024) | `h1` text, verbatim (max 203 characters) |
| `body_text` | nvarchar(max) | `articleBody` text, tags stripped, verbatim Italian |
| `section`, `tags` | nvarchar | breadcrumb and "Argomenti" as shown |
| `attachment_urls` | nvarchar(max) | as linked (not downloaded) |
| `published_text` | nvarchar(64) | visible date text, verbatim |
| `published_date` | date | parsed from `published_text` |
| `published_at_source` | varchar(32) | `datetime` attribute verbatim, e.g. `2026-12-02T15:31:25+01:00` |
| `published_at_precision` | varchar(8) | `day` until the owner decides OP-006 (`second` if the attribute is accepted) |
| `modified_text`, `modified_at_source` | nvarchar / varchar | "Ultima modifica" block, verbatim; NULL for 1,769 items |
| `listing_date`, `listing_snapshot_sha256` | date, char(64) | archive listing date and the listing page it was read from |
| `event_date` | date NULL | only a date the text states for the reported event; not extracted at S04; rule `event_date_rule_v1` defined and applied at S05 (gallery caption only, OP-010) |
| `retrieved_at_utc` | — | not repeated: `wds.source_snapshots.retrieved_at` of the item page, as for eu-sanctions and policy-timeline |

- **Natural key** (S01): `(source_id, publisher, item_url, published_date)`, unique; **primary key** `(source_id, source_snapshot_sha256, item_url)` (one row per item and page version, as 049 does per act and snapshot).
- **`effective_date` is not a column of `news_events`.** It is reached only through `wds.news_event_act_links` (`source_id`, `source_snapshot_sha256`, `item_url`, `quoted_text`, `act_key`, `match_basis`, `linked_source_id`, `linked_event_code`; FK to `wds.policy_events`), i.e. from `policy-timeline` / `eu-sanctions` / Category 2 events, never from the press text. Only `type+number+year` and CELEX matches become links; date-only matches stay leads until checked. *(S05: a link row also carries `link_status`, `evidence_basis` and `evidence`; only `confirmed` rows are links, and a date-only match is confirmed only on document-level evidence; see "Quality and verification (S05)".)*
- **Derived relevance** lives in `wds.news_event_relevance` (`source_id`, `source_snapshot_sha256`, `item_url`, `rule_version`, `relevance_class`, `fuel_terms`, `energy_terms`, `matched_in`, `exclusion_reason`, `owner_review`), key including `rule_version`, so a later rule never overwrites a source field or an earlier class.
- **Aliases:** none found, so no alias entity now; a later snapshot that shows one adds it.
- **Forecasting:** only `published_date` (or `published_at_source` if OP-006 accepts it), usable from the next calendar day Europe/Rome for date-only precision (S01). *(D15: day precision; S06 exports `available_from_date`.)*

## Quality and verification (S05, 2026-12-04)

Script: [validate_official_press.py](validate_official_press.py) (`validate`, `selftest`; run with `python -I`, offline; exit code 1 on a hard failure). It re-reads every raw page through its manifest row, re-parses it, reproduces the S04 outputs it relies on, and reads the `policy_events` exports and raw manifests/files of `policy-timeline`, `eu-sanctions` and Category 2 read-only (no web fetch was needed). No database, no DDL, `raw/` not written. `selftest`: **SELFTEST PASS** (relevance v2, event-date rule, act headings, Gazzetta codice, primary act of an event). Run 2026-12-04: **HARD CHECKS: PASS**; a second run gives byte-identical `s05_*` files; S04 files unchanged (hashes as in the S04 table); `acquire_official_press.py verify` and `package_release_assets.py verify`: **VERIFY PASS** after the run.

**Provisional defaults at S05 (adopted unchanged by owner decision [D15](../S05_OFFICIAL_PRESS_DECISIONS_20261204.md) on 2026-12-04, except that v2 became the adopted rule):** OP-006: `published_at_precision = day`, the `datetime` attribute stays a verbatim source field not used for timing, a date-only item is usable from the next calendar day Europe/Rome (S01). D10: `relevance_rules_v1` stays unchanged; [relevance_rules_v2.json](relevance_rules_v2.json) is a **proposal**; neither version is certified until the owner reviews the samples.

| Check | Result |
| --- | --- |
| Q00 S04 inputs | The six S04 outputs and `relevance_rules_v1.json` match the hashes in `s04_profile.json` |
| Q02 natural key `(source_id, publisher, item_url, published_date)` | 1,799 rows, 1,799 distinct |
| Q03 primary key `(source_id, source_snapshot_sha256, item_url)` | Unique; page SHA-256 unique |
| Q04 required fields | 18 fields non-empty in 1,799 of 1,799 (URL, snapshot file/SHA-256/bytes/retrieval, listing page/SHA-256/date, `og:url`, title, section, published text/attribute/date, article id, body hash); body length > 0 |
| Q05 date validity and range | All ISO dates; published and listing dates in 2022-10-22..2026-12-04 |
| Q06 not after retrieval | No visible date after the Europe/Rome date of retrieval (UTC+2 bound); no attribute instant after `retrieved_at_utc` |
| Q07 listing vs item date | Listing = visible = attribute local date in 1,799; `s04_date_mismatches.csv` 0 rows |
| Q08 last update (OP-007) | 30 items, none before publication |
| Q09 traceability | Every row equals an ok manifest row (file, SHA-256, bytes, retrieval time) and its listing row; 1,799 item and 90 listing files re-hashed |
| Q10 verbatim fields | A fresh parse of all 1,799 raw pages equals the 16 source fields of `s04_items.csv` (titles, dates, tags, article id, body hash, links) |
| Q11 encoding (OP-005) | Only the OP-005 page is invalid UTF-8 |
| Q12/Q13 relevance coverage | v1 and v2: each item exactly once, one rule version per file; an exclusion reason on every `not_relevant` row and only there |
| Q14 relevance v1 | Reproduced from the raw text for all 1,799 items |
| Q15 act links | Every one of the 233 citation rows has a status; `confirmed` only with a candidate event and evidence; date-only confirmed only on document-level evidence |
| Q16 event_date | Every item once; a date only with its quoted caption, never after publication (680 set) |
| Q17 corrections | `corrections.json` parses; 0 entries |
| I01-I03 (information) | All 51 months 2022-10..2026-12 have items (min 2, max 58 per month); body 283-20,189 characters (1st/99th percentile 584 / 10,587), at most 7 items a day (2026-07-29); duplicates as OP-008 |

| Output | Rows | SHA-256 |
| --- | ---: | --- |
| [processed/s05_quality_report.json](processed/s05_quality_report.json): every check, counts, PASS/FAIL, provisional defaults, output hashes | — | `0606bd9617a2a81261da3198203ceed45173043afbebb733d89a2da699cdc4fc` |
| [processed/s05_act_links.csv](processed/s05_act_links.csv): one row per citation and candidate event, `link_status` (`confirmed` / `rejected` / `unverified`), `evidence_basis`, `evidence` | 234 | `03107fe66a99e0a9de8fb7d7213d8bb22e0b4cba444d09f678565910785d66d6` |
| [processed/s05_event_dates.csv](processed/s05_event_dates.csv): `event_date`, status, quoted caption, lag, rule version | 1,799 | `bab790de7942a08af9a1065a5bc6b35f908e8ff6d00daad2da43ddceae7b18fe` |
| [processed/s05_relevance_v2.csv](processed/s05_relevance_v2.csv): proposal v2 class, counted and ignored terms, reason | 1,799 | `082c146f806be43c01ded82ef05b59a01220ed4e3b92ce18b7d7e3b58ead8ee4` |
| [processed/s05_relevance_transitions.csv](processed/s05_relevance_transitions.csv): v1 → v2 matrix | 9 | `08448cddbe815fdb70e2af0bb09f2e481bdae7a5760f37bdb08c66cb5d14f3a7` |
| [processed/s05_relevance_review_sample.csv](processed/s05_relevance_review_sample.csv): fresh sample, up to 4 per non-empty transition, none from the S04 sample, `owner_class` / `owner_note` empty | 20 | `b420477e2768b44c737ae13044ecb4a57a1ea650aca9ba4b02ce916069f60df4` |

**Act links (OP-009, OP-011).** 233 citation rows → 234 link rows (one citation has two candidate events). Number+year: a candidate is confirmed when the event is about that act (first act in its title) and the act heading is found in the event's stored source file, re-hashed. Date-only: confirmed only on document-level evidence (the item links the URL or landing page of the stored Category 2 file; or the Gazzetta act whose codice redazionale the stored Gazzetta issue prints under that heading; or it states the Gazzetta date of an issue with exactly one act under that heading); otherwise rejected.

| Status | Rows | Detail |
| --- | ---: | --- |
| `confirmed` | 7 | DL 33/2026 → `policy-timeline` `IT:26G00052:2.1`; L. 178/2020 and L. 234/2021 → `ev-incentives`; DD 27 luglio 2026 → `ev-incentives`; DD 12 giugno 2024 → `charging-grants`; DPCM 20 maggio 2024 → `ev-incentives` (2 items). Act-level only: the cited provision can differ from the event's (OP-011) |
| `rejected` | 6 | DL 34/2019 → Legge 58/2019 (a different act); date-only without document evidence: DPCM 10 giugno 2026 (×2 events), DD 4 agosto 2026 (a different decree, OP-009), DPCM 20 maggio 2024 and DD 3 giugno 2024 in the taxi/NCC item |
| `unverified` | 221 | No candidate event: 200 rows whose key no dataset has loaded (111 date-only, 71 number+year, 18 CELEX), 8 year-less numbers, 13 legal URLs without a parsable act; no act identity was checked for them |

`eu-sanctions`: 0 candidates. No loaded act is changed and `wds.policy_events` is not touched.

**event_date (rule `event_date_rule_v1`, OP-010).** Only a date the text states for the reported event: the photo-gallery caption ("Galleria fotografica Roma, 11 novembre 2025 … Un momento dell'incontro") with exactly one distinct full date and no date range, not after the publication date and at most 31 days before it. Nothing else is used: no "oggi"/"ieri" resolution, no dateline, no date from a sentence (a test on verb + date sentences found dates of earlier or future events). Result: **680 extracted** (661 equal to the publication date, 19 one to 30 days before), 1,091 none; NULL with a status: 13 several dates, 2 date ranges ("16 - 18 ottobre 2025"), 8 after publication and 5 one year before (caption errors, not corrected). Sample (`s05_event_dates.csv`): `tavolo-carburanti-presentate-alle-associazioni-di-categoria-...` published 2024-05-15, caption "Roma, 15 maggio 2024" → 2024-05-15; `attrazione-investimenti-esteri-missione-italia-usa-a-washington` 2025-10-27, caption "16 - 18 ottobre 2025" → NULL (`ambiguous_date_range`); `beko-tavolo-di-verifica-al-mimit-sul-piano-industriale` 2026-10-08, caption 9 ottobre 2026 → NULL (`rejected_after_publication`). A caption dates the photographs: `event_date` is the publisher's statement, never a forecasting time (only `published_date` is).

**Relevance v1 vs v2 proposal (OP-012).**

| v1 \ v2 | fuel | energy | not_relevant | v1 total |
| --- | ---: | ---: | ---: | ---: |
| fuel | 66 | 0 | 8 | 74 |
| energy | 0 | 39 | 397 | 436 |
| not_relevant | 0 | 0 | 1,289 | 1,289 |
| **v2 total** | 66 | 39 | 1,694 | 1,799 |

The 8 `fuel → not_relevant` items match only "biocarburanti" (7 also have energy terms only in the body); the 397 `energy → not_relevant` items match energy terms only in the body. No tag holds an energy term, so v2 energy is title-only in practice. The new sample covers the five non-empty transitions (4 each, ordered by SHA-256 of `s05:` + URL, excluding the 20 S04 sample items): the owner marks `owner_class` in both samples and chooses v1, v2 or a later version.

**Corrections.** [corrections.json](corrections.json) exists with 0 entries: no discrepancy has independent evidence of a replacement value (OP-005 and OP-007 are not reconstructed; OP-006 and D10 are owner decisions; act-link statuses and relevance are derived fields).

**Gate.** All S05 hard checks pass, with the open items OP-005, OP-006, OP-007, OP-010 and OP-012 documented and restricted to their rows or fields. The dataset is not yet a Validated Dataset (that gate needs S06); OP-006 and D10 stay open for the owner and do not block S06 normalization, which keeps both relevance versions and `published_at_precision = day`. *(Both settled by [D15](../S05_OFFICIAL_PRESS_DECISIONS_20261204.md), 2026-12-04.)*

## Normalization (S06, 2026-12-04)

Script: [normalize_official_press.py](normalize_official_press.py) (`normalize`, `selftest`; run with `python -I`, offline; exit code 1 and no export written if a check fails). It re-reads every item page through its manifest row (re-hashed), re-parses it with the S04 parser to get the body text, and joins the S04/S05 outputs. Owner decisions applied: [D14](../S03_OFFICIAL_PRESS_STORAGE_DECISION_20261204.md) (raw pages are release assets) and [D15](../S05_OFFICIAL_PRESS_DECISIONS_20261204.md) (day precision, next-day availability, relevance v2 adopted with v1 kept, `event_date_rule_v1`, confirmed links only). **No correction applied**: [corrections.json](corrections.json) has 0 entries (the script applies exact-key entries only, each with its issue ID in [DISCREPANCIES.md](DISCREPANCIES.md) and the original value it replaces). Exports are written to a temporary file and renamed. No database, no DDL; `raw/` is not written.

| Export (`processed/`) | Rows | SHA-256 | Content |
| --- | ---: | --- | --- |
| [news_events.csv](processed/news_events.csv) | 1,799 | `bc554fed7150b6fc135a9a26230e26dcb4582ddbf7a27008b781a976068ff10a` | One row per press item (2022-10-22 to 2026-12-04). Source fields verbatim in the original Italian; `published_at_precision = day`; `event_date` set for 680 items, NULL for 1,119 with its status (none 1,091, ambiguous_multiple_dates 13, rejected_after_publication 8, rejected_lag_over_31_days 5, ambiguous_date_range 2) |
| [news_event_act_links.csv](processed/news_event_act_links.csv) | 7 | `68b2d9cf6366908f45b032eaf18aa3789e2a4b094a1154bb90cfcfa86ca50ab7` | Only the `confirmed` S05 link rows (D15), with evidence basis and evidence; target = one `policy_events` row (`policy-timeline` 1, Category 2 `ev-incentives` 5, `charging-grants` 1). No date column: effective dates are read from the linked event, never from press text |
| [news_event_relevance.csv](processed/news_event_relevance.csv) | 3,598 | `31d2b886d81c473e1212ced93f91b52942ed8fe2492bc39fd384b4fd88e69a0c` | 1,799 items × 2 rule versions. v1 (`is_adopted_rule = 0`): fuel 74, energy 436, not_relevant 1,289; **v2, adopted** (`is_adopted_rule = 1`): fuel 66, energy 39, not_relevant 1,694; `owner_review = not_reviewed` (D15: samples not filled in) |
| [source_snapshots.csv](processed/source_snapshots.csv) | 1,889 | `3e417feb4468b4e908480169801f26e64706ff475c5294967b1c45665fc70034` | One row per stored file used: 1,799 item pages + 90 listing pages; SHA-256, URL, `retrieved_at` (UTC), manifest, and the release asset (tag `official-press-raw-20261204`, name, asset ID, archive SHA-256) |
| [s06_quality_report.json](processed/s06_quality_report.json) | — | `8cce95ad4d8474b65c61836962ad1eae63d8aa82ec15fa3c9e300c5655ffe36f` | Checks N00-N11, counts, export hashes |

**Column mapping (SQL types for S07; logical design of S04, additions marked S06).**

| Table | Column | SQL type | Source / rule |
| --- | --- | --- | --- |
| `news_events` | `source_id` | varchar(64) | `EVENTS_AND_NEWS__OFFICIAL_PRESS` |
| | `source_snapshot_sha256` | char(64) | SHA-256 of the item page (FK with `source_id` to `wds.source_snapshots`) |
| | `publisher` | nvarchar(128) | `Ministero delle Imprese e del Made in Italy` (D8/D9) |
| | `publisher_country` (S06) | char(2) | `IT` (S01 geography: publisher jurisdiction, national level) |
| | `item_url` | nvarchar(1024) | requested URL = `og:url` (max 253) |
| | `source_item_id` | int | Joomla article id |
| | `title` | nvarchar(1024) | `h1` verbatim (max 203) |
| | `body_text` | nvarchar(max) | `articleBody`, tags stripped, verbatim Italian; SHA-256 equals S04 `body_text_sha256` |
| | `body_utf8_valid` (S06) | bit | 0 only for the OP-005 page |
| | `section`, `tags` | nvarchar(128), nvarchar(512) | breadcrumb and "Argomenti" as shown (max 14 / 61) |
| | `attachment_urls` | nvarchar(max) | as linked, not downloaded (max 626) |
| | `published_text` | nvarchar(64) | visible date text verbatim |
| | `published_date` | date | parsed from `published_text` (Europe/Rome calendar date) |
| | `published_at_source` | varchar(32) | `datetime` attribute verbatim; not used for timing (D15) |
| | `published_at_precision` | varchar(8) | `day` (D15) |
| | `available_from_date` (S06, derived) | date | `published_date` + 1 day (D15) |
| | `modified_text`, `modified_at_source` | nvarchar(64), varchar(32) | "Ultima modifica" verbatim; empty for 1,769 items (OP-007) |
| | `listing_date`, `listing_snapshot_sha256` | date, char(64) | archive listing date and its page |
| | `event_date` | date NULL | `event_date_rule_v1` (OP-010, D15) |
| | `event_date_status`, `event_date_quoted`, `event_date_rule_version` (S06) | varchar(32), nvarchar(256), varchar(32) | from `s05_event_dates.csv` |
| | `snapshot_file` (S06) | nvarchar(500) | file name inside the snapshot folder (also in `source_snapshots.raw_file_path`) |
| `news_event_act_links` | `source_id`, `source_snapshot_sha256`, `item_url` | as above | FK to `news_events` |
| | `citation_where`, `citation_kind`, `quoted_text`, `act_key`, `match_basis` | varchar(16), varchar(16), nvarchar(512), varchar(64), varchar(64) | S04 citation, verbatim quote |
| | `linked_source_id`, `linked_source_snapshot_sha256`, `linked_event_code` | varchar(64), char(64), varchar(128) | FK to the 049 key `(source_id, source_snapshot_sha256, event_code)`; the SHA-256 column is an S06 addition the FK needs |
| | `linked_event_title`, `link_status`, `evidence_basis`, `evidence` | nvarchar(1024), varchar(16), varchar(64), nvarchar(max) | S05; `link_status` always `confirmed` |
| `news_event_relevance` | `source_id`, `source_snapshot_sha256`, `item_url`, `rule_version` | as above + varchar(32) | key; FK to `news_events` |
| | `rule_file_sha256` (S06), `is_adopted_rule` (S06) | char(64), bit | rule file hash; 1 only for `relevance_rules_v2` (D15) |
| | `relevance_class`, `fuel_terms`, `ignored_fuel_terms`, `energy_terms`, `energy_terms_body_only`, `matched_in`, `exclusion_reason`, `owner_review` | varchar(16), nvarchar(512) ×4, varchar(32), nvarchar(256), varchar(32) | S04 (v1) / S05 (v2); the two v2-only term columns are empty for v1 |
| `source_snapshots` (001) | `source_id`, `snapshot_sha256`, `raw_file_path`, `retrieved_at`, `published_at` | as 001 | `raw_file_path` repository-relative; `retrieved_at` UTC; `published_at` empty (the item date is in `news_events`) |
| | `url`, `kind`, `bytes`, `snapshot_manifest`, `release_tag`, `release_asset_name`, `release_asset_id`, `release_asset_sha256` | export-only lineage columns | not in 001; the S07 loader decides whether they go to a companion table |

Keys: `news_events` natural key `(source_id, publisher, item_url, published_date)` and PK `(source_id, source_snapshot_sha256, item_url)`; `news_event_act_links` key `(source_id, source_snapshot_sha256, item_url, act_key, linked_source_id, linked_event_code)`; `news_event_relevance` key `(source_id, source_snapshot_sha256, item_url, rule_version)`; `source_snapshots` PK `(source_id, snapshot_sha256)`.

**Leakage rule.** A forecasting or event-study feature may use an item only from `available_from_date` (the Europe/Rome day after `published_date`), never from `event_date`, `published_at_source`, `modified_*` or `listing_date`. `event_date` is the publisher's statement about the photographed event, not a release time. A legal effective date is read only from the linked `policy_events` row. One item has `available_from_date` 2026-12-05, after the acquisition day: this is the rule, not a data error.

| Check (in `normalize`) | Result 2026-12-04 |
| --- | --- |
| N00 S04/S05 inputs | All S04 and S05 outputs match the hashes in `s04_profile.json` and `s05_quality_report.json`; S05 `HARD CHECKS: PASS` |
| N01 row counts | 1,799 events = S04 items; 7 links = S05 `confirmed`; 3,598 relevance rows with v1/v2 classes equal to S05; `event_date` statuses equal to S05; 1,889 snapshot rows (1,799 items + 90 listings) |
| N02 keys | All five keys above unique (0 duplicates) |
| N03 foreign keys | Every link and relevance row has its `news_events` row; every event's item and listing SHA-256 is in `source_snapshots.csv`; every link resolves to exactly one `policy_events` row (source, SHA-256, event code) |
| N04 traceability | 1,889 of 1,889 snapshot rows are ok manifest rows and byte-identical members (SHA-256) of the uploaded release archives (assets 833831022 and 833831021), whose archive SHA-256 equals the D14 manifest |
| N05 verbatim | A fresh parse of the 1,799 pages equals 12 S04 source fields; `body_text` hash = `body_text_sha256` |
| N06 no future dates | No published, listing or event date after the Europe/Rome date of retrieval; no `event_date` after `published_date` |
| N07 availability | `available_from_date` = `published_date` + 1 day for all 1,799; precision `day` |
| N08 relevance / links | Only v2 adopted; exclusion reason exactly on `not_relevant`; every link `confirmed` with evidence; no date column in links |
| N09 event_date | Set only with status `extracted` and its quoted caption, rule `event_date_rule_v1` |
| N10 corrections | 0 applied |
| N11 determinism | A second build in the same run gives byte-identical exports |

`selftest`: **SELFTEST PASS** (next-day rule incl. year end, leap day and DST eve; event-code split; correction guard: refused without issue ID or with a wrong original, applied on exact key; CSV quoting). Run twice on 2026-12-04: **CHECKS: PASS** both times, all `processed/` files byte-identical across the two runs. Re-run after S06: `validate_official_press.py validate` **HARD CHECKS: PASS** (S05 files byte-identical), `acquire_official_press.py verify` **VERIFY PASS**, `package_release_assets.py verify` **VERIFY PASS**, all three selftests PASS.

**Gate.** S01-S06 are evidenced for the full acquired scope (all 1,799 MIMIT archive items, 2022-10-22 to 2026-12-04; earlier MISE releases not covered, D3). The dataset passes the **Validated Dataset** gate, with these restrictions kept on their rows or fields: OP-005 (one page with a missing character, `body_utf8_valid = 0`), OP-007 (30 items hold only the updated text), OP-010 (`event_date` is a caption statement, NULL where ambiguous), OP-011 (links are act-level), D15 (relevance classes are a keyword rule, not reviewed by a person). SQL integration (S07) has not started: nothing is deployed. *(S07 done on a disposable database, see the next section.)*

## Database integration (S07, 2026-12-04)

Owner decision [D16](../S06_OFFICIAL_PRESS_DECISIONS_20261204.md) (recorded before the DDL): registry status `ddl_defined` once the migration exists; the extra snapshot lineage columns go to a companion table in the same migration; the S06 SQL types are the base, to be proven on the disposable database.

**Migration** [071_news_events.sql](../../database/schema/071_news_events.sql) (SHA-256 `858d78d6a5b1d3cb3a8ba83c59bd691449f5a408511cb4218804a9aaad9cc73e`; next free number after 070, no collision; `-text` in `database/schema/.gitattributes` as 069/070). Additive: depends on 001 and 049 and changes neither; nothing is written to `wds.policy_events`.

| Object | Key and constraints |
| --- | --- |
| `wds.news_events` | PK `(source_id, source_snapshot_sha256, item_url)`; unique natural key `(source_id, publisher, item_url, published_date)`; FK item page and listing page to `wds.source_snapshots`; CHECK `published_at_precision = 'day'`, `available_from_date = published_date + 1 day`, `event_date` only with status `extracted`, its quoted caption and not after `published_date`, `modified_*` both or neither, non-empty URL/title/body/publisher |
| `wds.news_event_act_links` | PK `(source_id, source_snapshot_sha256, item_url, act_key, linked_source_id, linked_event_code)`; FK to `news_events`; FK `(linked_source_id, linked_source_snapshot_sha256, linked_event_code)` to the 049 key; CHECK `link_status = 'confirmed'` (D15), non-empty quote/evidence, linked source differs from this source |
| `wds.news_event_relevance` | PK `(source_id, source_snapshot_sha256, item_url, rule_version)`; FK to `news_events`; CHECK class in `fuel`/`energy`/`not_relevant`, exclusion reason exactly on `not_relevant`, hex rule hash; filtered unique index: one `is_adopted_rule = 1` row per item |
| `wds.news_snapshot_lineage` (D16) | PK `(source_id, snapshot_sha256)`, FK to `wds.source_snapshots`; `url`, `kind` (`item`/`listing`), `bytes`, `snapshot_manifest`, `release_tag`, `release_asset_name`, `release_asset_id`, `release_asset_sha256` |
| `wds.news_events_known_at(@as_of)`, `wds.news_event_relevance_known_at(@as_of)` | Items (and their adopted class) visible only from `available_from_date <= @as_of`; `event_date`, `published_at_source`, `modified_*`, `listing_date` and retrieval time are never filters |
| `wds.news_event_act_links_known_at(@as_of)` | A link is visible only when the item is available and the linked act's `public_known_date <= @as_of`; the act's effective date is returned from 049, never filtered on |

**Type change against the S06 proposal ([OP-013](DISCREPANCIES.md)).** `item_url` is `nvarchar(400)`, not `nvarchar(1024)`: with 1024 the keys exceed the 1,700-byte index key limit (the run's type probe prints SQL Server's warning, 2,176 bytes). The longest URL is 253 characters. The keys that contain `item_url` are `NONCLUSTERED` (over the 900-byte clustered limit). All other S06 types are used unchanged.

**Loader.** [build_loader_official_press.py](build_loader_official_press.py) generates `load_official_press_sqlserver.sql` (11,876,472 bytes, SHA-256 `18dfc6998d440898ee7606f2cb0408d3e39fe36312df8908f91ffaf2ae6f7e96`; byte-identical on two builds; not committed, `.gitignore`, as eu-sanctions). Inputs must be the S06 exports with the hashes of `s06_quality_report.json`; every snapshot row must be an ok row of a committed raw manifest (file, SHA-256, bytes, retrieval time, URL, kind). One transaction: registers the source, inserts missing rows of this source only, compares every stored row with the exports (`INTERSECT` under `Latin1_General_BIN2` plus `DATALENGTH` of every text column, the PT-016 lesson; empty CSV field = NULL), checks the counts and THROWs on any difference; it also THROWs if this source has any row in `wds.policy_events`.

**Run** ([run_sql_validation.sh](run_sql_validation.sh), [S07 checks](validate_official_press_s07.sql), [log](processed/S07_SQL_RUN.log)): disposable SQL Server 2022 (RTM-CU28) 16.0.4325.4 container, no published port, removed on exit (`MSSQL_SA_PASSWORD` passed by variable name only; no password or connection string in any file or log); server collation `SQL_Latin1_General_CP1_CI_AS`.
- 71 migrations applied in order; 071 applied a second time without error, its 30 objects unchanged.
- Baseline: the 16 Category 2 loaders, the certified policy-timeline loader (`c8dfc7ac…1f24`) and eu-sanctions loader (`525e59a3…ad54`), both checked against their certified SHA-256 (read only, not rebuilt); 19 Category 2 validators give exactly the 8 allowed B03D failures; policy-timeline 12/12 and eu-sanctions 14/14 S07 checks PASS.
- **Prerequisite and overlap check before loading:** 808 `policy_events` rows; each of the 7 link targets found exactly once, all loaded by other sources (`policy-timeline` `IT:26G00052:2.1`; `ev-incentives` `DD_20260727`, `DPCM_20240520` ×2, `LAW_20201230_178`, `LAW_20211230_234`; `charging-grants` `DD_20240612`); 0 official-press rows in `wds.policy_events`, before and after. Nothing is loaded into `policy_events`.
- Loader pass 1 inserts 1,889 snapshots, 1,889 lineage rows, 1,799 events, 7 links, 3,598 relevance rows; **pass 2 inserts 0** in every table.
- 13/13 S07 checks PASS: row counts equal to the exports; PK and natural key unique (also URL and page SHA-256); all FK and CHECK constraints trusted; 071 constraints and functions present; every link joins its item and one 049 row (policy-timeline 1, ev-incentives 5, charging-grants 1); relevance 2 versions per item, only v2 adopted, classes v1 74/436/1,289 and v2 66/39/1,694; day precision, next-day availability, dates 2022-10-22..2026-12-04 (1 item available 2026-12-05); 680 `event_date`, none after publication; every item and listing page registered with its lineage (1,799 item, 90 listing); on every publication date and the day after, `news_events_known_at` and `news_event_relevance_known_at` return exactly the items published before that day, and no link is visible before both its item and its act.
- Category 2, policy-timeline and eu-sanctions validator results, row checksums of all other sources, all 808 `policy_events` rows and the 051/069/070 module definitions unchanged after the load; official-press rows unchanged after all 18 baseline loaders ran again.
- Full round trip: all 1,799 titles and bodies (SHA-256 of UTF-16LE, body length) and the 7 evidence texts equal to the CSVs.
- Negative checks, each rejected for the expected reason: 0 trailing space in a title (loader THROWs and rolls back; `trailing space ignored by INTERSECT: yes`); 1 duplicate key; 2 duplicate natural key under another snapshot (`UQ_news_events_natural`); 3 link to a missing act (`FK_news_event_act_links_act`); 4 relevance row without item; 5 same-day availability; 6 precision other than `day`; 7 `event_date` after publication; 8 second adopted rule; 9 link status other than `confirmed`; 10 lineage kind other than item/listing. The loader then reconciles with 0 inserts. `ALL CHECKS PASSED`.
- `initialize_schema.py` on a throwaway local clone with 071 added: PLAN_ONLY, 71 migrations, 138 batches (071: 8).

**Visibility of the links ([OP-014](DISCREPANCIES.md)).** `news_event_act_links_known_at('2026-12-05')` returns 6 of 7 links: the `charging-grants` act `DD_20240612` has no `public_known_date` in Category 2 (`public_date_basis = not_proven`), so the function never shows that link. Its row is loaded; nothing in Category 2 is changed.

**Gate.** S07 is evidenced: executed schema, population log and verified row counts on a disposable SQL Server 2022 database. The **Integrated Dataset** gate is **not yet passed**: it needs S08 (cross-dataset joins and leakage checks). *(S08 done, see the next section.)* No persistent database deployment is claimed, and the B03 integrated load does not include this source. Restrictions of S06 still apply (OP-005, OP-007, OP-010, OP-011, D15), plus OP-014.

## Integration and analytical validation (S08, 2026-12-04)

Approved by the owner on 2026-12-04 ("vai prossimo passo"). Join partners: `policy-timeline` and `eu-sanctions` (certified, loaded read only by their certified loaders), the Category 2 acts of the 7 links, and MASE monthly prices.

**New object, migration [072_official_press_monthly_view.sql](../../database/schema/072_official_press_monthly_view.sql)** (SHA-256 `565e4d5d3b39628549680fd071f62fa9292332950350589928f67ad1f6d9fe84`; next free number after 071, no collision; `-text` in `database/schema/.gitattributes`). Additive: one view; no table, row or earlier object changes (071 stays `858d78d6…cc73e`; 049/069/070 untouched).
- `wds.v_official_press_monthly_mase`: one row per MASE monthly price row (740). Adopted relevance (v2) only, counted by `available_from_date` only: `fuel_items_prev_month` / `energy_items_prev_month` are the items published in the previous calendar month, all usable on the first day of the month; `last_relevant_published_date` is the latest fuel/energy item usable by then. The counts are **NULL** unless the whole previous month lies inside the acquired range (2022-10-22..2026-12-04): before the source starts there is no press, which is not zero press (D3). Covered: 94 rows (2022-12 to 2026-10, both fuels). The relevance classes are not split by fuel type, so both MASE fuel rows of a month carry the same counts.
- The 071 functions are reused unchanged: `news_events_known_at`, `news_event_relevance_known_at`, `news_event_act_links_known_at`.
- `initialize_schema.py` on a throwaway local clone with 071 and 072 added: **PLAN_ONLY, 72 migrations, 139 batches** (072: 1), 001-072 contiguous.

**Run:** [run_sql_validation.sh](run_sql_validation.sh) now takes `s07` (default, unchanged steps) or `s08`; `./run_sql_validation.sh s08`, exit 0, 2026-12-04T21:28:55Z-21:32:06Z. Log [processed/S08_SQL_RUN.log](processed/S08_SQL_RUN.log) (SHA-256 `6e72845ad3986a64f7798df1b12148773e784da45ca963f7365968824697e61d`, 291 lines). Disposable SQL Server 2022 (RTM-CU28) container, no published port, removed on exit; `MSSQL_SA_PASSWORD` generated per run and passed by name only (0 occurrences in the log, no container left). Checks: [validate_official_press_s08.sql](validate_official_press_s08.sql) (`8527b240…4004`); runner `e8a09ab4…ecc`. Two earlier attempts the same evening stopped with exit 1 and are not evidence: a T-SQL aggregate error in diagnostic D3 (Msg 8124, fixed) and a state comparison that counted the Brent source row registered by the partner loader as a change (the Brent registration is now left out of that comparison; the partner loader checks its own rows).

The log holds, in order:
1. **The full S07 proof again, now with 72 migrations**: loader build `18dfc699…7e96` (unchanged), 071 applied twice (30 objects unchanged), the 18 baseline loaders, the same 8 allowed Category 2 B03D failures, policy-timeline 12/12 and eu-sanctions 14/14 S07 checks, 7 of 7 link targets found once (808 `policy_events` rows, 0 of this source), loader pass 1 = 1,889 / 1,889 / 1,799 / 7 / 3,598, pass 2 = 0 everywhere, **13/13 S07 checks PASS**, other sources unchanged, official-press rows unchanged after the 18 loaders, round trip of 1,806 rows. No regression.
2. **Partners:** the eu-sanctions S08 loader (`bbe7528a…e028`, certified in its CERTIFICATION.md) twice: Brent 9,132 and MASE 740, then 0 and 0; the policy-timeline MASE loader (`e7ec6eed…0b6a`, certified) inserts 0 and its own comparison of all 740 rows passes, so both certified MASE loaders hold the same rows.
3. 072 applied a second time: definition unchanged.
4. **15/15 S08 checks PASS** (table below) and diagnostics D1-D5.
5. The view equals values computed independently in Python from `news_events.csv`, `news_event_relevance.csv` and the MASE CSV read from Git HEAD, for **all 740 rows** (94 covered; 62 with a fuel item in the previous month).
6. policy-timeline S08 **8/8** and eu-sanctions S08 **10/10** PASS with official-press and 072 present.
7. Other sources' validator results, row checksums, all `policy_events` rows, the 051/069/070 objects and the official-press rows unchanged after S08.
8. The 11 S07 negative checks again, then the loader reconciles with 0 inserts: `ALL CHECKS PASSED`.

| S08 check | Result |
| --- | --- |
| MASE monthly 740 rows loaded | PASS |
| As-of dates: every calendar day 2022-10-21..2026-12-06 (1,508 days), which contains every `published_date` and every next day | PASS |
| `news_events_known_at`: on every day d no row with `available_from_date > d`, and the count equals an independent count of items with `published_date < d` | PASS |
| `news_event_relevance_known_at`: same, only `relevance_rules_v2` rows, and the fuel/energy count equals the independent count | PASS |
| `news_event_act_links_known_at`: on every day no link whose item is not yet available or whose act `public_known_date` is NULL or later; count equals an independent count | PASS |
| Bounds: 0 items on 2022-10-22, 1,798 on 2026-12-04, 1,799 on 2026-12-05; 6 of 7 links on 2026-12-05 and on 9999-12-31 (OP-014) | PASS |
| Times separate (published, available, event, retrieval columns); `event_date <= published_date < available_from_date`; retrieval not before publication; the verbatim `datetime` attribute has `published_date` as its local date in 1,799 of 1,799 and lies before retrieval | PASS |
| Negative: a same-day read (`published_date <= d`) is detected as a leak | PASS |
| Negative: a read by `event_date` is detected | PASS |
| Negative: a link read without the act's public date is detected | PASS |
| Negative: a monthly count of items published inside the month itself is detected | PASS |
| View: one row per MASE monthly row (740, each joins its price row) | PASS |
| View: no item usable after the month start; previous-month counts equal an independent recount by `published_date` | PASS |
| View: NULL exactly outside coverage; 94 covered rows from 2022-12-01 | PASS |
| RQ1: the 7 links resolve to one act each and are all classified | PASS |

**Next-day rule (S01 "unless S08 proves a safer rule").** The source's own timestamp (the markup attribute, not shown on the page) always falls on the visible publication date, so availability from the next day is never earlier than the source's own time. No safer rule is needed for publication time. The text of updated items is a different matter (OP-015 below).

**RQ1 by linked act (D1; act-level links, OP-011; descriptive).** Position of the press date against the act's `public_known_date` in 049:

| Press item (published) | Act (linked source) | Act public date (basis) | Act effective | Position |
| --- | --- | --- | --- | --- |
| 2023-12-13 | L. 234/2021 (ev-incentives) | 2021-12-31 (PUBLICATION_STATED) | 2022-01-01 | press follows, 712 days |
| 2024-05-25 | DPCM 20 maggio 2024 (ev-incentives) | 2024-05-25 (PUBLICATION_STATED) | 2024-05-25 | same day |
| 2024-05-25 | L. 178/2020 (ev-incentives) | 2020-12-30 (PUBLICATION_STATED) | 2021-01-01 | press follows, 1,242 days |
| 2024-06-26 | DPCM 20 maggio 2024 (ev-incentives) | 2024-05-25 | 2024-05-25 | press follows, 32 days |
| 2025-04-18 | DD 12 giugno 2024 (charging-grants) | NULL (`not_proven`) | — | not classifiable (OP-014) |
| 2026-07-28 | DD 27 luglio 2026 (ev-incentives) | 2026-07-28 (PUBLICATION_STATED, no Gazzetta date) | — | same day |
| 2026-08-06 | DL 33/2026 art. 2 (policy-timeline) | 2026-03-18 (OFFICIAL_JOURNAL) | 2026-03-19 | press follows, 141 days |

Result: **0 precede, 2 same day, 4 follow, 1 not classifiable.** Only one link reaches `policy-timeline` and none `eu-sanctions`, so RQ1 by citation rests on 6 classifiable links; old acts cited years later (L. 178/2020, L. 234/2021) are background references, not announcements.

**RQ1 by date window (D2, D3; publication dates only; descriptive, no causal claim).** Adopted fuel (66) and energy (39) items against acts published within ±W days (policy-timeline: one date per act, the earliest article date; eu-sanctions: one row per act). `not_relevant` items are the chance baseline.

| Window | Acts | Item class | Items | Items with an act in window | Pairs: press precedes / same day / follows |
| --- | --- | --- | ---: | ---: | --- |
| ±7 days | policy-timeline | fuel | 66 | 12 (18%) | 5 / 0 / 7 |
| ±7 days | policy-timeline | energy | 39 | 2 (5%) | 1 / 0 / 1 |
| ±7 days | policy-timeline | not_relevant | 1,694 | 150 (9%) | 75 / 14 / 71 |
| ±7 days | eu-sanctions | fuel | 66 | 30 (45%) | 49 / 8 / 38 |
| ±7 days | eu-sanctions | energy | 39 | 23 (59%) | 24 / 3 / 27 |
| ±7 days | eu-sanctions | not_relevant | 1,694 | 861 (51%) | 1,076 / 201 / 1,001 |
| ±30 days | policy-timeline | fuel | 66 | 29 (44%) | 17 / 0 / 20 |
| ±30 days | policy-timeline | energy | 39 | 7 (18%) | 4 / 0 / 5 |
| ±30 days | policy-timeline | not_relevant | 1,694 | 426 (25%) | 268 / 14 / 295 |
| ±30 days | eu-sanctions | fuel | 66 | 60 (91%) | 194 / 8 / 132 |
| ±30 days | eu-sanctions | energy | 39 | 37 (95%) | 93 / 3 / 95 |
| ±30 days | eu-sanctions | not_relevant | 1,694 | 1,598 (94%) | 4,377 / 201 / 3,859 |

Act side (D3, ±7 days, acts published 2022-10-22..2026-12-04): policy-timeline 9 acts, 7 with a fuel/energy item nearby (5 with one before, 0 on the day, 5 after); eu-sanctions 120 acts, 80 with one (55 before, 11 on the day, 49 after).

Reading: fuel items lie near a policy-timeline act about twice as often as `not_relevant` items (18% vs 9% at ±7 days, 44% vs 25% at ±30), and as often before as after the Gazzetta date. Near eu-sanctions acts, relevant items are **no more frequent than the baseline** (EU acts are dense: about half of all items lie within 7 days of one), so date proximity says nothing about sanctions here. No item is matched to an act by date alone; these counts are not links.

**MASE monthly view (D5).** 47 covered months per fuel (2022-12 to 2026-10): 60 fuel and 37 energy items in the previous month in total, 31 months with at least one fuel item. The view is a feature table for RQ2; no price relation is estimated at S08.

**Restrictions on S08 use:**
- **OP-014, provisional default (NOT an owner decision):** the link to `charging-grants` `DD_20240612` (Category 2 `public_known_date` NULL, `not_proven`) stays loaded and stays invisible in `news_event_act_links_known_at` at every date; Category 2 is not changed. To be confirmed by the owner.
- **OP-015 (new):** 30 items were updated after publication (OP-007) and the stored text is the version at retrieval. 5 of them are adopted fuel/energy items (1 energy, 4 fuel, updated 1 to 53 days after publication), including the items of two links (DPCM 20 maggio 2024, updated after 2 days; DL 33/2026, after 53 days). For these items the title, publication date and availability are sound, but body-derived fields (relevance class, cited act) may come from text that was not public on `available_from_date`. The as-of objects do not mark them.
- Earlier restrictions stay: OP-005, OP-007, OP-010, OP-011, D15 (keyword relevance, not reviewed by a person).

**Gate.** S08 is evidenced: derived analysis view, join tests with policy-timeline, eu-sanctions, Category 2 acts and MASE monthly, and leakage checks with negative controls on a disposable SQL Server 2022 database. With S07, the dataset passes the **Integrated Dataset** gate, **with restrictions** OP-014 (one link never visible, provisional default) and OP-015 (updated texts), plus those of S06. No persistent deployment is claimed, and the B03 integrated load does not include this source. S09 (certification) has not started. *(S09 done, see the next section.)*

## Certification (S09, 2026-12-04)

**S09 · Analysis Ready, version `official-press-S09-v1`**, for 1,769 of 1,799 items, 3 of 7 act links and the 1,769 adopted (v2) relevance rows of those items, with the exclusions, restrictions and limits in [CERTIFICATION.md](CERTIFICATION.md). Scope fixed by owner decision [D17](../S08_OFFICIAL_PRESS_DECISIONS_20261204.md).

Regression rerun on 2026-12-04:
- `acquire_official_press.py verify` and `selftest`, `package_release_assets.py verify`, `profile_official_press.py selftest`, `validate_official_press.py selftest` and `validate` (HARD CHECKS: PASS), `normalize_official_press.py selftest` and `normalize` (CHECKS: PASS): all pass; every file of `processed/`, the scripts, rule files and manifests byte-identical before and after. GitHub digests of the 4 release assets (read with `gh api`, no upload) equal [manifest/github_release_assets.json](manifest/github_release_assets.json).
- `run_sql_validation.sh s07` and `s08`, each in a fresh disposable SQL Server 2022 (RTM-CU28) container, `MSSQL_SA_PASSWORD` generated per run (0 occurrences in the logs), containers removed. Both exit 0 with ALL CHECKS PASSED: 13/13 S07, 15/15 S08 checks, loader pass 2 inserts 0.
  - [S07 log](processed/S07_SQL_RUN.log) (`1610cbad…020b`) is now produced with **72 migrations** (072 exists since S08). It differs from the S07-stage log only in `applied 72 migrations` and the `module_definitions_051_069_070` state row (72 modules, the 072 view included; unchanged before and after the load).
  - [S08 log](processed/S08_SQL_RUN.log) byte-identical to the S08-stage log (`6e72845a…1d`).

**Certified rows ([OP-014, OP-015](DISCREPANCIES.md)).** [certify_official_press.py](certify_official_press.py) (`selftest` PASS) writes [processed/s09_certified_rows.csv](processed/s09_certified_rows.csv) (5,404 rows, `88fb9bd5…05f9`, byte-identical over two runs). Excluded: the 30 items with an "Ultima modifica" block (OP-015, option b; count checked against the S04 `modified_text` and S05 Q08), their adopted relevance rows and 3 links; the link to `charging-grants` `DD_20240612` (OP-014); the 1,799 `relevance_rules_v1` rows (not the adopted rule, D15). Certified v2 classes: fuel 62, energy 38, not_relevant 1,669. No certified link reaches `policy-timeline` (its only link, DL 33/2026, sits on an excluded item). Rows stay loaded; no migration, column or correction was added.

The discrepancy decisions OP-001 to OP-015 were reviewed. No correction is applied. OP-005, OP-007, OP-010, OP-011 and D15 stay as restrictions; OP-014 and OP-015 as exclusions. The human review section of the certificate is left for the owner.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [CERTIFICATION.md](CERTIFICATION.md) | S09 certificate `official-press-S09-v1`: certified rows, exclusions, restrictions, reproduction, version fingerprints, human review (for the owner) |
| [acquire_official_press.py](acquire_official_press.py) | S03 acquisition and offline `verify` / `selftest` |
| [profile_official_press.py](profile_official_press.py) | S04 profile (`profile`) and parser `selftest`, offline |
| [relevance_rules_v1.json](relevance_rules_v1.json) | Versioned D10 keyword rule (derived relevance class) |
| [relevance_rules_v2.json](relevance_rules_v2.json) | D10 rule written at S05 (energy only in title/tags, biofuel-only fuel ignored); **adopted** by owner decision D15 (v1 kept as the earlier version) |
| [validate_official_press.py](validate_official_press.py) | S05 quality checks, act-link verification, event-date rule, relevance v1/v2 comparison (`validate`, `selftest`), offline |
| [normalize_official_press.py](normalize_official_press.py) | S06 SQL-ready exports and their checks (`normalize`, `selftest`), offline |
| [package_release_assets.py](package_release_assets.py) | D14 deterministic release archives (`pack`, `verify`) |
| [build_loader_official_press.py](build_loader_official_press.py) | S07: generates the transactional loader `load_official_press_sqlserver.sql` (not committed; SHA-256 in the S07 log) |
| [validate_official_press_s07.sql](validate_official_press_s07.sql) | S07 SQL checks (13, PASS/FAIL, THROW on failure) |
| [validate_official_press_s08.sql](validate_official_press_s08.sql) | S08 SQL checks (15, PASS/FAIL, THROW on failure) and diagnostics D1-D5 (RQ1 joins, updated items, monthly view) |
| [certify_official_press.py](certify_official_press.py) → `processed/s09_certified_rows.csv` | S09 certified-row list (`certify`, `selftest`; OP-014, OP-015, D15, D17), offline |
| [run_sql_validation.sh](run_sql_validation.sh) | `s07` (default) / `s08` proof in a disposable SQL Server 2022 container; writes `processed/S07_SQL_RUN.log` / `processed/S08_SQL_RUN.log` |
| [manifest/github_release_assets.json](manifest/github_release_assets.json) | D14 release assets: SHA-256, size, asset ID per raw snapshot folder |
| [corrections.json](corrections.json) | Exact-key corrections of processed outputs; empty at S05 and S06 (none applied) |
| `processed/` | S04 profile outputs (`s04_*.csv`, `s04_profile.json`); S05 checks and derived files (`s05_*.csv`, `s05_quality_report.json`); S06 SQL-ready exports (`news_events.csv`, `news_event_act_links.csv`, `news_event_relevance.csv`, `source_snapshots.csv`) and `s06_quality_report.json`; S07 `S07_SQL_RUN.log`; S08 `S08_SQL_RUN.log` (both regenerated at S09); S09 `s09_certified_rows.csv` |
| `raw/` | Immutable snapshots and their `SNAPSHOT_MANIFEST_*.csv` (SHA-256, bytes, HTTP status, retrieval time per file); the snapshot folders are GitHub Release assets (D14), only the manifests are committed |
| `.gitattributes` | Keeps raw bytes and every file fingerprinted in CERTIFICATION.md unchanged in Git (no line-ending conversion) |
| `.gitignore` | Raw snapshot folders and release archives (D14) and the generated S07 loader are not committed; `processed/*.log` is kept |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** publisher, published timestamp, policy/market announcement, authoritative URL.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `EVENTS_AND_NEWS__OFFICIAL_PRESS` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.news_events` + `wds.news_event_act_links` + `wds.news_event_relevance` + `wds.news_snapshot_lineage` — **DDL defined** ([071](../../database/schema/071_news_events.sql), S07 2026-12-04; see "Database integration (S07)"); **S09 certified** `official-press-S09-v1` for 1,769 items / 3 links / 1,769 adopted relevance rows ([certificate](CERTIFICATION.md)) |
| Natural record key | `(source_id, publisher, item_url, published_date)`; primary key `(source_id, source_snapshot_sha256, item_url)` |
| Proposed fields | See the S04 column table: verbatim title, body, section, tags, attachments, published/modified text and attribute, listing date; derived links and relevance in separate entities |
| Source lineage | Preserve `source_id`, `source_snapshot_sha256`, original URL and source publication time |
| Database state | S07 and S08 verified on a **disposable** SQL Server 2022 database only ([S07 log](processed/S07_SQL_RUN.log), [S08 log](processed/S08_SQL_RUN.log); both rerun at S09 2026-12-04); certified rows by `processed/s09_certified_rows.csv`, not by a database column; S08 view `wds.v_official_press_monthly_mase` ([072](../../database/schema/072_official_press_monthly_view.sql)); no persistent deployment; see [ER inventory](../../database/ER.md) |

Maintain separate publication, real-world event and legal effective dates; never treat duplicate syndicated reports as independent events.

## Integration

Announcements, official statements, press conferences, legislative explanations. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
