# Normattiva/Gazzetta policy event ledger

[Project](../../../README.md) · [Phase 01](../../README.md) · [Events, News & Geopolitical Shocks](../README.md) · **policy-timeline**

**Post-S09 reviewed (2026-12-05):** version `policy-timeline-S09-v1+post-s09-r1` adds 57 events and 88 rate phrases (original article versions, companion source `EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY`), loaded and verified in SQL (P06); `policy-timeline-S09-v1` unchanged. View fix PT-018 (migration 077). [Post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md).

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

### Candidate rule extended by decision D7 (settled 2026-12-04)

D7 is an owner decision, recorded in the [S02 addendum](../S02_POLICY_TIMELINE_ADDENDUM_20261204.md).
- An act outside the four fixed title searches is admitted as a candidate when a MASE excise change points to it, that is, when it is a lead in [`processed/s08_mase_excise_gap_review.csv`](processed/s08_mase_excise_gap_review.csv).
- Its articles still become events only if they pass the D4 scope test.
- Method and D6 limits are unchanged.

## Acquisition (S03, 2026-12-03)

Script: [acquire_policy_timeline.py](acquire_policy_timeline.py) (`acquire`, `acquire-candidates`, `acquire-retry`, `lookup-l79`, `verify`). Normattiva Open Data synchronous endpoints only; no request to the Gazzetta Ufficiale or ADM; no block was met.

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

### Targeted re-acquisition (S03, 2026-12-04)

The manifests showed 6 article requests that had failed with a non-404 answer and were never stored later (PT-004, PT-007, PT-009). Each failure had been counted as an end-of-act miss, so the act could have been cut short. `acquire-retry` re-sends these requests and keeps probing until two consecutive 404s, without re-requesting articles already stored. It then runs the L. 79/2022 lookup (PT-005).

| Snapshot | Manifest | Rows | Stored | Not stored |
| --- | --- | ---: | ---: | --- |
| `raw/20261204T100841Z/` | none ([PT-010](DISCREPANCIES.md)) | - | 10 files | First run crashed before writing its manifest; kept as received, **superseded**, not used |
| `raw/20261204T101201Z/` | [SNAPSHOT_MANIFEST_20261204T101201Z.csv](raw/SNAPSHOT_MANIFEST_20261204T101201Z.csv) | 19 | 5: `095G0523` art. 49.1, `000G0325` art. 4.1, 3 lookup pages | 14 HTTP 404 (end-of-act probes) |
| `raw/20261204T101618Z/` | [SNAPSHOT_MANIFEST_20261204T101618Z.csv](raw/SNAPSHOT_MANIFEST_20261204T101618Z.csv) | 7 | 7: 1 exact lookup (`ricerca/avanzata`), 5 pages of the S02 probe "rideterminazione delle aliquote di accisa", article 1 of L. 79/2022 (lookup evidence); kinds `it_lookup` / `it_lookup_article`, not profiled | none |
| `raw/20261204T112556Z/` | [SNAPSHOT_MANIFEST_20261204T112556Z.csv](raw/SNAPSHOT_MANIFEST_20261204T112556Z.csv) | 7 | 1: DL 262/2006 art. 2.1 (PT-014) | 6 HTTP 404 |
| `raw/20261204T111220Z/` | [SNAPSHOT_MANIFEST_20261204T111220Z.csv](raw/SNAPSHOT_MANIFEST_20261204T111220Z.csv) | 397 | 211: 10 lookups, 196 article JSON files of 11 acts, 5 probes (`it_probe`, not profiled) | 183 HTTP 404 (end-of-act probes), 3 HTTP 500 (DL 262/2006 art. 2.1, DL 201/2011 art. 3.2, one probe); see "Gap-lead acquisition" below |

- Result: 2 articles recovered. The other 4 requests now answer 404: `076U0118` ends at article 2, and L. 79/2026, L. 166/2026 and L. 202/2026 have article 1 only. No act was cut short: `095G0523` ends at article 68 and `000G0325` at article 10.
- In `20261204T101201Z`, L. 79/2022 was not found: the text "conversione decreto-legge 30 aprile 2022, n. 36" gives 2,017 hits, newest first, and the 3 pages stored reach only 2025.
- L. 79/2022 (PT-005) found with `acquire_policy_timeline.py lookup-l79` (`20261204T101618Z`): an exact type/number/year query on `ricerca/avanzata` (fields as sent by the dati.normattiva.it client) returns one act, `22G00091`, GU n. 150 of 2022-06-29, the conversion of DL 36/2022 (PNRR). Its title and article 1 name no fuel or excise term, so it is out of D4 scope and its articles are not stored. The re-run S02 probe (243 acts) contains L. 79/2022 and not L. 79/2026, so the S02 entry was correct.
- `verify` (2026-12-04): **VERIFY PASS** on all six manifests after `20261204T101201Z`, and on all seven after `20261204T101618Z`.
- S04-S06 were rerun with this snapshot included; see "S04-S06 rerun after the targeted S03" below.

### Gap-lead acquisition (S03, 2026-12-04, decision D7)

Run with `acquire_policy_timeline.py acquire-gap-acts`. It made a new snapshot, `raw/20261204T111220Z/` ([manifest](raw/SNAPSHOT_MANIFEST_20261204T111220Z.csv), SHA-256 `525aaf9fa7a020ce8e0fa79f8d464d11527019712c7eb05675022c80c30799b1`), from 2026-12-04T11:12:20Z to 11:22:43Z.
- **Volume:** 397 requests, 211 stored, 183 HTTP 404 and 3 HTTP 500.
- **Blocking:** no blocked answer (no 403, 409 or "Request Rejected"). Only Normattiva Open Data was used; no Gazzetta and no ADM.

