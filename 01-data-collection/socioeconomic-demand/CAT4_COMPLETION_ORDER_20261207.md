# Category 4 — active completion order (2026-12-07)

**Latest checkpoint (2026-12-08):** [7/7 scoped S09](CAT4_S09_CERTIFICATION_20261208.md). M1.3 closed for selected scopes; global [M2 audit started](../gap-audit/M2_BASELINE_20261208.md). The earlier statements below document historical preparation. Integrated B01–B06, complete HICP cohabitation, remaining gaps, and oil activation governance remain open.

Owner clarification: this workstream remains on the laptop until Category 4 is finished, then global Phase 1 audits in order, then total database. Do not involve the fixed PC or require an intermediate transfer package. The previously staged prepare_cat4_fixed_pc_inputs.py is optional deferred packaging, NOT an active gate or S09 prerequisite. Do not execute it now. Keep the existing local originals, caches, transfer and historical addendum intact.

## Active work

| Scope | Existing verified evidence | Remaining work |
| --- | --- | --- |
| MASE fuel consumption | S09 selected scope | Preserve certificate; reconcile migration 069 collision before canonical integration |
| Economic controls | 18 ISTAT scopes SQL; 36,074 historical cells SQL; 4,306 supplement positions local | Canonical native/physical bindings, supplement SQL, semantic selection and P01–P07 |
| Regional income | 1 Eurostat matrix full batched SQL | Canonical loader, snapshot bindings, geography/vintage rules, P01–P07 |
| HICP | 5 Eurostat matrices full batched SQL | Canonical loader, classification/base/rate isolation, P01–P07 |
| Traffic | 2 Eurostat matrices full batched SQL; 260 MIT cells SQL; 1,457 supplement positions local | Canonical loader, supplement SQL, road-unit/edition dispositions, rights-filtered publication, P01–P07 |
| Tourism | 3 Eurostat matrices and 1 ISTAT scope full sequential SQL; 1,174 historical cells SQL; 38,204 supplement positions local | Canonical loader, supplement SQL, provider/geography/2025 scope rules, P01–P07 |
| Oil reuse | 151,522 candidate revisions SQL, exact changed original coordinates | Canonical 017/018 base parity, effective vintage overlay and nonduplication checks, P01–P07 |

All seven datasets must reach S09 for their explicitly certified scopes. Do not promote candidate evidence alone. Reuse existing acquisition archives and cached exports in situ. Canonical additive DDL/loaders with source registry/immutable snapshots, exact native reconstruction, repeat-zero, conflict rollback, trusted constraints and analytical safety checks. Use bounded SQL tests on the laptop (known 16 GiB start / 12 GiB guard, 2 GiB data / 1 GiB log scratch caps where suitable). Do not rerun previous full candidate gates merely to repeat evidence; test changed code and integration explicitly. If a simultaneous full database gate is required for a claim that cannot be established within laptop limits, record it as unverified, do not imply a PASS. Keep global database certification distinct from per-dataset S09.

No new acquisition planned for selected scope; remaining material gaps require explicit decisions, not silently discarded. Rights-restricted ANAS stays excluded. No automatic oil overlay activation. No unapproved publication or change to main; recheck current main and coordinate migration numbering when appropriate.

## Order after Cat4

1. Global Phase 1 gaps audit (all categories, colleague's completed datasets included).
2. Global consistency audit.
3. Global documentation audit.
4. Total Phase 1 database build and independent validation/restore.

Only at the appropriate final Phase 1 handoff, provide one owner-side command to assemble a single manifest-pinned archive of laptop-resident inputs needed by the fixed PC, excluding material not authorized for that transfer, and preserving provenance. No packaging or transfer task now. Existing previously created archives remain useful and must not be deleted.

Current remote checkpoint: Cat4 66e4ee1a65be633e07178cf60e4a10e93b257a6e; main 620d4c1a2777bd465a64d82b15332081785868be. Formal Cat4 S09 remains 1/7. This plan records sequencing and existing proofs; no new SQL execution or S09 claim.

[Mandatory data publication gate](CAT4_DATA_PUBLICATION_GATE_20261207.md): actual raw and structured bytes must be remotely available with exact manifests and verified retrieval before category closure. Rights exclusions explicit; open statistical publication staged, document and full scope audit pending. No new S09.

[Open statistical publication PASS](CAT4_OPEN_PUBLICATION_PASS_20261207.md): 76 originals and 34 structured exports, both private release assets owner fresh-readback and independent remote metadata verification PASS. Document publication and canonical SQL remain pending; original evidence ZIP archival pending. No new S09.

[Road and canonical document PASS](CAT4_ROAD_CANONICAL_PASS_20261207.md): seven raw PDFs and two structured files published and remotely verified, 81,149 canonical document positions SQL PASS, incremental 43,641, repeat-zero and rollback PASS. 326 historic positions held locally. Native canonical integration and S09 pending.

[Canonical native sample PASS](CAT4_CANONICAL_NATIVE_PASS_20261207.md): actual SQL 30/30 scopes, 41 batches, 91,293 positions, exact readback/replay/rollback/visibility PASS. Prior road evidence archived. Full canonical load remains unexecuted; no S09 increment.

[Full bounded oil effective-vintage PASS](CAT4_OIL_EFFECTIVE_PASS_20261207.md): 67/67 batches, 57,676,050 raw positions, 32,471,084 refreshed numeric observations, 151,522 revisions exact SQL and rollback. [Numbered integration checkpoint](CAT4_NUMBERED_INTEGRATION_20261207.md): main 001–077 preserved; 078–081 staged. Full canonical load and S08/S09 pending.


[Numbered integration owner PASS](CAT4_NUMBERED_FULL_PASS_20261207.md): 81/81 migrations, seven complete canonical scopes, 2,426,818 numeric observations, 1,008 tourism provider pairs and 168 price joins independently reviewed. [Remaining canonical gate and residual inventory](CAT4_REMAINING_CANONICAL_GATE_20261207.md) staged; no new S09. Previous owner ZIP byte archival included in next gate.


[Remaining canonical native R2 PASS](CAT4_REMAINING_BOUNDED_PASS_20261207.md): 23/23 scopes, 65/65 batches, 45,095,923 numeric positions, SQL-extracted GDP/HICP comparison independently recomputed. M1.1 closed, no simultaneous HICP/whole-category persistence or new S09. [M1.2 material review](CAT4_MATERIAL_REVIEW_20261207.md) staged; no repeated full SQL gate.


[Material review PASS and bounded candidates](CAT4_MATERIAL_REVIEW_PASS_20261207.md): 6/6 gates, 333 actual independently extracted new candidate positions, selected macro/visual original replay staged. No S09 increment or repeated full SQL. Actual new source publication and additive SQL pending.


[Final material original replay PASS and incremental gate](CAT4_FINAL_MATERIAL_INCREMENTAL_20261208.md): 2670 original-replayed positions, 32 additional visual printed road values, total delta 2702. Incremental SQL/publication staged, no S09 increment; no full native gate repetition.


[Final incremental SQL and publication PASS; S08 gate](CAT4_FINAL_INCREMENTAL_PASS_20261208.md): 2702 selected additions (83851 cumulative document positions), 13 new raw originals and three structured exports verified. M1.2 closed for selected scope; M1.3 bounded analytical gate staged; no S09 increment or full-category simultaneous persistence.
