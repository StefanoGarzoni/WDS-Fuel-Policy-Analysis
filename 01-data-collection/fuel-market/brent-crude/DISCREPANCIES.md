# Discrepancy and Research-Limitation Register — EIA Brent Daily

**Status:** S09 source-quality verification completed for the entire original 2026-11-22 EIA RBRTE.xls source vintage. [Green full-source SQL validation](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45061330178).

The original price facts are retained verbatim as numbers from the Excel workbook and original bytes are unchanged. Source SHA-256: `099cc50c88f3f28452b597744ca4c79147211cf15f9bbe3d7e232107d4e94672`.

| ID | Original evidence / scientific issue | Correct disposition | Status |
| --- | --- | --- | --- |
| BRENT-HISTORY-01 | Common requested lower date is **1970-01-01**, EIA historical RBRTE spot series begins **1987-05-20** | Record provider-limited coverage; **no fabricated 1970–1987 prices** | Verified source boundary |
| BRENT-UPDATE-01 | The workbook captured 2026-11-22 has **2026-11-17** as its latest reported original day | Freeze this source vintage, record five-day reporting lag at acquisition, obtain a new immutable version for later releases | Documented vintage |
| BRENT-FORMAT-01 | Original source is EIA legacy Excel `.xls`, with `Contents`, `Data 1`, `Sourcekey=RBRTE`, Excel dates and prices in USD/barrel | Strict original BIFF8 parsing with `xlrd`, validate sheet headers and units; retain raw unchanged, no guessed delimiters | Verified |
| BRENT-RAW-01 | **9,132 data rows** in original `Data 1`; no empty, nonnumeric or duplicated source observation in the certified snapshot | Exactly **9,132** source-hashed CSV and SQL facts. No original price corrections applied | QA passed |
| BRENT-CALENDAR-01 | Nontrading/nonreported days do not appear in EIA workbook | No forward-fill, interpolation or invented dates; monthly mean uses original observed days only | Verified methodological handling |
| BRENT-ECB-01 | **2,490 of 9,132 Brent price dates** have **no exact same-day ECB EUR/USD fixing**, including periods before the euro and date-calendar differences | LEFT JOIN retains all Brent USD prices; converted `brent_eur_per_barrel` is NULL if no original ECB fixing. **6,642** exact-day joins validated | Verified intentional NULLs |
| BRENT-RELEASE-01 | Original date indicates price observation, **not** verified public availability timestamp | Strict forecasting/backtesting needs a documented conservative release lag or independent publication calendar to avoid lookahead | Open analytical restriction |
| BRENT-MONTHLY-01 | `wds.v_brent_monthly` averages daily quoted days, not all calendar days; **475** source months matched the 1987–2026 original history | State observed-day weighting, do not assume identical estimation to retail MASE averages | Documented methodology |
| BRENT-FRED-01 | FRED CSV distribution endpoint was inaccessible from the GitHub runner (connection timeouts) | Used and validated the **primary original EIA daily XLS** instead; no data reconstructed from third-party mirrors | Acquisition resolved |

**SQL checks:** all 9,132 original-price values and exact source provenance compared row-by-row against SQL Server 2022, original snapshot foreign keys verified, 740 actual MASE monthly fact joins, 6,642 ECB same-day matches, second import **0** inserts and **9,132** unchanged; modified SQL quote detected and rolled back. [Machine-readable proof](processed/sql_integration_evidence.json).

## Correction and provenance rules for future updates

1. Download a new official EIA dated source vintage; preserve original bytes, acquisition time and checksum, without overwriting the prior XLS.
2. Re-audit all original rows, date ranges, duplicates, missing values, units, and revisions against the previous version. If historical prices differ, record the exact original period/value and primary evidence before approving any replacement.
3. Recreate the complete normalized dataset from the new original and repeat real SQL loading, idempotency, source-snapshot FK checks, ECB and MASE comparisons, and rollback testing.
4. Update the certification and all README/status/ER files **only after** the new version passes S05–S09. An updated workbook never silently replaces previously certified SQL facts.

No arbitrary repair, date filling or overwriting of the original source is justified by this certified snapshot.