**Exact lookups (`ricerca/avanzata`, type/number/year).** All 10 leads from `s08_mase_excise_gap_review.csv` were found. Every article of each was then stored, with continuation probing:

| Act | Codice | GU | Articles stored | Articles naming a fuel AND an excise term (D4 test, editorial notes excluded; evidence only, no event created) |
| --- | --- | --- | --- | --- |
| DL 201/2011 | `011G0247` | 2011-12-06 | 58 | 15.1: benzina 704.20, gasolio 593.20 EUR/1000 L (= MASE 2012-01) |
| DL 262/2006 | `006G0282` | 2006-10-03 | 47 | 1.1 (no rate); **art. 2.1 HTTP 500** ([PT-014](DISCREPANCIES.md)) |
| D.Lgs. 26/2007 | `007G0042` | 2007-03-22 | 9 | 1, 2, 3, 6, 7, 8. Art. 6.1: gasolio 423.00 EUR/1000 L (= MASE 2007-07) |
| DL 16/2005 | `005G0036` | 2005-02-21 | 2 | 1.1 comma 9: benzina 564, gasolio 413 EUR/1000 L (= MASE 2005-03) |
| DL 74/2012 | `012G0096` | 2012-06-07 | 29 | 2.1 comma 3: +2 cents/L to 31 Dec 2012, "disposta con provvedimento del direttore dell'Agenzia delle dogane" |
| L. 9/2014 | `14G00023` | 2014-02-21 | 1 | none (conversion article only) |
| L. 190/2014 | `14G00203` | 2014-12-29 | 1 | none in the stored text, which **ends at comma 100** ([PT-013](DISCREPANCIES.md)) |
| L. 549/1995 | `095G0612` | 1995-12-29 | 3 | 3.1 (regional share of the petrol excise, no national rate) |
| L. 350/2003 | `003G0383` | 2003-12-27 | 4 | 2.1 (no rate) |
| DL 355/2003 | `003G0388` | 2003-12-29 | 41 | 23.1: increase to 558.64 EUR/1000 L on benzina (= MASE 2004-02) |

**L. 244/2007 art. 1 ([PT-013](DISCREPANCIES.md)).**
- Re-acquired byte-identical to the 2026-12-03 copy (SHA-256 `aece32be…bc`), still ending at comma 100.
- Parameter probes: `versione: 1` returns the same bytes (field ignored); `sottoArticolo1: 1` returns HTTP 404; `progressivo: 1` returns HTTP 500.
- No Open Data request tested here returns commi 101 onward. The cause is not known. The server API documentation is not stored, so the probe fields are guesses.

**Allegato I of D.Lgs. 504/1995.**
- An act-level request, `idArticolo: 0`, and an `allegato: "I"` field all return article 1, byte-identical to the stored copy (SHA-256 `3bac198d…067b`). `idArticolo 0.2` returns HTTP 404.
- The free-text search "allegato I decreto legislativo 26 ottobre 1995, n. 504" returns 1,442 unrelated acts, newest first.
- The annex is **not reachable** through the Open Data requests tested ([PT-001](DISCREPANCIES.md)).

**Verify and next step.**
- **PT-014 retry.** Run with `acquire-retry --articles-only` (2026-12-04), which made the new snapshot `raw/20261204T112556Z/` ([manifest](raw/SNAPSHOT_MANIFEST_20261204T112556Z.csv), SHA-256 `1d1f4752b6e167ad048ed079d2561c31985a5b9016e0ae7271c31b0adc9fe136`), with 7 requests:
  - DL 262/2006 art. 2.1 is stored (HTTP 200, SHA-256 `f8a123cc…c753`). Its comma 57 sets gasolio to 416.00 EUR/1000 L, equal to MASE 2006-11;
  - DL 201/2011 art. 3.2 answers 404, so the earlier 500 came at the end of article 3;
  - continuation probes (2.2, 49, 50, 51, 52) answer 404.
- Two script changes for the retry:
  - in `acquire_policy_timeline.py`, a later 404 now clears an earlier non-404 failure, so articles already answered as absent are not retried;
  - `--articles-only` skips the L. 79/2022 lookup (PT-005 resolved).
- `verify` (2026-12-04): **VERIFY PASS** on all eight manifests, then on all nine after the retry.
- The new articles are not yet profiled, screened or normalized: the S04-S06 rerun is the next step.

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
| `gazette_publication_date`, `public_known_date` | GU date; `public_date_basis = 'OFFICIAL_JOURNAL'` (owner decision 2026-12-04, aligned with Category 2 Gazzetta/OJ rows; S04 draft label `gazette_publication`) |
| `effective_date`, `effective_evidence_sha256` | From the act's entry-into-force article (or a dated application clause of the provision), never from in-force-from; evidence = SHA-256 of that article JSON |
| others | NULL |

The natural key of S01 (source, act + article, jurisdiction `IT`, event date) is carried by `event_code` and the date columns, so the S01 open item on 049's key needs **no DDL change**. Retrieval time is `wds.source_snapshots.retrieved_at`.

