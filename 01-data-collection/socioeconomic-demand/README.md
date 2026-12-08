# Socioeconomic Drivers & Fuel Demand

Economic and transport variables needed to explain fuel use and limit confounding.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Socioeconomic Drivers & Fuel Demand** → individual datasets.

**Historical checkpoint (2026-12-06): 1/7 S09** — [MASE](fuel-consumption/CERTIFICATION.md) certified selected scope; all selected statistical originals acquired and structurally audited. [S05 native normalization](S05_NATIVE_NORMALIZATION_20261206.md): 36,074 selected historical macro cells normalized, 11 non-oil Eurostat matrices losslessly encoded and roundtripped; [oil delta](S05_OWNER_REVIEW_20261206.md) 151,522 rows normalized locally. [ISTAT SDMX native normalization](S05_ISTAT_NATIVE_20261206.md) PASS; full sequential Eurostat and ISTAT SQL proof PASS; remaining historical/traffic scope, semantic selection and canonical integration pending. Document gaps, rights and evidence publication pending; P01–P07/B01–B06 distinct. Migration collision resolved in 078–081; see latest numbered integration checkpoint below.

**Latest checkpoint (2026-12-08): 7/7 scoped S09.** [Category certification and evidence index](CAT4_S09_CERTIFICATION_20261208.md). M1.3 closed for selected scope; residual material gaps and final integrated build/restore remain open. Earlier checkpoints are historical.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain | Status | SQL target |
| --- | --- | --- | --- | --- | --- |
| [`fuel-consumption/`](./fuel-consumption/README.md) | [MASE domestic petroleum consumption](https://sisen.mase.gov.it/dgsaie/consumi-petroliferi) | Motor-fuel deliveries/consumption as intermediate variable from EV adoption. | Monthly/YTD; product and territory | S09 · selected scope | `wds.fuel_demand` + evidence/decision/core reference (078) |
| [`economic-controls/`](./economic-controls/README.md) | [ISTAT activity and employment](https://esploradati.istat.it/) | Economic production, employment and activity as price/demand controls. | Monthly/annual by variable | S09 · selected scope ([certificate](economic-controls/CERTIFICATION.md)) | `wds.cat4_istat_*` + document tables |
| [`regional-income/`](./regional-income/README.md) | [Eurostat disposable income by NUTS2](https://ec.europa.eu/eurostat/databrowser/product/page/nama_10r_2hhinc) | Purchasing power and affordability of new EVs by region. | Annual | S09 · selected scope ([certificate](regional-income/CERTIFICATION.md)) | `wds.cat4_euro_*` |
| [`inflation-hicp/`](./inflation-hicp/README.md) | [Eurostat harmonised inflation (HICP)](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_midx/default/table?lang=en) | General inflation and transport-price context. | Monthly | S09 · selected scope ([certificate](inflation-hicp/CERTIFICATION.md)); isolated full batch coverage | `wds.cat4_euro_*` |
| [`traffic-activity/`](./traffic-activity/README.md) | [MIT road mobility and ANAS traffic](https://www.mit.gov.it/) | Road and freight activity, particularly relevant for diesel consumption. | Monthly/quarterly/annual by measure | S09 · selected scope ([certificate](traffic-activity/CERTIFICATION.md)) | `wds.cat4_euro_*` + document tables |
| [`tourism-seasonality/`](./tourism-seasonality/README.md) | [ISTAT tourism and seasonal demand](https://esploradati.istat.it/) | Traffic/holiday/tourism seasonality as fuel-demand proxy. | Monthly/annual | S09 · selected scope ([certificate](tourism-seasonality/CERTIFICATION.md)) | `wds.cat4_euro_*`, `wds.cat4_istat_*` + document tables |
| [`oil-stock-import-controls/`](./oil-stock-import-controls/README.md) | [Eurostat oil product imports by partner](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_ti_oilm) | Supply chain exposure, imported products and origin composition. | Monthly | S09 · selected scope ([certificate](oil-stock-import-controls/CERTIFICATION.md)); logical reuse, overlay not activated | `wds.v_oil_supply_all_observed` (existing source) |

Statuses follow the [nine-stage data lifecycle](../README.md#standard-dataset-lifecycle) and describe evidenced repository progress. A source link means **catalogued**, not downloaded; SQL import scripts do not establish that a database import ran.

## What each child directory contains

- **`README.md`** — source, scientific role, data schema, files and transformations.
- **`DISCREPANCIES.md`** — anomaly evidence, independent checks and accepted corrections.
- **Source-specific artifacts:** `raw/` archives originals; `processed/` holds SQL-compatible exports and QA reports; scripts implement collection, validation and database loading.

## Shared SQL destinations

The **SQL target** column groups compatible source observations into reusable tables; it does not mean that a database table has been deployed. Every row retains its stable `source_id` and raw snapshot fingerprint when loaded. **DDL** = schema written, **logical** = entity/key designed, **candidate** = preliminary destination. See the [ER diagram and table inventory](../database/ER.md) and [source registry](../database/source_catalog.csv).

## Relationship to other categories

Petrol/diesel deliveries, income, inflation, economic activity, traffic, tourism and imports.

**Analysis convention:** Respect each indicator's original frequency, units, revision history and release lag. Compare volume and mass statistics only after documented conversion.

[Collection workflow and SQL-compatible data contract](../README.md).

S05 partial reconciliation (2026-12-06): [checkpoint and owner gate](S05_RECONCILIATION_20261206.md); [shared model contract](MACRO_MODEL_CONTRACT_20261206.md). GDP 12,969 common exact numeric matches reviewed; historical and oil full comparison staged. Only MASE S09; no migration yet.

S05 owner gate review (2026-12-06): [verified evidence and oil sparse normalization](S05_OWNER_REVIEW_20261206.md), 151,522 revision rows, 113 historical workbooks / 526 sheets / 368,779 cells. Historical semantic selection and real SQL pending. No new S09.

[Tourism bounded provider comparison](S05_TOURISM_PROVIDER_20261206.md): 5,292 matched Italy national monthly pairs, all 1,008 study-period numeric values equal; 585 numeric differences outside study. No automatic provider merge; SQL pending.

[MIT selected road summary extraction](S05_MIT_ROAD_SUMMARY_20261206.md) PASS: 260 original percentage cells, 85 candidate comparison keys, 17 discordant keys. Remaining documents and SQL pending.

[Historical tourism and cross-category overlap](S05_HISTORICAL_TOURISM_UNRAE_20261206.md): 1,174 selected historical tourism cells, 90 exact reconciliations, 114 UNRAE/MASE comparisons (23 differing). No new S09.

[Bounded native storage benchmark](S05_STORAGE_BENCHMARK_20261206.md): actual 549,162 sampled positions reconstructed in three layouts locally, SQL Server benchmark owner gate staged. Full scope SQL and document/publication gates pending.

[Phase 01 closure coordination and storage retry R2](PHASE01_CLOSURE_COORDINATION_20261206.md): owner preflight failed before SQL; sample replay PASS, MASE R4 missing. Global milestones and isolated replay documented; 1/7 S09 unchanged.

[Real SQL storage sample and UNRAE/MASE replay](S05_STORAGE_OWNER_PASS_20261206.md): owner gate 8/8 PASS, independent ZIP integrity review PASS; split numeric/missing layout candidate selected, full SQL certification pending. No new S09.

[Full Eurostat split-matrix candidate](S06_SPLIT_MATRIX_CANDIDATE_20261206.md): implementation and local fixture PASS, full native SQL gate staged, no new S09.

[Low-disk sequential SQL gate](S06_BATCHED_DISK_GATE_20261206.md): laptop preflight stopped before SQL, revised batch coverage candidate tested locally; full simultaneous build still required. No new S09.

[Full batched SQL owner PASS](S06_BATCHED_OWNER_PASS_20261206.md): 35/35 batches, 11/11 matrices, 69,917,722 physical positions, double exact reconstruction, zero unprojectable numerics; independent evidence review PASS. No simultaneous cumulative build or new S09.

[Remaining native owner gate](S06_REMAINING_NATIVE_GATE_20261206.md): ISTAT sequential native SQL and four selected export replays staged; local self-test PASS, real SQL pending. No new S09.

[Remaining gate R2 retry](S06_REMAINING_RETRY_R2_20261206.md): R1 three export replays PASS, oil export generated but QA filename mismatch, ISTAT blocked by missing lxml. Corrected wrapper staged with verified cache reuse; real SQL pending.

[Remaining R2 owner PASS](S06_REMAINING_OWNER_PASS_20261206.md): all 9 gates, 19/19 ISTAT scopes, 4,965,400 unique observations, 27 response fingerprints, all four selected export replays. Independent ZIP integrity/report parity PASS; canonical integration and S09 pending.

[Document/oil candidate gate](S06_DOC_OIL_CANDIDATE_20261206.md): exact source inventory and small cached export SQL persistence staged; owner execution pending. No new S09.

[Document/oil owner PASS and closure handoff](S06_DOC_OIL_OWNER_PASS_20261206.md): seven gates PASS, 37,508 document cells and 151,522 revisions exact SQL readback twice, repeat-zero and rollback PASS. Local transfer and residual document review staged; canonical integration/rights/S09 pending.

[Closure review and historical supplement](S06_CLOSURE_REVIEW_20261206.md): Closure review and three SQL evidence publications PASS; 42,510 additional historical native positions locally replayed. Bounded road review staged; canonical integration, rights/dispositions and S09 pending.

[Road supplement and fixed-PC inputs](S06_ROAD_SUPPLEMENT_AND_FIXED_PC_INPUTS_20261206.md): owner targeted review PASS; 1457 selected road positions, 573 repeated equal CNIT keys, 645 distinct CNIT keys, eight MIT unit-conflict positions held. Local normalization PASS, final transfer consolidation staged; canonical SQL and S09 pending.

**2026-12-07 active order supersedes earlier transfer instructions:** [Category 4 completion order](CAT4_COMPLETION_ORDER_20261207.md). Finish Cat4 on laptop, then global gaps → consistency → documentation → total database. Intermediate fixed-PC packaging is deferred and not a required gate. Retain all local originals and cache; do not execute the fixed-PC input consolidation now.

[Mandatory data publication gate](CAT4_DATA_PUBLICATION_GATE_20261207.md): actual raw and structured bytes must be remotely available with exact manifests and verified retrieval before category closure. Rights exclusions explicit; open statistical publication staged, document and full scope audit pending. No new S09.

[Open statistical publication PASS](CAT4_OPEN_PUBLICATION_PASS_20261207.md): 76 originals and 34 structured exports, both private release assets owner fresh-readback and independent remote metadata verification PASS. Document publication and canonical SQL remain pending; original evidence ZIP archival pending. No new S09.

[Road publication and canonical document owner gate](CAT4_ROAD_CANONICAL_GATE_20261207.md): nine pinned official MIT PDFs, two road exports and 81,475 document positions scope-aware SQL candidate. Owner rights scan/publication/SQL pending; no S09 increment.

[Road rights disposition R2](CAT4_ROAD_RIGHTS_R2_20261207.md): two CNIT historical PDFs and 326 pre-2009 positions held; seven PDFs and 1131 road supplement positions staged for publication and canonical SQL (81149 document positions total). Original statistical evidence archive verified on Git. Owner R2 pending; no S09 increment.

[Road and canonical document PASS](CAT4_ROAD_CANONICAL_PASS_20261207.md): seven raw PDFs and two structured files published and remotely verified, 81,149 canonical document positions SQL PASS, incremental 43,641, repeat-zero and rollback PASS. 326 historic positions held locally. Native canonical integration and S09 pending.

[Canonical native owner gate](CAT4_CANONICAL_NATIVE_GATE_20261207.md): scope/batch-aware native persistence staged, all 30 actual prefix samples with canonical registry binding, transactional replay/rollback and sample visibility guard planned. Full candidate proofs unchanged; no full canonical certification or new S09.

[Canonical native sample PASS](CAT4_CANONICAL_NATIVE_PASS_20261207.md): actual SQL 30/30 scopes, 41 batches, 91,293 positions, exact readback/replay/rollback/visibility PASS. Prior road evidence archived. Full canonical load remains unexecuted; no S09 increment.

[Full bounded effective oil owner gate](CAT4_OIL_EFFECTIVE_GATE_20261207.md): pinned original 017/018 base, separate complete-pair candidate view, full per-series old/new SHA/count comparison staged (57,676,050 raw positions, 32,471,084 refreshed numeric facts). Core local fixture PASS; actual owner SQL pending. No automatic activation or S09 increment.

[Full bounded oil effective-vintage PASS](CAT4_OIL_EFFECTIVE_PASS_20261207.md): 67/67 batches, 57,676,050 raw positions, 32,471,084 refreshed numeric observations, 151,522 revisions exact SQL and rollback. [Numbered integration checkpoint](CAT4_NUMBERED_INTEGRATION_20261207.md): main 001–077 preserved; 078–081 staged. Full canonical load and S08/S09 pending.

[Numbered schema and seven full native scopes owner gate](CAT4_NUMBERED_FULL_GATE_20261207.md): actual all-81 schema plus seven FULL canonical native scopes and retrospective real tourism/provider/price joins staged. Owner SQL pending; source residual decisions and remaining full native scopes still required.


[Numbered integration owner PASS](CAT4_NUMBERED_FULL_PASS_20261207.md): 81/81 migrations, seven complete canonical scopes, 2,426,818 numeric observations, 1,008 tourism provider pairs and 168 price joins independently reviewed. [Remaining canonical gate and residual inventory](CAT4_REMAINING_CANONICAL_GATE_20261207.md) staged; no new S09. Previous owner ZIP byte archival included in next gate.

[Remaining canonical R2 low-disk gate](CAT4_REMAINING_CANONICAL_GATE_20261207.md#r2-low-disk-execution-supersedes-the-r1-sql-plan-above): full isolated ISTAT scopes, exhaustive isolated canonical HICP batches with complete original coverage and incomplete visibility guard; historical sheet inventory. Real owner execution pending; global simultaneous persistence remains separate.


[Remaining canonical native R2 PASS](CAT4_REMAINING_BOUNDED_PASS_20261207.md): 23/23 scopes, 65/65 batches, 45,095,923 numeric positions, SQL-extracted GDP/HICP comparison independently recomputed. M1.1 closed, no simultaneous HICP/whole-category persistence or new S09. [M1.2 material review](CAT4_MATERIAL_REVIEW_20261207.md) staged; no repeated full SQL gate.


[Material review PASS and bounded candidates](CAT4_MATERIAL_REVIEW_PASS_20261207.md): 6/6 gates, 333 actual independently extracted new candidate positions, selected macro/visual original replay staged. No S09 increment or repeated full SQL. Actual new source publication and additive SQL pending.


[Final material original replay PASS and incremental gate](CAT4_FINAL_MATERIAL_INCREMENTAL_20261208.md): 2670 original-replayed positions, 32 additional visual printed road values, total delta 2702. Incremental SQL/publication staged, no S09 increment; no full native gate repetition.


[Final incremental SQL and publication PASS; S08 gate](CAT4_FINAL_INCREMENTAL_PASS_20261208.md): 2702 selected additions (83851 cumulative document positions), 13 new raw originals and three structured exports verified. M1.2 closed for selected scope; M1.3 bounded analytical gate staged; no S09 increment or full-category simultaneous persistence.
