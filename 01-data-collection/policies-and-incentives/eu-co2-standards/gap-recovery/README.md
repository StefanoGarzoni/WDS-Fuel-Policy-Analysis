# eu-co2-standards post-S09 recovery (P01-P07, 2026-12-03)

[eu-co2-standards](../README.md) · [S09 v1 certificate](../CERTIFICATION.md) · [discrepancies](../DISCREPANCIES.md) · [protocol](../../../POST_S09_RECOVERY.md)

Additive workspace for the post-S09 gates. **Nothing certified in S09 v1 is changed**: the processed CSVs, the loader, the S08 script and `raw/` keep their committed bytes. This directory is not a dataset of its own.

## P01 — baseline (completed)

[P01_BASELINE_20261203.json](P01_BASELINE_20261203.json) from [build_p01_baseline.py](build_p01_baseline.py) at HEAD `47b0372` (read-only; never overwrites a frozen baseline). Certified rows are read from the HEAD git blobs.

| Check | Result |
| --- | --- |
| Raw | 3 manifests, 38 files, 0 hash mismatches |
| Rows | 23 events (7 Parliament-and-Council, 15 delegated, 1 Commission regulation), 27 targets, M1/N1, target years 2020/2025/2030/2035, 5 units |
| Duplicates | 0 physical, 0 natural-key |
| Zeros | 0 |
| Semantic repeats | 2 pairs: 443/2009 95 g and 510/2011 147 g reworded by 333/2014 and 253/2014 with the same figure (wording versions, not independent observations) |
| Same figure in several acts | 95 g (M1, 2020) in 443/2009 and 2019/631; 147 g (N1, 2020) in 510/2011 and 2019/631: restatements, not independent samples |
| Conflicting vintages | 4 keys change value by amendment (2030 reduction, 2025 ZLEV): dated wording versions, no conflict |
| Arithmetic and dates | 50/50 (printed number = value; enacted ≤ published ≤ in force) |
| Byte form | All 15 tracked files differ from their blob in line endings only; the v1 rebuild test fails in a CRLF checkout (EUC-010); both SQL logs ignored by git (EUC-009) |

Quantified gaps: EUC-001 23/23 `announced_date` NULL (applicable to the 7 acts adopted by Parliament and Council); EUC-003 11 provision groups not normalized although their text is in `raw/`; EUC-004 8 rows in % of the 2021 target, 0 absolute values; EUC-006 1970-2008 without rows; EUC-007 amender list as of 2026-12-02; EUC-008 legal notice is a bot-check page.

## P02 — bounded search of the exact gaps (2026-12-03)

Official sources only: Cellar SPARQL and Cellar content negotiation of the Publications Office. 7 SPARQL queries and 23 GETs between 16:11:12Z and 16:13:09Z, logged with query text, time and HTTP status in [P02_SEARCH_LOG.txt](P02_SEARCH_LOG.txt). Nothing was stored in `raw/` in P02; every value used is re-acquired and hashed in P04.

| Gap | Searched | Finding | Disposition |
| --- | --- | --- | --- |
| EUC-007, later acts | v1 amenders query re-run | Same 20 amenders as on 2026-12-02; no act adopted later. `resource_legal_proposes_to_amend_resource_legal` lists a pending Commission proposal **COM(2025) 995** of 2025-12-16 amending 2019/631, not adopted (no amending act in Cellar) | **Acquire** both query results and the proposal text; record the proposal as an announcement event, never as a target |
| EUC-001, `announced_date` | `resource_legal_adopts_resource_legal` for the 7 Parliament-and-Council regulations | 7/7 proposals: COM(2007) 856 (443/2009), COM(2009) 593 (510/2011), COM(2012) 394 (253/2014), COM(2012) 393 (333/2014), COM(2017) 676 (2019/631), COM(2021) 556 (2023/851), COM(2025) 136 (2025/1214). The 16 Commission acts have no proposal: they are adopted by the Commission on their signature date | **Acquire** the 7 proposal texts; date resolution only where the printed "Brussels, d.m.yyyy" equals Cellar's document date |
| EUC-004, absolute targets | `resource_legal_based_on_resource_legal` → 2019/631: 39 Commission acts; text of 5 implementing decisions on manufacturer performance read | **Implementing Decision (EU) 2023/1623**, Annex II: "EU fleet-wide target 2025 93,6 g CO 2 /km", "2030 49,5 g CO 2 /km" (cars), "153,9 gCO 2 /km", "90,6 gCO 2 /km" (vans). Decisions 2022/2087, 2024/865, 2024/3098, 2026/1907: no fleet-wide target. No act states an absolute 2035 value | **Acquire** 2023/1623 and the six other performance decisions (negative evidence); 2035 stays % only |
| EUC-006, 1970-2008 | Cellar CELEX of the Community CO2 strategy acts | Commission Recommendations 1999/125/EC (ACEA), 2000/303/EC (KAMA), 2000/304/EC (JAMA): members "should … collectively achieve a CO2 emission target of 140 g/km CO2"; Decision No 1753/2000/EC (monitoring scheme, no target). No XHTML rendition (404); HTML text and OJ PDF available. Council conclusions of 25 June 1996 and COM(95) 689 are not legal acts with a target provision | **Acquire** the 4 acts; 1970-1998 stays without rows (no EU act found in this bounded search; not a proven absence) |
| EUC-003, provisions not normalized | existing `raw/` texts | Super-credits are printed per year (443/2009 Art. 5, 510/2011 Art. 5, 333/2014 Art. 5a, 2019/631 Art. 5). Phase-in: the 333/2014 wording prints two shares for 2020 ("95 % in 2020", "100 % by the end of 2020 onwards"), which the one-row-per-first-year key of 061 cannot hold without inventing a year. Premium tiers are a formula | See P03 |
| EUC-008, reuse notice | — | — | **Re-fetch** in P04 |
| EUC-009, EUC-010 | repository | — | P05/P07 |

