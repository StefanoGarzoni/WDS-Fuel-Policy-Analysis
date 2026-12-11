# A04.1 methodology

- Data: MASE definitive monthly consumption (tonnes, petrol_auto_total / diesel_motors), MASE self-service retail price (EUR/l), MIMIT price (ratio of eligible sums) as comparison. 84 months x 2 fuels, no missing values.
- YoY = Q_t / Q_{t-12} - 1 (relative %, denominator > 0). Annual totals only from 12 complete months. Index = 100 x Q_t / mean monthly Q in 2019.
- Seasonality: ratio of Q_t to a 2x12 centred moving average, averaged by calendar month over the years where the MA exists (2019-07..2025-06 -> 6 or 7 years per month), normalised to mean 1. Calendar/working-day effects are not separated.
- Lag convention: price at t-k vs consumption at t, k = 0..3. Specifications: (a) log MoM change of consumption minus its calendar-month mean vs log MoM price change (main), (b) same with MIMIT price, (c) YoY log differences (overlapping, strongly autocorrelated), (d) levels (shown only as a warning: trend-driven, NOT detrended). Each with and without Mar-Dec 2020. Pearson and Spearman; the 95% interval is a naive Fisher interval that ignores autocorrelation.
- Tags: all results [D] descriptive / [A] associative. No causal reading.
- 2026 extension (`extensions/2026/`): Jan-Oct of every year (10 months, same months), no annualisation. 2026 consumption is the preliminary workbook series (kept separate from the definitive series); price column = consumption-weighted MASE retail price over the same 10 months.