**Companion entity (logical, DDL at S07): `wds.fuel_excise_rates`**, one row per product rate set by a provision: `source_id`, `source_snapshot_sha256`, `event_code` (FK to the event), `product_text` as printed (e.g. "benzina", "gasolio usato come carburante"), `rate_value`, `rate_unit` as printed (e.g. "euro per mille litri"), `valid_from`, `valid_to`, `quoted_text`. Key `(source_id, source_snapshot_sha256, event_code, product_text, valid_from)`. Values are kept as printed; derived EUR/litre values get explicit names in views.

**Category 2 overlap** is checked at S05 by act (URN/codice redazionale) against Category 2 `processed/*events*.csv`, before any load.

After the supplementary S03 the profile covers all snapshots except `20261203T221645Z`: 1,548 articles of 225 acts (no empty text). After the targeted S03 (`20261204T101201Z`): **1,550 articles of 225 acts** (D.Lgs. 504/1995 now 119 articles, DL 268/2000 now 11); see the rerun below.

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
| [processed/policy_events.csv](processed/policy_events.csv) (049 columns) | 276 | `453335a39f7c10a5045b0e55c1717fe744d77cb33a4c6435a5e133dc3fd43fa5` (was `1446f336…0102` with label `GAZZETTA_UFFICIALE`) |
| [processed/fuel_excise_rates.csv](processed/fuel_excise_rates.csv) | 380 | `d86b9b404ed727d0bee84224585fda07ab74f7fd05f61497cb90db98d3eed45b` |
| [processed/s06_article_screen.csv](processed/s06_article_screen.csv) (scope decision for every article) | 1,550 | `5ac4cdfdb78d9b8c2ca02c80e4710e6302e41ffdae34f7946110ee8d1eb095d1` (was 1,548, `ea492413…dee70`) |

- **Scope rule (D4):** an article is an event when its text, without Normattiva's editorial "AGGIORNAMENTO" notes, names a fuel AND an excise term, or an average-price display duty. 276 of 1,550 articles from 166 acts, GU 1971-05-12 to 2026-09-17 (1970s 26, 1980s 110, 1990s 51, 2000s 53, 2010s 12, 2020s 24). Excluded: 1,098 without a fuel term, 176 without an excise or display term. 115 in-scope articles also name a non-road use (heating, agriculture, aviation...); they are kept and flagged in `s06_article_screen.csv` (`non_road_terms`), not dropped.
- **event_type:** `excise_rate_change` 218, `excise_rate_reduction` 35, `excise_base_act_provision` 19 (D.Lgs. 504/1995), `conversion_law` 3, `price_display_obligation` 1 (DL 5/2023). Keyword rules, a screening label, not a legal classification.
- **Dates:** `document_date` = `enacted_date` = act date; `gazette_publication_date` = `public_known_date` = GU date, `public_date_basis` = `OFFICIAL_JOURNAL` (owner decision 2026-12-04: same label as the Category 2 Gazzetta/OJ rows in 049; until then `GAZZETTA_UFFICIALE`, same meaning), the only date for forecasting joins; `effective_date` = act-level entry into force from P3 with its evidence hash, for 110 events, NULL otherwise. Provision-specific application dates stay in the text.
- **`fuel_excise_rates` (deviation from the S04 design):** product and validity period cannot be read reliably from free text, so the export keeps each rate phrase as printed: `rate_value_as_printed`, `rate_unit_as_printed`, `context_as_printed`, keyed `(source_id, source_snapshot_sha256, event_code, rate_index)`; 380 phrases in 125 events. No unit conversion, no lire/euro conversion.
- Asserts: 049 primary key unique; `CK_policy_events_effective`; GU never before the act; every rate row has its event; every article has a scope decision.

### S04-S06 rerun after the targeted S03 (2026-12-04)

I reran profile, then validate, then normalize, using these six manifests: `SNAPSHOT_MANIFEST_20261203T221645Z.csv` (listed but skipped by the profiler, PT-003), `20261203T222504Z`, `20261203T232247Z`, `20261204T084536Z`, `20261204T085545Z` and `20261204T101201Z`. No manifest was added during the run. The orphan folder `20261204T100841Z` has no manifest and is not read (PT-010). `verify` PASS; **HARD CHECKS: PASS**; **ALL ASSERTIONS PASS**.

| Output | Rows before → after | SHA-256 before → after |
| --- | --- | --- |
| `s04_article_profile.csv` | 1,548 → 1,550 | `ae4af960…e624bb` → `646985425031cf11d71754cb18767b945f526bfc3ffdeb43c8d4413305231718` |
| `s04_search_hits.csv` | 1,121 (unchanged) | `009da1c6…eec6cbc` (unchanged) |
| `s05_act_checks.csv` | 225 (unchanged); `095G0523` 118 → 119 articles, `000G0325` 10 → 11 | `724308a3…c07fc00` → `842d3c9c2e23c19f6c646ef6f742ca2ebfc2bd43f81e517917856f19ad980be9` |
| `s05_candidate_acts.csv` | 216 (unchanged) | `4e8fc21f…38f7f` (unchanged) |
| `s06_article_screen.csv` | 1,548 → 1,550 | `ea492413…dee70` → `5ac4cdfd…095d1` |
| `policy_events.csv` | 276 (unchanged) | `1446f336…0102` (byte-identical) |
| `fuel_excise_rates.csv` | 380 (unchanged) | `d86b9b40…d45b` (byte-identical) |

