# Category 4 shared native model — candidate contract (2026-12-06)

**Latest checkpoint (2026-12-08):** [7/7 scoped S09](CAT4_S09_CERTIFICATION_20261208.md). M1.3 closed for selected scopes; global [M2 audit started](../gap-audit/M2_BASELINE_20261208.md). The earlier statements below document historical preparation. Integrated B01–B06, complete HICP cohabitation, remaining gaps, and oil activation governance remain open.

**Design only, not canonical DDL.** Existing 001 provenance remains authoritative. No new S09. Physical storage choices and exact keys must be validated against normalized actual inputs, not inferred from counts.

## Native grain and lineage

| Logical entity | Candidate grain / purpose |
| --- | --- |
| Source snapshot (existing) | Existing source_id + immutable raw SHA; independent data and structure snapshot bindings, parent archive and raw member paths; never derive publication date from observation month |
| Macro dataset/structure | Provider, flow, DSD agency/id/version, actual metadata SHA and published native dimension definitions |
| Macro native series | Provider + source scope + exact ordered dimension codes; classification/valuation/base/edition remain explicit. Compare codes only within pinned concept/codelist semantics; deterministic hash with canonical JSON, verify full key to detect collisions |
| Physical source binding | Data SHA + native series locator and actual period axis; explicit row/column or XML series/observation ordinal; preserve exact native attributes and raw token, missing state and flags |
| Macro observations (candidate wds.macro_controls) | Verified source-native or explicitly reconciled series + actual native period + appropriate vintage/edition, value state, exact original token, optional checked DECIMAL projection; preserve unresolved variants and evidence |
| Equivalence / analytical selection | Versioned rule, scope, tested equality/semantic rationale, both evidence references, optional approved primary reference; no fuzzy join or automatic latest selection |
| Native workbook/report cells | Source SHA + nested member SHA + sheet/page + original row/column/cell locator; raw labels, number format, source period, printed unit, measure and scope only after review |

Do not replicate 25+ million missing HICP/income positions into both a fact and a second identical evidence row by default. Measure run compression or series-axis representation on the actual matrices. If used, encode only exact contiguous native cells with identical state/token/flag on observed source axes, and certify full reconstruction including missing markers, source locator, count and digest. Genuine numeric zeros distinct from missing and absent. Preserve native string even if numeric exceeds SQL precision; no silently rounded projection. Stable source IDs ECONOMIC_CONTROLS, REGIONAL_INCOME and INFLATION_HICP as registered, not one new source ID per analytical question. Use source-specific metadata and exact source_snapshot FK. No unapproved lossy compression.

## Explicit nonduplication decisions

- GDP quarterly common scope: 12969 exact numeric matches, 354 current-price note-only differences. Candidate shared analytical fact with both original bindings; preserve metadata. Do not deduplicate other codes by label or coincident value.
- Industrial production: index bases 2005/2010/2015/2021 distinct; labour editions distinct; SEC95/SEC2010 distinct. Age, sex, seasonal adjustment, valuation, industry code, reference geography, edition and frequency not optional key shortcuts.
- HICP: archived coicop and current coicop18 separate; original index bases and rate units distinct. No implicit splice even all-items. Regional household income direction/ESA item/unit/NUTS vintage distinct; no derived GDP proxy substitution.
- Tourism ISTAT exact repeated payloads verified across five flows; one native fact per verified scope/key with all physical references. Eurostat regional year+month dimension preserves annual axis, M01–M12 only valid monthly derivation; provider revisions, 2025 scope change, national/regional overlaps and cross-provider survey equivalence require explicit authority rules. No addition of arrivals/nights or rates across nonadditive groups.
- Traffic: vehicle counts, flows, IMR, TGM, vehicle-km, freight tonnes/tonne-km, actual/forecast not equivalent. CNIT repeated ACI/fuel/macro tables are evidence or excluded with reason, not new copies of certified facts.
- Oil: canonical 017/018 and source FUEL_MARKET__OIL_IMPORTS_STOCKS reused, Category 4 logical consumer adds zero duplicate base facts. Revision delta under same canonical source identity, frozen snapshot unchanged; additive overlay may expose selected newer vintage only after real diff/SQL gate.
- Cross-category MASE and UNRAE reported fuel data audit still open. Same values from independent source or genuinely revised vintages are not blindly deleted. Different analytical use alone never justifies a second physical fact.

