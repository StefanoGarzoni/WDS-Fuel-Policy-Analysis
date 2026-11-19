# MASE — Italian Monthly Retail Fuel Prices

**Official source:** [MASE monthly fuel prices](https://sisen.mase.gov.it/dgsaie/prezzi-mensili-carburanti) · [MASE Open Data](https://sisen.mase.gov.it/dgsaie/open-data)

**Repository state:** Original source-shaped JSON moved into this dataset's `raw/` folder. It has **not yet been certified** as a clean analysis table.

## Source files and scripts
- [raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json](raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json): 1996–2026 national product data (2026 partial), preserved byte-for-byte from prior `docs/`.
- [load_to_sqlserver.py](load_to_sqlserver.py): safe-by-default preview and optional idempotent SQL Server load into an existing `FuelPrices` table.
- Data subset verified from repository JSON: **12 monthly petrol and 12 monthly diesel records per year 2019–2025** (168 records for those two products/years).

## Data schema and native units
`ANNO`, `CODICE_MESE`, `NOME_MESE`, `CODICE_PRODOTTO`, `NOME_PRODOTTO`, `PREZZO`, `IVA`, `ACCISA`, `NETTO`.

**IMPORTANT:** Per the MASE official Open Data documentation, quoted fuel prices are multiplied by **1,000** for decimal precision. Convert to **EUR/litre** by dividing by 1,000 *after confirming the exact dataset*. Petrol and automotive diesel prices refer to **self-service**. The legacy SQL loader intentionally retains source-unit numeric values for compatibility with the pre-existing schema.

**Month code is not always a month:** 1–12 = calendar months, 13 = annual summary, 14–17 = quarterly summaries. Never treat aggregates as additional monthly observations or force them into a 12-month time-series.

Monthly source prices are day-weighted averages of preceding weekly source intervals, not simple arithmetic means of four weeks. Read the source documentation when building weekly/monthly joins.

## Analysis & QA
Primary target: national petrol and diesel retail price and tax/net components. Validate `PREZZO ≈ IVA + ACCISA + NETTO`, duplicate `(ANNO,CODICE_MESE,CODICE_PRODOTTO)`, yearly/monthly continuity, revisions and exceptional historical rows. Compare legal excise changes against reported component values rather than adding taxes twice. No physical raw file is modified by the loader.

## Loading (optional)
```bash
python 01-data-collection/fuel-market/mase-monthly-prices/load_to_sqlserver.py
# To write to your EXISTING SQL Server FuelPrices table:
# set WDS_DB_SERVER, WDS_DB_NAME, WDS_DB_USER, WDS_DB_PASSWORD
python 01-data-collection/fuel-market/mase-monthly-prices/load_to_sqlserver.py --apply
```
Install `pyodbc` only for `--apply`. The script does not create or drop the existing `FuelPrices` table. Keep credentials out of Git.

**Still needed:** licensing confirmation, complete provenance, automatic acquisition, source update/revision handling, validated EUR/litre normalized exports.
