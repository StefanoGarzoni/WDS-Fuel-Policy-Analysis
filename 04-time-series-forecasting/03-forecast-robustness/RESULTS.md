# Results

**REVIEWED — 2026-12-12.** S03 archive `5c02a18295bdfae040c3dac8e2e4e18edb54fc0ceb765771ad6b2403c13a53c7`. 1,992 prediction rows (three forecast options × 664 common origin/horizon observations, including identical options where champion is naive); 72 metric rows independently reconciled, max absolute error 7.99e-15 cent/L. Equal blend improves diesel weekly h1 test MAE 2.033→1.787; petrol h1 worsens 1.478→1.670. Weekly h12 blend attenuates champion error but naive remains better for both fuels. Monthly petrol h6 blend 14.268 vs champion 15.223 and naive 13.795; all other monthly blends identical to naive. Preserve S01 selection; no claim of independent validation of blend.

For champion, pooled coverage fixed80 184/247 (74.49%), expanding80 181/247 (73.28%), expanding90 201/247 (81.38%); mean widths .21347/.20382/.27966 EUR/L. All 2,223 test and 108 archived-option interval endpoints independently recomputed from settled residuals, max error 1.34e-15 EUR/L. 90% nominal sensitivity is wider but undercovers, not guaranteed. Origin-year metrics retained. No re-selection on test.

Exact S03 artifact publication and committed-byte verification PASS at e1de939.
