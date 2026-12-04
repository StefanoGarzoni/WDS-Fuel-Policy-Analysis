# MIMIT press releases — S09 Certification

**Status: S09 · Analysis Ready (2026-12-04), version `official-press-S09-v1`, only for the certified rows and with the restrictions defined below.** This does not claim that MIMIT (or MISE before it) published nothing before 2022-10-22, that every item published after the 2026-12-04 listing is included, or that every loaded row is certified.

Source ID `EVENTS_AND_NEWS__OFFICIAL_PRESS`. Source: [MIMIT press archive](https://www.mimit.gov.it/it/notizie-stampa) (`/it/notizie-stampa`, all 90 listing pages and 1,799 item pages, acquired 2026-12-04). Reuse terms: MIMIT legal notice in the S03 snapshot (`20261204T152704Z/0002_note_legal_notice.html`, SHA-256 `b4c87d45…61ca`): texts under CC-BY 3.0, cite source and page URL; images, logos and third-party content excluded (not acquired). Owner decisions: D3, D8, D9, D10 ([S01](../S01_DECISIONS_OFFICIAL_PRESS_GDELT_20261204.md)), D14 ([S03 storage](../S03_OFFICIAL_PRESS_STORAGE_DECISION_20261204.md)), D15 ([S05](../S05_OFFICIAL_PRESS_DECISIONS_20261204.md)), D16 ([S06](../S06_OFFICIAL_PRESS_DECISIONS_20261204.md)), D17 ([S08](../S08_OFFICIAL_PRESS_DECISIONS_20261204.md)).

## Certified scope

| Table | Certified | Loaded |
| --- | ---: | ---: |
| `wds.news_events` | 1,769 | 1,799 |
| `wds.news_event_act_links` | 3 | 7 |
| `wds.news_event_relevance` | 1,769 (adopted rule `relevance_rules_v2` only) | 3,598 |
| `wds.source_snapshots` / `wds.news_snapshot_lineage` (this source) | provenance only | 1,889 / 1,889 |

- **Certified rows:** the rows with `certified = yes` in [processed/s09_certified_rows.csv](processed/s09_certified_rows.csv), written by [certify_official_press.py](certify_official_press.py). The file has one row per loaded row of the three tables (5,404 rows), with `table`, `source_snapshot_sha256`, `item_url`, `row_key` (published date; `act_key|linked_source_id|linked_event_code`; `rule_version|relevance_class`), `certified`, `reason` and `restrictions`.
- **Items:** 1,769 press items, published 2022-10-22 to 2026-12-04 (2022: 51, 2023: 336, 2024: 446, 2025: 494, 2026: 442); 672 of them carry an `event_date`.
- **Relevance (adopted rule v2, D15):** fuel 62, energy 38, not_relevant 1,669 among the certified items. The 1,799 v1 rows stay loaded as the earlier rule and are not certified for analysis (`D15 rule_not_adopted`).
- **Act links:** 3 links, all to Category 2 `ev-incentives` acts: DD 27 luglio 2026 (`DD_20260727`), DPCM 20 maggio 2024 (`DPCM_20240520`, item of 2024-06-26) and L. 234/2021 (`LAW_20211230_234`). **No certified link reaches `policy-timeline` or `eu-sanctions`.**
- **Dates:** `published_date` is the visible date on the item page, checked against the archive listing (1,799 of 1,799 equal, 0 mismatches); precision `day` (D15); `available_from_date` = `published_date` + 1 day (Europe/Rome). `event_date` comes only from the photo-gallery caption (`event_date_rule_v1`). A legal effective date is read only from the linked `wds.policy_events` row, never from press text. Retrieval time is in `wds.source_snapshots`.
- **History:** from the earliest item of the MIMIT archive (2022-10-22) to the listing read at 2026-12-04T15:27Z. Earlier MISE releases are not covered (D3); no row is inferred before the first item, and the 1970 floor is not reached by this source.

```sql
-- load processed/s09_certified_rows.csv into #certified first (columns as in the file; [table] is a reserved word)
SELECT e.* FROM wds.news_events_known_at(@as_of) e
JOIN #certified c ON c.[table] = 'news_events' AND c.source_snapshot_sha256 = e.source_snapshot_sha256
 AND c.item_url = e.item_url AND c.certified = 'yes';
SELECT r.* FROM wds.news_event_relevance_known_at(@as_of) r
JOIN #certified c ON c.[table] = 'news_event_relevance' AND c.source_snapshot_sha256 = r.source_snapshot_sha256
 AND c.item_url = r.item_url AND c.row_key = CONCAT(r.rule_version, '|', r.relevance_class) AND c.certified = 'yes';
SELECT l.* FROM wds.news_event_act_links_known_at(@as_of) l
JOIN #certified c ON c.[table] = 'news_event_act_links' AND c.source_snapshot_sha256 = l.source_snapshot_sha256
 AND c.item_url = l.item_url AND c.row_key = CONCAT(l.act_key, '|', l.linked_source_id, '|', l.linked_event_code)
 AND c.certified = 'yes';
```

## Excluded from certification (loaded and flagged)

| Excluded rows | Reason | Issue |
| --- | --- | --- |
| 30 items (`news_events`), their 30 adopted relevance rows (4 fuel, 1 energy, 25 not_relevant) and 3 act links | The page carries an "Ultima modifica" block (`modified_at_source` set, updated 1 to 414 days after publication). Only the updated text is stored, so the body-derived fields (relevance class, act links, `event_date`) may rest on text that was not public on `available_from_date`. Title, publication date and availability are sound, but content at publication is not proven. Owner decision D17, option (b), the same rule as PT-017 in `policy-timeline` | OP-007, OP-015 |
| 1 act link: `DM:2024-06-12` → `charging-grants` `DD_20240612` (item `bonus-colonnine-il-29-aprile-ripartono-i-contributi-per-gli-utenti-domestici`) | The linked act has no `public_known_date` in Category 2 (`not_proven`), so `news_event_act_links_known_at` never shows it. The row stays loaded; Category 2 is not changed. Not certified for as-of use; not classifiable in RQ1 (D17) | OP-014 |
| 1,799 relevance rows of `relevance_rules_v1` | Earlier rule kept as a record; v2 is the adopted rule (D15). Not an error, not certified for analysis | OP-012, D15 |

The 3 excluded links are the two links of `ecobonus-2024-pubblicato-in-gazzetta-ufficiale-il-dpcm-con-le-misure-per-il-nuovo-piano-incentivi-auto` (DPCM 20 maggio 2024, L. 178/2020) and the only `policy-timeline` link, DL 33/2026 → `IT:26G00052:2.1` on `mimit-riunita-commissione-allerta-rapida-prezzi-su-carburanti-e-inflazione-con-sottosegretario-bizzotto-e-garante`.

The 30 excluded items (published date, last update, item path under `https://www.mimit.gov.it/it/notizie-stampa/`):

| Published | Updated | Item | Adopted class |
| --- | --- | --- | --- |
| 2022-12-23 | 2023-01-04 | `con-legge-di-bilancio-e-decreto-milleproroghe-novita-per-imprese-e-consumatori` | not_relevant |
| 2023-11-10 | 2023-11-13 | `mimit-urso-incontra-rappresentanti-filiera-nucleare` | energy |
| 2023-11-17 | 2023-12-21 | `concorso-lntellectual-property-award-2023-rivolto-ad-universita-ed-enti-di-ricerca` | not_relevant |
| 2023-11-20 | 2024-02-01 | `notizia-oggi-20-11` | not_relevant |
| 2024-04-22 | 2025-03-12 | `adeguamento-dei-limiti-dei-campi-elettromagnetici` | not_relevant |
| 2024-05-25 | 2024-05-27 | `ecobonus-2024-pubblicato-in-gazzetta-ufficiale-il-dpcm-con-le-misure-per-il-nuovo-piano-incentivi-auto` | fuel |
| 2024-06-12 | 2024-06-13 | `ecobonus-dal-17-giugno-al-via-incentivi-per-taxi-e-ncc` | fuel |
| 2024-06-27 | 2024-07-10 | `rc-auto-riunita-al-mimit-commissione-allerta-rapida-su-andamento-prezzi-2024` | not_relevant |
| 2024-07-03 | 2025-01-22 | `inaugurata-al-mimit-la-mostra-gli-scultori-della-velocita-i-capolavori-dei-maestri-carrozzieri-modenesi` | not_relevant |
| 2024-07-04 | 2025-08-22 | `alfabetizzazione-mediatica-e-digitale-a-tutela-dei-minori-on-line-lavviso-pubblico` | not_relevant |
| 2024-07-06 | 2024-07-15 | `pubblicate-le-linee-guida-del-credito-dimposta-in-ricerca-e-sviluppo-innovazione-tecnologica-design-e-ideazione-estetica` | not_relevant |
| 2024-08-07 | 2024-09-12 | `mimit-al-via-il-piano-transizione-5-0-apre-oggi-alle-12-la-piattaforma-per-prenotare-gli-incentivi` | not_relevant |
| 2024-12-05 | 2024-12-20 | `chimica-urso-serve-politica-industriale-pragmatica-al-lavoro-su-nonpaper-e-revisione-cbam` | not_relevant |
| 2024-12-13 | 2025-02-04 | `chimica-prosegue-confronto-tecnico-al-mimit-su-stabilimenti-versalis-in-sicilia` | not_relevant |
| 2024-12-13 | 2024-12-16 | `mimit-400-milioni-per-sostenere-lo-sviluppo-delle-tecnologie-critiche-ed-emergenti` | not_relevant |
| 2024-12-16 | 2025-10-08 | `manovra-urso-con-bonus-elettrodomestici-coniughiamo-sviluppo-industriale-e-transizione-green` | not_relevant |
| 2025-04-04 | 2025-04-07 | `uffici-di-trasferimento-tecnologico-utt-finanziamento-per-i-progetti-di-universita-e-centri-di-ricerca-italiani` | not_relevant |
| 2025-06-25 | 2025-07-07 | `carburanti-commissione-allerta-rapida-mimit-verso-la-stabilizzazione-dei-prezzi-alla-pompa` | fuel |
| 2025-09-10 | 2025-09-11 | `imprese-e-online-la-nuova-sezione-societa-benefit-dedicata-alle-imprese-che-adottano-questo-nuovo-modello-imprenditoriale` | not_relevant |
| 2025-09-30 | 2025-10-01 | `imprenditoria-femminile-premiati-a-palazzo-piacentini-i-3-progetti-vincitori-del-contest-make-it-a-case-promosso-dal-mimit-e-gestito-da-invitalia` | not_relevant |
| 2025-11-10 | 2025-11-17 | `transizione-5-0-urso-convoca-associazioni-dimpresa-al-mimit` | not_relevant |
| 2026-04-08 | 2026-04-10 | `consultazione-sulla-strategia-nazionale-2026-2028-in-materia-di-valorizzazione-delle-conoscenze-e-di-trasferimento-tecnologico` | not_relevant |
| 2026-04-22 | 2026-04-27 | `asi-e-mimit-al-via-il-percorso-sullumanesimo-spaziale-per-la-permanenza-umana-oltre-la-terra` | not_relevant |
| 2026-04-22 | 2026-04-23 | `mimit-mit-obbligo-assicurazione-monopattini-dal-16-luglio` | not_relevant |
| 2026-06-10 | 2026-07-07 | `commercio-adottate-le-linee-guida-ambulanti` | not_relevant |
| 2026-06-22 | 2026-06-23 | `mimit-505-milioni-per-ricerca-e-sviluppo-nelle-regioni-del-mezzogiorno` | not_relevant |
| 2026-06-24 | 2026-10-01 | `mimit-mur-urso-e-bernini-firmano-atto-di-indirizzo-strategico-2026-2028-per-la-valorizzazione-delle-conoscenze-e-il-trasferimento-tecnologico` | not_relevant |
| 2026-07-01 | 2026-07-02 | `internazionalizzazione-cabina-regia-mimit-maeci-approva-linee-strategiche-2026` | not_relevant |
| 2026-08-06 | 2026-09-28 | `mimit-riunita-commissione-allerta-rapida-prezzi-su-carburanti-e-inflazione-con-sottosegretario-bizzotto-e-garante` | fuel |
| 2026-09-07 | 2026-09-28 | `automotive-300-mln-per-la-filiera-con-mini-contratti-di-sviluppo` | not_relevant |

**Consequence:** the certified subset keeps 62 of 66 fuel items and 38 of 39 energy items. Two fuel items about the 2024 Ecobonus DPCM and taxi/NCC incentives, two Commissione allerta rapida fuel-price items (2025-06-25, 2026-08-06) and one nuclear item (2023-11-10) are not certified as publication-time content; they are usable descriptively only. A missing certified row never means that MIMIT published nothing on that day.

## Restrictions on certified rows (loaded, flagged, not corrected)

| Rows / columns | Restriction | Issue |
| --- | --- | --- |
| 1 item (`ue-urso-a-bruxelles-incontra-ministri-di-svezia-...`), `body_text` | One character missing in the source page (invalid UTF-8 byte, decoded as U+FFFD); `body_utf8_valid = 0`; not reconstructed | OP-005 |
| `modified_*` columns | Verbatim "Ultima modifica" text; every item with an update block is excluded above. The other items show no update block, which is the page's statement, not proof that they were never edited | OP-007, OP-015 |
| `event_date` (672 certified rows) | The publisher's photo-caption date, not a verified event fact and never a forecasting time; NULL where the caption is missing, ambiguous, after publication or more than 31 days before it (status recorded) | OP-010 |
| `news_event_act_links` | Act-level links: the cited provision can differ from the linked event's provision (e.g. L. 234/2021 cited for the Fondo straordinario editoria, event art. 1 c. 810). 221 citation rows have no candidate event and 6 were rejected; none is a link | OP-009, OP-011 |
| `news_event_relevance` | `relevance_rules_v2` is a documented keyword rule (energy only in title or tags; biofuel-only fuel ignored), adopted by the owner; the review samples were not filled in, so the class is **not a human judgement** (`owner_review = not_reviewed`) | D15, OP-012 |
| `published_at_source` | Verbatim markup `datetime` attribute; not used for timing (D15) | OP-006 |
| `v_official_press_monthly_mase` (072) | Counts adopted fuel/energy items of the previous month by `available_from_date` and **includes the 5 excluded relevant items**: the counts of 10 rows (months 2023-12, 2024-06, 2024-07, 2025-07, 2026-09, both fuels) and `last_relevant_published_date` of 6 of them (2023-12, 2025-07, 2026-09) differ from a count over certified items only; recount with the query above for certified use. The classes are not split by fuel type: petrol (benzina) and diesel rows of a month carry the same counts. NULL outside the covered months 2022-12..2026-10 | OP-015, README S08 |
| RQ1 / RQ2 results of S08 | Descriptive only: link positions and date-window counts are not causal estimates, and date proximity to eu-sanctions acts is no more frequent for relevant items than for the baseline. No price relation was estimated | README S08 |
| All rows | A press item is the publisher's statement, not a confirmed event (category analysis convention). Texts are Italian as published; nothing is summarised or translated | S01 |

**Leakage rule.** Forecasting and event-study features use an item only from `available_from_date` (the Europe/Rome day after `published_date`), through `wds.news_events_known_at(@as_of)`, `wds.news_event_relevance_known_at(@as_of)` and `wds.news_event_act_links_known_at(@as_of)` (a link also needs the act's `public_known_date <= @as_of`), restricted to the certified rows as above. Never filter on `event_date`, `published_at_source`, `modified_*`, `listing_date` or retrieval time, and never on an act's effective date. S08 proved this on every day 2022-10-21..2026-12-06 with four negative controls.

## Not covered

- MISE releases before 2022-10-22 (D3); other publishers: MEF, MASE, Presidency of the Council, EU Commission and Council press (D8, D9).
- Items published after the listing read at 2026-12-04T15:27Z; they need a new snapshot and a new version.
- Attachments (117 links recorded, not downloaded), images, video and third-party content (S01 exclusion, CC-BY 3.0 limits).
- The first text version of the 30 updated items (not in any snapshot, OP-007).
- Act identity of the 221 `unverified` citations (no candidate event loaded by any dataset).
- Persistent database deployment; the B03 integrated load does not include this source.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| S01-S03 | [Requirements, source assessment, acquisition](README.md); 3 manifests, `acquire_official_press.py verify`: **VERIFY PASS** (S09 rerun 2026-12-04; superseded orphan `20261204T144724Z` reported by name, OP-002); `package_release_assets.py verify`: **VERIFY PASS** (4 archives, members byte-identical, repack identical); GitHub digests of the 4 release assets re-read with `gh api` (read only): equal to the manifest SHA-256 and sizes |
| S04-S06 | S09 rerun of `profile_official_press.py selftest`, `validate_official_press.py selftest` and `validate` (**HARD CHECKS: PASS**), `normalize_official_press.py selftest` and `normalize` (**CHECKS: PASS**), `acquire_official_press.py selftest`: all PASS; every file of `processed/`, the scripts, rule files and manifests byte-identical before and after the rerun |
| S07 | [S07 log](processed/S07_SQL_RUN.log): fresh disposable SQL Server 2022 (RTM-CU28) 16.0.4325.4, 2026-12-04T21:38:17Z-21:40:49Z, exit 0, password in 0 lines. **72 migrations** (001-072; 072 is present on disk since S08, so this S07 rerun applies it too; the only differences from the S07-stage log are `applied 72 migrations` and the `module_definitions_051_069_070` state row, which counts every non-`news_` module and so now includes the 072 view: 72 modules, unchanged before and after the load), 071 a second time (30 objects unchanged); baseline of the 16 Category 2 loaders (the same 8 allowed B03D failures), policy-timeline 12/12 and eu-sanctions 14/14 S07 checks; 7 of 7 link targets found once (808 `policy_events` rows, 0 of this source); loader `18dfc699…7e96` (rebuilt byte-identical) pass 1 inserts 1,889 / 1,889 / 1,799 / 7 / 3,598, pass 2 inserts 0; **13/13 S07 checks PASS**; other sources unchanged; official-press rows unchanged after the 18 baseline loaders; round trip of 1,806 rows; 11 negative checks; ALL CHECKS PASSED |
| S08 | [S08 log](processed/S08_SQL_RUN.log): fresh disposable container, 2026-12-04T21:40:49Z-21:43:55Z, exit 0, password in 0 lines; **byte-identical to the S08-stage log** (`6e72845a…1d`): full S07 proof with 72 migrations, certified partner loaders (Brent 9,132, MASE 740, second pass 0), 072 applied twice, **15/15 S08 checks PASS** (no leakage on every day 2022-10-21..2026-12-06, four negative leakage controls detected), view equal to the CSV computation for all 740 rows, policy-timeline 8/8 and eu-sanctions 10/10 S08 checks, other sources unchanged, ALL CHECKS PASSED |
| S09 | Regression rerun above on the fingerprints below; discrepancy decisions OP-001 to OP-015 reviewed; certified rows defined by D17; `certify_official_press.py selftest` PASS and two `certify` runs byte-identical; ER, database README and category catalog synchronized |

## Reproduction

From `01-data-collection/events-and-news/official-press/` (Git Bash, Python 3, Docker for the SQL steps):

1. Raw pages: `gh release download official-press-raw-20261204 -p '<asset_name>'` for the four assets in [manifest/github_release_assets.json](manifest/github_release_assets.json), check each SHA-256 against that file, and unpack each archive into `raw/` (members match `raw/SNAPSHOT_MANIFEST_*.csv`). Then `python -I package_release_assets.py verify` and `python -I acquire_official_press.py verify`.
2. Offline pipeline: `python -I profile_official_press.py profile`, `python -I validate_official_press.py validate`, `python -I normalize_official_press.py normalize`, `python -I certify_official_press.py`; every output must equal the fingerprints below.
3. SQL proof: `MSSQL_SA_PASSWORD=<generated per run> ./run_sql_validation.sh s07 > processed/S07_SQL_RUN.log` and the same with `s08` (fresh disposable SQL Server 2022 container, no published port, removed on exit). The runner rebuilds the loader with `build_loader_official_press.py` and needs, read only, the 16 Category 2 loaders and the certified generated loaders of `policy-timeline` (`load_policy_timeline_sqlserver.sql` `c8dfc7ac…e21f`, `mase_monthly_s08_loader.sql` `e7ec6eed…0b6a`) and `eu-sanctions` (`load_eu_sanctions_sqlserver.sql` `525e59a3…ad54`, `partner_s08_loader.sql` `bbe7528a…e028`), whose SHA-256 it checks.

## Review limits and conditions

- Parsing, verification, link checks and the certification review were done by an AI agent. Relevance classes and `event_date` are rule outputs; the act links were checked against stored source files (S05 evidence in `s05_act_links.csv`). No person has read the press texts for this certificate.
- At certification the artifacts are not yet committed. The version is fixed by the fingerprints below; the commit that adds this file is the reproducible version. The raw pages are in the GitHub Release (D14), not in Git; the generated loader `load_official_press_sqlserver.sql` is not in Git ([.gitignore](.gitignore)) and the runner rebuilds it byte-identical.
- All fingerprinted files keep exact bytes in Git: `* -text` in [.gitattributes](.gitattributes) (this folder), `071`/`072` in `database/schema/.gitattributes`, and the five decision files in `events-and-news/.gitattributes`.
- Any change to the files below, or a new source vintage, requires a new version and recertification.

## Human review

*Completed by the project owner.*

- Reviewer, date: Mattia Donghia, 2026-12-04
- Result: all OK. The owner reviewed the checklist below and reported no finding. The sample rows were not recorded.
- Suggested checklist (record the sample rows or seed):
  - a sample of certified items: title, visible publication date and URL against the stored page or the live site;
  - a sample of the 30 excluded items: the "Ultima modifica" block is on the page;
  - the 3 certified act links and the OP-014 link: cited act and linked event;
  - a sample of v2 fuel / energy / not_relevant classes (the S05 review sample can be used);
  - a sample of `event_date` values against the photo captions;
  - the discrepancy decisions OP-001 to OP-015 and decision D17;
  - the S07 and S08 logs (ALL CHECKS PASSED, no password in the logs).

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [processed/news_events.csv](processed/news_events.csv) | `bc554fed7150b6fc135a9a26230e26dcb4582ddbf7a27008b781a976068ff10a` |
| [processed/news_event_act_links.csv](processed/news_event_act_links.csv) | `68b2d9cf6366908f45b032eaf18aa3789e2a4b094a1154bb90cfcfa86ca50ab7` |
| [processed/news_event_relevance.csv](processed/news_event_relevance.csv) | `31d2b886d81c473e1212ced93f91b52942ed8fe2492bc39fd384b4fd88e69a0c` |
| [processed/source_snapshots.csv](processed/source_snapshots.csv) | `3e417feb4468b4e908480169801f26e64706ff475c5294967b1c45665fc70034` |
| [processed/s09_certified_rows.csv](processed/s09_certified_rows.csv) | `88fb9bd5de479542e7755cfcc3d3d80b08d6479c69dbc68cbe5c603d7a5105f9` |
| [processed/s06_quality_report.json](processed/s06_quality_report.json) | `8cce95ad4d8474b65c61836962ad1eae63d8aa82ec15fa3c9e300c5655ffe36f` |
| [processed/s05_quality_report.json](processed/s05_quality_report.json) | `0606bd9617a2a81261da3198203ceed45173043afbebb733d89a2da699cdc4fc` |
| [processed/s05_act_links.csv](processed/s05_act_links.csv) | `03107fe66a99e0a9de8fb7d7213d8bb22e0b4cba444d09f678565910785d66d6` |
| [processed/s05_event_dates.csv](processed/s05_event_dates.csv) | `bab790de7942a08af9a1065a5bc6b35f908e8ff6d00daad2da43ddceae7b18fe` |
| [processed/s05_relevance_v2.csv](processed/s05_relevance_v2.csv) | `082c146f806be43c01ded82ef05b59a01220ed4e3b92ce18b7d7e3b58ead8ee4` |
| [processed/s05_relevance_transitions.csv](processed/s05_relevance_transitions.csv) | `08448cddbe815fdb70e2af0bb09f2e481bdae7a5760f37bdb08c66cb5d14f3a7` |
| [processed/s05_relevance_review_sample.csv](processed/s05_relevance_review_sample.csv) | `b420477e2768b44c737ae13044ecb4a57a1ea650aca9ba4b02ce916069f60df4` |
| [processed/s04_items.csv](processed/s04_items.csv) | `ef86611839784b30d9eab1471ab948e64fd692fa8e9dc4bc3166199fd30d26dd` |
| [processed/s04_act_citations.csv](processed/s04_act_citations.csv) | `6e6561c2bed5929c0e793ff7f1a5441f91fb88a88a44d27fdffda3bae5da3cb5` |
| [processed/s04_relevance.csv](processed/s04_relevance.csv) | `12aa2fb48596c0c1a8d6dba9520959c3502d2b9cc58f802e58e294cda7c0ec0f` |
| [processed/s04_relevance_review_sample.csv](processed/s04_relevance_review_sample.csv) | `c3f02621fd2ba80516238f721705efef05566f3d7ce9b03ee5a43bd552586986` |
| [processed/s04_date_mismatches.csv](processed/s04_date_mismatches.csv) | `ad7bf8779be191d26452a6cb29bb53e7a2d93ad8993420b6aa178f73c3e79f8b` |
| [processed/s04_profile.json](processed/s04_profile.json) | `b16415b62edfc116efc028b691b3697f657cc885fde89f17569f509b4af3d5c2` |
| [processed/S07_SQL_RUN.log](processed/S07_SQL_RUN.log) | `1610cbadb260208e4b657f124547a97d8718a7d440d8fa702b625bc98026020b` |
| [processed/S08_SQL_RUN.log](processed/S08_SQL_RUN.log) | `6e72845ad3986a64f7798df1b12148773e784da45ca963f7365968824697e61d` |
| [relevance_rules_v1.json](relevance_rules_v1.json) | `2d0bb7a940d9cf97355045ccf173de7ef3244531de611f985b8afe7f4ab3b42b` |
| [relevance_rules_v2.json](relevance_rules_v2.json) | `193f58eb2f5ddd0cce051098fb9988ae5a4001b800c3ce185efb739a393e5e81` |
| [corrections.json](corrections.json) | `e947c280b7b6efb6c7291bad2b5277e0df1bbf8523f2e8f04fe58af072440877` |
| [acquire_official_press.py](acquire_official_press.py) | `9f6475dcf542dc0947f05f856190cd8740ff3f75839fcb2b60cc2d054bc03dd8` |
| [profile_official_press.py](profile_official_press.py) | `5cae5b09ab171076c710b532c7a47878daff781364adba3a8c452ad08095dde5` |
| [validate_official_press.py](validate_official_press.py) | `c3f78d0e562a400cdfa38c6502f581e31aede2e71c8e7245e5d34d3e0c3d9682` |
| [normalize_official_press.py](normalize_official_press.py) | `408e6536e5d3c25a7719173fb23036f6312a6de8fc58fd261322d41f6012c575` |
| [package_release_assets.py](package_release_assets.py) | `644437f5ebf85928005cf13850081f7aa1e82c309d6b627323db597a309ebebe` |
| [build_loader_official_press.py](build_loader_official_press.py) | `e973947217877652348a9a3919b5a1b150579eeccf9696460893b51d8ce10d15` |
| [certify_official_press.py](certify_official_press.py) | `2cced2436d39d9f775b242f6a6b5613af370660734edd79e278bc3e89e8cf18b` |
| [validate_official_press_s07.sql](validate_official_press_s07.sql) | `3ae77fcc13ca8e42e0b76f0b928080b6d6126ab0d0982e00d48b007c60c31acf` |
| [validate_official_press_s08.sql](validate_official_press_s08.sql) | `8527b2404a239f37103c310f91430cca7297e4cd01705897fa301cefb7614004` |
| [run_sql_validation.sh](run_sql_validation.sh) | `e8a09ab47cbc95605fc1d6a7c9e988d7220d269f3d8e340b90854729d1ffaecc` |
| [manifest/github_release_assets.json](manifest/github_release_assets.json) | `969d8bdd138947747e813223d58ec2cce7428247520a3d6e2b1d11d2240e2790` |
| [raw/SNAPSHOT_MANIFEST_20261204T144645Z.csv](raw/SNAPSHOT_MANIFEST_20261204T144645Z.csv) | `2b3c26fd020bc771f9f4eb7a578e47bb53a34fd91f97020871721967e5bffba2` |
| [raw/SNAPSHOT_MANIFEST_20261204T152704Z.csv](raw/SNAPSHOT_MANIFEST_20261204T152704Z.csv) | `488994b52ba62ac0b3da2d874969b5dd7edc0054ad06f9fce7204b48adfef3c6` |
| [raw/SNAPSHOT_MANIFEST_20261204T192141Z.csv](raw/SNAPSHOT_MANIFEST_20261204T192141Z.csv) | `a9e6adbf82b601f98eb316929219d1af63df003282dbe3f9caad77ddd82c2be7` |
| `load_official_press_sqlserver.sql` (generated, not in Git) | `18dfc6998d440898ee7606f2cb0408d3e39fe36312df8908f91ffaf2ae6f7e96` |
| [071_news_events.sql](../../database/schema/071_news_events.sql) | `858d78d6a5b1d3cb3a8ba83c59bd691449f5a408511cb4218804a9aaad9cc73e` |
| [072_official_press_monthly_view.sql](../../database/schema/072_official_press_monthly_view.sql) | `565e4d5d3b39628549680fd071f62fa9292332950350589928f67ad1f6d9fe84` |
| [S01_DECISIONS_OFFICIAL_PRESS_GDELT_20261204.md](../S01_DECISIONS_OFFICIAL_PRESS_GDELT_20261204.md) | `75f2398015e2a6c161e8333a3665c29addfd800ce5fb4b400fcd967ac673bb05` |
| [S03_OFFICIAL_PRESS_STORAGE_DECISION_20261204.md](../S03_OFFICIAL_PRESS_STORAGE_DECISION_20261204.md) | `16bf4dd997b25a45fde746d6569b9e730fdd0026d17bc36536eea515025a7bd3` |
| [S05_OFFICIAL_PRESS_DECISIONS_20261204.md](../S05_OFFICIAL_PRESS_DECISIONS_20261204.md) | `06085a6c132af0027447886fbcc88e486f22c6698ba439fffcb401fb2ac4cfcf` |
| [S06_OFFICIAL_PRESS_DECISIONS_20261204.md](../S06_OFFICIAL_PRESS_DECISIONS_20261204.md) | `d8c19ed671b7f562fb77640bb12195230793cdc89341b885691d1f3f8ab3a26b` |
| [S08_OFFICIAL_PRESS_DECISIONS_20261204.md](../S08_OFFICIAL_PRESS_DECISIONS_20261204.md) | `b77c836bff77aa39c223188606246f0d941a1a48ada5422be057a8143b6045a3` |
| Release asset `official-press_raw_20261204T144645Z.tar.gz` (ID 833831047, 537 bytes, GitHub digest equal) | `fdf40d1b01d91ce49429ecc62fdfdfc7a33882760489fe4d0ce2b445922b8f28` |
| Release asset `official-press_raw_20261204T144724Z.tar.gz` (ID 833831024, 16,437,002 bytes, GitHub digest equal) | `d3afc23eb4e386d462fb3f5b54e094130a74da6a5a8b6bb42f9e14a443e97698` |
| Release asset `official-press_raw_20261204T152704Z.tar.gz` (ID 833831022, 27,326,734 bytes, GitHub digest equal) | `a41484d6500abe6b2032db647fc4792ec352fb40fc3162bd649cec3b0d0df3f8` |
| Release asset `official-press_raw_20261204T192141Z.tar.gz` (ID 833831021, 25,344,725 bytes, GitHub digest equal) | `431f5323d53b80aa3fa2b8424c9224a4cf75ae9fecbec2713fdc8a426985c116` |