- Neither recovered article is in D4 scope. `IT:095G0523:49.1` has no fuel term once the editorial notes are removed. `IT:000G0325:4.1` has no excise or display term, and its non-road term is "riscaldamento". The S05 results P2-P5 are unchanged (225 ok; P3 50/36/6/133; P4 0; P5 216 acquired).
- The 049 primary key is unique across 276 rows, and there are 0 `CK_policy_events_effective` violations.
- Rerun again after the PT-005 lookup (2026-12-04), with all seven manifests including `20261204T101618Z`: its rows are `it_lookup` / `it_lookup_article`, which the profiler re-hashes but does not profile. All seven `processed/` files are byte-identical to the hashes above; `verify` PASS, **HARD CHECKS: PASS**, **ALL ASSERTIONS PASS**.

### S04-S06 rerun after the gap-lead S03 (2026-12-04, decision D7)

Profile, validate and normalize were rerun over all manifests, including `20261204T111220Z` and `20261204T112556Z`. Only the existing scripts were used. No rule changed, and no event is inferred from MASE: every new row comes from stored article text.

| Output | Rows before → after | SHA-256 before → after |
| --- | --- | --- |
| `s04_article_profile.csv` | 1,550 → 1,746 (+197 new articles; 1 re-acquired copy, L. 244/2007 art. 1, byte-identical; 4 superseded copies) | `64698542…1718` → `1d7dc4a3…0a73` |
| `s04_search_hits.csv` | 1,121 (unchanged) | `009da1c6…6cbc` (unchanged) |
| `s05_act_checks.csv` | 225 → 235 | `842d3c9c…80be9` → `0668af09…a6300` |
| `s05_candidate_acts.csv` | 216 (unchanged; the title rule is kept, and D7 acts are admitted beside it) | `4e8fc21f…f7f` (unchanged) |
| `s06_article_screen.csv` | 1,550 → 1,746 (in scope 276 → 290; no fuel term 1,098 → 1,279; no excise or display term 176 → 177) | `5ac4cdfd…95d1` → `7abe366d…e1c1b` |
| `policy_events.csv` | 276 → 290 (+14, 0 removed, 0 changed) | `453335a3…fa5` → `4201a9e5…eae3` |
| `fuel_excise_rates.csv` | 380 → 421 (+41, 0 removed, 0 changed) | `d86b9b40…d45b` → `481b3ac8…1f0` |

S05 results:
- **Hard checks:** PASS. P2: 235 ok, 0 mismatches.
- **P3 entry into force:** day following 53, day of publication 39, not found 134, other wording 9.

The 14 new events (D4 test on the article text, Normattiva editorial notes excluded), with the rates they print:
- **L. 350/2003** art. 2: 6 rates.
- **DL 355/2003** art. 23: 558.64 EUR/1000 L.
- **DL 16/2005** art. 1: 564 / 413.
- **DL 262/2006** art. 1, and art. 2, which carries 416.00 (2 rates).
- **D.Lgs. 26/2007** arts. 1, 2, 3, 6, 7 and 8: art. 6 sets gasolio 423.00.
- **DL 201/2011** art. 15: 704.20 / 593.20.
- **DL 74/2012** art. 2: +2 cents/L by an ADM measure.
- **L. 549/1995** art. 3.

**Category 2 overlap.**
- L. 190/2014 is already loaded by `environmental-regulations` (`IT_L_190_2014`). Its only stored article (art. 1, cut at comma 100, PT-013) is **out of D4 scope**, so no policy-timeline event cites it and no Category 2 row is touched ([PT-015](DISCREPANCIES.md)).
- DL 201/2011, L. 350/2003 and the other 7 acts are not in any Category 2 `*events*.csv`. This was checked by URN, by title and by a direct text search.
- No new event URL is a URN shared with another source. 57 events still have no URN (PT-011).

**Limits carried over:**
- The keyword `event_type` labels apply to the new rows as well (PT-012). For example, L. 549/1995 art. 3 is labelled `conversion_law` because its text contains "conversione", but it is a budget-law provision. Several D.Lgs. 26/2007 articles concern rules other than a road-fuel rate.
- 174 of the 290 events have no `effective_date` (PT-006); `other_wording` applies to D.Lgs. 26/2007, L. 190/2014 and L. 350/2003.
- These rows are correct as screening output under the documented S06 rules. The provision-level revision stays a separate later step.

**Downstream state.**
- S07 and S08 have **not** been rerun. `review_mase_excise_gaps.py` asserts the S08 set of 30 months, so it will need re-running at S08.

### `public_date_basis` label (S06, 2026-12-04)

Owner decision 2026-12-04: `public_date_basis` = `OFFICIAL_JOURNAL`, the label Category 2 already uses in 049 for Gazzetta and Official Journal publication dates. Only the label changes; the meaning (Gazzetta Ufficiale publication date) does not. This rerun used the six manifests above plus `20261204T101618Z` (PT-005 lookup). The profiler does not read that manifest's kinds (`it_lookup`, `it_lookup_article`). `verify` PASS; HARD CHECKS PASS; ALL ASSERTIONS PASS.

- Of the 7 outputs, only `policy_events.csv` changed: 276 rows, SHA-256 `1446f336…0102` → `453335a39f7c10a5045b0e55c1717fe744d77cb33a4c6435a5e133dc3fd43fa5`.
- A column-by-column diff against the previous content (HEAD) differs only in `public_date_basis` (`GAZZETTA_UFFICIALE` → `OFFICIAL_JOURNAL`). Replacing the label back gives byte-identical files.

## Database integration (S07, 2026-12-04)

Owner decisions of 2026-12-04: migration number **069** for this dataset, with 070 reserved for eu-sanctions; `public_date_basis` = `OFFICIAL_JOURNAL`.

