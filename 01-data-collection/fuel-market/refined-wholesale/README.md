# CIF MED refined-product quotations

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **refined-wholesale**

## Source and purpose

- **Official source:** [CIF MED refined-product quotations](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti)
- **Original temporal grain:** Quarterly reports / referenced quotes
- **Role in the study:** Wholesale Mediterranean gasoline and diesel inputs beyond crude Brent.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** reference period, CIF MED gasoline/diesel benchmark, unit/currency and quotation methodology.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Keep wholesale fuel and crude benchmarks separate; verify historical availability, quotation timing and units. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `FUEL_MARKET__REFINED_WHOLESALE` — [central source catalog](../../database/source_catalog.csv) |
| SQL destination | `wds.reported_fuel_market_observations` — [DDL 026](../../database/schema/026_reported_fuel_market_observations.sql), [views 027](../../database/schema/027_reported_fuel_market_views.sql); **real SQL Server 2022 verified, S09 for frozen scope** |
| Natural record key | Immutable PDF hash + page + printed cell locator + series/product/market/service/period/unit; SHA-256 `observation_id`. Separate source series and report vintages retain evidence, rather than overwriting a period. |
| Data fields | reference period, CIF MED gasoline/diesel benchmark, unit/currency and quotation methodology. |
| Lineage | Record `source_id` and original `source_snapshot_sha256`; the composite key refers to `wds.source_snapshots` |

| Database state | **Real isolated SQL Server 2022 integration verified; no persistent deployment**; [ER inventory](../../database/ER.md) |

Source folders document how their own records map into shared SQL entities. Another source can target the same table without sharing its `source_id` or raw snapshot identity.

## Integration

Wholesale Mediterranean gasoline and diesel inputs beyond crude Brent. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

## Source acquisition audit — 2026-11-24 (S02; original byte handoff pending)

The existing MIMIT quarterly report source and [monthly dashboards](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-carburanti) both include refined product quotations and gross theoretical distribution margin. The monthly January 2024 dashboard visibly labels historical values from January 2022 at displayed EUR/litre precision. The indexed catalog showed at least 32 monthly dashboard publications (January 2024–August 2026) and 12 quarterly report pairs (2023 Q3–2026 Q2), with older cached index views showing fewer publications. The collector must check the actual live index; these are lower-bound discovery counts, not guaranteed source data coverage or a ceiling. Source availability before this window must be evaluated independently.

