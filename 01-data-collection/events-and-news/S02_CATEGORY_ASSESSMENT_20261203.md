# Category 5 — S01/S02 source assessment (2026-12-03)

[Project](../../README.md) → [Data Collection](../README.md) → [Events, News & Geopolitics](README.md) → **S01/S02 assessment**

**Status: desk assessment only.** No source bytes were downloaded, no snapshot or SHA-256 exists, and every dataset stays at **S02 · Catalogued**. Findings come from web reads on 2026-12-03 (provider pages quoted below); items marked *unverified* must be confirmed at S03 from a stored snapshot. Open decisions are listed at the end and block S03 for the datasets they affect.

## S01 — Requirements common to the category

| Item | Requirement |
| --- | --- |
| Research role | Dated external shocks and information timing for the pump-price and fuel-demand mechanisms ([category README](README.md)). |
| Grain | One row per event (or per news record for GDELT), never a day-filled series. |
| Time fields | Kept separate: `event_date` (when it happened), `published_at` (first public release), `effective_date` (legal application, if any), `retrieved_at_utc`. Forecasting features may use only `published_at`. |
| Geography | Italy and EU first; global only for oil-supply events (OPEC, sanctions on exporters). |
| Period | Full available source history from 1970-01-01 where it exists; no back-casting. |
| Deduplication | Syndicated or repeated reports are not independent events ([category README](README.md) analysis convention). |
| SQL | Reuse `wds.policy_events` ([049](../database/schema/049_policy_events.sql), already DDL-defined by Category 2) for legal acts; `wds.news_events` / `wds.market_events` remain candidates ([ER](../database/ER.md)). |

## S02 — Findings per dataset