- **DDL:** [069_fuel_excise_rates.sql](../../database/schema/069_fuel_excise_rates.sql) (SHA-256 `78eabf4d…bec5`) creates `wds.fuel_excise_rates`. It is additive: 049 and its existing rows are not changed. `initialize_schema.py` plans 001-069 as contiguous (PLAN_ONLY, 69 migrations, 119 batches). This was checked on a throwaway local clone, because the plan reads only from Git commits; nothing was committed in this repository.
- **Loader:** `build_loader_policy_timeline.py` generates `load_policy_timeline_sqlserver.sql` (SHA-256 `91fa63a5…`) from `processed/` and the manifests. In one transaction it:
  - registers the source and the 340 referenced snapshots (event, date-evidence and effective-evidence hashes, using the latest manifest copy);
  - inserts the missing rows for this source only;
  - compares every stored row with the CSV (binary collation, NULL-safe);
  - checks the counts 340 / 276 / 380, and stops with an error on any difference.

  The 049 columns not in the export (`program_code`, `site_publication_date`, `mimit_list_date`) and `announced_date` are loaded as NULL: there is no evidence for them in this source.
- **Run:** `run_sql_validation.sh`, disposable SQL Server 2022 (RTM-CU28) container. The sa password is read only from `MSSQL_SA_PASSWORD` and passed by variable name; it does not appear in the log ([S07_SQL_RUN.log](processed/S07_SQL_RUN.log)). Results:
  - 69 migrations applied.
  - The 16 Category 2 loaders and 19 validators ran as a baseline. They gave exactly the 8 allowed failures listed in B03D (EVI-020, ENV-017, AFIR-010, eu-co2-standards v1, two gap-recovery absolute totals).
  - Loader pass 1 inserted 340 / 276 / 380; **pass 2 inserted 0 / 0 / 0**, so the load is idempotent.
  - **12 of 12 S07 checks PASS:**
    - row counts 276 / 380;
    - 049 primary key unique;
    - `event_code` unique within the source;
    - `CK_policy_events_effective` holds;
    - all foreign keys and check constraints trusted;
    - 5 constraints on `wds.fuel_excise_rates`;
    - every rate joins its event;
    - basis, date and order checks;
    - the four NULL columns above are NULL;
    - every evidence hash is registered;
    - no act URN is shared with another source;
    - 57 events have no URN ([PT-011](DISCREPANCIES.md)).
  - After the load, the Category 2 validator failures, the Category 2 row checksums (`data_sources` 15, `source_snapshots` 268, `policy_events` 211) and the 051 objects (`v_incentive_terms` 209 rows, `incentive_terms_known_at('2026-12-04')` 197 rows) were all unchanged.
  - The round-trip sample of 10 rows (5 fixed events, compared with a title hash, and 5 random rates) matched the CSVs.
  - Negative checks: an altered stored rate makes the loader fail and roll back; `rate_index` 0 is rejected by `CK_fuel_excise_rates_index`.
- **Category 2 overlap before the load:**
  - act keys from URLs and titles: 0 shared, out of 46 Category 2 act keys;
  - the 16 ministerial decrees with no URN: none of their dates appear in any Category 2 event row;
  - in the database: 0 shared act URNs.
- The B03D fingerprint covers rows whose `source_id` is not `POLICIES_AND_INCENTIVES__*`, comparing them before and after B03D. Rows of this source that already exist stay unchanged during B03D, so the fingerprint still holds. This source is not part of the B03 integrated load.

### S07 re-proof after extending 069 (2026-12-04)

Owner decision of 2026-12-04: the S08 as-of objects go into this dataset's own 069, which was uncommitted and not deployed anywhere persistent. 070 and 071 were not used. The file keeps its name; its header now lists the added objects. 069 is now SHA-256 `60cd440e73bc7745f594361c251186cf40e2f721dcecf8c7af980e1107aabc47` (4 batches; was `78eabf4d…bec5`). `initialize_schema.py` plan, run on a throwaway clone: **PLAN_ONLY, 69 migrations, 122 batches**, 001-069 contiguous.

`run_sql_validation.sh s07` passed again, exit 0, ALL CHECKS PASSED:
- 69 migrations;
- Category 2 baseline with the same 8 allowed failures;
- loader pass 1 inserted 340 / 276 / 380, pass 2 inserted 0 / 0 / 0;
- 12 of 12 S07 checks;
- Category 2 unchanged;
- round trip;
- 2 negative checks.

`processed/S07_SQL_RUN.log` (`8d540a9e…f692`) is byte-identical to the first S07 run: the output is deterministic, and the new objects print nothing. The loader is unchanged (`91fa63a5…1f24`).

## Integration and analytical validation (S08, 2026-12-04)

**Objects (in 069):**
- `wds.policy_timeline_events_known_at(@as_of)`: events published on or before @as_of. Act date, publication date, effective date and retrieval time are separate columns. Retrieval time is provenance only and never filters.
- `wds.fuel_excise_rates_known_at(@as_of)`: rates, visible only through an event already published.
- `wds.v_policy_timeline_monthly_excise`: one row per MASE monthly price row. Distinct excise acts are counted by **publication date only**: `acts_published_before_month` (usable as a forecasting feature) and `acts_published_in_month` (same-month description). Effective dates are not used.

