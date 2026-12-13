# Fuel demand, electric vehicles and predictive models

Backup SHA-256 `c99e4b9c40880527672db86fe2a6bcccbca91ccbc955f7f2717287a3505993d1` (independent restore PASS, `colleague-common/setup_receipt.json`). Main period Italy 2019-2025; 2026 only as separate extensions. Findings are descriptive, associative or predictive. No causal effect is identified.

## 1. Status
The table preserves execution states. [Central review](07-scientific-synthesis/REVIEW.md) records the findings accepted under P3-D46 and limits on their interpretation.

| ID | Main 2019-2025 | 2026 |
|---|---|---|
| Common panels and QA | RUN_PASS | RUN_PASS |
| A04.1 consumption | RUN_PASS | RUN_PASS (preliminary demand) |
| A04.2 price elasticity | RUN_PASS (inconclusive) | RUN_PASS |
| A04.3 excise vs market | RUN_PASS (inconclusive) | RUN_PASS |
| A05.1 BEV/PHEV Italy vs Europe | RUN_PASS | RUN_PASS |
| A05.2 fuel price vs EV share | RUN_PASS (null) | RUN_PASS |
| A05.3 Ecobonus windows | RUN_PASS | RUN_PASS |
| A05.4 charging vs adoption | RUN_PASS | RUN_PASS (provisional, to 2026-Q2) |
| A05.5 cost per 100 km | RUN_PASS | RUN_PASS (to 2026-S1; tariffs to Oct) |
| A05.6 regional adoption | RUN_PASS (2019-2025) | No regional stock for 2026 yet |
| A06.1 model benchmark | RUN_PASS | RUN_PASS |
| A06.2 interpretability | RUN_PASS | RUN_PASS |

## 2. Findings, by strength of evidence

**Robust** (same reading across the checks run)
1. Diesel 23.80 -> 23.26 Mt (-2.3%) and petrol 7.34 -> 8.94 Mt (+21.8%), 2019-2025; in Jan-Oct 2026 diesel -5.2%, petrol +4.8% (preliminary).
2. BEV share of Italian registrations 0.55% -> 6.17% (2019-2025), still far below Germany and France; the gap widened again in 2026.
3. Regions with higher income have a higher electric share of the car stock (rank correlation 0.81-0.88 every year). The relative gap between the richer and poorer halves fell from 5.4 to 2.8 times while the absolute gap grew from 0.07 to 0.73 points.
4. No monthly association between fuel prices and BEV/PHEV share is distinguishable from zero in Italy or in the four-country panel with month-of-year effects.
5. Fuel prices add little to Ridge predictions of BEV share changes in the reported tests.

**Dependent on assumptions**
- Price elasticity of demand: about zero or positive on 2019-2025, negative (-0.60 petrol, -0.54 diesel) only in the post-hoc 2022-2026 window.
- Home charging is cheaper than fuel under the declared consumption figures; public DC/HPC was not in 2025.
- Regional income coefficient: clear only without Trentino-Alto Adige and Aosta Valley, or through ranks.
- Ridge beats the naive BEV benchmark (0.16 points [0.07, 0.27] on 2024-2025, 0.08 [0.03, 0.14] in 2026), but the seasonal naive is not beaten in 2026 and no model helps on consumption.

**Relations across topics.** Fuel prices move the running-cost advantage of an electric car, but that advantage is not visibly followed by registrations within three months. The regional income gradient concerns fleet stocks, while the monthly price model concerns changes in registration shares. Their magnitudes are not comparable. These are two separate descriptive facts: the data do not show that income causes adoption.

**Against the literature** (Phase 2 records)
- ST016, ST007, ST050 find negative short-run elasticities (about -0.1 to -0.3): neither confirmed nor rejected by our monthly aggregates.
- ST026 finds fuel-price shocks raise BEV shares, more where charging is denser: not reproduced at monthly frequency over 2019-2026 (different design and window).
- ST044 (sub-national incentives matter): not testable here; it is an omitted factor in A05.6.
- ST048 and ST030 on charging: our count-based null is compatible with ST030; ST048 uses capacity and a long-run design.

**Open questions:** household-level price response; effect of income-targeted incentives; home-charging access by region; orders versus deliveries around incentive openings; fleet registrations by region before 2025.

## 3. Best figures
`A04.1_fig01_monthly_trends`, `A04.2_fig01_coefficient_plot`, `A05.1_fig01_bev_phev_share`, `A05.3_fig02_event_plot_yoy_pp`, `A05.5_fig01_cost_per_100km`, `A05.6 F1_income_bev_share_2025` and `F2_income_group_share`, `A06.1_fig01_test_metrics`; each in its analysis `figures/` folder.

## 4. Limits
- No activity, traffic or HICP controls.
- 2026 consumption is preliminary; 2026 EAFO stocks are flagged by the source; electricity to 2026-S1.
- Electric cars by region come from ACI sheets outside the analytical database; 2025 is the only year by user region.
- Ecobonus booking dates and fund availability are external (press, Parliament and MIMIT).
- Forecast-style results use observed lags; they are not real-time forecasts.

## 5. Integrated findings

The [synthesis](07-scientific-synthesis/RESULTS.md) and the [research website](https://stefanogarzoni.altervista.org/WDS/analysis.html) use the following interpretations.

| Evidence | Interpretation |
|---|---|
| [A05.3](05-ev-adoption/A05.3/RESULTS.md) | The extra 2020 fund had money left on 14 December. The 2022 electric allocation had about EUR 127 million unused. In 2024 the 0–20 g/km allocation ran out within nine hours. |
| [A05.4](05-ev-adoption/A05.4/extensions/2026/RESULTS.md) | Adding provisional quarters through Q2 2026 gives no clear positive quarterly association. |
| [A05.6](05-ev-adoption/A05.6/RESULTS.md) | Fixed income groups across 20 regions show a narrower ratio and a wider percentage-point gap. The 2025 user-region comparison is separate. |
| [A06.1](06-machine-learning/colleague/A06.1/RESULTS.md) | Ridge reduced the BEV change error by about 11% against zero change on the held-out panel. The seasonal rule had the lowest demand error. |
| [A06.2](06-machine-learning/colleague/A06.2/extensions/2026/RESULTS.md) | Removing fuel prices barely changed Ridge error for BEV shares in either period. |

## 6. Reproduction
See [panel construction](colleague-common/README.md). Python 3.11 (`colleague-common/requirements-lock.txt`). Modelling reads Parquet or the tracked `inputs/`; extraction needs the read-only login (`WDS_SQL_SERVER`, `WDS_SQL_DATABASE`, `WDS_SQL_USER=wds_research_reader`).
