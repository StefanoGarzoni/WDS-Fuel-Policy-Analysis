# A04.3 - Method

- **Question:** does Italian fuel consumption react differently to the market (net-of-tax) part of the price than to the excise part?
- **Data:** MASE monthly self-service price components (net price, excise, VAT; retail = net + excise + VAT, VAT = 22% of net + excise, checked) and MASE consumption, via `demand_it_monthly.parquet`; petrol and diesel separately; 2019-01..2025-12.
- **Regressors:** Delta of the VAT-inclusive net price (market) and of the VAT-inclusive excise, each divided by last month's retail price. The two sum to the % change of the retail price, so one unit of each costs the consumer the same and the coefficients are directly comparable. VAT is not a separate regressor: it is a fixed proportion of the other two.
- **Model T1:** `dlog(consumption) ~ lagged dlog(consumption) + market and excise components at lags 0-2 + month effects`, OLS with HAC(3) errors. Reported: cumulative sum of lags 0-2 for each component, and the Wald test of their difference. **T2** adds the excise change of next month (announcement/anticipation check).
- **Robustness:** HAC(6); excluding Mar-Dec 2020 and the following two months; COVID dummy; excluding the energy-shock window 2022-02..2023-03, which holds all large excise changes.
- **QA / limits:** the excise changes in only 6 months (Mar-Apr 2022 cut, Dec 2022-Jan 2023 reversal, May-Jun 2025 small realignment), coinciding with the energy price shock. Excise is therefore weakly identified and not treated as exogenous. Associative [A], no causal reading.
- **Phase 2:** ST007, ST050 are benchmarks with different data and identification. [Synthesis](../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** `outputs/tax_market_sample.parquet`, `outputs/coefficients.csv`; figures: coefficients across specifications, component changes.
- **2026 extension:** see `extensions/2026/METHODOLOGY.md`.
