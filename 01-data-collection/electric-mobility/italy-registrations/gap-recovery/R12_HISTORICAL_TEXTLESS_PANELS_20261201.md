# UNRAE R12 — historical quantitative textless panels (2026-12-01)

**Historical S06 candidate; subsequently certified in [R12 S09](CERTIFICATION_R12.md).** [Current R11 S09](CERTIFICATION_R11.md) · [Frozen contract](recovery_20261130/r12_contract.json) · [R3 original review archive](recovery_20261130/r3/github_review_archive_manifest.json).

## Inputs and selection

Pinned private Release 812472192 (89,050,817 bytes); full local SHA-256, CRC and 31 member hashes checked on both replays. Original Book 2013 PDF identities 06fe8d535622ddf361a1615a7e3cc38b775a6e444d833391ca9ffdf3139c0992 and 1c68bb732098cf52981f445c0e0968e39cd841b2f1a162d6369c07b4b0ee6b87 already archived and contributing under R10. Both 54-page PDFs verified. All 18 selected pages rendered; native text absent. The two decoded image parts per page have identical digests, dimensions and coordinate boxes across variants; full-page renders are not asserted identical. No new originals or snapshots. Prior R10 pages 10/11 do not overlap this selection.

| One-based PDF page | Panel | Positions per variant | Period |
| --- | --- | ---: | --- |
| 17 | Buyer sex shares | 6 | 2005, 2012, 2013 |
| 21 | Region top/bottom five rank and change | 20 | 2013 vs 2012 |
| 22 | Province top/bottom five rank and change | 20 | 2013 vs 2012 |
| 23 | Private buyer sex by area | 24 | 2005, 2013 |
| 28 | Commercial body classification counts | 44 | 2010–2013 |
| 35 | Used counterparties | 8 | 2012–2013 |
| 38 | Export age shares | 12 | 2011–2012, Jan–Sep 2013 |
| 40 | Turnover by channel EUR billion and change | 12 | 2011–2013 |
| 41 | Assofin funded credit flows EUR billion, share, change | 21 | Jan–Sep 2013 vs 2012 |
| Total | Nine panels per variant | 167 | 2005–2013 |

334 source physical/logical positions, all numeric; 167 distinct printed positions replicated in two source variants, **not independent measurements**. Manual visual transcription of printed labels only, no OCR or bar-height estimation. Entire image-panel bbox and logical row/column retained, not native word bbox. Original literal tokens (including decimal-dot Assofin amounts and signs separated by spaces) and source labels retained. Preserve top/bottom only, not full geographic ranks; no inference for omitted middle ranks. Body counts use commercial classification rather than ministerial registration category. 2013 used counterparties and exports provisional; 50 Jan–Sep flags and 16 provisional flags across variants. Turnover actual customer price including IVA/IPT/discounts/options; Assofin consumer credit funded flows distinct from Experian requests. Auto-new subset excluded from additive total check. No assumption that shares are comparable across scopes.

## Validation and integration

94 arithmetic/order checks (47 per variant), all pass: sex shares, body totals, used/export share sums, rounded turnover change intervals, funded-credit totals excluding subset, geographic rank/change ordering. Two deterministic replays, three byte-identical exports each. 334 unique IDs/logical physical keys, 28 technical grouped SQL checksums expected. 14 semantic validation mutations and three export hash mutations rejected per replay; four scripts compile, package CRC and member byte checks pass. Replay verifies image identities and frozen labels, not independent pixel reading. R12 full preflight tested with real R12 exports and simulated prior 61,099 domestic / 255 comparative / 223 snapshot context, cross-table collision rejected; actual combined preflight/real SQL pending. R11 runner body retained except function signature and disposable database/container naming, R12 appended after previous gates. Expected 61,433 domestic + 255 comparative = 61,688 / 223, 31 load groups with exact readback twice and zero repeat inserts, 28 R12 technical groups, 334 manual/variant flags each, 50 Jan–Sep flags, 16 provisional flags, two negative SQL constraints, full fact/provenance/view regression including 464 original view rows, 40 Ember / 80 MASE pairs and earlier aggregate checks. No new DDL; 47 canonical migrations.

## Separate full report acquisition

R11 optional download rejected both official hosts at a combined page/title condition, exact failed subcondition unknown; no retained bytes. R12 owner wrapper optionally retries after publishing SQL candidate, retains bounded readable PDF from official HTTPS hosts in a separate **quarantine** review ZIP with SHA-256, page count, independent title/page check results, native cover excerpt and rendered cover; no automatic upload, source acceptance or SQL inclusion even if these checks pass. Synthetic fixture with wrong page count and absent title correctly retained for review; simulated retrieval failure remained pending. Actual report acquisition not tested locally. Review raw identity and redistribution/retention before extraction and archive.

## Remaining

223 previously acquired identities / 3,719 pages all contribute. After R12 S09, the 18 selected quantitative textless pages will have selected printed values; other embedded charts and native tables remain open. Other ten of the 28 previously classified textless pages are cover/context/methodology, forecast or organizational (prior topic screening); 15 baseline textless pages already reviewed separately. No closure of other quantitative material, nine missing historical monthly observations, 21 publication hints, 25 unverified dates, full baseline PDF replay or unified build/restore. Full Credit & Mobility report additional, not acquired/certified.

Certification transition (2026-12-01): owner joint SQL PASS; independent remote artifact verification and two frozen-transcription replays PASS. 61,688 / 223. Owner full report quarantine ready, 41 pages and native title check false; original candidate bytes not yet independently reviewed. [Status](recovery_20261130/r12/full_report_acquisition_status.json). Original contract retained.