**Join partner, MASE monthly prices** (`MASE_MONTHLY_FUEL_PRICES`, 740 rows, 1996-01 to 2026-10, with `excise_eur_l`). MASE weekly has no `excise_eur_l` values (0 of 2,206), so it cannot test the excise link.
- **The certified Python loader (`load_canonical_sqlserver.py`) was not used.** It needs pyodbc and ODBC Driver 18, which are not installed here and were not to be installed (owner decision, 2026-12-04).
- Instead, `build_mase_monthly_s08_loader.py` generates an S08-only SQL loader, `mase_monthly_s08_loader.sql` (`e7ec6eed…0b6a`). It reads the CSV from Git HEAD, read-only, pinned to blob `0bba4a43…`. The canonical LF bytes have SHA-256 `2ee56b60…14dd`; the CRLF working copy differs. It also checks that the raw snapshot equals the SHA-256 certified in the MASE README:54 and CERTIFICATION.md:14 (`272950f3…ddc0`), and that `validation_report.json` holds the same value.
- The CSV-to-table mapping follows MASE README:53.
- Proof: 740 rows loaded and compared field by field; a second pass inserted 0; a 10-row round-trip sample equals the certified CSV.
- This loader serves only this test. It is not a canonical MASE load.

**Run:** `run_sql_validation.sh s08`, exit 0. Log: [S08_SQL_RUN.log](processed/S08_SQL_RUN.log) (`a972fd3e…b3ca3`). It contains the full S07 proof, then S08:

| S08 check | Result |
| --- | --- |
| MASE monthly 740 rows loaded | PASS |
| Events as-of: for every publication date d, nothing published on or after d visible on d-1, and the exact count visible on d | PASS |
| Rates as-of: same, for every publication date | PASS |
| Bounds: 0 rows before the first publication; 276 events and 380 rates after the last | PASS |
| As-of functions return only this source | PASS |
| Act, publication, effective and retrieval times are separate columns; act ≤ publication, publication ≤ effective (where present), publication ≤ retrieval | PASS |
| Monthly view: one row per MASE month (740) | PASS |
| Monthly view: no event published on or after the month start in the "before month" feature; counts recomputed independently | PASS |
| Category 2 validator results, row checksums and 051 views unchanged after S08 | PASS |

**Cross-source excise timing (diagnostic, not patched):**
- **D1.** 31 excise acts (types `excise_rate_change` / `excise_rate_reduction`) have an act-level effective date inside the MASE range. For **19**, the MASE monthly excise of petrol or diesel changes in the effective month or the next. **12 do not: mismatch rate 12/31 = 38.7%.** Reading the stored article texts:
  - **4 acts are consistent with no change:**
    - DL 268/2000 art. 2 suspends the annual increase.
    - L. 290/2000 art. 4 compensates the regions for an earlier cut.
    - DL 115/2022 art. 8 and DL 144/2022 art. 4 extend the 2022 cut, so the rate stays unchanged. They apply from 22 Aug to 20 Sep 2022, and from 18 Oct to 31 Oct plus 4 Nov to 18 Nov 2022. These windows differ from the act-level entry into force (10 Aug and 24 Sep 2022).
  - **6 are not petrol/diesel rate changes**, even though the keyword screen labelled them so: D.Lgs. 66/2005 and 51/2017 (fuel quality), D.Lgs. 128/2005 (biofuels), DM 156/2008 (biodiesel), DM 128/2009 (bioethanol), DM 37/2015 (application rules).
  - **2 are not determined:** DL 246/2001 and DL 313/2001. Their article 1 begins with the preamble.

  No wrong date was found. The mismatches come from the screening label and from act-level versus provision-level dates ([PT-012](DISCREPANCIES.md)).
- **D2.** MASE excise changes in 51 months. 21 of them have a policy-timeline excise act published or entering into force in that month or the month before; from 2005, 16 of 37. The other months are **not explained** by this dataset. Possible causes, **not proven**: decree-set changes not on Normattiva (PT-001); acts whose title names no fuel term, outside the candidate searches (S05 limit); provision windows. MASE's own revisions were not examined.

  **Offline review of the 30 unexplained months (2026-12-04, [review_mase_excise_gaps.py](review_mase_excise_gaps.py) → [processed/s08_mase_excise_gap_review.csv](processed/s08_mase_excise_gap_review.csv), no network, no database):**
  - **4 explained by a stored act outside the ±1-month window:**
    - 1999-01: DPCM 15 Jan 1999, cited in the stored note of DPR 361/1999;
    - 2000-01 and 2000-03: ministerial decrees of 29 Dec 1999, 23 Feb 2000 and 17 Mar 2000, cited in the stored update notes of DL 383/1999 art. 1, whose rates in lire equal the MASE values;
    - 2026-01: D.Lgs. 43/2025 art. 3, 672.90 EUR/1000 L from 1 Jan 2026.
  - **12 MASE monthly-averaging tails:** in each, the month before already holds part of the same step. MASE's monthly weighting is not documented, so no day of change is inferred.
  - **14 likely missing acts.** These are hypotheses, not facts. Each is a persistent rate change with no stored act. Search leads are named for 8 of them (e.g. DL 201/2011, DL 262/2006, D.Lgs. 26/2007, L. 190/2014); none for 2011-07, 2011-11 and 2012-08. The 2008 cut points to the decree under L. 244/2007 art. 1 c. 290-291, and the stored text of that article ends at comma 100.
  - **0 unknown.**

**Coverage limits that restrict S08 use:**
- PT-006: 174 of 290 events (166 of 276 before D7) have no `effective_date`, so they are absent from any join on effective date. Publication joins are unaffected.
- PT-008: 17 acts are served only as abrogation placeholders, so their content is missing.
- PT-011: 57 events have no act URN, so URL-based joins don't apply to them; use `event_code`.
- PT-012: `event_type` and act-level `effective_date` are not a legal classification or a provision window. Don't use them as a ground-truth rate-change signal without reading the provision.