## Acceptance

Full source-native replay, explicit dispositions for missing/non-numeric/rights/gaps, all original lineage, verified semantic mapping, exact SQL readback twice and second load zero, deliberate conflict rollback, no orphan or untrusted constraints, study country and period joins with geography/frequency/unit guards. Canonical migration reconciliation against latest main and category-wide P01–P07/B01–B06 distinct. No SQL claims until actual gate.

Oil refresh implementation checkpoint: [151,522 exact sparse delta rows, local roundtrip proof and additive contract](S05_OWNER_REVIEW_20261206.md). Full refreshed view must retain separate selected vintage and actual physical provenance, no automatic partial activation. Historical hours before 1980 are explicitly out-of-published-scope physical zeros, not genuine observations. Real SQL pending.

Native matrix storage evidence (2026-12-06): [S05 checkpoint](S05_NATIVE_NORMALIZATION_20261206.md). 69,917,722 physical cells reconstructed exactly using 36,044,220 runs; missing-only runs 405,782. Candidate direct numeric + missing-run model versus all-token RLE requires actual SQL query/size test before final DDL. Selected historical GDP and labour scope normalized; primary reference flag not a substitute for numeric state. No semantic splice.

[ISTAT native normalization](S05_ISTAT_NATIVE_20261206.md): 4,965,400 scoped native positions and 5,499,274 reconstructed physical positions. Exact response bindings with series ordinal and ordered period sequence preserve provenance without duplicate value payload. Candidate SQL factoring only; further semantic selection pending.

Tourism provider selection candidate refined: [bounded comparison](S05_TOURISM_PROVIDER_20261206.md) verifies 1,008 exact national Italy study pairs, 585 differences outside 2019–2025. Primary/reference rule limited to explicitly tested native scopes, not a general provider equivalence or additive join. No SQL gate.

MIT report native cells: [reviewed summary extraction](S05_MIT_ROAD_SUMMARY_20261206.md) verifies 260 physical cells, 85 comparison keys, 17 discordant. Preserve report/page/table/bbox, period and comparison reference, do not treat percent changes as levels or combine TGM and vehicle-km.

[Historical tourism and UNRAE/MASE overlap](S05_HISTORICAL_TOURISM_UNRAE_20261206.md) reviewed. 90 exact historical table reconciliations; 23/114 UNRAE comparison differences; MASE primary, no automatic source merge. No SQL change.

Physical storage evidence: [sample benchmark](S05_STORAGE_BENCHMARK_20261206.md), 2,106 actual native series across eleven Eurostat matrices, exact retrieval parity of dense/hybrid/RLE. Real SQL sample pages/timings pending; no definitive physical schema choice or full gate.

[Real SQL storage sample and UNRAE/MASE replay](S05_STORAGE_OWNER_PASS_20261206.md): owner gate 8/8 PASS, independent ZIP integrity review PASS; split numeric/missing layout candidate selected, full SQL certification pending. No new S09.

[Full Eurostat split-matrix candidate](S06_SPLIT_MATRIX_CANDIDATE_20261206.md): implementation and local fixture PASS, full native SQL gate staged, no new S09.

[Full batched SQL owner PASS](S06_BATCHED_OWNER_PASS_20261206.md): 35/35 batches, 11/11 matrices, 69,917,722 physical positions, double exact reconstruction, zero unprojectable numerics; independent evidence review PASS. No simultaneous cumulative build or new S09.

[Remaining R2 owner PASS](S06_REMAINING_OWNER_PASS_20261206.md): all 9 gates, 19/19 ISTAT scopes, 4,965,400 unique observations, 27 response fingerprints, all four selected export replays. Independent ZIP integrity/report parity PASS; canonical integration and S09 pending.

