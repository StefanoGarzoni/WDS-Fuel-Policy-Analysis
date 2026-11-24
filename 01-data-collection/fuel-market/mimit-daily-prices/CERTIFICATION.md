# MIMIT Current Daily Prices & Active Stations — S09 Certification

**Status: S09 · Analysis Ready for the specific, immutable 2026-11-22 daily source snapshot, NOT for the complete historical 2015–2026 time series.**

**Independent complete-source and real SQL Server 2022 validation:** [successful GitHub Actions #45141029110](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45141029110).  
**Source QA:** [processed/validation_report.json](processed/validation_report.json) · **Real SQL evidence:** [processed/sql_integration_evidence.json](processed/sql_integration_evidence.json) · **Discrepancy ledger:** [DISCREPANCIES.md](DISCREPANCIES.md).

## Original provenance, exact scope, verified bytes

| Original CSV uploaded to the correct working branch by repository owner | Original extraction date in the source | Bytes | Original SHA-256 |
| --- | --- | ---: | --- |
| [`raw/prezzo_alle_8.csv`](raw/prezzo_alle_8.csv) | **2026-11-22** | 3,942,061 | `45bf4e59513f52e2cd2faf6e2c2f1cce9ecba7522ab6dd667a2eb4fc4f87664c` |
| [`raw/anagrafica_impianti_attivi.csv`](raw/anagrafica_impianti_attivi.csv) | **2026-11-22** | 3,579,522 | `88aa720926d15ba0734ea67f5efb198c17ab2b3a250da3393b7f9ee90048514e` |

The originals were **manually downloaded from the ministerial published links and uploaded by the repository owner**, after independently automated acquisition from `www.mimit.gov.it` and related ministry domains failed with connection timeouts ([direct 5-attempt failure #45135484757](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45135484757), [fallback probe #45135849590](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45135849590)). **MIMIT HTTPS did not respond to CI, so an independent re-download with checksum comparison could not be completed**. The files' header, structure and extraction dates match the published official data specification, but the complete provenance claim is accurately limited to the owner's stated original-source upload. Do not misrepresent the SHA check of uploaded bytes as independent ministerial authentication.

Official primary source: [MIMIT Open Data — Carburanti, Prezzi praticati e anagrafica degli impianti](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti). Official direct source endpoints: [prices](https://www.mimit.gov.it/images/exportCSV/prezzo_alle_8.csv) and [registry](https://www.mimit.gov.it/images/exportCSV/anagrafica_impianti_attivi.csv). Published format on 2026-11-22: pipe-separated UTF-8 text; the first line `Estrazione del 2026-11-22` is the **08:00 source reference date**, which must not be confused with `dtComu` (individual price manager-communication timestamp) or the later file-download date.

## Complete actual-source observations

| Source-backed fact | Verified count |
| --- | ---: |
| All original price rows | **92,833 / 92,833**, 5 original fields |
| All original registry rows | **23,977 / 23,977**, 10 intended original fields |
| Originally malformed registry rows from unescaped vendor `|` separators | **115 / 115**, all recovered exactly under a reviewed, versioned field-join rule |
| Incomplete/uncertifiable registry rows after exact reconstruction | **0** |
| Source daily price fuel names preserved | **59 distinct original fuel labels** |
| Original distinct stations with reported prices | **21,679** |
| Original distinct active stations in paired registry | **23,977** |
| Price rows with no same-day original registry station ID | **0** |
| Registry original missing/invalid coordinates | **4** (kept in original text, derived numeric coordinates are NULL) |
| Derived SQL geographic coordinates rounded to at most 15 decimal places | **126** (original unrounded strings retained in separate original-coordinate fields) |
| Real SQL Server source price rows verified one-for-one | **92,833** |
| Real SQL Server source registry rows verified one-for-one | **23,977** |
| Same-day SQL price-to-registry joined rows | **92,833**, **0 unmatched** |
| Repeated real-source SQL import | **0 new price rows and 0 new registry rows** |
| Deliberate price mutation / transaction rollback | **Detected / verified** |

All source fuel labels, including premium products, HVO, gas and brand-specific names, were kept **exactly as published**. Only standard unambiguous names are additionally mapped to canonical fuel/price units; unknown commercial product strings are **not guessed**. The SQL `wds.station_fuel_prices` base table retains every price label even when the derived `fuel_type` or `price_unit` remains NULL.

## S01–S09 evidence

| Stage | Actual completed proof |
| --- | --- |
| **S01–S02** | Primary ministry source and price+registry joined original grain identified; exact current snapshot distinguished from the independently managed 2015–2026 quarterly historical archives |
| **S03** | Two original 2026-11-22 CSVs manually supplied and preserved byte-for-byte in `raw/`; SHA-256 and source-extraction dates recorded and pinned |
| **S04** | All original price and registry records profiled; delimiter/schema, 59 original source fuel labels, price communication timestamp range, missing coordinates and exact-day matching established. [Original-upload forensic CI #45139961044](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45139961044) |
| **S05** | 115 unescaped pipe source records classified and reconstructed by a strict, lossless versioned rule that rejoins only documented vendor fragments. Exact concatenation reproduces the source delimiters; 4 invalid/missing geo coordinates flagged, no synthetic replacement; [discrepancies](DISCREPANCIES.md) |
| **S06** | [normalize_daily.py](normalize_daily.py) produces complete original-data [price CSV](processed/mimit_daily_prices_2026-11-22.csv.gz), [registry CSV](processed/mimit_daily_registry_2026-11-22.csv.gz) and [QA JSON](processed/validation_report.json). Source-to-processed replay is independently repeated byte-for-byte in [CI #45140516574](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45140516574) and S09 SQL CI |
| **S07** | [load_daily_sqlserver.py](load_daily_sqlserver.py) transactionally creates canonical, original-SHA-FK `wds.station_fuel_prices`, `wds.stations` and `wds.station_registry_snapshots` with existing [DDL 007](../../database/schema/007_station_fuel_prices.sql) and [DDL 008](../../database/schema/008_station_registry_snapshots.sql) |
| **S08** | [Current same-date view 019](../../database/schema/019_mimit_current_daily_join_view.sql) tested on **92,833 real original SQL prices with full same-day station attributes**, 0 unmatched, 0 duplicate reinserts, deliberate SQL quote corruption rejected and rolled back |
| **S09** | Real SQL Server 2022 original-source [CI #45141029110 success](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45141029110), all original rows compared, source SHA FKs verified; source QA, discrepancy tracking, data files, lineage, ER and documentation published |

## Certified boundary and warnings

1. **Single published 08:00 date only:** `2026-11-22`. This is a current daily-source vintage, not proof that the **full historic daily series** has been acquired or normalized. The separate MIMIT original quarterly archives 2015–2026 Q3 are stored in GitHub Releases; both [historical prices](../mimit-station-prices/CERTIFICATION.md) and [historical registry](../mimit-station-registry/CERTIFICATION.md) were subsequently certified **S09** independently. October–November 2026 dates that are not covered by these historical quarters are **not reconstructed** from the live 22 Nov snapshot.
2. **Publication/availability:** the source extraction date labels the effective 08:00 reference day, individual price `dtComu` can be years earlier; the source download/upload date is distinct. Do not train as-of models using a source record before its authentic public availability.
3. **Unescaped delimiters are original MIMIT source defects**: 115 lines were split into more than 10 columns. Field restoration was performed in normalized output only using exact `gestori.prezzibenzina.it` fragments and positional validations; `raw/` remains untouched. The [full QA report](processed/validation_report.json) records every affected original row.
4. **Coordinate fidelity:** all original coordinate text is preserved; when its precision exceeds SQL's `DECIMAL(19,15)`, only the derived numeric geography is rounded (126 source rows), never the source text. Four null/invalid geo pairs are retained as NULL coordinates with anomaly flags.
5. **Source limitations:** manual first-party-source upload is stated explicitly, not represented as separately authenticated through inaccessible MIMIT HTTPS from GitHub. This certification is source-file-specific, and a later daily snapshot must be independently dated, archived and re-certified.
6. **Real SQL Server in ephemeral GitHub Actions** was actually executed and audited; **no production or persistent WDS database was populated or claimed**.

## Reproduction

From repository root, no external downloads needed:
```bash
python -m unittest discover -s 01-data-collection/fuel-market/mimit-daily-prices -p 'test_*.py' -v
python 01-data-collection/fuel-market/mimit-daily-prices/normalize_daily.py
python 01-data-collection/fuel-market/mimit-daily-prices/load_daily_sqlserver.py
# Requires ODBC Driver 18, pyodbc and explicit authorized WDS_DB_* SQL credentials:
python 01-data-collection/fuel-market/mimit-daily-prices/load_daily_sqlserver.py --apply
python 01-data-collection/fuel-market/mimit-daily-prices/load_daily_sqlserver.py --check
```

**Primary SQL proof:** [CI run #45141029110](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45141029110). The workflow includes source hash gates, synthetic recovery tests, exact replay, real SQL insert+readback, idempotent second import, original-date price/registry join and corruption rollback.
