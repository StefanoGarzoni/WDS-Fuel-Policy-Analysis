# Source discrepancy and research-limitation ledger — EU Weekly Oil Bulletin

**Source quality audit complete, S09 for original weekly *price* sheets only.** Verified directly against the [complete European Commission XLSX original](raw/ec_weekly_oil_bulletin_history_2026-11-22.xlsx) dated 2026-11-22; [source QA](processed/validation_report.json) and [real SQL Server CI #45064897959](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45064897959).

**Immutable source SHA-256:** `d03df345caa9b7ddad9a70b4fccf81b658dd7122fa55f61b49f6637e968f70d5`.

| Issue | Grounded finding | Treatment / decision | State |
| --- | --- | --- | --- |
| EU-HISTORY-01 | Project requested floor 1970-01-01; Commission weekly price history begins 2005-01-03 and latest observed Monday 2026-11-16 (2026-11-22 vintage) | Keep **all genuine 2005–2026 data**; no invented pre-2005 years or post-16-Nov observations | Provider-limited scope verified |
| EU-CALENDAR-01 | **1,093** original source Monday dates; **49** historically missing weekly reference dates between first and last original dates | Preserve missing weeks; detailed original gap intervals are in QA JSON. Do not interpolate | Documented original gaps |
| EU-BLANK-01 | **104,769** source price cells are blank in the 30-geography/6-product/2-tax matrices | Preserve as missing; do not equate blank with zero or create SQL fact for unobserved combination. Missingness depends on country/product/year availability | Documented omission |
| EU-ZERO-01 | **Four** original price cells contain numeric 0.0 | Retain exact source fact with `observed_zero` flag; exclude from positive price analytical view; not an automatic real zero-price assumption | Observed, flagged |
| EU-TAX-01 | **43** original same-week/source-geo/product gross-price observations are below corresponding prices without tax | Retain both source facts; preserve every pair in `unexpected_negative_tax_spreads_all` in QA, flag **86** rows `suspect_tax_inversion`, exclude from derived analytical price/tax difference rather than arbitrarily repair | Open source anomaly, excluded from derived view |
| EU-UNITS-01 | Four products are EUR/1,000 litres; two heavy fuel oil grades are EUR/tonne | Keep exact original units in base SQL. Only volume-quoted **euro95/diesel** are divided by 1,000 in `wds.v_eu_oil_bulletin_road_fuels`; never mix tonne and litre units | Verified transformation |
| EU-FX-01 | Two price sheets also include **30,754** source currency exchange-rate reference cells for non-euro countries | Preserve source price sheet, rate value/string, geography and raw header with FK; do not reinterpret unknown exchange-direction/quoting conventions or overwrite ECB FX observations | Retained as separate source-backed facts |
| EU-GEO-01 | **30** source geographical/aggregate codes include `EU`, `EUR`, national codes and historical `UK` | Preserve original source codes, do not pretend that EU aggregates are countries nor UK current EU member | Verified geographic distinction |
| EU-PUBLICATION-01 | Original weekly source labels Monday price date, but Commission national inputs are submitted Wednesdays and bulletin is delivered Thursdays | Do not assume a Monday price fact was known on Monday morning. For historical modeling apply publication-time/as-of evidence or conservative lag | Analytical restriction |
| EU-OTHER-01 | Original seven-sheet workbook includes five supplemental tabs (Consumption, VAT, Excise duties, Excise duty components, Other Indirect Taxes) in addition to two certified price sheets | Retain the full official raw workbook. **The supplemental datasets are not yet S09**; scope them separately in fiscal/demand categories and certify original units/validity independently | Explicit boundary |
| EU-SQL-01 | **288,711** original prices + **30,754** ancillary FX references inserted, exact source SHA and SQL values checked, **2,122** IT MASE weekly fact matches | Transactional SQL validation in ephemeral SQL Server 2022, second import 0 new prices/FX, deliberate quote corruption detected and rolled back | Fully verified ([CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45064897959)) |

## Review protocol for revised snapshots

The historical EU price XLSX may change old observations with new releases. Never overwrite the frozen original. For any new vintage, store its acquisition date and exact SHA; re-run full source S04–S06 profiling, diff every source key/value and explicit anomaly list, obtain evidence before changing any previously certified fact, reapply transactional SQL with source-awareness, redo MASE comparison and complete new S09 report.

**All original data are preserved in `raw/`. No corrections, imputation, deduplication by guessing or silent deletion of suspicious prices are performed.** Complete anomalies, including all 43 inverted gross/net source pairs, are available in the [machine-readable source report](processed/validation_report.json).
