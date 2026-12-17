# Phase 6 — Reporting and presentation

## Technical reports

[Download the English technical report (PDF)](WDS_Technical_Report_EN.pdf)

[Download the Italian technical report (PDF)](WDS_Technical_Report_IT.pdf)

Both versions contain the same eight-page technical report, including the bibliography, with the Politecnico di Milano logo on the first page. They cover the research questions, data sources and engineering, methodology, statistical results, forecasting benchmarks, evaluation, reproducibility and limitations. The reports explain the reduction from an estimated original volume exceeding 600 million records to approximately 43 million analytical records to make the analyses feasible on the available hardware.

## AI-use documentation

[Download the AI-use document (PDF)](AI-use_document.pdf)

This document accompanies the final project submission and records the use of AI in the project.

## Presentation decks

[Download the Italian PowerPoint](WDS-IT.pptx) · [Download the English PowerPoint](WDS-EN.pptx)

Both decks contain the same eleven slides (the last one is a thank-you slide), six editable charts and speaker notes. The talk follows three questions from the cost of a 50-litre tank to the decision to buy an electric car and the accuracy of fuel price forecasts. The final three slides answer those questions in order.

## How to present in five minutes

Download the PowerPoint and open the **Notes** pane to rehearse. In Presenter View, use the time at the top of each note as a cue. Read only **What to say** (*Da dire*) aloud. **How to read the slide** identifies the comparison to point out. **Background** explains unfamiliar terms and calculations for questions after the talk. **Sources** identifies the underlying analysis.

| Time | Slides | What to explain |
| --- | --- | --- |
| 0:00–0:50 | 1–2 | Start with the €101.21 tank in June 2022. Explain why answering three questions required 42 datasets and a review of 22 studies. |
| 0:50–1:20 | 3 | Contrast the estimated 600 million-plus raw rows with 43 million rows in the analytical database. Provincial summaries retain daily price movements but lose individual station histories. |
| 1:20–2:30 | 4–5 | Distinguish a price change after a tax cut from its cause. Then test how much fuel prices help predict the electric share of new registrations. |
| 2:30–3:30 | 6–7 | Explain the simplest forecast, repeating the last price. We selected models on 2022–2024 data and evaluated them on later dates in 2025–2026. Translate a difference in error into cents per tank. |
| 3:30–5:00 | 8–10 | Allow 30 seconds each for the tax gap, electric adoption and the limits of forecasting. |

## Why these six charts

Each chart answers a different question. Check the unit and the comparison before interpreting bar height. **Lower is better on slides 5 and 7**, which show errors. **Higher is better on slide 10**, which shows the reduction in error.

| Slide | Why this chart | What to point out |
| --- | --- | --- |
| 2. Data sources | Bars compare the number of datasets across five topics without listing all 42 sources. | The 13 fuel datasets form the largest group. The counts measure coverage, not the importance of a variable. |
| 4. Petrol and diesel | Two monthly lines on the same scale show the rebound after March 2022. A single before-and-after figure would hide June’s peak. | The 22.68-cent drop per litre comes from a separate **daily** comparison for the first week. Changes in crude oil prices prevent us from attributing the entire fall to the tax cut. |
| 5. Electric registrations | Three bars compare repeating last month with the Ridge model, with and without fuel prices. | Mean absolute error fell from 1.49 to 1.33 percentage points versus repeating the previous share. Removing fuel prices changed the error by only 0.001 points. The last two bars look equal because of rounding. |
| 7. Pretrained models | Paired bars compare the same fuel, horizon and evaluation dates. This shows the size of the gain alongside the winner. | For petrol, the one-week error fell from 1.478 to 1.228 cents per litre. On 50 litres that means 12.5 cents less error, not a discount at the pump. |
| 9. Regional adoption | Two lines follow the same groups of ten regions over time, ranked by 2019 income. This keeps changes in group membership from distorting the trend. | In 2025 the shares were 1.14% and 0.41% of **all cars on the road**. The estimate alongside the chart concerns **new registrations**, a different population. |
| 10. Forecast horizon | Grouped bars show how the gain over the last known price shrinks between one and four weeks. The text gives the reversal at twelve weeks. | At one week the error fell by 24.1% for petrol and 4.8% for diesel. At twelve weeks repeating the last price beat both selected Phase 4 models. |

## Why these conclusions

**Taxes.** Slide 8 uses amounts in euros because the components add up directly. In 2025, Italy’s €14.96 higher taxes on 50 litres of petrol more than offset its €3.07 lower pre-tax cost relative to Spain. The resulting €11.89 gap answers the opening question without assuming how prices would react to a future tax change.

**Electric cars.** A clear regional income gap sits alongside an uncertain relationship with petrol prices. A 10-cent rise per litre corresponded to an estimated +0.41 percentage points in the change in the electric share of new registrations. The interval spans −1.05 to +1.87 points, including zero. We kept both findings to show why a regional pattern cannot explain an individual purchase.

**Forecasts.** The short-term gains and the twelve-week reversal matter together. The separate **3 wins in 12 tests** compare pretrained models with Phase 4 selections, whereas the bars compare Phase 4 with the last known price. Pretrained models won for both fuels at one week and for petrol at six months.

## What we left for discussion

We prioritised results that answer one of the three opening questions and can be explained with a clear comparison in thirty seconds. Other findings need different units, extra assumptions or more time to interpret.

- **Fuel consumption and the cost of driving.** National tonnes, energy costs per 100 km and household purchase decisions measure different things. Home charging costs also depend on consumption and tariff assumptions. See [the analysis synthesis](../03-statistical-ai-analysis/07-scientific-synthesis/RESULTS.md), A04 and A05.5.
- **Incentives and charging infrastructure.** Funds running out or charging points increasing cannot tell us how many additional buyers switched to electric cars. That requires a credible comparison with what would have happened otherwise. See A05.3–A05.4 in the [findings table](../03-statistical-ai-analysis/07-scientific-synthesis/outputs/findings.csv).
- **All twelve scores, scenarios and uncertainty intervals.** A full ranking takes longer to read than the talk allows. Hypothetical oil and tax shocks also answer a different question from historical accuracy. See [Phase 4 results](../04-time-series-forecasting/RESULTS.md) and [matched model comparisons](../04.5-foundation-model-forecasting/04-comparative-synthesis/RESULTS.md).

[Explore the interactive evidence](../05-agentic-dashboard/README.md) · [Project overview](../README.md)
