# OPEC and global crude-oil production — primary EIA International Statistics

**S09 · Analysis Ready — EIA-estimated production of crude oil *including lease condensate*, with EIA-defined OPEC aggregate.** This does **not** certify OPEC's own crude-only statistics, announced quotas, or country production targets. [Full S01–S09 certification](CERTIFICATION.md) · [green real SQL Server CI #45144469223](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45144469223).

[Project](../../../README.md) → [Data Collection](../../README.md) → [Fuel Market](../README.md) → **opec-production**.

## Verified primary official source

**Publisher:** [U.S. Energy Information Administration (EIA)](https://www.eia.gov/), **not OPEC**. First-party original bulk snapshot: [EIA International Energy Statistics `INTL.zip`](https://www.eia.gov/opendata/bulk/INTL.zip), frozen at `raw/eia_intl_2026-11-23.zip`, original SHA-256:

`2a79be689b8d93787745b129630b1a5a97365ecb4528381d02da490264628857`

The complete original ZIP is preserved unchanged. The **logical source extraction** selects all official `INTL.57-1-*-TBPD.M` and `INTL.57-1-*-TBPD.A` original series, without filtering country, geography/aggregate, original period or observed/missing value. EIA names the statistical product **"Crude oil including lease condensate production"** with source unit **thousand barrels per day (TBPD)**. OPEC has its own source-defined geography `OPEC`, not inferred from a static list of member countries; the complete EIA `WORL` reference aggregate is included.

The original source has **monthly observations dated January 1973–July 2026** and **annual observations 1973–2025**, depending on each geography's actual coverage. The 1970 project floor is *provider-limited*: do not invent 1970–1972 or months beyond July 2026. All original available years are acquired rather than only 2019–2025.

## Complete original source census

| Metric | Verified original-source value |
| --- | ---: |
| Distinct original EIA geo/aggregate codes | **261** |
| Original monthly series / annual series | **261 / 261** |
| Total original source cells | **117,527** |
| Source numeric observations | **109,066** |
| Original numeric zeros (not missing) | **35,718** |
| Original missing `--` markers | **8,461** |
| Original values less than zero | **0** |
| Real SQL rows compared source-exact | **117,527** |
| EIA-defined OPEC–World comparable monthly / annual periods | **643 / 53** |
| Inserted on second full source SQL load | **0** |

The **8,461 original `--` markers are retained as source facts with NULL numeric quantity**, never imputed. Actual numeric zeros remain zero. Original source numeric strings retain all published decimals; the analytical `DECIMAL(38,18)` field is separately labeled derived, and any conversion precision loss is checked in [source QA](processed/source_quality.json). Original `geography` expressions and short geo codes are distinct (some groups list multiple country codes), avoiding incorrect geographical attribution.

## Files, processing and full lineage

| File | Purpose |
| --- | --- |
| [raw/eia_intl_2026-11-23.zip](raw/eia_intl_2026-11-23.zip) | Complete immutable 2026-11-23 official EIA International bulk ZIP, original SHA pinned |
| [processed/eia_crude_production_series_all.csv.gz](processed/eia_crude_production_series_all.csv.gz) | All 522 original series metadata, including original geography expressions, units, first/last source observation and latest source update |
| [processed/eia_crude_production_observations_all.csv.gz](processed/eia_crude_production_observations_all.csv.gz) | All 117,527 original numeric/zero/missing source cells with original literal, period, frequency, source JSON line/cell index and original SHA |
| [processed/source_quality.json](processed/source_quality.json) | Original-source series/year/geo census, missing markers, true zeros, periods and provenance |
| [processed/sql_integration_evidence.json](processed/sql_integration_evidence.json) | Exact real SQL row/source SHA checks, original OPEC/World joins, double import and corruption/rollback |
| [prepare_eia_production.py](prepare_eia_production.py) | Source-validated, deterministic, complete 1973–2026 extraction and exact original token preservation |
| [load_eia_production_sqlserver.py](load_eia_production_sqlserver.py) | Transactional SQL import/readback, original-source SHA FK, idempotency and fail-closed source-key mutation detection |
| [test_eia_production.py](test_eia_production.py) | Source fixture regression: missing vs zero, geographic expressions, source SHA mismatch and byte-identical replay |
| [DISCREPANCIES.md](DISCREPANCIES.md) / [CERTIFICATION.md](CERTIFICATION.md) | Research restrictions, original-source anomalies and complete S01–S09 evidence |

The original ZIP was downloaded directly from the EIA domain; [full original S06 CI #45143958056](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45143958056) independently replayed the derived files twice **byte-for-byte identically**.

## SQL model and real-data S09

- Stable original-source ID `FUEL_MARKET__OPEC_PRODUCTION` in [source catalog](../../database/source_catalog.csv) identifies the *research variable* (OPEC-related production), **not the original publisher**. The actual publisher, official EIA URL and original ZIP SHA are recorded explicitly.
- [Schema 020](../../database/schema/020_eia_opec_crude_production.sql) defines `wds.oil_production_series` (source/series metadata) and `wds.oil_production` (source/series/date facts), with composite original ZIP SHA FK and exact `--` marker/NULL constraints.
- [View 021](../../database/schema/021_eia_opec_crude_production_view.sql) defines `wds.v_eia_opec_world_production`, joining the provider-defined `OPEC` aggregate to the observed `WORL` aggregate at exactly the *same date and frequency*, returning an optional production share. **Do not mix annual/monthly records or reconstruct OPEC membership.**
- [Real SQL CI #45144469223](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45144469223) executed all 117,527 original cells/522 series in disposable SQL Server 2022, compared each stored source field against the deterministic files, found 696 original OPEC–World same-period matches, verified second import inserted **0** new facts and rejected/rolled back deliberate source value corruption.

**No permanent shared SQL Server was deployed.** The successful isolated SQL run is the exact reproducible S09 integration proof.

## Research boundary: production is not a quota

EIA's **crude *including lease condensate*** values are suitable for quantitative world/producer production controls and descriptive comparisons with Brent, while OPEC's own crude-only (frequently secondary-source) production and *announced group/individual production targets* are separate series. The OPEC portal's complete tabular downloads require authenticated access; therefore **no OPEC-origin official crude-only production table or announced quota series is falsely claimed here**. OPEC announcements, membership changes and quota changes must be acquired, dated and verified separately if those variables are later needed for causal political analysis.

Source-period dates are measurement/reference dates, **not authenticated public release timestamps**; account for source publication lag in forecasting. See [methodological discrepancy register](DISCREPANCIES.md).

## Reproduction

```bash
python -m unittest discover -s 01-data-collection/fuel-market/opec-production -p 'test_*.py' -v
python 01-data-collection/fuel-market/opec-production/prepare_eia_production.py
python 01-data-collection/fuel-market/opec-production/load_eia_production_sqlserver.py
# Authorized dedicated SQL Server with ODBC Driver 18, pyodbc, WDS_DB_* settings:
python 01-data-collection/fuel-market/opec-production/load_eia_production_sqlserver.py --apply
python 01-data-collection/fuel-market/opec-production/load_eia_production_sqlserver.py --check
```

Freeze each revised EIA bulk version under a new original vintage and SHA; compare historical source keys/values exactly and recertify before appending/updating certified source facts. No original file is ever rewritten.

## Archived GitHub Actions workflows

[Workflows (`workflows/`)](workflows/) contains the original YAML automation definitions used during data engineering and validation. These workflows implement EIA/OPEC production normalization (S06) and final SQL certification and publication (S09).

The definitions are retained alongside their authoritative dataset for traceability and reproducibility. They are **archived, not active GitHub Actions**: GitHub only discovers workflow definitions under the repository-root `.github/workflows/` directory. To replay one via Actions, review its original triggers, branch filters, permissions, dependencies and pinned run/artifact IDs, restore the necessary YAML files to that directory, and verify that the historical inputs and required services are still available. Local scripts and versioned evidence remain the primary replay and certification references.
