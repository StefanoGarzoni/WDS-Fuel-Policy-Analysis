# A08.3 — Methodology

Eurostat frozen original nrg_ti_oilm O4100_TOT TOTAL and RU imports, nrg_stk_oilm O4000 STKCL_EUE emergency closing stocks; THS_T; no aggregation across partners or stock classes, no candidate revision overlay. Preserve source flags and missingness; valid Russia share 0–100 only. Compare same-sample Italy net price YoY models with Brent and lagged outcome, add one lagged supply feature (total imports YoY, emergency stocks YoY, Russia-share YoY pp) at a time; calendar HAC(12) for overlapping annual changes; ≥36 rows and variation gate. Core and extended separately. No supply coefficient causal, and observation dates not as-of publication.

Inputs: accepted S01/S03 and pinned colleague panels (where applicable); A08.3 targeted read-only SQL. Baseline evidence unchanged.

Code definitions verified against Eurostat: [crude imports](https://ec.europa.eu/eurostat/databrowser/view/nrg_ti_oilm__custom_20438198/default/table), [TOTAL partner code](https://ec.europa.eu/eurostat/databrowser/view/nrg_ti_oilm__custom_4222034/default/table?lang=en), [STKCL_EUE emergency closing stock](https://ec.europa.eu/eurostat/databrowser/view/nrg_stk_oilm__custom_22993801/default/table). Actual observations come only from the frozen certified DB snapshots, not the live tables.
