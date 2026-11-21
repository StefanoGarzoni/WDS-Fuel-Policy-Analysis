# MASE Monthly Fuel Prices — Data Quality Report

- Status: **study_window_validated_with_historical_warnings**
- Source SHA-256: `272950f39020a0a9894a7786c3300d7eaaf4316b77bfbc75a20b4e42c370ddc0`
- Source records: **3234**
- Monthly petrol/diesel records: **740**
- Study window: **2019–2025**, **168 / 168** expected rows
- Missing study-window months: **0**
- Study-window arithmetic anomalies: **0**
- Whole-source arithmetic anomalies: **4**

## Monthly coverage (petrol / diesel)

| Year | Petrol | Diesel |
| --- | ---: | ---: |
| 1996 | 12 | 12 |
| 1997 | 12 | 12 |
| 1998 | 12 | 12 |
| 1999 | 12 | 12 |
| 2000 | 12 | 12 |
| 2001 | 12 | 12 |
| 2002 | 12 | 12 |
| 2003 | 12 | 12 |
| 2004 | 12 | 12 |
| 2005 | 12 | 12 |
| 2006 | 12 | 12 |
| 2007 | 12 | 12 |
| 2008 | 12 | 12 |
| 2009 | 12 | 12 |
| 2010 | 12 | 12 |
| 2011 | 12 | 12 |
| 2012 | 12 | 12 |
| 2013 | 12 | 12 |
| 2014 | 12 | 12 |
| 2015 | 12 | 12 |
| 2016 | 12 | 12 |
| 2017 | 12 | 12 |
| 2018 | 12 | 12 |
| 2019 | 12 | 12 |
| 2020 | 12 | 12 |
| 2021 | 12 | 12 |
| 2022 | 12 | 12 |
| 2023 | 12 | 12 |
| 2024 | 12 | 12 |
| 2025 | 12 | 12 |
| 2026 | 10 | 10 |

## Source arithmetic discrepancies

Tolerance: 0.05 in original EUR/1,000 L units.

| Year | Period code | Product | Delta (EUR/1,000 L) |
| --- | ---: | --- | ---: |
| 2002 | 1 | Benzina | -0.14 |
| 2013 | 4 | O.C. fluido BTZ | -236.10 |
| 2013 | 5 | O.C. fluido BTZ | -125.63 |
| 2013 | 13 | O.C. fluido BTZ | -22.32 |

## Corrections and open issues

Verified corrections applied: **1**
Source discrepancies still unresolved: **3**
See DISCREPANCIES.md for verification and source URLs.

## Interpretation

The study window passes structural completeness and decomposition checks.
The entire historical source contains the discrepancies above; none were silently corrected.
For forecasting, retain only information published at or before each forecast origin.