## P03 — complementary review

| Candidate | Relevance to RQ1-RQ4 | Decision |
| --- | --- | --- |
| Absolute 2025/2030 EU fleet-wide targets, Implementing Decision 2023/1623 (EUC-004) | RQ2 stringency in g CO2/km comparable with the 95/147 g of 2020 | **Include**: 4 rows `FLEET_WIDE_TARGET` |
| ACEA/KAMA/JAMA Recommendations 1999-2000, Decision 1753/2000/EC (EUC-006) | RQ1/RQ2 pre-2009 history | **Include**: 4 events, 3 rows `RECOMMENDED_COLLECTIVE_TARGET` (non-binding, separate metric) |
| Commission proposals (EUC-001) | RQ4 announcement dates | **Include**: 7 `announced_date` resolutions (not applied to v1 rows in SQL) and 1 event for the pending COM(2025) 995 |
| Super-credit multipliers and caps (EUC-003) | RQ3: an explicit incentive to supply vehicles below 50 g CO2/km | **Include** from existing raw: 21 rows |
| Art. 4 phase-in shares (EUC-003) | RQ2 2012-2017 | **Defer: key decision** (two 2020 shares in one wording; no year may be invented) |
| 2012-2018 tiered premiums, Annex I mass formulas and coefficients (a, TM0), eco-innovation caps, derogations, E85 reduction (EUC-003) | Manufacturer-specific or formula parameters | **Exclude** (unchanged scope limit) |
| EEA manufacturer monitoring data (EUC-005) | Different grain | **Exclude** (unchanged: candidate separate dataset) |
| Manufacturer performance values in the implementing decisions | Manufacturer-year grain, same as EEA data | **Exclude** |
| Text of COM(2025) 995 (proposed 2035 wording) | Proposed values are not law | **Exclude as values**; event only |

## P04 — acquisition (2026-12-03)

One batch with [acquire_gap_recovery.py](acquire_gap_recovery.py) into `gap-recovery/raw/` (not `../raw/`: the certified v1 normalizer and `verify` read every `../raw/SNAPSHOT_MANIFEST_*.csv` and reject a second file with the same name). Manifests carry snapshot file, URL, kind, UTC retrieval time, SHA-256, bytes, content type, status and HTTP status; failed requests stay listed.

| Snapshot | Files | Content |
| --- | ---: | --- |
| `raw/20261203T161509Z/` ([manifest](raw/SNAPSHOT_MANIFEST_GR_20261203T161509Z.csv)) | 36 ok, 2 failed | 6 SPARQL queries and results (amenders, proposals, proposals to amend, acts based on 2019/631, dates, OJ dates); 4 precursor acts (HTML + OJ PDF); 7 implementing decisions; 6 proposals (HTML; COM(2025) 995 via its 300 list, 2 items); legal-notice request. COM(2017) 676 and COM(2021) 556: HTTP 404 for HTML |
| `raw/20261203T161615Z/` ([manifest](raw/SNAPSHOT_MANIFEST_GR_20261203T161615Z.csv)) | 2 ok, 4 failed | The two 300 lists; items refused with HTTP 406 (wrong Accept type, fixed in the script) |
| `raw/20261203T161630Z/` ([manifest](raw/SNAPSHOT_MANIFEST_GR_20261203T161630Z.csv)) | 6 ok | COM(2017) 676 and COM(2021) 556: 300 lists and XHTML items |

`python -I gap-recovery/acquire_gap_recovery.py verify`: 44 files re-hashed equal, no unlisted file, stored query text equal to the regenerated one. The legal notice again returned a JavaScript bot-check page (HTTP 202); it was not bypassed (EUC-008 stays open). No access restriction was bypassed.

## P05 — additive normalization (2026-12-03)

`python -I gap-recovery/build_gap_recovery.py` writes, deterministically and without network or SQL:

