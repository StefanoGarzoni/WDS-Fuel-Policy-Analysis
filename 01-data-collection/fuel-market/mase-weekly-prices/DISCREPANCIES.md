# Discrepancy Register — MASE Weekly Prices

**Source:** [MASE weekly price export](https://sisen.mase.gov.it/dgsaie/api/v1/weekly-prices/report/export?format=JSON&lang=it).  
**Raw snapshot:** [1,104 original reports](raw/mase_weekly_prices_2026-11-21.json); [QA report](processed/validation_report.json); [reproducible monthly comparison](processed/monthly_reconciliation.json). All original values are retained unchanged. No unverified numeric correction is applied.

| ID | Original evidence | Effect / disposition | Status |
| --- | --- | --- | --- |
| W01 — 2006 duplicate | `2006-05-01` and `2006-05-02`, identical for every original price field | Keep both raw rows; export **one** reference week starting `2006-04-24`; record both dates in QA | **Resolved as duplicate**, no price change |
| W02 — nonstandard date | `DATA_RILEVAZIONE=2023-01-01` (Sunday), petrol **1644.09** EUR/1,000L, diesel **1707.84** | Treat label as week **ending** 2023-01-01, reference week begins `2022-12-26`; preserve original source label. Contemporaneous [ANSA description](https://www.ansa.it/sito/notizie/economia/2023/01/10/benzina-dati-ministero-aumento-in-linea-con-rialzo-accise_0011160a-3661-4e90-beb4-ced8f505e1ac.html) corroborates the ≈1.644 EUR/L January 1 petrol price. | **Documented mapping**, no price change |
| W03 — missing observations | Study-reference weeks beginning `2019-12-16` and `2019-12-23` absent from JSON | 363 of 365 expected weeks (726 instead of 730 fuel rows). Never forward-fill or invent prices; exclude affected months from exact weighted reconciliation | **Open source coverage gap** |
| W04 — historical gaps | 32 gaps longer than 7 days in the source's reference-week series | Dates and lengths itemized in `validation_report.json.nonweekly_gaps`; distinguish absence from a valid zero | **Documented; source not complete every historical week** |
| W05 — monthly mismatch | Weighted weekly versus published MASE monthly, Jan 2023 petrol: **1.82817 vs 1.83359**, diesel **1.87537 vs 1.88054** EUR/L | Values differ by ≈0.00542 and 0.00517 EUR/L; retain both originals; potential boundary/tax/period methodology needs independent confirmation | **Open methodological discrepancy** |
| W06 — monthly mismatch | Dec 2025 petrol: **1.69452 vs 1.69686**, diesel **1.65410 vs 1.65260** EUR/L | Values differ by ≈−0.00234 and +0.00150 EUR/L; do not modify source or infer a preferred record | **Open methodological discrepancy** |

## Monthly reconciliation convention

For each calendar month, take the weekly value for each calendar day of its Mon–Sun interval, sum and divide by the number of days. Compare to [MASE's published monthly series](../mase-monthly-prices/processed/fuel_prices_monthly_2019_2025.csv). A month is **not comparable** if any required weekly observation is absent.

The [official MASE monthly methodology](https://sisen.mase.gov.it/dgsaie/prezzi-mensili-carburanti) describes a day-weighted weekly aggregation. Our comparison matches within 0.00003 EUR/L for **162 of 166 comparable** month/fuel pairs; Jan 2023 and Dec 2025 remain exceptions. Calendar-year tax changes may affect boundary weeks; that possibility does not constitute an independently verified correction.

## Resolution protocol

For each further issue retain the original row, affected record key/date, observed and independently verified values, source URL, and decision. Never edit raw snapshots or substitute arithmetic hypotheses for primary evidence. Exclude affected joins/analyses until comparable data or an accepted documented exception exists.
