# What moves Italian pump prices and mobility?

## Market prices and fiscal policy

In 2025 a 50-litre petrol purchase cost **EUR 11.89 more in Italy than Spain** on average. The tax component added EUR 14.96 and a lower pre-tax price offset EUR 3.07. That decomposition answers why the observed gap exists. Estimating what drivers would have paid without a tax change requires a counterfactual. [A01.4](../01-market-eda/A01.4/RESULTS.md)

Monthly petrol and diesel changes track Brent in euros. The eight core asymmetry tests find insufficient evidence of different responses to rises and falls. The longer-run results in ST001 and ST033 concern different horizons. [A02.1](../02-price-determinants/A02.1/RESULTS.md) · [A02.3](../02-price-determinants/A02.3/RESULTS.md)

Italian self-service petrol fell 22.68 cents/L in the first week of the 2022 excise cut. ST023 estimates pass-through using comparison markets. Our pre/post difference includes contemporaneous oil and refining changes, so dividing it by the statutory cut would misstate the causal evidence. [Event window](../03-policy-and-events/A03.1/RESULTS.md) · [Comparator sensitivity](../08-advanced-discovery/A08.4/RESULTS.md)

## Demand, incentives and electric mobility

Italian petrol tonnage rose 21.8% between 2019 and 2025 while diesel fell 2.3%. The estimated petrol response to price changes is imprecise and sensitive to the pandemic period. The aggregate model cannot isolate the household tax response. [Consumption](../04-fuel-demand/A04.1/RESULTS.md) · [Elasticities](../04-fuel-demand/A04.2/RESULTS.md) · [Tax contrast](../04-fuel-demand/A04.3/RESULTS.md)

BEVs reached 6.17% of new Italian registrations in 2025. Including plug-in hybrids brings the share to 12.63%. Despite the lower home charging cost in the second half of that year, the estimated BEV share response to a ten-cent petrol increase ranges from −1.05 to +1.87 percentage points. A zero response remains plausible. ST026 examines a different shock window and outcome. [Registrations](../05-ev-adoption/A05.1/RESULTS.md) · [Estimates](../05-ev-adoption/A05.2/RESULTS.md) · [Energy costs](../05-ev-adoption/A05.5/RESULTS.md)

For the three [Ecobonus windows](../05-ev-adoption/A05.3/RESULTS.md), [external sources](../05-ev-adoption/A05.3/inputs/external_booking_dates.csv) date the start of bookings. In 2024, funds for the 0–20 g CO₂/km band ran out in under nine hours. Exhaustion dates remain unknown for 2020 and 2022. Monthly registrations cannot isolate this short response. [Charging analysis](../05-ev-adoption/A05.4/RESULTS.md) stops at the verified quarterly sample. [Regional analysis](../05-ev-adoption/A05.6/RESULTS.md) requires regional income and EV data. These are limits on identification and coverage, not findings of zero effect.

## Prediction and stability

Ridge reduced the BEV share-change error from 1.49 to 1.33 percentage points on the held-out panel. Adding price and policy information produced little incremental improvement over the lag, season and country variables. None of the 20 exploratory cross-series comparisons delivered a stable improvement. A historical association alone provides no guarantee of future forecast accuracy. [Benchmark](../06-machine-learning/colleague/A06.1/RESULTS.md) · [Feature groups](../06-machine-learning/colleague/A06.2/RESULTS.md) · [Stability](../08-advanced-discovery/A08.2/RESULTS.md)

See the [comparison with prior studies](outputs/literature_comparison.csv), [selected figures](outputs/figure_index.csv) and [time-ordered forecast evaluation](../../04-time-series-forecasting/SCIENTIFIC_OVERVIEW.md). Demand and mobility estimates are reported at their documented execution status.
