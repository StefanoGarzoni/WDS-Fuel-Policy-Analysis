# A05.6 Results - territorial EV adoption

Status: RUN_PASS

## Findings
1. **Electric-car share rises with regional income.** 2025 stock by user region against 2024 income: Spearman 0.83, Pearson 0.65 (0.88 without Trentino-Alto Adige and Aosta Valley), n=20. The rank correlation is 0.81-0.88 in every year from 2019.
2. **The relative gap narrows while the absolute gap widens.** The higher-income half had 5.4 times the share of the lower-income half in 2019 (0.083% vs 0.015%) and 2.8 times in 2025 (1.14% vs 0.41%); the difference grew from 0.07 to 0.73 points. Without the two regions above: 4.1 to 2.5 times, 0.05 to 0.61 points.
3. **Higher-income regions added more.** The 2019-2025 change rises with log 2019 income: 1.29 points per log unit, 95% CI [0.87, 1.71], without the two regions; 2.29 [0.63, 3.95] with all 20.
4. **Owner region distorts the map.** In 2025 Trentino-Alto Adige is 3.32% by owner and 2.31% by user, Tuscany 1.27% and 0.84%, while most other regions are higher by user. Regional policy work should use the user basis.
5. **Recharging density adds no detectable association once income is in the model** (2025 user basis: -0.14 points per extra point per 1,000 cars, [-0.38, 0.09] without the two regions; 0.56 [-1.23, 2.34] with all 20). With 18-20 regions and possible reverse causation this is not evidence that infrastructure is irrelevant.

With all 20 regions the income coefficient in the two-variable model is imprecise (user basis 0.44 [-5.42, 6.30]); without the two fleet regions it is 2.04 [0.92, 3.15].

## Meaning and limits
Electric cars remain concentrated in higher-income regions, so purchase support that does not target income is likely to reach those regions more; the data do not identify the effect of income or of any policy. See [Method](METHODOLOGY.md).

Outputs: [associations](outputs/associations.csv), [income gap](outputs/income_gap.csv), [panel](outputs/regional_panel.csv), [QA](outputs/qa.json). Figures: [F1](figures/F1_income_bev_share_2025.png), [F2](figures/F2_income_group_share.png). Phase 2: ST044, ST026 ([synthesis](../../../02-literature-review/SYNTHESIS.md)).
