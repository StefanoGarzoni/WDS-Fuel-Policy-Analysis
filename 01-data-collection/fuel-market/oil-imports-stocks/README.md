# Eurostat crude oil and petroleum-product stocks and imports

[Project](../../../README.md) · [Phase 01](../../README.md) · [Category 1 — Fuel Market](../README.md) · **oil-imports-stocks**

**Status: S09 · Analysis Ready** for full 2008–2026 Eurostat oil imports and full 2013–2026 stocks. Every original value (including real numeric zeros, negatives and published flags) was certified using [successful real SQL Server CI #45068798448](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45068798448). [Full S01–S09 certification](CERTIFICATION.md).

## Primary source and scope

Two distinct official original Eurostat datasets, downloaded via the [Eurostat SDMX 2.1 TSV API](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/), original unmodified gzip bytes:

| Dataset | What it measures | Genuine published range in original 2026-11-22 snapshot | Original SHA-256 |
| --- | --- | --- | --- |
| [`nrg_stk_oilm`](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_stk_oilm) | Monthly stocks by `geo`, petroleum product (`siec`) and type of stock/flow (`stk_flow`) | **2013-01 to 2026-10** | `8dac7006fe8b52946dafe1dc94822949d01b7d2ac5d6b131b42b47ac5e419e19` |
| [`nrg_ti_oilm`](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_ti_oilm) | Monthly petroleum imports by destination `geo`, origin `partner` and `siec` product | **2008-01 to 2026-10** | `c517110aa35957707b66b714f24ffc138976099938bc2c425a8d731e030adf41` |

**Acquisition policy:** collect and process every available original observation from the research horizon beginning 1970 through the latest actually published month. There is no Eurostat data for these two historical series before their provider start years. **2019–2025 is a downstream analysis filter only**. The 2026 source vintage remains frozen; new releases require separately named originals and recertification.

## Entire original data inventory and S06 source quality

| Metric | Oil stocks | Oil imports |
| --- | ---: | ---: |
| Original source series | 65,394 | 207,171 |
| Genuine numeric original observations | 7,934,613 | 24,385,642 |
| Explicitly reported zero source values | 6,042,597 | 23,339,049 |
| Nonzero values, including original negatives | 1,892,016 | 1,046,593 |
| Lossless contiguous-month runs of original zeros | 127,683 | 704,945 |
| Explicit missing original cells | 2,920,791 | 22,435,004 |
| Original negative facts retained | 1,630 | 210 |
| Original provisional `p` numeric facts | 76,403 | 117,066 |

The full source contains **32,320,255 original published numeric observations**; the **29,381,646 literal numeric zeros** become **832,628 exact, reversible same-source-series zero runs**, not missing values, removed observations, imputed values or inferred zeros. The remaining **2,938,609 nonzero facts** stay individual records. Original `:` missing markers are absent from the numeric table; 94 source missing cells explicitly carry `@C`, still missing. All quantities use the source's **`THS_T` thousands of metric tonnes**; no implicit barrels/litres conversion.

## Actual files and reproducible ETL

| Artifact | Contents |
| --- | --- |
| [raw/eurostat_nrg_stk_oilm_2026-11-22.tsv.gz](raw/eurostat_nrg_stk_oilm_2026-11-22.tsv.gz) | Unchanged official compressed stock-series TSV |
| [raw/eurostat_nrg_ti_oilm_2026-11-22.tsv.gz](raw/eurostat_nrg_ti_oilm_2026-11-22.tsv.gz) | Unchanged official compressed import-series TSV |
| [processed/source_quality.json](processed/source_quality.json) | Complete source audit, original hashes, source counts, flags, missing/negative/provisional series and periods |
| `processed/{nrg_stk_oilm,nrg_ti_oilm}_nonzero_all.csv.gz` | Individual nonzero original numeric facts, including negative revisions |
| `processed/{nrg_stk_oilm,nrg_ti_oilm}_zero_runs_all.csv.gz` | Exact runs of identical original reported zero tokens with same status flag and series key |
| [profile_eurostat.py](profile_eurostat.py) | Exhaustive official source matrix audit; deterministic missing/numeric flags |
| [prepare_eurostat.py](prepare_eurostat.py) | Source hash/frequency and unit gates; retains every genuine observation and exact original decimal text, produces deterministic gzip |
| [load_eurostat_sqlserver.py](load_eurostat_sqlserver.py) | Transactional canonical SQL loader, conflict detection, source FK, exact original-key/value checks and idempotency |
| [test_eurostat.py](test_eurostat.py) | Synthetic original TSV fixtures, lossless expansion/replay and fail-closed regression |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Missing markers, negative values, provisional status, date coverage, unit and source-semantic restrictions |

Two full original-source normalizations were checked **byte-for-byte identical** in [GitHub Actions #45067911229](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45067911229). Synthetic source fixture tests passed in [#45068098116](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45068098116).

## SQL schema design and data integrity

- **Source ID:** `FUEL_MARKET__OIL_IMPORTS_STOCKS` (stable [source catalog](../../database/source_catalog.csv)). Each of the two original source gzip files has a distinct raw SHA-256 in `wds.source_snapshots`.
- **Physical planned tables:** `wds.oil_supply_nonzero`, `wds.oil_supply_zero_runs`, `wds.oil_supply_month_calendar`, [DDL 017](../../database/schema/017_eurostat_oil_supply.sql). Source-aware natural keys: dataset code + original Eurostat series-key + month (or first run month), with original SHA FK and source line number, product, geo, stock flow or import partner, original flags and decimal text.
- **Original-observation view:** `wds.v_oil_supply_all_observed`, [view 018](../../database/schema/018_eurostat_oil_supply_view.sql), expands each source zero run using **only actual calendar months in the original source**. It preserves nonzero facts and does not create rows for missing cells. The complete view can be large; use filtered original dimensions and periods in analysis.
- **Value controls:** preserve signed numeric quantities, source qualifiers, original unit, original month and original row references. Do not mix stocks with imports, combine stock types, or sum partner/product aggregates without documented nonoverlap.
- **Integrations:** MASE monthly Italian fuel prices for temporal descriptive alignment; as-of publication lag must be considered in forecasting. Original data joined to **448 MASE Italy import months** and **328 MASE Italy stock months** on original month keys; confirmed in the real-data [SQL Server CI #45068798448](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45068798448).

**SQL Server S07–S09 certified:** **2,938,609** genuine nonzero observations + **832,628** lossless original zero runs inserted into an **ephemeral SQL Server 2022**, reconstructing all **32,320,255** observed numeric source facts; the second complete load inserted **zero** rows, all source rows/values/flags were compared exactly, and a deliberately altered SQL source value was detected and the transaction rolled back. [Machine-readable SQL evidence](processed/sql_integration_evidence.json) · [S09 certification](CERTIFICATION.md). **No permanent/shared SQL Server instance has been deployed or claimed.**

## Reproduction

```bash
python -m unittest discover -s 01-data-collection/fuel-market/oil-imports-stocks -p 'test_*.py' -v
python 01-data-collection/fuel-market/oil-imports-stocks/prepare_eurostat.py
python 01-data-collection/fuel-market/oil-imports-stocks/load_eurostat_sqlserver.py
# Only with authorized WDS_DB_* SQL Server credentials and ODBC Driver 18 + pyodbc:
python 01-data-collection/fuel-market/oil-imports-stocks/load_eurostat_sqlserver.py --apply
python 01-data-collection/fuel-market/oil-imports-stocks/load_eurostat_sqlserver.py --check
```

The original TSVs are provided directly through Eurostat. This S09 certification applies specifically to the original-source 2026-11-22 vintage. A new vintage must be stored alongside these originals, compared by exact source key/month/flag, and revalidated; never overwrite already certified historical prices or quantities.

## Archived GitHub Actions workflows

[Workflows (`workflows/`)](workflows/) contains the original YAML automation definitions used during data engineering and validation. These workflows cover Eurostat oil stocks and imports: source probing, normalization, contract tests and full-history S09 SQL certification.

The definitions are retained alongside their authoritative dataset for traceability and reproducibility. They are **archived, not active GitHub Actions**: GitHub only discovers workflow definitions under the repository-root `.github/workflows/` directory. To replay one via Actions, review its original triggers, branch filters, permissions, dependencies and pinned run/artifact IDs, restore the necessary YAML files to that directory, and verify that the historical inputs and required services are still available. Local scripts and versioned evidence remain the primary replay and certification references.