| Dataset | Source checked | Reuse terms found | History / coverage found | Access from this environment | Assessment |
| --- | --- | --- | --- | --- | --- |
| [`gdelt-news`](gdelt-news/README.md) | [GDELT data](https://www.gdeltproject.org/data.html), [about/terms](https://www.gdeltproject.org/about.html) | "unlimited and unrestricted use for any academic, commercial, or governmental use"; redistribution "must include a citation to the GDELT Project and a link" | 1.0 Events back to 1979-01-01 (daily files); 2.0 Events from 2015-02-19 per the Event Codebook V2.0 (*unverified from GDELT's own page*); 2.0 updates every 15 minutes; also in BigQuery | Pages HTTP 200 | **Usable.** Volume is the risk: scope must be filtered (Italy/EU actors or locations, energy/fuel themes) before storing derived rows. Raw bulk files via `data.gdeltproject.org/gdeltv2/masterfilelist.txt` (*listing not read yet*). |
| [`opec-decisions`](opec-decisions/README.md) | opec.org home and press room | Website terms **not read**. OPEC publications (e.g. Annual Statistical Bulletin) allow non-commercial use with full acknowledgement; commercial use and full reproduction need written permission (*secondary search, website terms unverified*) | Not read | **HTTP 402 on every page** (refusal of automated client); not bypassed | **Blocked for automated acquisition.** See decision D2. |
| [`eu-sanctions`](eu-sanctions/README.md) | Council timeline (catalogued URL); [EUR-Lex Reg. 833/2014](https://eur-lex.europa.eu/eli/reg/2014/833/oj/eng) | Council: reuse with source acknowledged (Council Decision on reuse of Council documents; website notice *not read*, HTTP 403). EUR-Lex: reuse of legal documents permitted (Decision 2011/833/EU, already evidenced in [AFIR S02](../policies-and-incentives/afir-charging-mandates/S02_EU_SOURCE_ASSESSMENT.md)) | Reg. 833/2014 of 31 July 2014, OJ L 229 31.7.2014; consolidated versions 2014-09-12 to 2026-07-24 | Council pages HTTP 403; EUR-Lex HTTP 200 | **Usable via EUR-Lex/Cellar** (same method as AFIR S02): base acts Reg. 833/2014 + Decision 2014/512/CFSP and their amending acts. The Council timeline is a secondary index only. |
| `geopolitical-news` (removed, see D1 decision) | Catalogued URL is the **same Council timeline as `eu-sanctions`** | — | — | HTTP 403 | **Duplicate definition.** See decision D1. |
| [`official-press`](official-press/README.md) | [MIMIT press archive](https://www.mimit.gov.it/it/notizie-stampa), [MIMIT notes](https://www.mimit.gov.it/it/note) | "i testi pubblicati sul presente sito sono messi a disposizione con licenza CC-BY 3.0"; cite source and page URL; images/logos excluded | Archive paginated (90 pages × 20, ~1,800 items), **earliest 2022-10-22**; each item carries a publication date; title search only | HTTP 200 | **Usable, but history is truncated at 2022-10-22.** Earlier MISE releases need another source (decision D3). EU press (Commission/Council) not assessed. |
| [`policy-timeline`](policy-timeline/README.md) | [Normattiva](https://www.normattiva.it/), [legal notes](https://www.normattiva.it/staticPage/legal) | "La riproduzione dei testi ... è consentita purchè venga menzionata la fonte"; only the Gazzetta Ufficiale text is official | Open data portal `dati.normattiva.it` announced (*not read*) | HTTP 200 | **Usable**, but overlaps Category 2 (`environmental-regulations`, `ev-tax-benefits` already load Normattiva acts into `wds.policy_events`). Scope must be limited to fuel-price measures not already loaded (decision D4). |

No access restriction was bypassed. A direct retry of the OPEC and Council pages with another client was not run.

## Open decisions (block S03 where noted)

- **D1 — `geopolitical-news`** (blocks its S03). Its catalogued source duplicates `eu-sanctions`. Options: (a) redefine it as GDELT-derived supply-shock events (no new source); (b) drop it and keep 5 datasets; (c) name a new primary source.
- **D2 — `opec-decisions`** (blocks S03). opec.org refuses automated requests. Options: (a) owner downloads the relevant press releases manually in a browser and stores them as snapshots, after reading the website terms; (b) use a secondary source with clear reuse terms; (c) record the block in `DISCREPANCIES.md` and stop.
- **D3 — `official-press` history** (blocks pre-2022 scope only). Accept 2022-10-22 onward as the documented source scope, or search the archived MISE site for earlier releases.
- **D4 — `policy-timeline` scope** (blocks S03). Proposed: Italian fuel-price measures only (excise changes, the 2022 excise cut and its extensions, the 2023 average-price display obligation), excluding acts already in Category 2 sources.

## Proposed order

1. `eu-sanctions` via EUR-Lex/Cellar (method already proven in this repo).
2. `policy-timeline` after D4.
3. `official-press` (MIMIT, 2022-10-22 onward).
4. `gdelt-news` with a fixed filter.
5. `opec-decisions` after D2.

## Decisions recorded

- **D1 — settled 2026-12-03 by the project owner: option (b).** `geopolitical-news` is dropped; the category keeps 5 datasets. Its folder (catalogue README and empty discrepancy register, no data or snapshot) and its candidate registry entry `EVENTS_AND_NEWS__GEOPOLITICAL_NEWS` were removed; it was never acquired or loaded. Sanctions are covered by [`eu-sanctions`](eu-sanctions/README.md); supply-shock news coverage stays with [`gdelt-news`](gdelt-news/README.md). The `geopolitical-news` rows in the S02 table and D1 above are kept as the historical assessment.
- **D4 — settled 2026-12-03 by the project owner: proposed scope.** `policy-timeline` covers Italian fuel-price measures only (excise changes, the 2022 excise cut and its extensions, the 2023 average-price display obligation), excluding acts already loaded by Category 2 sources into `wds.policy_events`.
- **D5 — settled 2026-12-03 by the project owner.** `eu-sanctions` covers EU restrictive measures on both Russian and Iranian energy trade: the Russia regime (Reg. (EU) 833/2014, Decision 2014/512/CFSP and amending acts) and the Iran regime (Reg. (EU) 267/2012 with its predecessors and amending acts, and the related CFSP decisions). EU acts only; Italian implementing acts belong to `policy-timeline`.
- **D6 — settled 2026-12-03 by the project owner.** For `policy-timeline`, measures set by ministerial or interministerial decree (2022 excise-cut extensions, the MIMIT decree implementing the 2023 average-price display) are sought on the MEF and MIMIT websites, checking both the decree texts and the sites' reuse terms. If no source with usable reuse terms is found, the dataset is limited to acts available on Normattiva and the decree-set events are recorded as unreachable in `policy-timeline/DISCREPANCIES.md`. Gazzetta Ufficiale and ADM are not used (blocked; reproduction forbidden without written consent).
- D2 and D3 remain open.
