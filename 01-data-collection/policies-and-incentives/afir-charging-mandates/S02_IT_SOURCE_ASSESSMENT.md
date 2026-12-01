# S02/S03 source assessment - Italian national implementation (afir-charging-mandates)

Date: 2026-12-01. Scope: Italian acts implementing or enforcing Directive 2014/94/EU and Regulation (EU) 2023/1804 (AFIR). EU-level texts are owned by another agent and are not touched here. This file is a proposal for the README; the README, `DISCREPANCIES.md` and `corrections.json` were not edited.

## Result in one paragraph

107 original files were retrieved from Normattiva and the MIT site in two immutable snapshots (no failures except one probe). The Italian legal chain for Directive 2014/94/EU is covered: D.Lgs. 257/2016 in full, plus the PNIRE legal basis (DL 83/2012 art. 17-bis to 17-septies) and the acts that amended them. **No Italian act implementing or enforcing Regulation (EU) 2023/1804 was found**, and the PNIRE plan texts (DPCM 26-09-2014, DPCM 18-04-2016) were **not acquired** (only the Gazzetta Ufficiale carries them officially; its reuse terms could not be verified). Completeness is not claimed.

## Candidates, authority, terms

| Source | Use | Authority / coverage seen | Reuse terms seen | Method | Decision |
| --- | --- | --- | --- | --- | --- |
| [Normattiva](https://www.normattiva.it/) (`uri-res/N2Ls?urn:nir:stato:...`) | Act page (title, GU reference, entry into force, article index), every article version with "Testo in vigore dal", amendment notes per article | State portal (Presidency of the Council and IPZS). Consolidated text, **not authentic**. D.Lgs. 257/2016 page states "Ultimo aggiornamento all'atto pubblicato il 11/12/2021": later amendments may be missing | [Legal notice](https://www.normattiva.it/staticPage/legal) (snapshotted): reproduction allowed citing the source, its non-authentic and free nature; informational purpose only | Plain HTTP, 1 s between requests, one cookie session, `User-Agent: research-data-collector`. `robots.txt` (snapshotted) allows `/`, disallows only `/ricerca/` and `/mfr/ricerca/` (search paths, not used) | Selected, labelled NON_AUTHENTIC_CONSOLIDATED_TEXT |
| [Gazzetta Ufficiale](https://www.gazzettaufficiale.it/) | Authentic text, publication metadata, DPCM texts of PNIRE | Official gazette. Public act-detail pages answer HTTP 200 (e.g. `eli/id/2017/01/13/17G00005/sg`: "GU Serie Generale n.10 del 13-01-2017 - Suppl. Ordinario n. 3", "Entrata in vigore: 14/01/2017"). Seen in a probe only, **not stored** | **Not verified**: the legal-notice URL (`/informazioni/note-legali`) answered "Request Rejected" to the automated client (failed row in manifest 224622Z). `robots.txt` returns 404 | None stored | **Blocked pending reuse-terms check.** No bypass attempted |
| [MIT PNIRE page](https://mit.gov.it/node/2762) | Official landing page of the plan (ministry) | Ministry of Infrastructure and Transport. Page text only; it carries **no plan PDF**; "Data di pubblicazione: 06/02/2016, ultima modifica 26/10/2022" | [Note legali](https://mit.gov.it/note-legali) (snapshotted): content CC-BY 3.0 unless stated, cite source and URL; ministry text prevails over site | HTTP; `robots.txt` (snapshotted) does not disallow the node | Selected (landing page only) |
| Normattiva for DPCM 26-09-2014 | PNIRE DPCM | `urn:nir:presidenza.consiglio.ministri:decreto:2014-09-26` returned the portal's "Errore" page (HTTP 200, 32 KB, not an act). Not stored | - | - | Not available there; not stored |
| Third-party copies of the PNIRE (ambientediritto.it, ACI rivista giuridica, trade press) | Leads | Not official | Not assessed | None | Leads only; never evidence of a value |
| Regional/municipal charging rules, ARERA tariffs, MASE/MIT PNRR charging calls | - | Out of scope here | - | None | Charging grants belong to [charging-grants](../charging-grants/README.md); tariffs to Electric Mobility |
| dati.normattiva.it (open data) | Possible systematic enumeration | Not assessed | Not assessed | None | Open lead for S02 follow-up |

## Acts acquired (`raw/`, kind `it_act`, `it_article`, `it_article_updates`)

| Act | What was acquired | Why |
| --- | --- | --- |
| D.Lgs. 16-12-2016 n. 257 (GU n.10 13-01-2017, SO n.3; in force 14-01-2017 per Normattiva) | Act page, all 24 articles in every version, annexes, amendment notes | Implementation of Directive 2014/94/EU: Quadro Strategico Nazionale, deadlines (e.g. art. 4: 31-12-2025, art. 6: 31-12-2020/2025), art. 21 repeals DL 83/2012 art. 17-septies c. 2 |
| DL 22-06-2012 n. 83, art. 17-bis to 17-septies (all versions) + act page of L. 07-08-2012 n. 134 | Articles 17 (subarticles 2-7, confirmed by heading text in the files) | Introduced by the conversion law (GU 11-08-2012); legal basis of the PNIRE (17-septies) |
| D.Lgs. 08-11-2021 n. 199, art. 45 | Article, all versions | Notes say it inserted letters e-bis to e-quater in D.Lgs. 257/2016 art. 2 c. 1 |
| D.Lgs. 08-11-2021 n. 210, art. 23 | Article | Notes say it inserted c. 13-bis, 13-ter in D.Lgs. 257/2016 art. 4 |
| DL 24-04-2017 n. 50, art. 52-bis; L. 21-06-2017 n. 96 (act page) | Article and act page | Inserted art. 17-septies c. 4 lett. a-bis |
| DL 12-09-2014 n. 133, art. 39; L. 11-11-2014 n. 164 (act page) | Article, act page | Amended art. 17-bis c. 2 lett. c. Text contains no "ricarica" string: relevance to be confirmed at S04, may be excluded |
| L. 30-12-2020 n. 178 (act page only) | Act page | c. 725 (17-septies c. 9) and c. 726 (257/2016 art. 8 c. 5-bis). **Article 1 itself was not fetched** (very large); the cited commi are not yet in `raw/` |
| DL 16-07-2020 n. 76, art. 57 (9 versions) | Article | National EV-charging simplification. Not named in the 257/2016 amendment notes; included as a candidate related act, relevance to be confirmed at S04. Its conversion law (L. 120/2020) was **not** acquired |

## Coverage and history start

- Earliest Italian act acquired: DL 83/2012 (GU 26-06-2012); the AFIR-relevant chain starts there, and the Directive 2014/94/EU implementation with D.Lgs. 257/2016 (13-01-2017). No Italian act before 2012 was assessed; none is known to be in scope, but **no systematic enumeration was done**.
- Latest acquired state: Normattiva text as of 2026-12-01, with the portal's own "last update" caveat above. A newer act than the notes list (including any AFIR implementing act) may exist and be missing.
- Observation/publication/retrieval times: legal dates come from the act pages; the retrieval time is in the manifests (UTC). Normattiva article pages show "Testo in vigore dal" per version, which is the effective date of that wording, not the act's announcement date.

## Acquisition record

| Manifest | Folder | Rows | OK | Failed |
| --- | --- | ---: | ---: | ---: |
| [SNAPSHOT_MANIFEST_IT_20261201T224350Z.csv](raw/SNAPSHOT_MANIFEST_IT_20261201T224350Z.csv) | `raw/20261201T224350Z/` | 67 | 67 | 0 |
| [SNAPSHOT_MANIFEST_IT_20261201T224622Z.csv](raw/SNAPSHOT_MANIFEST_IT_20261201T224622Z.csv) | `raw/20261201T224622Z/` | 41 | 40 | 1 (Gazzetta legal notice, rejected) |

Every ok row was re-hashed from disk: SHA-256 and byte size match, and the folders contain no file absent from the manifests. Columns: `snapshot_file, source_url, kind, linked_from, retrieved_at_utc, sha256, bytes, content_type, status` (same as the environmental-regulations manifests). Note: `retrieved_at_utc` is taken immediately before each request.

The acquisition script was written outside the repository (session scratchpad) because ownership rules allowed only snapshots, manifests and this file. **Reproducibility gap:** a script like `acquire_*.py` should be added to the dataset by its owner; the method is: act page by URN, parse `showArticle(...)` links, fetch each version link and its `vediAggiornamentiAllArticolo` note.

## Restrictions and blocked items

1. Gazzetta Ufficiale: reuse terms unverified (legal notice rejected). Authentic text not acquired. DPCM texts of PNIRE (2014, 2016) therefore not acquired.
2. Normattiva: non-authentic, informational. Every Italian row must be flagged non-authentic.
3. DPCM 26-09-2014 is not retrievable from Normattiva with the URN tried.
4. Regulation (EU) 2023/1804 implementing act: not found in the Normattiva amendment notes of the acquired acts; web searches found none. Absence is **unproven**: no systematic search is possible without the disallowed search paths or an open-data enumeration.
5. L. 178/2020 art. 1 commi 725-726, L. 120/2020 not acquired.

## Proposed DISCREPANCIES.md entries (not written)

| Issue ID | Observation | Field | Original | Evidence | Status |
| --- | --- | --- | --- | --- | --- |
| AFIR-IT-001 | All Italian rows | authenticity | Normattiva consolidated text | Normattiva legal notice (snapshotted): only the printed Gazzetta text is official | Open; flag `NON_AUTHENTIC_CONSOLIDATED_TEXT` |
| AFIR-IT-002 | PNIRE DPCM 26-09-2014 and 18-04-2016 | missing source text | none | Only Gazzetta (reuse terms unverified); MIT page has no plan file | Open; plan targets stay null |
| AFIR-IT-003 | Italian measures for Regulation (EU) 2023/1804 | coverage | none found | Searches and amendment notes of the acquired acts show none | Open; unproven absence |
| AFIR-IT-004 | Normattiva currency | staleness | "Ultimo aggiornamento ... 11/12/2021" on the 257/2016 page | Act page snapshot | Open; recheck amendments after 2021 against Gazzetta |
| AFIR-IT-005 | DL 133/2014 art. 39, DL 76/2020 art. 57 | relevance | no 257/2016 link in notes | Snapshots | Open; decide include/exclude at S04 |

## Proposed README text (S02 section, to be merged by the owner)

> Italian national implementation (S02/S03, 2026-12-01): Normattiva is the selected source for D.Lgs. 257/2016 (implementation of Directive 2014/94/EU), the PNIRE legal basis in DL 83/2012 art. 17-bis to 17-septies, and the amending provisions listed in `S02_IT_SOURCE_ASSESSMENT.md`. Texts are consolidated and not authentic; Gazzetta Ufficiale reuse terms are unverified and the PNIRE DPCM texts are not acquired. No Italian act implementing Regulation (EU) 2023/1804 was found. Completeness is not claimed.

## Proposed S04 mapping notes

- Grain: one row per (source_id, act, provision, article version, territory=IT, scope, deadline). Obligation rows come from 257/2016 art. 3, 4, 6, 21 and annexes (Quadro Strategico Nazionale, III). Targets (value + unit such as kW or points) must be quoted from the text; the annex pages are the first thing to profile (graphic annexes may hold no machine text, as seen for D.Lgs. 187/2021 in environmental-regulations).
- Dates: `announced_date` (not stated by Normattiva, null unless the delegation/preamble gives it), `enacted_date` (act date in the URN), `effective_date` from "Testo in vigore dal" / "Entrata in vigore"; deadlines in a separate field, never merged. GU publication date and retrieval time as their own columns.
- Versions: each Normattiva `versione` is a dated row (amendment = new row); the amendment note gives the amending act and date.
- `wds.policy_events` has no columns for target value, unit or scope: a companion obligations table is needed (as `wds.vehicle_regulation_obligations` for environmental-regulations). Check that table's design for reuse before proposing a new one; take the next free migration number in `database/schema/` then.
- Lineage: `source_id` POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES; `source_snapshot_sha256` from the manifests above; the Normattiva legal-notice snapshot supports the licence note.
- Join with EU rows by the act's implemented-directive field (257/2016 art. headings cite "articolo N della direttiva 2014/94/UE"), which gives RQ2 a direct link.
- Database sync check at S04 owner: `source_catalog.csv` and `ER.md` entries to be updated then; nothing was touched here.

## Disagreements and gaps noticed

- Category README lists the dataset as "S02 - Catalogued" while the dataset README says the S01 draft is awaiting owner review: S02 (national scope) now has this evidence, but the owner has not approved the README text.
- The dataset README source link is EU-only; national sources need to be added by the owner.
