# A04.2 methodology

Separate models for petrol and diesel; consumption = MASE definitive tonnes, price = MASE self-service retail EUR/l (MIMIT as sensitivity). All estimates are associative [A]: price is endogenous and common shocks (activity, season, pandemic) drive both series.

- M1 (levels): log Q_t = a + b log P_t + month-of-year effects + linear trend; OLS, HAC (Newey-West) lag 3. Prone to spurious correlation: residual Durbin-Watson about 0.85.
- M2 (differences, preferred): dlogQ_t = a + phi dlogQ_{t-1} + b0 dlogP_t + b1 dlogP_{t-1} + b2 dlogP_{t-2} + month effects. Nested comparison on the same 81 months: M2a (b0 only), M2b (b0-b2), M2c (adds phi). sum_beta = b0+b1+b2 is the conditional cumulative response of the price terms; with phi in the model, dynamic multipliers = cumulative level response of log Q to a permanent +1% price level change: psi_0=b0, psi_h = phi psi_{h-1} + b_h; long run = sum_beta/(1-phi) (stable since |phi|<0.15); delta-method SE with the HAC covariance.
- HAC lag 3 baseline; 6 and 12 as sensitivity. Ljung-Box (6, 12 lags), Durbin-Watson, max Cook's distance, VIF of price terms, ADF (AIC lags) and KPSS (auto lags) on levels and differences. Unit-root tests have low power on 84 points.
- Robustness (`robustness.csv`): HAC 6/12, MIMIT price, exclusion of Mar-Dec 2020 (differences never span the gap: rows with t, t-1 or t-2 in the window are dropped), a 2020 dummy control, sub-samples 2021-2025 and 2019-2021. No model search was performed to favour any sign.
- No Cat4 (traffic/activity/HICP) controls were used: the packed Eurostat/ISTAT series were not selected within the time budget; the controls are month effects, trend (levels) and the 2020 treatment above. This is a limit: activity is an omitted common factor.
- 2026 extension: `extensions/2026/METHODOLOGY.md`.