Supplementary, separately attributed published FIGISC report vintages: [annual 1996–2022](https://www.figisc.it/blog/2023/01/08/quotazioni-e-prezzi-italia-ministero-medie-annuali-1996-2022/), [monthly January 2000–May 2024](https://www.figisc.it/blog/2024/06/23/andamento-greggio-raffinati-e-prezzi-italia-mase-dati-mensili-2000-2024/), [historical fundamentals January 2000–July 2024](https://www.figisc.it/blog/2024/08/13/fondamentali-di-mercato-prezzi-e-fattori-dati-01-01-2000-31-07-2024/), [monthly January 2011–October 2026](https://www.figisc.it/blog/2026/11/15/mercati-internazionali-prezzi-e-raffinazione-gennaio-2011-ottobre-2026/). These are publisher-reported scopes, not yet validated row-level coverage. The public reports quote third-party market data, not a freely licensed primary Platts feed. MIMIT's [legal notice](https://osservaprezzi.mise.gov.it/strumenti-per-l-utente/note-legali) states general CC-BY 3.0 text licensing unless otherwise specified; it does not establish a commercial data redistribution license. FIGISC rights are separately reserved. Project owner confirms university authorization for academic use (2026-11-24); acquisition of accessible originals proceeds without a separate rights-review gate for this private research project. Preserve attribution and provenance; authorization is owner-reported and is not an independent declaration of a public redistribution license. No paid data or subscription authorized.

### Local source handoff (no Actions, no SQL)

Run in PowerShell, synchronizing the local checkout before every execution:

```powershell
cd "$HOME\Desktop\WDS-Fuel-Policy-Analysis"
git switch main
git pull --ff-only
python -m unittest discover -s 01-data-collection/fuel-market/refined-wholesale -p test_collect_cif_med_sources.py -v
python 01-data-collection/fuel-market/refined-wholesale/collect_cif_med_sources.py
```

`$HOME\WDS_CIF_MED_SOURCE_HANDOFF.zip` includes original HTTP bodies, exact URLs/final URLs, retrieval times, size, hashes, both live index pages and selected public reports, legal notice, supplementary FIGISC publications and explicit failures. Regional-only quarterly supplements are indexed but not downloaded because the two targeted datasets are national/benchmark measures. A failed download yields a partial ZIP and nonzero exit, never S03. Existing output is not overwritten. The original bytes could not be retrieved in the current assistant environment (network DNS failure and download failure); the initial owner-side source acquisition later completed for the frozen partial corpus described below. The collector passed five synthetic/contract-only offline unit tests and Python compilation; they do not validate genuine reports.

### Subsequent certification gates

1. Independently verify archive integrity and source inventory. Reconcile report months and publication vintages, including historical overlaps and gaps. Keep MIMIT and FIGISC series and methodologies distinct. Do not infer values from unlabeled chart shapes; extract printed numbers at published precision only, with PDF page and original label, currency/unit, grain and source revision. No undocumented density, FX or quotation timing conversion.
2. Preserve all genuine relevant report observations and conflicting vintages; no first-wins. Distinguish CIF MED quote benchmarks from Brent, industrial retail prices, crack spreads and OPEC regional product benchmarks. Confirm precise reference dates and service/market basis. Seek earlier legitimate public observations within 1970–latest, document inaccessible periods, and do not imply raw commercial daily coverage.
3. Normalize source-backed values into stable series keys and define reusable SQL tables, FK provenance, constraints and exact temporal joins. Test real full-source rows twice in disposable local SQL Server 2022, exact values, zero duplicate insertions, and rollback. Only after source and SQL verification publish S09. The related [gross margin dataset](../retail-margins/README.md) will reuse this acquisition without merging source IDs or certificates.

## First handoff received — 2026-11-24

[Independent source handoff audit](SOURCE_HANDOFF_AUDIT_20261124.md): 38/64 selected PDF downloads, 46/46 checksums, 1,266 text-bearing PDF pages. All 13 quarterly report pairs passed; monthly vintage and FIGISC attachment gaps are documented. Historical S02 milestone; source retention and real SQL subsequently verified.

## Normalization review — 2026-11-25

**Current state: S09 · Analysis Ready for the frozen structured printed observations.** [Certificate](CERTIFICATION.md). Source ZIP retained in a private Release, S06 regression passed, and real local SQL Server 2022 S07/S08 verified. Missing source vintages and coverage gaps remain documented. The full 1970–latest requested acquisition horizon remains bounded by accessible and interpretable original observations, not by a fabricated continuous series.

### Original source name versus actual data, and our decisions

| Source / title | What the frozen publication actually contains | Decision |
| --- | --- | --- |
| MIMIT monthly fuel dashboards (10 of 34 original PDFs, 2026-01 to 2026-10) | Native text and monthly stack-chart labels, 10 ppm gasoline/diesel CIF MED in EUR/L (Staffetta Quotidiana via MIMIT/BMTI), plus margin, taxes and pump prices. January 2026 vintage has month labels Jan 2024–Jan 2026. Later rolling windows begin Jan 2025. 24 links for Jan 2024–Dec 2025 returned 404. | Extracted 470 published CIF MED cells; both products have all 34 months Jan 2024–Oct 2026. The missing PDFs are missing publication vintages, not 24 missing observation months. No claim of daily quote history. |
| MIMIT quarterly reports and national General/North 1 chart supplements (13+13, Q3 2023–Q3 2026) | Quarterly publication frequency, but page 3 of chart supplements has monthly national component labels from Jan 2022. Labels are selectively suppressed to prevent overlap; narrative reports contextualize source/units, may contain selected more precise textual quotes; no exhaustive daily numeric table. | Extracted 578 literal CIF MED cells from chart supplements; 57 petrol and 54 diesel distinct months. Supplement plus monthly dashboards covers all 58 months Jan 2022–Oct 2026 for both products. 436 quarterly quote bar/label slots do not have a uniquely validated printed number; explicitly recorded in QA, not filled using geometry. Scope is the printed structured national series, not every incidental numeric sentence or chart line. Narrative reports retained intact. |
| FIGISC DINAMICHE FONDAMENTALI MERCATO, title Jan 2000–Jul 2024 | Tables 3 and 4 (PDF pp. 6 and 9) report annual CIF MED (24 full years 2000–2023, Jan–Jul partial 2024), with USD/tonne and EUR/litre values; daily graphs lack individually printed numbers. | 150 source cells, including 50 corroborating EUR/L cells from table 4. 100 distinct product-period-unit groups; duplicates at source-cell level are retained as evidence, not counted as additional periods. 2024 is PARTIAL_Y ending 31 July. No daily digitization or interpolation. |
| FIGISC MERCATI INTERNAZIONALI 2011–2026 | pp. 9–15 contain monthly gasoline/diesel quote tables for US Gulf, Rotterdam, Mediterranean and Singapore, in USD/barrel: 190 months Jan 2011–Oct 2026. | 1,520 source cells (190 × 2 × 4); keep all markets, separately identified. Mediterranean regional quote is **not asserted to equal** Staffetta/Platts CIF MED 10 ppm EUR/L. No unverified mass/volume conversion, FX equivalence, or cross-market concatenation. |
| FIGISC medie mensili 2000–2024 and medie annuali 1996–2022 | Article HTML acquired; two attachment-plugin requests returned 500. Direct original attachments identified in HTML; direct and alternate monthly MIMIT paths could not be retrieved by the current environment. | Keep both original URLs and failed acquisition evidence in manifest. No rows fabricated from title or article claims. Missing pre-2000 years and 2000–2010 monthly regional quotes remain documented gaps; monthly CIF MED EUR/L pre-Jan 2022 remains unavailable in the frozen structured corpus. Reopen only if additional originals are actually acquired. |

### Extraction and discrepancy decisions

Native PyMuPDF 1.26.7 text, chart label bounding boxes and PDF vector segment positions. No OCR. For charts, axis tick spacing and segment geometry are used **only to reject mismatched text labels** (tolerance EUR 0.012/L, not a source value calculation); every accepted value is the literal two-decimal printed text. Date labels in monthly dashboards and quarterly chart start/end positions are reconciled against the monthly sequence and bar count. A PDF cell is never reused across measures. FIGISC tables are parsed by original row sequence, period and column headers. Original text, original column label, product, market, unit, calendar period, page, cell location, source URL, SHA and report title remain in each normalized row. No synthetic publication dates (report labels are retained; actual retrieval dates are in original manifest).

FIGISC table 3 has a diesel column header `GASOLIO $/LT`, despite the EUR/L table title. All 25 diesel numbers agree exactly with table 4's explicitly labelled `PLATT’S CIF MED GASOLIO €/LT`; the original incorrect header is kept, canonical unit is EUR/L with this intra-document corroboration. Table 4 corroborates the 25 petrol EUR/L values as well. The 2024 partial period is not treated as a full year. Two genuine monthly-versus-quarterly gasoline differences are preserved: Jan 2026 EUR 0.42/L monthly vs 0.43 quarterly, Apr 2026 EUR 0.71/L monthly vs 0.72 quarterly. They are different publication families, not silent corrections; no disagreements within the same family/series at source precision. Same-series view returns NULL on disagreements. No merged MIMIT/FIGISC continuous quote series is asserted. The related margin discrepancies are documented in the [margin README](../retail-margins/README.md#normalization-review--2026-11-25).

### Reproducibility and outputs

- [Original source manifest](processed/source_manifest.json) (original bytes, successful and failed URLs, HTTP, SHA, size, retrieval metadata). [Extraction QA](processed/extraction_qa.json) includes complete 38-PDF inventory (1,266 pages), all 863 absent/ambiguous chart-label slots across both measures, every coverage group and all nine cross-publication differences.
- [2,718 normalized quote rows (CSV gzip)](processed/wholesale_observations.csv.gz); [1,157 normalized margin rows (CSV gzip)](../retail-margins/processed/margin_observations.csv.gz). All 3,875 printed source cells retained. 2,080 distinct series-period-product-market-service-unit groups across both measures; observation IDs and original cell locations unique. [Extract code](extract_cif.py), [contract tests](test_cif_pipeline.py) and [local real SQL test](run_cif_sql_local.py). Replayed the entire frozen source twice: all CSV, gzip, manifest and QA files byte-identical; 5/5 tests passed including real archive/exports and negative tamper/duplicate tests. The subsequent real SQL execution passed on 2026-11-25; see [SQL evidence](processed/sql_integration_evidence.json).
- Frozen owner-supplied source ZIP SHA-256 `ce236d714fa0d67cfba20f9ceb2441bced85a74dade049cc093a8ec0056fbc9d`. [Immutable private Release](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/cif-med-original-handoff-20261124) tag `cif-med-original-handoff-20261124`; asset 791124570, 72,479,652 bytes; independently matched live SHA-256 and size. The runner refuses to overwrite mismatched data.
- Shared report-observation DDL 026 preserves exact original decimal and composite FK, unlike daily Brent DDL 012. Views 027 preserve independent series and exact same-report component joins. Real SQL verified 3,875 rows, 2,080 series groups and 1,042 same-report pairs exactly against Python; repeated import 0 new rows, all fields compared twice, lineage and rollback passed. No persistent WDS DB and no full cross-dataset pump-price identity claimed.

### Owner-side final execution (no hosted Actions)

```powershell
cd "C:\Users\stefa\OneDrive\Desktop\WDS-Fuel-Policy-Analysis"
git switch main
git pull --ff-only
docker context use desktop-linux
python -m unittest discover -s 01-data-collection/fuel-market/refined-wholesale -p test_cif_pipeline.py -v
python 01-data-collection/fuel-market/refined-wholesale/run_cif_sql_local.py --publish-source
```

The runner reads the original ZIP already at `$HOME\\WDS_CIF_MED_SOURCE_HANDOFF.zip`, the committed CSV gzip files, and your existing Docker SQL Server 2022 and ODBC 18 setup. It prints a single `CIF_MED_SQL_PASS` JSON line and saves `$HOME\\WDS_CIF_MED_SQL_EVIDENCE.json`. Completed on 2026-11-25. [Owner SQL evidence](processed/sql_integration_evidence.json) and [independent review](processed/s09_review.json) are retained. No repeat acquisition required for this frozen scope.

## Historical expansion audit — 2026-11-25

[Historical gap recovery investigation](../gap-recovery/HISTORICAL_GAP_RECOVERY_20261125.md) identifies alternate official MIMIT URLs, additional FIGISC annual and service/network margin releases, and older OPEC/IEA spot price report candidates. Historical search plan; subsequent recovery results are tracked in the shared workspace. Prior frozen S09 scope unchanged. The 1970 horizon remains a research target, not a claim of full source coverage.

## Recovered originals and new candidate FIGISC national series — 2026-11-25

[Verified recovery handoff and extraction audit](../gap-recovery/RECOVERY_HANDOFF_REVIEW_20261125.md): 145/161 candidate PDFs, including 22/24 missing MIMIT vintages and both missing FIGISC attachments. **2,262 new candidate wholesale source cells** cover Jan 2000–May 2024 monthly and 1996–2025 full annual periods, with exact source unit/precision and table references. 1997 is present despite 2025 edition cover saying 1998; data rows govern. Prior S09 scope preserved; additive scope now certified. The source-gap findings above refer to the earlier frozen corpus, not the recovered candidate archive.

[Shared gap-recovery workspace](../gap-recovery/README.md) is the single location for recovery tools, candidate exports, validation evidence, source routing and outstanding gaps. Final recertified dataset outputs will live in their respective source directories; no candidate row is currently part of the certified exports.

## Additive historical recovery — 2026-11-26

The [shared recovery workspace](../gap-recovery/README.md) independently extracted **5,495 wholesale original cells**. The [completion audit](../gap-recovery/EXTRACTION_COMPLETION_20261126.md) documents real source titles, report vintage and coverage, unit conversions, conflicts, excluded cells and unresolved acquisition gaps. The base S09 certificate is unchanged; total 8,213 original cells is now certified for the frozen base plus additive recovery scopes. [DDL 028](../../database/schema/028_reported_fuel_market_recovery.sql) adds a separate recovery observation table under the existing source ID, and [DDL 029](../../database/schema/029_reported_fuel_market_recovery_views.sql) supplies unified views. No duplicate load of candidate exports, no synthetic dates or substituted benchmarks. Final source-specific routing and additive certification completed.

## Final recovery certification — 2026-11-26

**S09: 8,213 original source cells** (base plus 5,495 recovered). [Final recovery export](processed/wholesale_recovery_observations.csv.gz) has all 26 recovery table columns and is the sole source-specific recovery load input; the earlier workspace inputs are evidence only for this purpose. [Additive certificate](CERTIFICATION.md#additive-recovery-certification--2026-11-26) · [shared evidence](../gap-recovery/README.md#final-additive-s09-review--2026-11-26). Base exports unchanged. Published values and conflicts retained, not deduplicated by period or made into an artificial continuous series. No persistent DB.