[Document/oil owner PASS and closure handoff](S06_DOC_OIL_OWNER_PASS_20261206.md): seven gates PASS, 37,508 document cells and 151,522 revisions exact SQL readback twice, repeat-zero and rollback PASS. Local transfer and residual document review staged; canonical integration/rights/S09 pending.

[Closure review and historical supplement](S06_CLOSURE_REVIEW_20261206.md): Closure review and three SQL evidence publications PASS; 42,510 additional historical native positions locally replayed. Bounded road review staged; canonical integration, rights/dispositions and S09 pending.

[Road supplement and fixed-PC inputs](S06_ROAD_SUPPLEMENT_AND_FIXED_PC_INPUTS_20261206.md): owner targeted review PASS; 1457 selected road positions, 573 repeated equal CNIT keys, 645 distinct CNIT keys, eight MIT unit-conflict positions held. Local normalization PASS, final transfer consolidation staged; canonical SQL and S09 pending.

[Road publication and canonical document owner gate](CAT4_ROAD_CANONICAL_GATE_20261207.md): nine pinned official MIT PDFs, two road exports and 81,475 document positions scope-aware SQL candidate. Owner rights scan/publication/SQL pending; no S09 increment.

[Road and canonical document PASS](CAT4_ROAD_CANONICAL_PASS_20261207.md): seven raw PDFs and two structured files published and remotely verified, 81,149 canonical document positions SQL PASS, incremental 43,641, repeat-zero and rollback PASS. 326 historic positions held locally. Native canonical integration and S09 pending.

[Canonical native owner gate](CAT4_CANONICAL_NATIVE_GATE_20261207.md): scope/batch-aware native persistence staged, all 30 actual prefix samples with canonical registry binding, transactional replay/rollback and sample visibility guard planned. Full candidate proofs unchanged; no full canonical certification or new S09.

[Canonical native sample PASS](CAT4_CANONICAL_NATIVE_PASS_20261207.md): actual SQL 30/30 scopes, 41 batches, 91,293 positions, exact readback/replay/rollback/visibility PASS. Prior road evidence archived. Full canonical load remains unexecuted; no S09 increment.

[Full bounded effective oil owner gate](CAT4_OIL_EFFECTIVE_GATE_20261207.md): pinned original 017/018 base, separate complete-pair candidate view, full per-series old/new SHA/count comparison staged (57,676,050 raw positions, 32,471,084 refreshed numeric facts). Core local fixture PASS; actual owner SQL pending. No automatic activation or S09 increment.

[Full bounded oil effective-vintage PASS](CAT4_OIL_EFFECTIVE_PASS_20261207.md): 67/67 batches, 57,676,050 raw positions, 32,471,084 refreshed numeric observations, 151,522 revisions exact SQL and rollback. [Numbered integration checkpoint](CAT4_NUMBERED_INTEGRATION_20261207.md): main 001–077 preserved; 078–081 staged. Full canonical load and S08/S09 pending.


[Numbered integration owner PASS](CAT4_NUMBERED_FULL_PASS_20261207.md): 81/81 migrations, seven complete canonical scopes, 2,426,818 numeric observations, 1,008 tourism provider pairs and 168 price joins independently reviewed. [Remaining canonical gate and residual inventory](CAT4_REMAINING_CANONICAL_GATE_20261207.md) staged; no new S09. Previous owner ZIP byte archival included in next gate.


[Remaining canonical native R2 PASS](CAT4_REMAINING_BOUNDED_PASS_20261207.md): 23/23 scopes, 65/65 batches, 45,095,923 numeric positions, SQL-extracted GDP/HICP comparison independently recomputed. M1.1 closed, no simultaneous HICP/whole-category persistence or new S09. [M1.2 material review](CAT4_MATERIAL_REVIEW_20261207.md) staged; no repeated full SQL gate.