| Output | Content |
| --- | --- |
| [processed/gr_events.csv](processed/gr_events.csv) | 10 `wds.policy_events` rows, companion source `POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY` (slug `eu-co2-standards-gap-recovery`): 443/2009, 510/2011, 333/2014, 2019/631 (copies of the v1 rows, needed as setting events of the super-credit rows), Recommendations 1999/125/EC, 2000/303/EC, 2000/304/EC, Decision No 1753/2000/EC, Implementing Decision (EU) 2023/1623 and the pending proposal COM(2025) 995 (`announced_date` only) |
| [processed/gr_fleet_targets.csv](processed/gr_fleet_targets.csv) | 28 `wds.fleet_co2_targets` rows: 3 `RECOMMENDED_COLLECTIVE_TARGET` (140 g/km CO2 by 2008/2009, non-binding), 4 `FLEET_WIDE_TARGET` (2023/1623: 93,6 and 49,5 g CO2/km cars, 153,9 and 90,6 g CO2/km vans for 2025/2030), 18 `SUPER_CREDIT_MULTIPLIER`, 2 `SUPER_CREDIT_CAP` (7,5 g CO2/km 2020-2022), 1 `SUPER_CREDIT_VEHICLE_CAP` (25 000 vans per manufacturer) |
| [processed/gr_date_resolutions.csv](processed/gr_date_resolutions.csv) | EUC-001: 7 proposals; 4 `announced_date` resolved (printed date = Cellar document date: 443/2009 2007-12-19, 2019/631 2017-11-08, 2023/851 2021-07-14, 2025/1214 2025-04-01), 3 open (EUC-011, EUC-012) |
| [corrections.json](corrections.json) | 4 exact-key entries (source, snapshot SHA-256, event code, field, original NULL, new value, evidence SHA-256), `applied_in_sql: false` |
| [processed/gr_manifests.csv](processed/gr_manifests.csv) | SHA-256 of the three gap-recovery manifests |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | Additive loader with the v1 `insert_check` pattern (idempotent, every column reconciled, THROW on mismatch, exact counts) |

The resolutions are **not applied to the v1 rows**: the v1 files stay certified and the resolved dates are a documented condition of use. Rows of acts with no entry-into-force provision (the three Recommendations, 2023/1623) carry `effective_date` NULL and `wording_valid_from` = OJ publication (EUC-016). Phase-in shares are deferred (EUC-014).

[test_gap_recovery.py](test_gap_recovery.py): 15/15 ([report](processed/S05_GAP_RECOVERY_QA_REPORT.json)): v1 fingerprints and 061 unchanged, v1 `corrections.json` empty, v1 suite 15/15, manifests verify, amender list unchanged, only 2023/1623 states absolute targets, deterministic rebuild, every quote cut from its hashed text after the enacting formula with value and years printed in it, natural key and lineage, 2019/631 Art. 5 not amended later, copied events equal to v1, Cellar date agreement, dates inside 1970-01-01..2026-12-03, wording-end ordering, exact-key corrections. Mutation check: `93.6` → `93.7` in `gr_fleet_targets.csv` fails `test_outputs_are_byte_identical`; restoring gives back SHA-256 `6ed6ae15…`.

Repository fixes (EUC-009, EUC-010): [../.gitignore](../.gitignore) un-ignores the S07/S08 and P06 logs; [../.gitattributes](../.gitattributes) sets `-text` on the certified CSVs, the v1 loader and the logs, and those four files were rewritten from their HEAD blobs, so the working copy now equals the certified SHA-256 and the v1 rebuild test passes (15/15) on this Windows checkout; `git diff` shows no content change.

## P06 — cumulative SQL gate (2026-12-03)

[run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) in a disposable SQL Server 2022 container (RTM-CU28, 16.0.4325.4; random password in the container environment only; no published port; removed on exit), 16:23:41Z-16:24:12Z, exit 0, [log](processed/P06_SQL_RUN.log) (input SHA-256 listed in it):

1. Stage A, certified scope: 001/049/061 and the v1 loader twice (`LOADED events=23 targets=27`), v1 S08 28/28.
2. Stage B: additive loader twice (`events=10 targets=28 snapshots=12`, second pass reconciles every column, no insert); [validate_gap_recovery.sql](validate_gap_recovery.sql) 27/27 (counts, lineage, trusted constraints, copied events equal to v1, NULL effective dates, proposal as announcement only, printed values, 11 `known_at` dates, no future leakage, 443/510 rows end on 2019-12-31 known on 2019-04-25, v1 `known_at` unchanged, equal CELEX dates across sources, no as-of fan-out); v1 loader again (reconciles); v1 S08 fails **only** on `no_target_attached_to_another_source_event` (EUC-015, measured).
3. Stage C: ev-incentives (28 events), environmental-regulations (35), afir-charging-mandates (17), v1 and additive loaders again; 27/27 again, as-of join from 96 other-source events without fan-out.
4. Negative checks: altered additive value rejected and rolled back (28 rows remain); a target re-pointed to another source's event violates the FK; a zero value violates `CK_fct_value`.

## P07 — additive certification

[CERTIFICATION_GAP_RECOVERY.md](CERTIFICATION_GAP_RECOVERY.md) (`eu-co2-standards-GR1`). The v1 certificate keeps its scope and gets one dated note line. Category catalog row (owned by the main session) needs the post-S09 mention; see the certificate.
