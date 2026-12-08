# Category 4 — scoped S09 certification and evidence index (2026-12-08)

**Responsibility update (2026-12-08):** [Phase 1 final delivery contract](../PHASE1_FINAL_HANDOFF_CONTRACT_20261208.md). This workstream delivers audited, complete-in-scope data, schema, documentation and reproducibility on main. M5 is branch consolidation/merge and technical handoff; physical integrated database build, load and restore are the separate receiving team's tasks. Earlier M5/physical-build references are historical for this workstream, not waived technical validations.

**7/7 datasets scoped S09; M1.3 complete for explicitly selected and tested scopes.** Original MASE certificate retained, six scoped certificates issued. This is not a permanent deployment, category-wide B01–B06 closure, blanket source completeness, general as-of analytical panel, or completed Phase 1. HICP original coverage verified in exhaustive isolated canonical batches; full simultaneous scope completion and view census required at M5.

## Final S08 independent evidence review

[Exact owner ZIP](evidence/WDS_CAT4_S08_20261208-173321-957085_EVIDENCE.zip), 3,629 bytes, SHA-256 `9d80b69be359cec7a6f63df28dc2dd38091710ced6302e9885717b993e3a0680`, Git blob `8842e3f814155745ede0ecb89c58c17ea6c9eb29`. CRC, four unique members, three manifest length/SHA matches, 5/5 PASS, exit 0. SQL Server 16.0.4325.4. [Runner](run_cat4_s08.py) at a8ae97d1505120760b41cb0341121510e518ad6b, blob 1b7e55a496c6881db0db3fbcde5b63a122b9bcd4. Independent arithmetic: 18,789 native selected rows (6,042 IT), 12,084 exact period matches across 9 scopes; 1,848 monthly price-value matches subset. 168 certified IT MASE monthly prices, 84 months, 2 fuels. Annual/quarterly joins test complete month coverage (12/3), not average or month broadcasting. 580 absent slots in nonempty series (GDP 207, income 7, freight 366); fully empty/unselected series not enumerated in this gate. Exact join digest `23ab90a93e4dc25c445c7b82da9c0088aa66fa00acb8f605fd681a5c4578508c`. Actual SQL is owner evidence, not reviewer re-execution. Earlier 1,008 tourism pairs and 168 actual price joins retained. Previous incremental ZIP archived at 394f2b9d78ab53c8a51583a3e406c68daf3a6a, exact Git blob 2920f82c1cff99eefbe82f6e4225ba9b4b49927d independently checked directory entry.

| Dataset | Native numeric | Native missing | Document positions | Certificate |
| --- | ---: | ---: | ---: | --- |
| MASE consumption | separate | separate | separate | [S09](fuel-consumption/CERTIFICATION.md) |
| ISTAT economic controls | 4285171 | 54682 | 42717 | [S09](economic-controls/CERTIFICATION.md) |
| Eurostat household income | 276008 | 33292 | 0 | [S09](regional-income/CERTIFICATION.md) |
| Eurostat HICP | 40810752 | 25432592 | 0 | [S09](inflation-hicp/CERTIFICATION.md) |
| Eurostat and MIT road traffic | 334844 | 290548 | 1601 | [S09](traffic-activity/CERTIFICATION.md) |
| ISTAT and Eurostat tourism | 1815966 | 1549267 | 39533 | [S09](tourism-seasonality/CERTIFICATION.md) |
| Eurostat oil supply logical reuse | 0 | 0 | 0 | [S09](oil-stock-import-controls/CERTIFICATION.md) |
| Statistical/document scopes (excludes MASE and reused oil) | 47,522,741 | 27,360,381 | 83,851 | 30 native scopes; 47 HICP batches |

Counts are source-native positions, not physical DB rows or a unique harmonized fact count. Baseline document SQL 81,149 plus 2,702 additive positions tested separately, with exact offline baseline collision check and 22 prior-object seed cells. 134 final numeric tokens unprojectable exactly, 217 nonnumeric; no loss. Oil frozen 32,320,255 and candidate 32,471,084 numeric separately, not added as new Category 4 facts. 81 numbered migrations executed; 001–077 unchanged, 078–081 additive. [Numbered gate](CAT4_NUMBERED_FULL_PASS_20261207.md), [remaining gate](CAT4_REMAINING_BOUNDED_PASS_20261207.md), [oil gate](CAT4_OIL_EFFECTIVE_PASS_20261207.md), [document delta](CAT4_FINAL_INCREMENTAL_PASS_20261208.md).

## Publication and replay

Private release metadata independently rechecked 2026-12-08; owner previously fresh-downloaded and verified members (reviewer did not repeat binary downloads).
- [Open statistical raw/structured](open_publication_20261207.json), tag cat4-open-statistical-inputs-20261207, ID 472002637, 76 originals and 34 structured exports.
- [Road raw/structured](road_publication_20261207.json), tag cat4-selected-road-inputs-20261207, ID 472064725, 7 raw and 2 structured.
- [Final raw/structured](material_final_publication_20261208.json), tag cat4-final-material-20261208, ID 474007615, 13 additional raw, 3 selected exports, canonical payload and replay code. Across the three releases: 96 selected original objects and 39 selected exports (reused roots not copied).
- [MASE four input assets](fuel-consumption/processed/r9_sql_evidence/publication.json), cat4-mase-r4-primary-20261203 / cat4-mase-r8-delta-20261204; metadata rechecked against all four input pins. Separate existing C1 oil originals/certificate.

Download with authenticated gh release download TAG --repo StefanoGarzoni/WDS-Fuel-Policy-Analysis --pattern NAME --dir FOLDER; verify outer SHA and every manifest member and use exact source bindings/attribution. Existing owner replay scripts pinned in prior evidence; final GitHub-first integration adapters and fresh build/restore still M5. Rights holds 9 ANAS, 2 CNIT, AISCAT third-party annexes, MASE UNEM restricted positions outside certified redistributable scope. Mixed original review/raster bundles not automatically published.

## Post-S09 recovery and remaining gates

P01 inventory and quality baseline reviewed for selected scopes; P02–P04 material dispositions in [material review](CAT4_MATERIAL_REVIEW_20261207.md), [review PASS](CAT4_MATERIAL_REVIEW_PASS_20261207.md), [selected original replay](CAT4_FINAL_MATERIAL_INCREMENTAL_20261208.md), and certificates. P05 canonical schema/normalization and native semantics verified, P06 executed SQL proofs by tested scope plus S08, P07 scoped S09 issued. No repeated identical native/oil bulk gate just to relabel evidence. MASE original certificate preserved, no new additive certificate. Unresolved target-period gaps and availability searches explicitly pass to M2; no blanket claim P02 search complete for all residual gaps. Material additions require affected P05/P06/P07 only. Integrated category/phase B01–B06, fresh retrieval, full raw replay where authorized and restore still pending. No main modifications; fixed-PC handoff only after global audits.

Next [M2 global gap inventory](../gap-audit/M2_BASELINE_20261208.md), M3 consistency, M4 documentation, M5 full DB, M6 closure.
