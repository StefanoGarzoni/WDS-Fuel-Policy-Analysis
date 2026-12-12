# A05.4 2026 sensitivity

Status: RUN_PASS (provisional data). The main 2020Q1-2025Q4 result remains the reference.

EAFO flags every 2026 quarter `2026_partial_or_unverified_cutoff`. Q1 and Q2 are completed calendar quarters from the same source documents as the earlier series (2025Q4 matches it exactly). Q3 shows stock falls in Italy and Spain and is used only as a check; Q4 cannot be complete and is not used.

| Sample | Panel: BEV-share change per +10% points (pp, 95% CI) | n |
|---|---|---|
| to 2025Q4 (main) | -0.17 [-0.45, 0.10] | 86 |
| to 2026Q2 (provisional) | -0.26 [-0.53, 0.01] | 94 |
| to 2026Q3 (check) | -0.30 [-0.57, -0.04] | 98 |

Italy alone stays indistinguishable from zero in all three samples.

**External check (Italy).** Motus-E reports 78,253 public points at 31 March 2026 and 84,564 at 30 June ([Motus-E](https://www.motus-e.org/faq-items/quante-colonnine-di-ricarica-a-uso-pubblico-ci-sono-in-italia/), [Vado e Torno](https://www.vadoetornoweb.com/colonnine-ricarica-italia-motus-e-numeri/)), against 76,572 and 78,792 in EAFO. The two agree roughly on Q1 growth, not on Q2 (+8% vs +3%).

**Reading.** Provisional quarters give no evidence of a positive quarterly association. The negative estimate that appears when Q3 is added depends on unverified stock declines and is not interpreted.

Run: `python scripts/run_a054_2026.py` (reader login). Outputs: `outputs/coefficients_2026.csv`, `eafo_2026_points.csv`, `run_manifest.json`.
