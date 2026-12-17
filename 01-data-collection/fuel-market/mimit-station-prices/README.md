# MIMIT — Historical Station Fuel Prices

> **Historical station prices — certified S09:** [certificate](CERTIFICATION.md), [immutable 47-quarter evidence archive](processed/WDS_MIMIT_47_ORIGINAL_SQL_S08_HANDOFF.zip), [reverification tool](verify_offline_s09_handoff.py). The [historical station registry](../mimit-station-registry/CERTIFICATION.md) and the one-day current feed retain independent scopes.

[Project](../../../README.md) → [Phase 01](../../README.md) → [Fuel Market](../README.md) → **MIMIT historical station prices**

**Status: S09 · Analysis Ready** for the 47 available original price quarters. 385,935,154 canonical original price facts in 47 source quarters (2015 Q1–2026 Q3); 42 historical successful GitHub SQL jobs and five owner-executed local SQL Server 2022 Developer tests, 196 source-anchored quarantined observations and three identical original duplicates. No permanent WDS database deployment or full-history SQL join is claimed. All 94 originals are [SHA-256-pinned in Releases](manifest/github_release_assets.json). Source-only earlier milestones below are historical, not the current lifecycle.

## Source, grain and purpose

| Property | Meaning |
| --- | --- |
| Official source | [MIMIT historical fuel-price archives](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi) |
| Official specification | [MIMIT CSV metadata](https://www.mimit.gov.it/images/stories/opendata/Metadati_10_febbraio_2026_prezzi_carburanti_archivio.pdf) |
| Historical coverage | From March 2015; core study window **2019–2025** with 28 price quarters in the [study manifest](manifest/archives_2019_2025.csv) (1,412 MB published compressed sizes). Full archive preserved: **2015–2026 Q3**, 47 quarters × **both** price/anagrafica feeds = **94 assets**, with SHA-256 in the [verified dual-source manifest](manifest/archives_2015_2026_planned.csv) |
| Observational grain | One station × daily 08:00 snapshot × fuel label × self/served |
| Intended analysis | Distribution of pump prices among stations, spatial differences (after joining separate historical station registry), service and brand differences |
| Units | Published `prezzo` has **3 decimal places**; EUR/litre for petrol/diesel, EUR/kg for methane |
| Important temporal distinction | `snapshot_date` = price as of 08:00; `dtComu` = last price communication, which may predate the snapshot |

The original price snapshots do **not** contain province, coordinates or brand. Those belong to the separately versioned historical **station anagrafica** files; joining today's station registry to historical prices would introduce geographic/brand misclassification.

## Source-to-artifact hierarchy

| Path | What it contains |
| --- | --- |
| [`manifest/archives_2019_2025.csv`](manifest/archives_2019_2025.csv) | 28 research-window price URLs and acquisition/SHA registry |
| [`manifest/archives_2015_2026_planned.csv`](manifest/archives_2015_2026_planned.csv) | Legacy filename; now the **94 verified/retained archives** with SHA-256 and release tags |
| [`manifest/github_release_assets.json`](manifest/github_release_assets.json) | **Authoritative verified inventory**: all 94 Release asset URLs, sizes, hashes and status |
| [`raw/README.md`](raw/README.md) | Rules for retaining huge original archives externally (with exact SHA-256) |
| [2020 full annual source QA](../mimit-station-registry/processed/2020_source_year_summary.json) | Four original quarter pairs; observed missing dates, byte-identical TAR duplicates and exact-day joins |
| [`processed/2019_Q1_source_profile.json`](processed/2019_Q1_source_profile.json) | **Real archive QA**: 90 days and 8,398,152 records, types, missing days, duplicate keys, anomalous prices |
| [`profile_original_price_quarter.py`](profile_original_price_quarter.py) | Reproducible full-archive price profiling without changing the original |
| [`probe_archive.py`](probe_archive.py) | Downloads/inspects one official archive without extracting untrusted tar paths; checks daily CSV headers |
| [`verify_official_index.py`](verify_official_index.py) | Checks the 28 official quarter URLs, published size metadata and optionally the live index |
| [`test_verify_official_index.py`](test_verify_official_index.py) | Manifest-coverage checks using synthetic HTML, not source-price records |
| [`normalize_station_quarter.py`](normalize_station_quarter.py) | Streaming daily CSV → deterministic compressed source-labelled subset and QA report |
| [`test_probe_archive.py`](test_probe_archive.py) / [`test_normalize_station_quarter.py`](test_normalize_station_quarter.py) | No-network regression tests based on explicitly synthetic fixtures |
| [`test_station_schema_sqlserver.py`](test_station_schema_sqlserver.py) | Disposable SQL Server schema/constraint test using **synthetic** station data only |
| [`mimit-station-sql-contract.yml`](workflows/mimit-station-sql-contract.yml) | CI execution of the proposed schema; **not** a production import or S07 data integration |
| [`DISCREPANCIES.md`](DISCREPANCIES.md) | Source-access verification and quality-assessment decisions |
| [Shared station-price SQL design](../../database/schema/007_station_fuel_prices.sql) | Proposed `wds.station_fuel_prices` table; also reusable by the current-price dataset |
| [ER registry](../../database/ER.md) | Status, keys, relationships and deployment evidence |

## Extraction and quality workflow

The original MIMIT page publishes quarterly `.tar.gz` containers with daily `prezzo_alle_8-YYYYMMDD.csv` members. Historical 2019–2025 CSVs use semicolon separators; metadata note a switch to pipe-delimited exports beginning **10 February 2026**, handled by source-header detection.

1. Check the [manifest against the live ministerial index](verify_official_index.py), then select an official archive URL; retrieve bytes to external controlled storage, record SHA-256, source URL and retrieval time. Never rewrite the original.
2. Inspect tar members without extracting filenames to a filesystem. Identify the actual header after `Estrazione del` and retain the date in each daily member's name.
3. Stream daily rows; retain exact source fuel labels. The current **study subset** includes standard `Benzina`/`Gasolio`, both service modes; other original products remain in the archive for a separate mapping.
4. Parse IDs, decimal prices and communication timestamps without converting local reported times to invented UTC times. Prices ≤0.010 EUR/unit remain flagged; duplicates and malformed rows fail validation rather than silently disappearing.
5. Produce normalized external `.csv.gz`, checksum-linked to its originating quarter, and JSON QA (counts, date coverage, exclusions, anomalies). Only source-backed corrections may be applied to derived data.
6. After complete, independently validated source coverage, load into SQL and verify province/brand joins against **historical** registry snapshots, then certify.

**Bulk-source policy:** The full **7.455 GB compressed, two-feed history is stored as GitHub Release assets, grouped by year** (not Git commits). The complete verified manifest is committed to `main`. The two original feeds share quarterly filenames, so release asset names are disambiguated without changing original bytes. Archiving all original station snapshots in Git would create multi-gigabyte history. Only code, manifest, QA evidence, SQL definitions and suitably small aggregated outputs belong in Git; external archives and large normalized files must remain reproducibly retrievable and checksummed.

## Historical source profiling detail — 2019 Q1

The original `mimit_prezzi_2019_Q1.tar.gz` was byte-checked against the release manifest (SHA-256 `6bbf61c1945ffa35c963cf2bd69cdabf8546926ceca7eb301221bcd529209f55`) and **all 90 daily CSV files were inspected**. [Machine-readable results](processed/2019_Q1_source_profile.json):

| Evidence | Verified 2019 Q1 values |
| --- | ---: |
| Daily 08:00 files (2019-01-01 to 2019-03-31) | 90; no missing dates |
| Source records (all fuel labels) | 8,398,152 |
| Original distinct fuel names | 40 |
| Standard `Benzina` / `Gasolio` records | 3,136,354 / 3,124,437 |
| Service mode self / served | 4,489,225 / 3,908,927 |
| Duplicate station+fuel+mode keys within days | 0 for standard fuel labels |
| Standard-fuel prices ≤0.010 EUR/L | **487**, retained and flagged for review |

These totals apply **only to 2019 Q1**. This is a valid real-data S04 pilot, not evidence that all other quarters have been profiled. Preserve fuel labels exactly and keep anomalous prices for investigation rather than making silent corrections.

## S04 — Verified exact-day match with historical anagrafica

The full [2019-Q1 source join profile](../mimit-station-registry/processed/2019_Q1_price_registry_join.json) checked **8,398,152** original price facts against **2,010,651** original station-day registry observations. **8,395,992** prices joined by exactly `idImpianto + snapshot_date` (**99.974%**); **2,160** retained prices have no same-day station record. All 90 registry and price days are present. [Real-source CI audit](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45047185973).

Historical brand, manager and coordinates must come from the **same-day** registry, not today's station metadata. The canonical [LEFT JOIN view](../../database/schema/009_station_price_registry_view.sql) preserves all price facts and leaves unmatched geography NULL. Its behavior has passed both [synthetic SQL CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45047392459) and [two real-original price/registry daily SQL join checks](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45158443326). The historical price series subsequently passed all 47 original SQL quarter proofs; the two-day join test is not a full-history SQL join.
## S04 — Full 2019 source audit (four quarters)

The [2019 aggregate source report](../mimit-station-registry/processed/2019_source_year_summary.json) consolidates **all eight original 2019 price and anagrafica archives**, independently matched by SHA-256 to the GitHub Release inventory. [Annual QA CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45048565289).

| Quality measure | Verified 2019 result |
| --- | ---: |
| Original price files physically present | 365 |
| Days with usable price rows | **363** |
| Original station price facts actually available | **34,787,377** |
| Same-day prices successfully linked to historical anagrafica | **34,758,291 (99.91639%)** |
| Prices without same-day anagrafica | **29,086** — **preserved** |
| Original registry station-day rows | **8,316,189** |

**Source-data corruption:** The original `prezzo_alle_8-20191003.csv` and `prezzo_alle_8-20191004.csv` each contain **316 repeats of `Estrazione del ...`**, with **no price header and no price observations**. Their files are present, but those two dates are *missing usable source data*. No values have been fabricated or forward-filled. Consult [DISCREPANCIES.md](DISCREPANCIES.md).

**2019–2025 has been profiled in full**; this older section records the 2019 baseline. All 19 additional quarters were also profiled and all 47 were later normalized and SQL-verified.
## S04 — Full 2020 historical price source audit

[2020 original annual QA](../mimit-station-registry/processed/2020_source_year_summary.json) records all **four real price/anagrafica quarter pairs**, each verified against immutable GitHub Release SHA-256 values.

| Original 2020 evidence | Validated |
| --- | ---: |
| Daily price CSV dates physically present | **366** |
| Dates with usable price observations | **364** |
| Price rows in the original source | **36,175,861** |
| Prices with same-day registry station metadata | **36,044,707** (**99.63745%**) |
| Unmatched price rows (not dropped) | **131,154** |
| Actual daily registry station observations | **8,608,524** |

**Missing source observations:** the daily price files **2020-05-07** and **2020-12-25** have no usable data. The **2020-09-09** daily price CSV appears twice in Q3 with **byte-identical** contents (same SHA-256 `857f3331ee13fcc83f88a5012420bb259b07c8090b35b293be981954dd156f0d`): the profiling counts it once but records both TAR entries. The original archive remains unchanged. [Discrepancy register](DISCREPANCIES.md).

The real **2020-Q2 registry** also duplicates a TAR member for May 7, with one metadata-only and one valid original CSV; this was checked before any selection. No source data have yet been imported into SQL Server.

## S04 — Core research-window source profile: 2019–2025

[Full original-source study QA](../mimit-station-registry/processed/2019_2025_research_window_source_QA.json) · [Archived annual-report replay workflow](../mimit-station-registry/workflows/mimit-research-window-s04.yml) · [28 quarterly original-source inspections](../mimit-station-registry/processed/)

| Original 2019–2025 evidence | Verified |
| --- | ---: |
| Quarterly price/anagrafica pairs profiled | **28** (56 original Release assets, SHA-256 verified) |
| Calendar days | **2,557** |
| Days with usable price data | **2,548** |
| Raw CSV price lines | **239,893,687** |
| Parseable station price observations | **239,893,681** |
| Same-day matching registry observations | **239,187,127** (**99.70547%** of parseable prices) |
| Prices lacking same-day registry | **706,554**, retained |
| Unparseable original price lines | **6** (4 malformed CSV lines + 2 invalid IDs; all in 2022 Q4) |

**Nine dates have no usable price observations:** 2019-10-03/04, 2020-05-07 and 2020-12-25, 2021-02-20/21 (source CSVs have only extraction metadata), 2022-03-15/16 and 2025-01-11 (price CSV missing from original TAR). Dates are recorded individually with reason in the [global QA](../mimit-station-registry/processed/2019_2025_research_window_source_QA.json); **no filler, interpolation or invented observation**. Byte-identical duplicate source TAR entries are fingerprinted and counted once; conflicting populated duplicates fail the profiler.

The original source contains an anomalous [2022-12-27 CSV](../mimit-station-registry/processed/2022_Q4_prezzi_original_forensics.json) with malformed lines and NUL bytes. It remains intact. **This earlier milestone verified S04 source availability/profile only.** The complete source subsequently reached S09; 182 corrupt-tail records are quarantined without invention, along with 14 nonphysical prices.

## SQL mapping and reuse

| Source field / provenance | Canonical SQL target |
| --- | --- |
| Stable `source_id` | `FUEL_MARKET__MIMIT_STATION_PRICES` → `wds.data_sources` |
| Quarterly original SHA-256 | `source_snapshot_sha256` → `wds.source_snapshots` |
| Name of daily price CSV in quarter | `archive_member` |
| `prezzo_alle_8-YYYYMMDD.csv` | `snapshot_date` |
| `idimpianto`, `descCarburante`, `isSelf` | `station_id`, `source_fuel_label`, `is_self` |
| `prezzo` | `price_eur_per_unit DECIMAL(10,3)`; `price_unit` explicitly set for known fuels |
| `dtComu` | `last_communicated_at DATETIME2(0)` (no UTC assumption) |
| Derived only | `fuel_type` standard family and `price_anomaly` indicator |

**Row identity:** source ID + snapshot date + station ID + original fuel label + service mode. Do not collapse independent operators' records or mistake an unchanged daily snapshot price for a new price announcement. `wds.station_fuel_prices` is shared with the current MIMIT feed, but source IDs prevent collisions; `wds.stations` and `wds.station_registry_snapshots` are defined for the time-varying registry source.

## Verify and use the scripts

```powershell
python -m unittest discover -s 01-data-collection/fuel-market/mimit-station-prices -p "test_*.py" -v
python 01-data-collection/fuel-market/mimit-station-prices/verify_official_index.py
# Add --online to compare against the live ministerial listing

# Once an original MIMIT archive is available in an external data directory:
python 01-data-collection/fuel-market/mimit-station-prices/probe_archive.py --archive <path-to-original-2019Q1.tar.gz> --report <profile.json>
python 01-data-collection/fuel-market/mimit-station-prices/normalize_station_quarter.py --archive <path-to-original-2019Q1.tar.gz> --output <normalized.csv.gz> --report <validation.json>
```

The [automated probe](workflows/mimit-station-probe.yml) passes offline tests; its live ministerial-index request also timed out from GitHub Actions ([index diagnostic](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44908303596)), while the catalog URLs were independently inspected on the official web page. The historical archive host timed out in the [initial direct download](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44906955340). A [separate SQL contract workflow](workflows/mimit-station-sql-contract.yml) **passed** on SQL Server 2022 ([run #44908303611](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44908303611)) using **two synthetic test records only**, including source/snapshot foreign keys, primary key, decimal values and repeatable DDL. Source acquisition and historical-price SQL integration remain separate, evidence-gated steps.

**External comparison, not a source substitution:** [Palumbo (2023), Italian Automotive Fuel Prices](https://data.mendeley.com/datasets/7sx5knn6y8/1) reprocesses MIMIT historical observations for 2018–2023. It may support secondary reconciliation after original acquisition, but changes station identifiers/attributes and does not cover the complete 2019–2025 research period. Never register it as an original MIMIT quarter.

## S09 — complete original-source mixed SQL certification

385,935,154 canonical original price facts in 47 source quarters (2015 Q1–2026 Q3); 42 historical successful GitHub SQL jobs and five owner-executed local SQL Server 2022 Developer tests, 196 source-anchored quarantined observations and three identical original duplicates. No permanent WDS database deployment or full-history SQL join is claimed.

The [local execution handoff](LOCAL_SQL_S09_HANDOFF.md) was run with Actions disabled. [Recheck the archived original evidence](verify_offline_s09_handoff.py) using Python; `--check-github` independently checks historical job metadata while available. Normalized full exports are reproducible from the immutable source TARs; they are not all retained as large CSVs in Git. Only the source labels Benzina/Gasolio have the documented canonical mapping; unmapped labels remain exact with NULL family/unit. See [CERTIFICATION.md](CERTIFICATION.md) for evidence and limitations.

## Archived GitHub Actions workflows

[Workflows (`workflows/`)](workflows/) contains the original YAML automation definitions used during data engineering and validation. These workflows preserve historical station-price acquisition and profiling, duplicate/timestamp forensics, normalization, aggregation, SQL contract and proof checks, and S09 certification/publication. Cross-source audits controlled by the station-registry scripts are archived in the [registry workflows](../mimit-station-registry/workflows/).

The definitions are retained alongside their authoritative data or schema for traceability and reproducibility. They are **archived, not active GitHub Actions**: GitHub only discovers workflow definitions under the repository-root `.github/workflows/` directory. To replay one via Actions, review its original triggers, branch filters, permissions, dependencies and pinned run/artifact IDs, restore the necessary YAML files to that directory, and verify that the historical inputs and required services are still available. Local scripts and versioned evidence remain the primary replay and certification references.
