# Phase 5 — Interactive research website

[Open in English](https://stefanogarzoni.altervista.org/WDS/en.html) · [Apri in italiano](https://stefanogarzoni.altervista.org/WDS/index.html)

How much of a tank of fuel goes to taxes? Do higher petrol prices encourage people to buy electric cars? Can we forecast the next refill more accurately than by using today’s price? The website explores these questions for Italy, with comparisons to France, Germany and Spain.

## Choose a route

- **For a quick overview**, scroll through the home page. Its five sections summarise the project, data, analysis, forecasts and results. Open a numbered chapter for the full explanation.
- **For a guided reading**, open **Chapters** (**Indice** in Italian), start at 01 and follow **Continue reading** at the bottom of each chapter. Use **EN** or **IT** to switch languages.
- **For a specific question**, use [Explore the data](https://stefanogarzoni.altervista.org/WDS/explore.html) or [Esplora i dati](https://stefanogarzoni.altervista.org/WDS/esplora.html). The seven shortcuts lead directly to examples, including the cost of driving 100 km and the largest forecast error.

## Chapter guide

| Chapter | English | Italiano | What to try |
| --- | --- | --- | --- |
| 01 | [Project](https://stefanogarzoni.altervista.org/WDS/project.html) | [Progetto](https://stefanogarzoni.altervista.org/WDS/progetto.html) | Change the tank size. Holding litres constant lets you see what a price change costs on one receipt. |
| 02 | [Data](https://stefanogarzoni.altervista.org/WDS/datasets.html) | [Dataset](https://stefanogarzoni.altervista.org/WDS/dati.html) | Open any of the five families covering 42 datasets. Check how often prices are measured and when the information becomes available. |
| 03 | [Literature](https://stefanogarzoni.altervista.org/WDS/literature.html) | [Letteratura](https://stefanogarzoni.altervista.org/WDS/letteratura.html) | See how 22 studies informed the tests. Do pump prices respond equally quickly when crude oil rises and falls? |
| 04 | [Database](https://stefanogarzoni.altervista.org/WDS/database-en.html) | [Database](https://stefanogarzoni.altervista.org/WDS/database-it.html) | Switch between **Per price** and **Per group** to see how weighting changes an average. Check which questions still require individual station records. |
| 05 | [Analysis](https://stefanogarzoni.altervista.org/WDS/analysis.html) | [Analisi](https://stefanogarzoni.altervista.org/WDS/analisi.html) | Compare petrol and diesel, then follow crude oil, taxes and consumption through to electric cars, charging and regional income. |
| 06 | [Forecasts](https://stefanogarzoni.altervista.org/WDS/forecasting.html) | [Previsioni](https://stefanogarzoni.altervista.org/WDS/previsioni.html) | Compare two fuels at six horizons. Try the 20% oil price increase with and without an excise cut. These are hypothetical scenarios. |
| 07 | [Pretrained AI](https://stefanogarzoni.altervista.org/WDS/tsm-en.html) | [IA preaddestrata](https://stefanogarzoni.altervista.org/WDS/tsm-it.html) | Choose TimesFM 2.5, TimesFM 3.0 or Chronos-2 and a fuel. Compare one-week estimates with actual prices, then inspect the largest miss. |
| 08 | [Results](https://stefanogarzoni.altervista.org/WDS/results.html) | [Risultati](https://stefanogarzoni.altervista.org/WDS/risultati.html) | Open **All scores and selected models** to compare all 12 tests. Read the limitations and open questions about taxes, incentives and forecast accuracy. |

## Two examples to reproduce

**What did a full tank cost in June 2022?** In chapter 05, choose **Self** and select **06/2022** on the monthly chart. Petrol averaged €2.0243 per litre. Set the tank to 50 litres in chapter 01 to see the equivalent cost of €101.21. Switch to **Attended** in chapter 05 to compare service modes for the same month. These are national averages, not a quotation from an individual station.

**What does a forecast win mean?** In chapter 07, choose TimesFM 3.0 and petrol. The lines show the forecast and the observed price. The bars make small errors easier to see. The 24 forecasts start four weeks apart, but each looks only one week ahead. Chapter 08 answers a different question by comparing the average errors of the selected models across 12 fuel and horizon combinations. For petrol one week ahead, the difference is 0.25 cents per litre, or 12.5 cents on 50 litres. This measures accuracy, not money saved.

## Where the numbers come from

The charts use precomputed observations and forecasts in the browser. Changing a control selects an existing result. No SQL connection or model installation is needed. The main historical comparison covers 2019–2025. Forecast evaluation also includes dates in 2026 where the actual price is known.

Open **Technical sources** at the end of a chapter to trace the analysis. Private GitHub links require repository access.

| Feature | Evidence |
| --- | --- |
| 84 monthly prices per fuel and service mode | [Market series](../03-statistical-ai-analysis/01-market-eda/A01.1/outputs/chart_data/A01_1_01.csv) |
| Database size, aggregation and trade-offs | [Analytical schema](../02.5-database-engineering/analytical/ER.md) |
| Battery electric and plug-in hybrid shares | [Annual registration data](../03-statistical-ai-analysis/05-ev-adoption/A05.1/outputs/chart_data/A05.1_fig03_annual_shares.csv) |
| Weekly forecasts by model and fuel | [Market-input experiment](../04.5-foundation-model-forecasting/03-multivariate-ablation/) |
| Twelve matched comparisons | [Validation-selected models](../04.5-foundation-model-forecasting/04-comparative-synthesis/RESULTS.md) |

[Presentation and speaker notes](../06-reporting-and-presentation/README.md) · [Project overview](../README.md)
