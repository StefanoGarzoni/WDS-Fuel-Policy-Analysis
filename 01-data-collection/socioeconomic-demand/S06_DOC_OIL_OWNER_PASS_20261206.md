# Category 4 — document/oil candidate SQL PASS and closure transfer (2026-12-06)

**PASS:** owner 7/7 gates, independent ZIP integrity review PASS. WDS_CAT4_DOC_OIL_20261206-204049-167990_EVIDENCE.zip (19181 bytes), SHA256 74424933079e308d61e48d1ba63fee017aaa68d97e1544d86a534b7ee75f3c67. Exact inventory four members, CRC and all three output SHA/size checks PASS. Runner commit 0b80abe76f8e20b16bd8da07a03b0bd7209a74fa, SHA256 a3d9e48c78e62cae4843112c0ecee44a63f08458c4e1c68119a86e9407380d58. SQL Server 16.0.4325.4, same pinned image as prior gates. Actual SQL performed by owner, not independently rerun. Document QA SHA 88bbb15228b7b70ca555ed571ea0a7da5bc2bcb35a72807b9fca2eaa6b1de136; SQL QA SHA 46c041444813d61f35622a3bdbf9eb5c72630f45cda5234fbd1e739d479c420d; inventory SHA b817220d935cbb2d8fe8b9e9e0731d81274e3e6ebae7bd90de377afeae8bb4a1.

| Table / scope | Verified |
| --- | ---: |
| Registry sources / snapshots | 4 / 13 |
| Document objects / cells | 13 / 37508 |
| Macro numeric / missing / out-of-scope | 30375 / 4589 / 1110 |
| Macro numeric not exactly DECIMAL(38,12) | 18 |
| Tourism / MIT cells | 1174 / 260 |
| Oil revision pairs / rows | 2 / 151522 |
| Exact readback twice and repeat-zero | all six tables |
| Deliberate conflict rollback | PASS |
| Final sampled host free bytes | 20094275584 |

18 high-precision macro tokens preserved without rounding; NULL projection is not a missing raw observation. Oil both original changed coordinates checked, overlay remains NOT_PERMITTED. No canonical base-view full parity yet. No duplicate Category 1 oil facts. No new S09.

## Inventory and pending source gaps

165 acquisition receipts: 149 OK, 16 FAILED, nine quarantined ANAS PDF receipts. 77 selected receipts (76 distinct raw SHA); 79 unselected/failed, 9 quarantine. Count receipts, not datasets or distinct failed endpoints. R1 regional Eurostat data failure recovered in R2; employment rate recovered in earlier employment archive; remaining repeated failures include historical ISTAT indexes/methodology and CKAN TGM. All selected statistical flows obtained, not complete historical/provider coverage. Reconcile recovered requests, assess remaining material gaps, never assume a failed request represents a missing fact. Source catalogue/release check confirms two ISTAT S03 assets and one macro Eurostat S03 asset present with expected digests; traffic/tourism release absent. No upload of mixed traffic archives with ANAS restricted documents.

## One remaining local-only transfer/review intervention

[prepare_cat4_handoff.py](prepare_cat4_handoff.py) SHA256 7323663a0a55d92bd4b4fdd4a32e543155b7ec13047af6b5b9345b6d617a8224, blob 64f4c41143189e1ac4d15d1291448ccb78fe9512. Uses exact previously tested run_cat4_doc_oil_gate.py blob 347752f001cc4bb6fe4cff96dbf931c526c00437. Compilation and local ZIP fixture PASS (safe names, duplicate/path traversal rejection, wrong pin rejection, exact manifest readback); actual local bare Git fixture PASS for first fast-forward publication, repeated no-change, stale-head rejection and unchanged checkout. Actual owner inputs/review and GitHub push still pending.

No SQL or recollection. Keep local-only transfer ZIP for fixed PC, includes 30 pinned native exports, four selected CSV exports, selected original raw objects including both oil vintages and metadata, raw receipts, frozen QA and four prior evidence ZIPs. Exclude all nine ANAS PDFs. Does not grant redistribution rights; not a publishable source bundle or final DB build. Review evidence ZIP contains selected original S05 historical/oil evidence (not raw ANAS documents), all source receipts, compact PDF page/heading and CNIT nested-member inventory, transfer manifest summary and publication result. PDF relevance scan is triage, not semantic extraction or visual verification. Record parse errors and apparent restrictive markers without treating absence of markers as rights approval.

Optional owner publication via --publish-head: only the three small prior verified technical SQL evidence ZIPs (Eurostat, ISTAT, document/oil), pinned SHA256; exact expected remote head, temporary Git index, fast-forward only, no checkout or main modification, no overwrite of differing existing assets, remote head/blob readback. Do not publish historical S05 or local transfer ZIP or unreviewed sources. If remote moved, fail independently, no force push. Return terminal and WDS_CAT4_CLOSURE_REVIEW_*_EVIDENCE.zip; retain WDS_CAT4_LOCAL_TRANSFER_*.zip locally. No Docker required. Final canonical loader/schema, selected scope dispositions, rights-filtered source publication, old/effective oil baseline check and cumulative database build remain required. Main checked 620d4c1a2777bd465a64d82b15332081785868be, schema through 077; MASE migration collision remains open. Cat4 1/7 S09.

[Closure review and historical supplement](S06_CLOSURE_REVIEW_20261206.md): Closure review and three SQL evidence publications PASS; 42,510 additional historical native positions locally replayed. Bounded road review staged; canonical integration, rights/dispositions and S09 pending.
