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
| SQL destination | `wds.oil_market_prices` — **Candidate mapping; existing [Brent DDL 012](../../database/schema/012_oil_market_prices.sql) does not yet support certified CIF MED report vintages/frequencies** |
| Natural record key | source, quote period and refined product |
| Data fields | reference period, CIF MED gasoline/diesel benchmark, unit/currency and quotation methodology. |
| Lineage | Record `source_id` and original `source_snapshot_sha256`; the composite key refers to `wds.source_snapshots` |

| Database state | **No executed canonical SQL deployment verified**; [ER inventory](../../database/ER.md) |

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

`$HOME\WDS_CIF_MED_SOURCE_HANDOFF.zip` includes original HTTP bodies, exact URLs/final URLs, retrieval times, size, hashes, both live index pages and selected public reports, legal notice, supplementary FIGISC publications and explicit failures. Regional-only quarterly supplements are indexed but not downloaded because the two targeted datasets are national/benchmark measures. A failed download yields a partial ZIP and nonzero exit, never S03. Existing output is not overwritten. The original bytes could not be retrieved in the current assistant environment (network DNS failure and download failure); actual local source acquisition remains pending. The collector passed five synthetic/contract-only offline unit tests and Python compilation; they do not validate genuine reports.

### Subsequent certification gates

1. Independently verify archive integrity and source inventory. Reconcile report months and publication vintages, including historical overlaps and gaps. Keep MIMIT and FIGISC series and methodologies distinct. Do not infer values from unlabeled chart shapes; extract printed numbers at published precision only, with PDF page and original label, currency/unit, grain and source revision. No undocumented density, FX or quotation timing conversion.
2. Preserve all genuine relevant report observations and conflicting vintages; no first-wins. Distinguish CIF MED quote benchmarks from Brent, industrial retail prices, crack spreads and OPEC regional product benchmarks. Confirm precise reference dates and service/market basis. Seek earlier legitimate public observations within 1970–latest, document inaccessible periods, and do not imply raw commercial daily coverage.
3. Normalize source-backed values into stable series keys and define reusable SQL tables, FK provenance, constraints and exact temporal joins. Test real full-source rows twice in disposable local SQL Server 2022, exact values, zero duplicate insertions, and rollback. Only after source and SQL verification publish S09. The related [gross margin dataset](../retail-margins/README.md) will reuse this acquisition without merging source IDs or certificates.

## First handoff received — 2026-11-24

[Independent source handoff audit](SOURCE_HANDOFF_AUDIT_20261124.md): 38/64 selected PDF downloads, 46/46 checksums, 1,266 text-bearing PDF pages. All 13 quarterly report pairs passed; monthly vintage and FIGISC attachment gaps are documented. S02 retained until acquisition is reconciled and original bytes durably retained.
