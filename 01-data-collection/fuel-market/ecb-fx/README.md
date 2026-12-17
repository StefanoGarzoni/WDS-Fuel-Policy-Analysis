# ECB — EUR/USD daily official historical reference rates

**Status: S09 · Analysis Ready** for the available historical record, **1999-01-04 through 2026-11-20**, comprising **7,141 actual ECB reference-rate dates**. See [complete S09 certification](CERTIFICATION.md), including successful [real-data SQL integration run #45055698229](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45055698229).

[Project](../../../README.md) → [Data collection](../../README.md) → [Fuel market](../README.md) → ECB EUR/USD.

## Scope and original source

| Property | Verified specification |
| --- | --- |
| Official source | [ECB euro foreign exchange reference rates, complete historical ZIP](https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip) |
| Original raw snapshot | [raw/ecb_eurofxref_hist_2026-11-22.zip](raw/ecb_eurofxref_hist_2026-11-22.zip), 2026-11-22 acquisition, immutable |
| Original ZIP SHA-256 | `e9eb14dc6b891d182675809374bcc34f2afb3418d1142a3e05fa0bd13637804e` |
| Date range | 1999-01-04 to 2026-11-20, 7,141 source quote dates |
| Minimum requested project date | **1970-01-01**, subject to availability; the EUR ECB reference series starts in 1999 |
| Grain | One ECB published rate for EUR→USD per business/reference date |
| Source unit | Published `USD`: US dollars for one euro |
| Derived unit | `eur_per_usd` = Decimal reciprocal of original USD per EUR |
| Scientific role | Convert USD/barrel Brent quotations to comparable EUR/barrel after date alignment |
| Core study filter | 2019–2025, **not** an acquisition/processing cutoff |

## Repository files

| Path | Function |
| --- | --- |
| [raw/ecb_eurofxref_hist_2026-11-22.zip](raw/ecb_eurofxref_hist_2026-11-22.zip) | Exact official original snapshot, not modified |
| [processed/ecb_usd_eur_daily_all.csv](processed/ecb_usd_eur_daily_all.csv) | Full available date range normalized as typed, source-hashed observations |
| [processed/validation_report.json](processed/validation_report.json) | Original SHA, audit coverage, source-day counts and unit conventions |
| [prepare_ecb.py](prepare_ecb.py) | Strict original ZIP/CSV parsing, unique date checks, Decimal conversion |
| [load_ecb_sqlserver.py](load_ecb_sqlserver.py) | Transactional SQL Server integration, idempotency and row-by-row checks |
| [test_ecb.py](test_ecb.py) | No-network synthetic parser and reproducibility tests |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Provider coverage and methodological restrictions |
| [CERTIFICATION.md](CERTIFICATION.md) | S01–S09 evidence and limits |

## SQL lineage and analytical integration

**Stable source ID:** `FUEL_MARKET__ECB_FX`, registered in the [central source catalog](../../database/source_catalog.csv).
**Canonical target:** `wds.exchange_rates` ([SQL 010](../../database/schema/010_exchange_rates.sql)), **primary key** (source ID, original quote date, base currency, quote currency), with original ZIP SHA stored as FK into `wds.source_snapshots`.
**Analytical view:** `wds.v_exchange_rates_monthly` ([SQL 011](../../database/schema/011_exchange_rates_monthly_view.sql)); 335 original-source months, with observed quote-day counts.
**Integration:** 668 MASE monthly pump-price observations have an ECB FX monthly match in real SQL Server CI.

Validation forbids automatic interpolation and refuses changed previously observed historical prices. The reference rate for a day may be published later on that day, so features in forecasting must obey as-of time boundaries; monthly averages require the month's observations to be available.

## Reproduction

```bash
python 01-data-collection/fuel-market/ecb-fx/prepare_ecb.py
python -m unittest discover -s 01-data-collection/fuel-market/ecb-fx -p 'test_*.py' -v
python 01-data-collection/fuel-market/ecb-fx/load_ecb_sqlserver.py
# On an authorized SQL Server 2022 instance with WDS_DB_* configuration:
python 01-data-collection/fuel-market/ecb-fx/load_ecb_sqlserver.py --apply
python 01-data-collection/fuel-market/ecb-fx/load_ecb_sqlserver.py --check
```

The certified SQL execution was in an **ephemeral container** and does not assert deployment of a persistent project DB. For later ECB publications acquire an additional immutable dated snapshot, investigate revisions and rerun S05–S09.

### Frozen-vintage replay correction

The known original ZIP SHA-256 binds default replay to its acquisition date 2026-11-22; the final published quote is 2026-11-20. Unknown ZIPs retain wall-clock acquisition freshness checks and explicit `today` overrides remain available. No original, derived or SQL fact changed; all value, duplicate, future-date and freshness guards are retained. The integrated B03A loader pins the same date and original SHA in its frozen adapter.

## Archived GitHub Actions workflows

[Workflows (`workflows/`)](workflows/) contains the original YAML automation definitions used during data engineering and validation. The workflow covers full-history ECB exchange-rate acquisition, quality checks and S09 SQL certification.

The definitions are retained alongside their authoritative dataset for traceability and reproducibility. They are **archived, not active GitHub Actions**: GitHub only discovers workflow definitions under the repository-root `.github/workflows/` directory. To replay one via Actions, review its original triggers, branch filters, permissions, dependencies and pinned run/artifact IDs, restore the necessary YAML files to that directory, and verify that the historical inputs and required services are still available. Local scripts and versioned evidence remain the primary replay and certification references.