### S07 and S08 rerun after D7 (2026-12-04)

The rerun covers the S06 output of 290 events and 421 rates. It was run with `run_sql_validation.sh s07` and then `s08`, each in a fresh disposable SQL Server 2022 (RTM-CU28) container with no published port, removed on exit. The password was read only from `MSSQL_SA_PASSWORD`; both logs contain 0 occurrences of it.

**Gap in the first S07 proof (fixed, [PT-016](DISCREPANCIES.md)).** SQL Server ignores trailing spaces when it compares strings, even under `Latin1_General_BIN2` and in `INTERSECT`. The loader's `same()` therefore accepted a stored text that differed from the CSV only by trailing spaces. The run logs this directly: `trailing space ignored by INTERSECT: yes`.
- `same()` in [build_loader_policy_timeline.py](build_loader_policy_timeline.py) now also compares `DATALENGTH` of every text column.
- Negative check 0 appends a space to `event_title` of `IT:011G0247:15.1`. The loader then THROWs "Stored row differs from normalized file: wds.policy_events", and counts, checksums and the altered byte length are identical before and after, so the transaction rolled back. After the title is restored, the loader passes again.

**Schema plan.** `initialize_schema.py` on a throwaway local clone plans 001-070: PLAN_ONLY, 70 migrations, 130 batches. 069 is unchanged (`60cd440e…c47`); 070 is `b422a8c1…318`.

**S07** ([log](processed/S07_SQL_RUN.log), SHA-256 `58f18fd7e086495010a06e5b3400c1601908cc64a08830c707d8c3642b0f7746`):
- Baseline before the policy-timeline load:
  - 70 migrations applied;
  - 16 Category 2 loaders, giving exactly the 8 allowed B03D validator failures;
  - the current eu-sanctions loader (generated, not in Git; a read-only copy, SHA-256 `525e59a3…ad54`): 307 events, 466 provisions, 310 regimes, and its 14 S07 checks all PASS.
- The loader (`load_policy_timeline_sqlserver.sql`, SHA-256 `c8dfc7ac35a3e83dce57a6dd41029fc430d98b91d5d12c727ffc100c3517e21f`) was run twice: the first pass inserted 359 snapshots, 290 events and 421 rates; the second inserted 0 rows.
- All 12 S07 checks pass, including `row_counts_290_events_421_rates`, `events_without_act_urn_are_57` and `no_act_urn_shared_with_another_source`.
- The following are unchanged after the load:
  - the Category 2 validator FAIL set;
  - the eu-sanctions S07 results;
  - row checksums of the Category 2 and eu-sanctions rows, and of the 070 tables;
  - the 051 views;
  - the three 070 `*_known_at` functions;
  - the 070 module definitions.
- The 12-row round-trip sample equals the CSVs (it includes `IT:011G0247:15.1` and `IT:006G0282:2.1`).
- Three negative checks pass: trailing space, altered rate, and `rate_index` 0.

**S08** ([log](processed/S08_SQL_RUN.log), SHA-256 `43b2009e66b26ac344f8445c8994ab2bfb7053c0ccbb1083c2c1819ff2ae7327`):
- The full S07 proof runs again.
- MASE monthly is loaded by the S08-only loader (unchanged, `e7ec6eed…0b6a`): 740 rows, then 0 on the second pass, and a 10-row round trip equal to the Git HEAD CSV.
- All 8 S08 checks pass, including no leakage at every publication date for events and rates and `known_at_bounds_0_before_first_290_421_at_last`.
- Category 2 and eu-sanctions are unchanged after S08.
- **D1:** 36 acts with an act-level effective date from 1996-02 to before 2026-10. 24 show a MASE excise change in the effective month or the next, including all 5 new acts: DL 355/2003, DL 16/2005, DL 262/2006, DL 201/2011 and DL 74/2012. The 12 no-change acts are the same as before (PT-012).
- **D2:** of 51 MASE change months, 30 now have an act in [month-1, month], up from 21; from 2005, 24 of 37, up from 16.
- **Gap review.** [review_mase_excise_gaps.py](review_mase_excise_gaps.py) keeps the 30 months of the first run as rows and asserts that the D2 gaps now equal those 30 minus the 9 months a new event explains. The script output is [processed/s08_mase_excise_gap_review.csv](processed/s08_mase_excise_gap_review.csv), SHA-256 `bfefb2e0958d95ec773056ad232a1cd4599520d66ed0095a00c0caf97913dfef`, with column `d2_status_now`.
  - **16 explained by a stored act:**
    - 4 from the first run;
    - 9 now explained in D2: 2004-01, 2005-02, 2005-03, 2006-10, 2006-11, 2011-12, 2012-01, 2012-06, 2012-07;
    - 2004-02 and 2007-06/07: the printed rate equals MASE, but the publication falls outside the window.
  - **6 MASE monthly-averaging tails.**
  - **8 likely missing:** 1996-02, 2008-03, 2008-05, 2011-07, 2011-11, 2012-08, 2014-03, 2015-01.
  - **0 unknown.**

## Certification (S09, 2026-12-04)

**S09 · Analysis Ready, version `policy-timeline-S09-v1`**, for 191 of 290 events and 287 of 421 rate rows, with the exclusions, restrictions and limits in [CERTIFICATION.md](CERTIFICATION.md).

