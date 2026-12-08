# Handoff routing checkpoint (2026-12-08)

**Static global route reconciliation PASS; premerge acceptance pending.** [Global handoff index](PHASE1_GLOBAL_HANDOFF_INDEX_20261208.json) maps 43 catalogued datasets (42 active, one exclusion), 81 ordered migrations and all 151 release assets. All 1390 absolute Git path/blob references in the six selected manifests matched the premerge branch tree; this is a reference count, not a count of distinct files. 129 B01 assets previously received actual byte verification; 12 selected Cat4 assets match actual owner staging. No duplicate download of those assets for this audit.

- [C1/C3 exact routes](M4_C1_C3_EXACT_LOAD_ROUTES_20261208.json): 23 datasets, B03A/B/C/E1/E2 certified checkpoints, historical MIMIT reconstruction route. 945/953 B01 files unchanged before main reconciliation; six README changes and two ECB code/test changes.
- [C2 exact routes](M4_C2_EXACT_LOAD_ROUTES_20261208.json): eight datasets, 16 SQL loaders and 19 validators, B03D prior persistent proof.
- [Cat4 load contract](CAT4_REMOTE_LOAD_CONTRACT_20261208.md): seven datasets, 12 verified assets, 30 native scopes and canonical document/oil files. No new SQL or full raw-native/MASE assembly.
- [C5 exact routes](M4_C5_EXACT_LOAD_ROUTES_20261208.json): four active and one exclusion. Three generated SQL loaders; original official press four archives include one superseded orphan OP-002, preserved but not a certified input. Prior local SHA/upload digest and current metadata matched; fresh remote byte replay still not independently checked. OPEC original files owner-local only D19; generated certified structured SQL uses tracked exports/manifests.
- [MIMIT replay pins](M4_MIMIT_REPLAY_PINS_20261208.json) and [contract](M4_MIMIT_REPLAY_CONTRACT_20261208.md): 94 originals and exact certified normalized outputs over 47 quarters; not all normalized files stored remotely.

Receiving-team final integrated SQL, capacity, backup/restore and unified query validation remain separate. Do not equate any source-specific proof or static reference audit with deployment.
