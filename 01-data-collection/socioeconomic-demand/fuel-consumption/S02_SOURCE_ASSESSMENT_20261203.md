# S01–S02 source assessment — 2026-12-03

**Status:** source discovery and acquisition runner staged; original bytes not acquired yet. No S03, SQL deployment or certification claim.

## Acquisition inventory

| Family | Official entry point | Observed availability / role |
| --- | --- | --- |
| Definitive and preliminary domestic deliveries | [SISEN consumption](https://sisen.mase.gov.it/dgsaie/consumi-petroliferi) | Annual definitive workbooks 2002–2025; preliminary 2026 January–September visible at discovery; actual newest release to be discovered on acquisition. |
| National and provincial bulletins | [SISEN bulletin](https://sisen.mase.gov.it/dgsaie/bollettino-petrolifero) | Year selector 2003–2026; provider reports underlying collection since 1996. Old HTM tables (e.g. 2003 Tav. 56–60, 68–91) and newer Excel tables (9–11). Select by actual title, not a constant table number; probe 1996–2002 explicitly. Include national deliveries, provincial petrol/diesel, LPG and other products. |
| Historical balance | [BEN](https://sisen.mase.gov.it/dgsaie/bilancio-energetico-nazionale) | Eurostat methodology workbook 1990–2020 and classical reports. Complementary review only: energy balances are not automatically equivalent to domestic motor fuel deliveries. |
| Methodology and rights | [Questionnaire](https://sisen.mase.gov.it/dgsaie/questionario-petrolifero), [open data](https://sisen.mase.gov.it/dgsaie/open-data), [legal](https://sisen.mase.gov.it/dgsaie/note-legali) | Capture rendered indexes; provider states IODL 2.0 for open data and requires attribution. Review terms for each original family before publication. |
| Earlier source candidates | [ISTAT historical series](https://seriestoriche.istat.it/), [UNMIG historical archive](https://unmig.mase.gov.it/archivio-storico-dei-buig-e-delle-carte-dei-titoli-minerari/), [UNEM historical statistics](https://www.unem.it/wp-content/uploads/2016/01/STATISTICHE.pdf) | Annual energy and historic product series possible; not proven equivalent to SISEN monthly deliveries. Review targeted gaps after original inventory; do not impute or mix distinct measures. |

## Acquisition handoff

The portal returns a JavaScript shell to non-rendering clients. The reviewer environment cannot fetch public source binaries. Run [collect_mase_consumption.py](collect_mase_consumption.py) with Python 3.11, Playwright Chromium, openpyxl and xlrd (see [requirements](requirements-acquisition.txt)). First install Chromium with `python -m playwright install chromium`, then `python collect_mase_consumption.py --self-test` and `python collect_mase_consumption.py --out <new-directory>`.

One evidence ZIP contains official response/rendered indexes, selected occurrences, exact original payloads in content-addressed paths, SHA-256, HTTP/browser provenance, preview profiles and partial failure details. Identical source bytes stored once; repeated source occurrences retained. No SQL or main modification. The runner is staged and has not been executed against live portal; owner self-test and evidence required. Successful acquisition is not proof of completeness: inspect all index rows (including hidden/alternate versions), missing years/months, actual file formats, worksheet layouts and revisions before S03.

## Data contract for S04 review

Retain original measures, units, source file/sheet/cell, reporting vintage, native frequency, actual province/region/country codes, channel/network breakdown, cumulative versus monthly amounts, and provisional versus final status. Do not sum monthly and cumulative values, national and province totals, or duplicated revisions. Reuse shared source registry and snapshots. Candidate `wds.fuel_demand` remains logical until real layout profiling; cross-check existing UNRAE national consumption observations, MASE price series and future traffic controls. No numbered migration reserved on the parallel integration baseline.

## Scope of this branch

Separate acquisition branch based on 103902c. B01–B06 for the existing 31 certified scopes continue independently. Merge only reviewed changes after reconciliation against current main; preserve frozen B01/B02 inventories. Category closure still requires P01–P07 and integrated release gates.