Regression rerun on 2026-12-04:
- `acquire_policy_timeline.py verify`: VERIFY PASS on all 9 manifests.
- `profile` → `validate` (HARD CHECKS: PASS) → `normalize` (ALL ASSERTIONS PASS) → `review_mase_excise_gaps.py`: all 8 `processed/*.csv` byte-identical to the S06/S08 outputs above. `build_loader_policy_timeline.py` and `build_mase_monthly_s08_loader.py` rebuild both loaders byte-identical (`c8dfc7ac…e21f`, `e7ec6eed…0b6a`).
- `run_sql_validation.sh s07` and `s08`, each in a fresh disposable SQL Server 2022 (RTM-CU28) container. Both exit 0 with ALL CHECKS PASSED; the password does not appear in either log.
  - Baseline: 16 Category 2 loaders (8 allowed B03D failures) and the current eu-sanctions loader (307 / 466 / 310, 14/14 checks).
  - Loader pass 1 inserted 359 / 290 / 421, pass 2 inserted 0 / 0 / 0; 12/12 S07 and 8/8 S08 checks; 3 negative checks.
  - Both logs are byte-identical to the rerun after D7 (`58f18fd7…7746`, `43b2009e…7327`).

**Certified rows ([PT-017](DISCREPANCIES.md)).** Normattiva serves each article in its current consolidated version. For 99 events the served version starts after the act's own entry into force (or, with no entry-into-force date, more than 15 days after publication), so their text, scope decision and rate phrases may come from later amendments: on the publication date the S08 as-of objects would show content that was not yet public. These 99 events and their 134 rates stay loaded but are **excluded from certification**. They include the 2022 excise-cut articles, DL 5/2023 art. 1 and all D.Lgs. 504/1995 provisions. [certify_policy_timeline.py](certify_policy_timeline.py) writes the list, [processed/s09_certified_rows.csv](processed/s09_certified_rows.csv) (`2e1f92e5…9827`, deterministic over two runs).

The discrepancy decisions PT-001 to PT-017 were reviewed. No correction is applied. The open items stay as restrictions on columns (PT-006, PT-011, PT-012), as coverage limits (PT-001, PT-002, PT-008, PT-013, the 8 likely-missing MASE months) or as the PT-017 exclusion.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [CERTIFICATION.md](CERTIFICATION.md) | S09 certificate `policy-timeline-S09-v1`: certified rows, exclusions, restrictions, version fingerprints |
| [acquire_policy_timeline.py](acquire_policy_timeline.py) | S03 acquisition (`acquire`, `acquire-candidates`, `acquire-retry`, `lookup-l79`) and offline verification (`verify`) |
| [profile_policy_timeline.py](profile_policy_timeline.py) | S04 offline profile of articles and search hits |
| [validate_policy_timeline.py](validate_policy_timeline.py) | S05 quality checks |
| [normalize_policy_timeline.py](normalize_policy_timeline.py) | S06 normalized exports |
| [build_loader_policy_timeline.py](build_loader_policy_timeline.py) → [load_policy_timeline_sqlserver.sql](load_policy_timeline_sqlserver.sql) | S07 generated transactional loader |
| [validate_policy_timeline_s07.sql](validate_policy_timeline_s07.sql), [validate_policy_timeline_s08.sql](validate_policy_timeline_s08.sql), [run_sql_validation.sh](run_sql_validation.sh) (`s07` / `s08`) | S07 and S08 checks and the disposable SQL Server runner; logs `processed/S07_SQL_RUN.log`, `processed/S08_SQL_RUN.log` |
| [build_mase_monthly_s08_loader.py](build_mase_monthly_s08_loader.py) → [mase_monthly_s08_loader.sql](mase_monthly_s08_loader.sql) | S08-only SQL loader of the certified MASE monthly CSV (not the canonical MASE loader) |
| [review_mase_excise_gaps.py](review_mase_excise_gaps.py) → `processed/s08_mase_excise_gap_review.csv` | S08 follow-up: offline review of the 30 D2 months ([PT-012](DISCREPANCIES.md)) |
| [certify_policy_timeline.py](certify_policy_timeline.py) → `processed/s09_certified_rows.csv` | S09 certified-row list (PT-017) |
| `processed/` | S04 profiles, S05 check reports, S06 exports (`policy_events.csv`, `fuel_excise_rates.csv`, `s06_article_screen.csv`), S07/S08 logs, S08 gap review, S09 certified rows |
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
| SQL destination | `wds.policy_events` (049, unchanged) + `wds.fuel_excise_rates` ([069](../../database/schema/069_fuel_excise_rates.sql)) — **DDL defined, real SQL verified** in a disposable container (S07/S08, 2026-12-04); **S09 certified** `policy-timeline-S09-v1` for 191 events / 287 rates ([certificate](CERTIFICATION.md)) |
| Natural record key | source + `event_code` `IT:<codice_redazionale>:<article>.<sub-article>` + date columns |
| Proposed fields | event ID, legal source, jurisdiction, scope, announcement, enactment, effective date. |
| Source lineage | Preserve `source_id`, `source_snapshot_sha256`, original URL and source publication time |
| Database state | S07/S08 verified in a disposable SQL Server 2022 container only (S09 rerun 2026-12-04); **no persistent deployment**, not in the B03 integrated load; certified rows by `processed/s09_certified_rows.csv`, not by a database column; see [ER inventory](../../database/ER.md) |

Maintain separate publication, real-world event and legal effective dates; never treat duplicate syndicated reports as independent events.

## Integration

Verified primary legal event dates, scopes and amendments. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
