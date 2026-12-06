# Category 4 — closure review and historical supplement (2026-12-06)

**Closure review PASS; 1/7 S09 unchanged.** Owner review ZIP WDS_CAT4_CLOSURE_REVIEW_20261206-210954-341144_EVIDENCE.zip SHA256 16fe07e14fc2c37106e99431eb08f3e89b98f5bb4690fbc6e0169c6bea467f85. Independent CRC, exact inventory, seven manifest member sizes/SHA256 PASS. Nested S05 original evidence SHA256 87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda, CRC PASS. Actual transfer ZIP not supplied: owner manifest summary only independently inspected.

## Local transfer and evidence publication

WDS_CAT4_LOCAL_TRANSFER_20261206-210954-341144.zip, 298364791 bytes, 122 members, SHA256 b4e7aaf55bfd70513c87ab7ac98bbf2adb7d38afaf34b67c2921f8371c2da4b7. 30 native exports, four selected CSV exports, 78 selected originals plus two frozen oil raw objects, nine ANAS PDFs excluded. Local transfer only; no redistribution approval. Keep it unchanged for fixed PC.

Owner publication commit d4815a97f294ba45bfcfcf1eee145f309c2414e4 independently verified on remote branch: exact three evidence blob IDs and sizes match owner manifest and prior independent local ZIP checks. Original-byte publication of these three SQL evidence ZIPs is now complete:
- [Eurostat batches](evidence/WDS_CAT4_NATIVE_BATCHED_20261206-152137-684660_EVIDENCE.zip), blob 694d1e52ed2306f0f8d25190bc03f42ee12a766b.
- [ISTAT and residual](evidence/WDS_CAT4_REMAINING_20261206-184204-115168_EVIDENCE.zip), blob 7504f2f82793f574b678c24f99808dd554e93ddb.
- [Document/oil](evidence/WDS_CAT4_DOC_OIL_20261206-204049-167990_EVIDENCE.zip), blob babd505c3f2ca49617c098c41602d62ad51e3b0b.

ISTAT S03 (two assets) and Eurostat macro S03 (one asset) already published with expected GitHub API digests. Mixed traffic/tourism archives and S05 evidence still require rights-filtered publication; do not upload mixed originals or local transfer.

## Actual document and gap triage

41 scanned documents = 37 PDFs (5796 pages) + four nested ZIP inventories. 2229 keyword-selected pages, 15 textless pages, no scan errors. Counts are search triage only, not table extraction/coverage proof. 113 historical workbooks, 526 sheets, 368779 nonempty source cells independently inspected previously; nested original evidence available in current review.

Of 16 failed receipts, two selected statistical scopes recovered (monthly employment rate and regional Eurostat tourism). Remaining 14 failure receipts refer to ten distinct endpoints: four ISTAT historical index/method/glossary endpoints, two ANAS index URLs, three CKAN resource/catalog URLs and one MIT report URL with unescaped spaces. No selected statistical scope missing. ANAS index failures partially mitigated by nine archived reports, all quarantined. Do not equate inaccessible documentation to missing values. CKAN station-level November 2015 is not a continuous road series. MIT Q2 2024 URL encoding failure remains open. The historical tourism index/method/glossary gaps and precise scope implications remain in P01–P07; no blanket completeness claim.

Prioritize direct quantitative controls not yet normalized: household fuel/lubricant expenditure, relevant production/value-added sectors, regional/provincial tourism 2009–2010, and printed CNIT traffic levels. No duplicate ACI vehicle totals, unrelated modes or macro/fuel facts from CNIT. Preserve parent/child categories and reported valuations/geographic levels. Remaining sheets not yet individually dispositioned; do not call historical coverage complete.

## New actual local historical supplement

[Normalizer](prepare_historical_supplement.py) SHA256 1eda61eac564360fa0d0e2e9940ae5a8ebaa378982608c0f8753eb8dbb677240. Two actual runs on nested pinned S05 evidence produced byte-identical [QA](historical_supplement_qa.json) and CSV.GZ; local SQLite all-row exact readback twice and physical uniqueness PASS. No new SQL Server test yet. Gzip SHA256 5f28b0fa4cc75ac3c9f2317d67e3566b52905eadf1a7c4a12a9bde9728e5884c; decompressed CSV SHA256 cb45b0d98d59ec656853e9304d6b7f997ea3920f9bc7f9930d45c1d407b2a607 (cross-platform semantic byte pin).

| Selected scope | Native positions |
| --- | ---: |
| Household expenditure (t33–35, t37–39) | 1622 |
| Production at producer prices (t12–14) | 1342 |
| Value added at basic prices (t24–26) | 1342 |
| Monthly arrivals/nights (Tav2.31, 2009–2010) | 37008 |
| Gross/net occupancy (Tav2.11, 2009–2010) | 1196 |
| Total | 42510 |

42076 numeric, 434 published nonnumeric tokens; 288/288 exact comparisons with existing national monthly tourism tables; 12328 exact accommodation sum comparisons, eight involving published nonnumeric tokens (not coerced to zero), no numeric discrepancies. Original March 2009 header/row offset handled explicitly. 127 and 130 published geographic labels including national/regional/provincial totals, not counts of provinces. Occupancy accommodation scope conservatively unresolved pending methodological confirmation. Native labels, physical keys, exact original values and binary64, year/month, currency/valuation/classification preserved. No new GDP physical duplicate, no cross-vintage harmonization, no summing parents with children. Output is selected native evidence, not automatically additive independent facts. Scope and overlap decisions still required.

## Next bounded owner intervention: targeted road originals

[Runner](prepare_cat4_targeted_road_review.py), SHA256 673ca837fe99533d9f8c4423934ff93f267b7a8388e738c09c9f9b64a0ff8703. Local Python compilation, synthetic PDF page/word/PNG and manifest fixture PASS; wrong hash, page out of range, duplicate page rejected; missing original produces partial evidence ZIP PASS. Actual road PDFs not available in reviewer container (official host DNS failed); selected pages cannot be interpreted from keyword headings alone. Owner reads only pinned existing local traffic archive, S05 evidence and base transfer; no network, SQL, Docker, new downloads or modifications to original data. Capture exact full page raster and text/word coordinates for 20 targeted pages:
- CNIT 2005 pages 170–173, CNIT 2008 pages 175–177;
- CNIT 2022–23 pages 190–193, CNIT 2023–24 pages 74–77;
- MIT Q2 2025 pages 151–155 (estimates by fuel/vehicle class, distinct from actual road counts).
Original 1-based PDF page indexes, not printed page numbers. No ANAS restricted PDFs. No assumptions about numeric coverage before visual review.

Reproduce historical supplement as separate local-only addendum with frozen decompressed CSV pin; retain base transfer unchanged. Return WDS_CAT4_ROAD_REVIEW_*_EVIDENCE.zip, retain WDS_CAT4_HISTORICAL_ADDENDUM_*.zip locally. Actual owner run pending. Next: extract relevant road levels and estimates with full coordinates, finish material gap/disposition audit, canonical native loader and provenance, oil effective overlay validation, rights-filtered publication, migration reconciliation with main, cumulative fixed-PC build. Main unchanged. No S09 increment and no repeat of prior full native SQL tests.

[Road supplement and fixed-PC inputs](S06_ROAD_SUPPLEMENT_AND_FIXED_PC_INPUTS_20261206.md): owner targeted review PASS; 1457 selected road positions, 573 repeated equal CNIT keys, 645 distinct CNIT keys, eight MIT unit-conflict positions held. Local normalization PASS, final transfer consolidation staged; canonical SQL and S09 pending.
