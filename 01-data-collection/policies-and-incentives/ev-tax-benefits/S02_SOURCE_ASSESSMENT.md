# S02 — Source discovery and assessment (ev-tax-benefits)

Assessed on 2026-12-02 against the [S01 requirements](README.md#requirements-s01). Every reachability statement below comes from a probe on that date with the user agent `research-data-collector`; the S03 manifest records the definitive status of each URL.

## Selected sources (acquired in S03)

| # | Jurisdiction | Provision | Provider / official URL | Authority | Historical coverage | Reuse terms | Method |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | IT (national) | DPR 5 Feb 1953 n. 39 (Testo unico tasse automobilistiche), art. 20 — five-year exemption for electric vehicles | Normattiva, `https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.del.presidente.della.repubblica:1953-02-05;39` | Official state legal database (Presidenza del Consiglio / IPZS); legal notice says the Gazzetta Ufficiale print text prevails | Every article version with its "Testo in vigore dal/al" interval: 3 versions, 1953-02-25 → present (pre-1970 text retained) | Reproduction allowed citing the source and its non-authentic, free nature ([legal notice](https://www.normattiva.it/staticPage/legal)) | HTTP GET of act and article-version pages (same method as `environmental-regulations/`) |
| 2 | IT (national) | L. 27 Dec 1997 n. 449, art. 17 c. 5 lett. b — tax reduced to one quarter after the five-year exemption | Normattiva, `…urn:nir:stato:legge:1997-12-27;449` | as above | 6 article versions, 1998-01-01 → present | as above | as above |
| 3 | IT-21 Piemonte | L.R. 30 Dec 2015 n. 31, art. 3 c. 3 and art. 7 (replacement of l.r. 23/2003 art. 5 c. 2 lett. g, in force 2016-04-01) | Bollettino Ufficiale Regione Piemonte BU52S1 31/12/2015, `https://www.regione.piemonte.it/governo/bollettino/abbonati/2015/corrente/attach/l201531_auto.pdf` | Official regional gazzetta (primary publication) | One dated act | No explicit reuse clause found; official public act | HTTP GET of the PDF |
| 4 | IT-21 Piemonte | l.r. 23 Sep 2003 n. 23, art. 5 c. 2 lett. g — current consolidated text with amendment notes | Arianna (Consiglio regionale del Piemonte), `http://arianna.cr.piemonte.it/iterlegcoordweb/dettaglioLegge.do?urnLegge=urn:nir:regione.piemonte:legge:2003-09-23;23` | Official regional legal database (consolidated, non-gazette) | Current text only; earlier wordings are visible only through notes | [Note legali](http://arianna.cr.piemonte.it/iterlegcoordweb/note_legali.do) captured; path not disallowed by robots.txt | HTTP GET |
| 5 | DE (federal) | Kraftfahrzeugsteuergesetz § 3d — exemption for electric vehicles | gesetze-im-internet.de (BMJ / Bundesamt für Justiz), `https://www.gesetze-im-internet.de/kraftstg/xml.zip` and `/kraftstg/__3d.html` | Official federal consolidation service (non-gazette) | Current consolidated text only ("Stand: zuletzt geändert durch Art. 1 G v. 22.12.2025 I Nr. 342") | [Hinweise](https://www.gesetze-im-internet.de/hinweise.html) captured; robots.txt allows all | HTTP GET (XML archive + HTML) |
| 6 | ES (national) | Real Decreto Legislativo 2/2004 (TRLRHL), art. 95.6 a–b — municipal IVTM reductions of up to 75 % | BOE open-data API, `https://www.boe.es/datosabiertos/api/legislacion-consolidada/id/BOE-A-2004-4214/texto/bloque/a95` | Agencia Estatal BOE (official) | Every consolidated version of the block with `fecha_vigencia`; one version, in force from 2004-03-10 | Reuse allowed for commercial and non-commercial use under the BOE licence of 27 Jun 2024 ([aviso legal](https://www.boe.es/informacion/aviso_legal/index.php)) | REST API (XML) |

## Candidates assessed and not acquired

| Candidate | Reason | Consequence |
| --- | --- | --- |
| FR — Code des impositions sur les biens et services art. L.421-30 ff. (regional tax on the registration certificate; exemption for electric vehicles) on Légifrance | HTTP 403 to automated requests on article and section pages; the PISTE API needs registered credentials that this project does not hold; the open LEGI bulk dump is disproportionate for one provision. Not bypassed. | **France comparator not acquired** in this version. |
| IT-25 Lombardia — l.r. 14 Jul 2003 n. 10, art. 48 c. 7 lett. a on NormeLombardia | "Request Rejected" (WAF) to automated requests. Not bypassed. Regional summary pages are not a primary act. | **Lombardia not acquired.** |
| DE — amending acts in the Bundesgesetzblatt (`recht.bund.de`) needed for earlier § 3d wordings | HTTP 403 (including robots.txt). | German history before the current consolidation is not acquired; only the current text. |
| IT — the other 18 regions and 2 autonomous provinces | Not assessed in this version (one legal database per region). | Regional coverage is limited to Piemonte. |
| Municipal parking benefits (IT, FR, DE, ES) | No national register exists; each municipality publishes its own acts. Selection rule not met in this version. | **No parking rows**; RQ1/RQ2 for parking stay open. |
| ACI homepage (previous catalogue link) | Collection agent, not the legislator; summary only. | Kept only as historical catalogue reference, not a source. |

## Fit to the S01 requirements

- **Authority:** all acquired values come from official legal databases or the official regional gazette. Normattiva, Arianna and gesetze-im-internet are official but non-authentic consolidations; this limit is stated with every row (`text_status`).
- **History:** Italian national rules from 1953 (pre-1970 retained); Spain from 2004 (source start); Piemonte from the 2016 act; Germany current text only.
- **Units and values:** the benefits are legal shares, durations and dates, kept as written (e.g. "ridotto ad un quarto", "hasta el 75 por ciento", "für zehn Jahre").
- **Scope decision:** the certified subset is *national ownership-tax rules for IT, DE, ES and the Piemonte regional exemption*. France, the other Italian regions and municipal parking are explicitly outside the acquired scope.

## Round 2 — extension for `ev-tax-benefits-S09-v2` (2026-12-02, snapshot `20261202T151342Z`)

Probed and acquired with the same user agent; `python -I acquire_ev_tax_benefits.py --round2` reproduces the run (new folder, nothing in `raw/20261202T142812Z/` touched).

### Selected

| # | Jurisdiction | Provision | Provider / official URL | Authority | Historical coverage | Reuse terms | Method |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 7 | IT-21 Piemonte | l.r. 23/2003 art. 5 c. 2 lett. g, **every point-in-time version** | Arianna, `…dettaglioLegge.do?urnLegge=urn:nir:regione.piemonte:legge:2003-09-23;23@<date>` (versions listed in the page timeline with "dal … al …") | Official regional legal database (non-authentic consolidation) | 20 versions, 2003-10-10 → present; letter g names electric vehicles from 2004-05-18 | as source 4 | HTTP GET of the timeline page and of each version |
| 8 | IT-23 Valle d'Aosta | l.r. 8 Oct 2019 n. 16 art. 12 (historic text) and l.r. 21 Dec 2023 n. 28 art. 9 c. 7–9 (current + historic text) | Consiglio Valle d'Aosta, `https://www.consiglio.vda.it/app/leggieregolamenti/dettaglio?pk_lr=9241&versione=S`, `…pk_lr=10862&versione=V` / `S` | Official regional legal database of the Council | 2019-10-23 → present (art. 12 repealed 2024-01-01 by l.r. 28/2023 art. 13 c. 3) | No reuse clause found on the site (no legal-notice page); robots.txt allows the path; official public acts | HTTP GET |
| 9 | IT-TN Trento | l.p. 11 Sep 1998 n. 10 art. 4 c. 6 duodecies — national five-year exemption also for first registration abroad, from 2025-01-01 | Consiglio provinciale di Trento, Codice provinciale (`legge.aspx?uid=832`); the page loads its text from `/_layouts/15/DetailControl/CodiceProvinciale_response.aspx` (POST `id=832&tipoContenuto=ultimotesto`), the same request the public page makes | Official provincial code of the Council ("Testo aggiornato al 01 gennaio 2026") | Current consolidated text only | [Note legali](https://www.consiglio.provincia.tn.it/Util/Pages/Note-legali.aspx) captured: contents freely available unless stated; robots.txt disallows only `/doc/clex_*.pdf` and other paths not used | HTTP POST (page endpoint) |
| 10 | ES | RDL 2/2004 — official metadata (`fecha_disposicion`, `fecha_publicacion`, `fecha_vigencia`) | BOE open-data API `…/id/BOE-A-2004-4214/metadatos` | Agencia Estatal BOE | — | as source 6 | REST API (XML) |

Trento's other art. 4 benefits (c. 6 ter, 6 octies–6 undecies) concern hybrid, gas and hydrogen vehicles, not battery-electric ones, and are outside the electric scope of this version.

### Assessed and not acquired (round 2)

| Candidate | Reason | Consequence |
| --- | --- | --- |
| IT-25 Lombardia — official circular 1 Oct 2025 n. 4 (regione.lombardia.it) | Official, but a paraphrase of l.r. 10/2003 art. 48 c. 7 lett. a, undated as a wording, and the act itself is still blocked (NormeLombardia WAF, re-checked) | Snapshot kept as evidence only (DISC-EVT-005); **no Lombardia row** |
| IT-BZ Bolzano — LexBrowser (`lexbrowser.provinz.bz.it`) | `robots.txt`: `User-Agent: * Disallow: /` (snapshot `terms_bz_robots`). Not crawled. | **Bolzano not acquired** |
| FR — Légifrance | Still HTTP 403 (re-checked). The DILA LEGI open dump (`echanges.dila.gouv.fr/OPENDATA/LEGI/`, Licence Ouverte, no credentials) holds the whole code only in a 1.2 GB global archive; daily increments contain only articles changed that day. Storing 1.2 GB of raw for one article is disproportionate to the folder contract. PISTE needs credentials. | **France not acquired**; reopen if a PISTE key or a targeted LEGI extract becomes available |
| DE — `recht.bund.de` | Still HTTP 403 (re-checked) | DISC-EVT-002 stays open |
| IT — the other 16 regions (Abruzzo … Veneto) | Not assessed one by one in this round. Without a regional rule the national DPR 39/1953 art. 20 and L. 449/1997 rows apply; absence of a row is **not** evidence that a region has no own rule | Regional coverage: Piemonte, Valle d'Aosta, Trento only |
| Municipal parking (IT, FR, DE, ES) | Probed Roma and Milano: only service pages and press reports were found; the governing Giunta deliberations (and their history) were not identified as primary acts. A reproducible rule (e.g. largest municipalities by ISTAT population) would also need every selected municipality's acts. The current DDL has no parking benefit type. | **No parking rows** in v2 either |
