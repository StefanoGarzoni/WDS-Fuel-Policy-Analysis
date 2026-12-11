# Results — Phase 3

A00 and A01.1–A01.5 reviewed from the actual P3-S01 R2 archive; artifacts published on the market branch (415d320). Only evidence-backed results enter this register. [D] descriptive; [A] associative; [C] causal with explicit identification; [P] predictive.

| ID | Owner | Status | Finding / meaning | Evidence |
|---|---|---|---|---|
| A00 | Stefano | REVIEWED | 178,087,782 comparable observations; 178,075,743 eligible; 521,790 unresolved geography | [Results](market-common/RESULTS.md) · [Colleague](colleague-common/RESULTS.md) |
| A01.1 | Stefano | REVIEWED | [D] June 2022 monthly self-service peaks: petrol 2.0243 EUR/L, diesel 1.9637; 2025 vs 2019 nominal +9.8% and +12.0% | [Results](01-market-eda/A01.1/RESULTS.md) |
| A01.2 | Stefano | REVIEWED | [D] 2025 region spread: petrol 5.65 cent/L (Marche 1.7221 to Trentino-Alto Adige 1.7786); diesel 6.53 (Campania 1.6446 to Trentino-Alto Adige 1.7099) | [Results](01-market-eda/A01.2/RESULTS.md) |
| A01.3 | Stefano | REVIEWED | [D] 2025 equal-month served premium 14.07 petrol and 14.05 diesel cent/L; Pompe Bianche peer gap -1.28/-1.43 cent/L self-service | [Results](01-market-eda/A01.3/RESULTS.md) |
| A01.4 | Stefano | REVIEWED | [D] 2025 petrol IT–ES gross gap +23.78 cent/L, net gap -6.14, tax component gap +29.92 | [Results](01-market-eda/A01.4/RESULTS.md) |
| A01.5 | Stefano | REVIEWED | [D] Tax share petrol 64.31% (2019), 47.95% (2022), 59.51% (2025); diesel 59.76%, 41.77%, 55.96% | [Results](01-market-eda/A01.5/RESULTS.md) |
| A02.1 | Stefano | REVIEWED (baseline) | [A] IT monthly contemporaneous Brent-EUR correlation: petrol 0.6113, diesel 0.5804; weekly petrol lag 0 r=0.4402, diesel lag 1 r=0.4181. | [Results](02-price-determinants/A02.1/RESULTS.md) |
| A02.2 | Stefano | REVIEWED (baseline) | [A] IT monthly finite cumulative Brent-EUR slope (0–3): petrol 0.5118 [0.2731,0.7506], diesel 0.5226 [0.2451,0.8001]; historical 0.6802/0.6701. | [Results](02-price-determinants/A02.2/RESULTS.md) |
| A02.3 | Stefano | REVIEWED (baseline) | [A] All eight IT core equality contrasts at impact and final horizon fail to reject at 5%; monthly cumulative p=0.4903 petrol/0.8660 diesel; weekly 0.2296/0.4232. | [Results](02-price-determinants/A02.3/RESULTS.md) |
| A02.4 | Stefano | PLANNED | — | [Results](02-price-determinants/A02.4/RESULTS.md) |
| A03.1 | Stefano | PLANNED | — | [Results](03-policy-and-events/A03.1/RESULTS.md) |
| A03.2 | Stefano | PLANNED | — | [Results](03-policy-and-events/A03.2/RESULTS.md) |
| A03.3 | Stefano | PLANNED | — | [Results](03-policy-and-events/A03.3/RESULTS.md) |
| A03.4 | Stefano | PLANNED | — | [Results](03-policy-and-events/A03.4/RESULTS.md) |
| A06.3 | Stefano | PLANNED | — | [Results](06-machine-learning/market/A06.3/RESULTS.md) |
| A06.4 | Stefano | PLANNED | — | [Results](06-machine-learning/market/A06.4/RESULTS.md) |
| A04.1 | Colleague | PLANNED | — | [Results](04-fuel-demand/A04.1/RESULTS.md) |
| A04.2 | Colleague | PLANNED | — | [Results](04-fuel-demand/A04.2/RESULTS.md) |
| A04.3 | Colleague | PLANNED | — | [Results](04-fuel-demand/A04.3/RESULTS.md) |
| A05.1 | Colleague | PLANNED | — | [Results](05-ev-adoption/A05.1/RESULTS.md) |
| A05.2 | Colleague | PLANNED | — | [Results](05-ev-adoption/A05.2/RESULTS.md) |
| A05.3 | Colleague | PLANNED | — | [Results](05-ev-adoption/A05.3/RESULTS.md) |
| A05.4 | Colleague | PLANNED | — | [Results](05-ev-adoption/A05.4/RESULTS.md) |
| A05.5 | Colleague | PLANNED | — | [Results](05-ev-adoption/A05.5/RESULTS.md) |
| A05.6 | Colleague | PLANNED | — | [Results](05-ev-adoption/A05.6/RESULTS.md) |
| A06.1 | Colleague | PLANNED | — | [Results](06-machine-learning/colleague/A06.1/RESULTS.md) |
| A06.2 | Colleague | PLANNED | — | [Results](06-machine-learning/colleague/A06.2/RESULTS.md) |
| A07 | Joint | PLANNED | — | [Results](07-scientific-synthesis/RESULTS.md) |

## Synthesis
Pending measured results and merge. Literature results are not our own findings.

2026 extension: planned in separate per-analysis `extensions/2026/` folders; core evidence immutable. [Scope](EXTENSION_2026.md).

P3-S02B: A00/A01.1–5/A02.1–3 extension and robustness **IMPLEMENTED**, no new measured findings yet. Preserve core rows above; update this register after reviewing the new evidence. A02 baseline artifact publication completed in c573f27; P3-S02B first runtime stopped before extraction (SQL authentication 28000/18456). No extension findings yet.

P3-S02B R2: reader PASS, 1,088 national daily and 3,888 native province-month rows extracted. Calendar guard stopped before analysis; 2026-09-05 absent, 2025-01-11 also absent in baseline. R3 recovery implemented; no accepted extension estimates yet.
