# Results

**REVIEWED — 2026-12-12.** Archive SHA-256 `ac4200bdb8a84651b7e00028703fca75b10cc6b4ec932a7ff053302b6de4e74a`. 36 files, 34 manifest artifacts, eight figure triples. 1,540 prediction rows, 168 scenarios, 112 origins (56 per fuel), zero fits failed after retry, 11.493 s. All 120 metric rows independently reconciled from CSV (max error 1.42e-14). S01 comparison uses S02 common dates (notably diesel monthly h1 n=21). 

All six validation selections among S02 candidates are gross naive. Validation-selected S01 petrol h6 seasonal naive is separately retained, with better validation MAE than S02 gross naive (10.07 vs 11.66 cent/L). Do not reinterpret S02 selection as replacing the S01 champion. Test common MAE cent/L, naive / market SARIMAX / stock SARIMAX:
- Petrol h1 4.818 / 5.192 / 5.244; h3 8.484 / 8.804 / 8.829; h6 13.795 / 12.172 / 12.229.
- Diesel h1 5.895 / 6.380 / 6.467; h3 12.272 / 16.502 / 16.559; h6 18.825 / 17.761 / 17.732.

Neither market nor stock model beats naive in validation; stocks do not consistently improve the market variant. Test h6 gains exploratory, no reselection. Fixed interval 84/112 covered (75.0%), mean width .26680 EUR/L; adaptive 73/112 (65.18%), width .18021. Adaptive narrower but undercovers, not recommended as final. 

All 168 scenario accounting identities independently verified (max residual 7.77e-16 EUR/L); tax-only ±.10 EUR/L yields ±12.2 cent/L gross mechanically at fixed net/VAT. Final market log-oil lag-2 coefficients negative (petrol −.02609, diesel −.05031), likewise stock variant (−.02710/−.05065); at h6 +20% unknown oil implies market scenario −.543/−1.240 cent/L. Do not interpret as structural oil response: lag-only model omits contemporaneous transmission; convergence does not establish economic validity. Retain all scenarios as diagnostics; not endorsed as economically credible directional oil scenarios. Stock coefficients positive in this specification; not comparable with Phase 3 YoY regression estimands. Frozen reference-period origin and assumed availability lags, not verified historical public-release times. No live forecast or causal claim.

Next S03: conditional dynamic log-change ARX including contemporaneous oil scenario and lagged oil, plus fixed forecast combination and settled-residual interval sensitivity. Test already inspected, exploratory follow-up. Exact artifact publication pending checked import.
