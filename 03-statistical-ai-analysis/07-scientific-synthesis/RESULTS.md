# What moves Italian pump prices and mobility?

## Market prices and fiscal policy

In 2025 a 50-litre petrol purchase cost **EUR 11.89 more in Italy than Spain** on average. The tax component added EUR 14.96 and a lower pre-tax price offset EUR 3.07. That decomposition answers why the observed gap exists. Estimating what drivers would have paid without a tax change requires a counterfactual. [A01.4](../01-market-eda/A01.4/RESULTS.md)

Monthly petrol and diesel changes track Brent in euros. The eight core asymmetry tests find insufficient evidence of different responses to rises and falls. The longer-run results in ST001 and ST033 concern different horizons. [A02.1](../02-price-determinants/A02.1/RESULTS.md) · [A02.3](../02-price-determinants/A02.3/RESULTS.md)

Italian self-service petrol fell 22.68 cents/L in the first week of the 2022 excise cut. ST023 estimates pass-through using comparison markets. Our pre/post difference includes contemporaneous oil and refining changes, so dividing it by the statutory cut would misstate the causal evidence. [Event window](../03-policy-and-events/A03.1/RESULTS.md) · [Comparator sensitivity](../08-advanced-discovery/A08.4/RESULTS.md)

## Demand, incentives and electric mobility

Italian petrol tonnage rose 21.8% between 2019 and 2025 while diesel fell 2.3%. The estimated petrol response to price changes is imprecise and sensitive to the pandemic period. The market and excise coefficients both have intervals spanning zero. Their difference is also inconclusive (petrol p = 0.46, diesel p = 0.32). Excise varies in only six months per fuel, so the national aggregates cannot isolate a household response. [Consumption](../04-fuel-demand/A04.1/RESULTS.md) · [Elasticities](../04-fuel-demand/A04.2/RESULTS.md) · [Tax contrast](../04-fuel-demand/A04.3/RESULTS.md)

BEVs reached 6.17% of new Italian registrations in 2025. Including plug-in hybrids brings the share to 12.63%. Despite the lower home charging cost in the second half of that year, the estimated BEV share response to a ten-cent petrol increase ranges from −1.05 to +1.87 percentage points. A zero response remains plausible. ST026 examines a different shock window and outcome. [Registrations](../05-ev-adoption/A05.1/RESULTS.md) · [Estimates](../05-ev-adoption/A05.2/RESULTS.md) · [Energy costs](../05-ev-adoption/A05.5/RESULTS.md)

### Did the incentives bring purchases forward?

[Bookings](../05-ev-adoption/A05.3/inputs/external_booking_dates.csv) opened on 1 September 2020, 25 May 2022 and 3 June 2024. The extra 2020 fund for the two bands up to 60 g CO₂/km still had around EUR 4 million on 14 December. The 2022 electric allocation ended with around EUR 127 million unused. In 2024 the 0–20 g/km allocation sold out in under nine hours. There was no consistent immediate jump in registrations across the three windows. Telling new purchases from orders brought forward requires order and delivery dates and a comparable group without the incentive. [Evidence and sources](../05-ev-adoption/A05.3/RESULTS.md)

### Why the regional gap both shrank and grew

Rank the 20 regions once by 2019 disposable income per person. Across the ten higher-income regions, the share of electric cars in the fleet was 5.4 times that of the other ten in 2019 and 2.8 times in 2025. The absolute gap rose from 0.07 to 0.73 percentage points. The lower-income group grew faster relative to a smaller initial share. The comparison uses all cars by registered owner, unlike the registration flows above. [Group data](../05-ev-adoption/A05.6/outputs/income_gap.csv)

Annual rank correlations range from 0.81 to 0.88. Counting by user region in 2025 gives 0.83 against 2024 income. Company and rental fleets affect owner location, particularly in Trentino-Alto Adige and Aosta Valley. Excluding those regions leaves the same pattern. The regional averages reveal neither household income nor the distribution of subsidies. [Regional analysis](../05-ev-adoption/A05.6/RESULTS.md)

### Charging and new registrations

Across four countries, about 10% more charging points corresponds to −0.17 percentage points of BEV share change, with an interval of −0.45 to +0.10. Adding provisional observations through Q2 2026 gives −0.26 [−0.53, +0.01]. Both samples are compatible with zero. Counts omit charging power, and providers may follow demand. The 2026 Italian sources disagree on Q2 growth. [Main analysis](../05-ev-adoption/A05.4/RESULTS.md) · [Sensitivity](../05-ev-adoption/A05.4/extensions/2026/RESULTS.md)

## Prediction and stability

In 96 country-months in 2024–2025, Ridge reduced mean absolute error for the monthly change in BEV share from 1.49 to 1.33 percentage points against an unchanged share. That is an 11% reduction, or 0.16 points [95% block-bootstrap interval 0.07, 0.27]. The seasonal rule gave the lowest errors for both fuels, although differences were uncertain. Removing fuel prices changed Ridge error by −0.001 points in the test and +0.009 in the [2026 extension](../06-machine-learning/colleague/A06.2/extensions/2026/RESULTS.md). None of the 20 exploratory cross-series comparisons delivered a stable improvement. A historical association alone provides no guarantee of future forecast accuracy. [Benchmark](../06-machine-learning/colleague/A06.1/RESULTS.md) · [Feature groups](../06-machine-learning/colleague/A06.2/RESULTS.md) · [Stability](../08-advanced-discovery/A08.2/RESULTS.md)

See the [comparison with prior studies](outputs/literature_comparison.csv), [selected figures](outputs/figure_index.csv) and [time-ordered forecast evaluation](../../04-time-series-forecasting/SCIENTIFIC_OVERVIEW.md). See the [review scope](REVIEW.md) for checks and limitations.
