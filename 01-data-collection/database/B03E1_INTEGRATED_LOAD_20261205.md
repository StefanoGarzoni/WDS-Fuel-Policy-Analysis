# B03E1 — IEA integrated baseline and supplements (2026-12-05)

**B03E1 certified on the owner persistent instance (2026-12-05). Do not rerun this load.** [Runner](build_integrated_e1.py) · [B03D certified checkpoint](b03d_review_20261205.json) · [Build/restore contract](BUILD_RESTORE.md).

B03E is split by physical load profile: E1 loads both IEA datasets together, E2 loads ACI stock and turnover with streaming adapters. This is not a new S09 scientific certificate.

| Table/grain | Added physical rows |
| --- | ---: |
| Shared source registry / snapshots | 2 / 237 |
| IEA annual and legacy observations | 108,874 |
| Baseline affordability chart documents / positions | 33 / 1,551 |
| Trend supplement documents / cells | 176 / 35,051 |
| Affordability supplement documents / cells | 20 / 985 |
| **Total** | **146,929** |

Expected persistent census: **6,262,479 rows; 64 tables; 68 migrations; 40 source IDs; 1,773 snapshots; 28/31 frozen primary datasets.** 624 shared 065 positions referenced by affordability views are not copied.

## Execution

- Exact B02 and B03D evidence SHA-256; same named container, volume, database and SQL version; full B03D metadata/census and policy fingerprint regression.
- Stage both frozen Git source trees from B01's verified object cache; validate every SHA-1/SHA-256 and length. Verify five cached Release assets against the frozen inventory and receipts. No new source or Release downloads.
- Replay the two baseline normalizers, trend analytical QA and both supplementary normalizers; compare every certified baseline export, supplementary manifest and normalized CSV/QA archive member exactly.
- Source-scoped exact typed readback twice with zero second inserts; six real SQL fixed-point decimal probes; preserve physical/native scope, missing states, signed cells and vintages.
- One transaction for the two IEA sources; no DDL, no deletes, no update of earlier facts. Preserve prior source/snapshot content, policy fingerprints and global schema/census. Seven baseline views, five trend supplementary views, five affordability views; 10,904 vintage comparisons, 12 corrigendum pairs and four focus-country TCO results.
- ZIP evidence from the owner contains inputs, replay pins, table checks, instance, precommit/final census and outcome (including failure traceback). A failure before commit rolls back the transaction; a failure after commit must be reviewed before retry. Never remove the existing volume/cache/checkpoint.

`python build_integrated_e1.py --repo <repo> --cache <cache> --b02 <B02 ZIP> --b03d <B03D ZIP> --out <fresh folder>`

Runner blob `91342910ecd23600d673ea73e30f85da7583917d` at commit `fd30cc86ca3247f13d6d6e1672de1cc35f0936d8`. The source-level gates are certified; new integrated runner static-reviewed against their exact interfaces and B03D evidence. Python compile/self-test and actual SQL must run on owner machine. B03E2, B03F, residual raw replay, B04–B06 and final binary evidence publication remain open. Subsequent migrations 069+ and later categories are outside this frozen instance until explicitly integrated.

## Certified result — 2026-12-05

[Independent review](b03e1_review_20261205.json): exact evidence SHA/CRC and seven members, 92 staged Git files, five Release assets, four full normalization replays with exact export pins, 11 load groups exact twice, zero repeat inserts, 21 CHECK predicates, 17 views, 137,684 decimal values and six SQL probes. Pre/post-commit evidence byte-identical; schema unchanged from B03D; 64/64 counts, 6,262,479 physical rows, 28/31 frozen datasets. Next [B03E2](B03E2_INTEGRATED_LOAD_20261205.md).
