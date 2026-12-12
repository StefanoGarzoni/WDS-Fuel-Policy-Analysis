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
| A02.4 | Stefano | REVIEWED | [A] Adding refined quotation log changes improves adjusted R² in all six matched-sample pairs (+0.0735–0.3473); all six quote coefficients positive, nominal p<0.002. | [Results](02-price-determinants/A02.4/RESULTS.md) |
| A03.1 | Stefano | REVIEWED (baseline) | [D] MIMIT self-service, first seven days vs −15…−2: 2022 cut petrol −22.68/diesel −21.49 cent/L; 2023 restoration +14.18/+13.68; 2026 cut −4.80/+2.18. | [Results](03-policy-and-events/A03.1/RESULTS.md) |
| A03.2 | Stefano | REVIEWED (baseline) | [D] IT 2026 gross four-week gap change vs DE petrol −20.73/diesel −17.88; FR −16.13/−14.75; ES −1.56/−3.54 cent/L. | [Results](03-policy-and-events/A03.2/RESULTS.md) |
| A03.3 | Stefano | REVIEWED (baseline) | [A] Six monthly models (91 same-month, 92 prior-month observations); all 18 event coefficients have p>0.05 (minimum p=.2006). Current Brent and lagged price change significant in all four fuel models. | [Results](03-policy-and-events/A03.3/RESULTS.md) |
| A03.4 | Stefano | REVIEWED | [P] TF-IDF balanced logistic improves held-out agreement with rule labels: macro F1 .3227→.5865; accuracy .9380→.9594. | [Results](03-policy-and-events/A03.4/RESULTS.md) |
| A06.3 | Stefano | REVIEWED | [P] Chronological explanatory holdout: validation selects Gradient Boosting for all four IT series; MAE reduction vs zero-change 22.2–26.8%. | [Results](06-machine-learning/market/A06.3/RESULTS.md) |
| A06.4 | Stefano | REVIEWED | [A] Oil USD largest mean absolute grouped Shapley contribution in 9/10 series; removal increases holdout MAE in all ten. Prior-event group zero in both Italian monthly selected models. | [Results](06-machine-learning/market/A06.4/RESULTS.md) |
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

## 2026 extensions — reviewed, P3-S02B R3

| ID | Status | Finding / meaning | Evidence |
|---|---|---|---|
| A00 | REVIEWED | 18,593,095 comparable and eligible observations, Jan–Sep 2026; 30,547 unresolved geography; exact monthly reconciliation by fuel/service reported PASS. 271 shared month-days, 36 common complete brand ISO weeks. Archive 167 files, nine manifests, 157 artifact hashes verified; no repeated daily/monthly SQL scans. Full independent Parquet decoding not available. | [Extension results](market-common/extensions/2026/RESULTS.md) |
| A01.1 | REVIEWED | [D] 271 common month-days: petrol self 1.746716→1.852981 EUR/L (+10.63 cent/L, +6.08%); diesel 1.659425→1.985753 (+32.63 cent/L, +19.67%). Observed-month comparison +10.56/+32.52 cent/L; conclusions robust to the missing-day restriction. Observation weighted, not volume weighted. ST004/ST038 context. | [Extension results](01-market-eda/A01.1/extensions/2026/RESULTS.md) |
| A01.2 | REVIEWED | [D] All 20 regions show increases. Jan–Sep observed-month regional petrol increases range from Sardegna +8.92 to Campania +11.49 cent/L; diesel from Valle d’Aosta +29.70 to Puglia +33.57. 214 matched native province/fuel keys; historical boundaries not harmonized. Unknown geography separate. ST043 context, no station-level replication. | [Extension results](01-market-eda/A01.2/extensions/2026/RESULTS.md) |
| A01.3 | REVIEWED | [D] Equal-month served premium falls from 14.08 to 13.67 cent/L petrol and 14.10 to 13.63 diesel. 96 native brand-year-fuel-mode rows, 48 matched keys, 36 complete common ISO weeks; conditional peer gaps not causal or market shares. ST023/ST043 context. | [Extension results](01-market-eda/A01.3/extensions/2026/RESULTS.md) |
| A01.4 | REVIEWED | [D] 46 common ISO weeks (2–47): gross petrol changes IT +13.32, DE +32.55, FR +26.34, ES +11.13 cent/L; diesel +36.11/+46.60/+44.34/+27.08. IT petrol net +19.17 and tax component −5.85 cent/L; diesel net +32.56 and tax +3.55. Accounting not policy effect. ST020/ST042/ST005 context. | [Extension results](01-market-eda/A01.4/extensions/2026/RESULTS.md) |
| A01.5 | REVIEWED | [D] Jan–Oct fiscal share petrol 59.45→51.93%, diesel 55.96→47.50%; net price petrol +19.14, diesel +32.48 cent/L. Excise changes −8.78/−3.54 cent/L; VAT +2.28/+6.37. Forty monthly source rows, max identity residual 0.00001 EUR/L. ST023/ST005 context; no causal pass-through claim. | [Extension results](01-market-eda/A01.5/extensions/2026/RESULTS.md) |
| A02.1 | REVIEWED | [A] IT monthly lag-zero Brent-EUR correlation rises petrol 0.6113→0.6555, diesel 0.5804→0.6300, n=84→94. Weekly core vs extended n=348→394 at lag zero, prior completed oil week. 516 correlations. ST004/ST038 context. | [Extension results](02-price-determinants/A02.1/extensions/2026/RESULTS.md) |
| A02.2 | REVIEWED | [A] 80 models, no skips. Extended monthly EUR ADL(1) conditional lag sum petrol 0.4264 [0.1700,0.6828], diesel 0.4248 [0.0959,0.7538], n=94. Weekly residual calendar lag-one correlation DL→ADL petrol 0.152→−0.028, diesel 0.349→−0.047, n=386. ADF levels not rejected, differences rejected; Engle–Granger p=0.118–0.207 across four monthly diagnostics, no supported ECM here. Conditional sums not total dynamic response or long-run elasticities. ST001/ST033/ST032 context. | [Extension results](02-price-determinants/A02.2/extensions/2026/RESULTS.md) |
| A02.3 | REVIEWED | [A] 40 models/80 contrasts. Extended IT ADL petrol impact asymmetry monthly p=.0410, weekly p=.0234 (positive-minus-negative slopes +.302/+ .205); cumulative p=.454/.359. Diesel impact p=.100/.087; cumulative p=.557/.624. Exploratory nominal significance only: no multiplicity correction, not proof of structural break or causal asymmetry. ST004/ST032/ST001/ST033 context. | [Extension results](02-price-determinants/A02.3/extensions/2026/RESULTS.md) |

70 figure triples total, 180 econometric models total (60 baseline + 120 robustness, not independent samples); 120 symmetry contrasts total. R3 exact artifact publication completed in a5a6918. Historical/core evidence unchanged.

P3-S03 A03.1–3 baseline implemented; no new measured findings. A03.2 controls and subsidy price basis unresolved; A03.3 monthly feature associations precede event-level design. A02.4/A03.4 remain P1.

P3-S03 baseline reviewed: 88 ZIP entries, 84 manifest artifacts, 23 figure triples, 7.734 s. 93 figure triples in total. R3 extension artifacts published in a5a6918; A03 artifacts published in 360ff9f. Causal policy identification and daily geopolitical event designs remain unresolved.

P3-S04 A06.3/A06.4 reviewed: 60 held-out model evaluations, 450 validation evaluations, 32 grouped ablations, 160 shifts; 16 figure triples. Metrics and Shapley additivity independently reconciled; exact artifact publication completed in b190603. Total 109 figure triples. All 13 market P0 analyses have reviewed baselines; not all original identification/extension ambitions met.

P3-S05 runtime/review PASS for A02.4, A03.4 and A03.1–3 extensions. Independent press-label review pending; policy designs still noncausal; supply controls not included.

## P3-S05 reviewed extensions

| ID | Finding | Evidence |
|---|---|---|
| A02.4 | [A] Adding refined quotation log changes improves adjusted R² in all six matched-sample pairs (+0.0735–0.3473); all six quote coefficients positive, nominal p<0.002. | [Results](02-price-determinants/A02.4/RESULTS.md) |
| A03.1 | [D] First-week sign robust to alternative pre-windows and mean/median in 2022 and 2023; mixed in 2026. | [Results](03-policy-and-events/A03.1/extensions/policy-robustness/RESULTS.md) |
| A03.2 | [D] 288 gross/net/tax contrasts pass coverage; 2026 relative gross changes highly sensitive to pretrend extrapolation. | [Results](03-policy-and-events/A03.2/extensions/policy-robustness/RESULTS.md) |
| A03.3 | [D] 84 certified first decisions → 55 covered quote anchors, six overlap-flagged; 21 isolated directional anchors (17 increase, four decrease). | [Results](03-policy-and-events/A03.3/extensions/opec-event-windows/RESULTS.md) |
| A03.4 | [P] TF-IDF balanced logistic improves held-out agreement with rule labels: macro F1 .3227→.5865; accuracy .9380→.9594. | [Results](03-policy-and-events/A03.4/RESULTS.md) |

125 figure triples, 198 econometric specifications (186+12), 60 ML holdout evaluations and 450 validation evaluations across the market branch. All 15 planned market analyses have reviewed scoped results; not all identification or semantic-validation ambitions achieved. S05 exact artifact import and cumulative committed-byte verification PASS in 2e21704; A07 joint synthesis pending.

## Market closure — 2026-12-11

15/15 scoped analyses reviewed; A00 complete. All six archives (610 files, 28 manifests, 576 manifest artifacts, 125 figure triples) verified against the fetched remote commit `2e217045e9ea921d0042c39ffabdf4eccec75fab`; owner exit code 0. Market analytical and artifact delivery work complete. A07 joint review/merge remains open. Scientific limits above remain unchanged.

## Advanced discovery — P3-S06

- A08.1: Market regimes and anomalies — IMPLEMENTED, no measured results yet.
- A08.2: Cross-domain lag discovery — IMPLEMENTED, no measured results yet.
- A08.3: Oil supply sensitivity — IMPLEMENTED, no measured results yet.
- A08.4: Synthetic fiscal benchmarks — IMPLEMENTED, no measured results yet.

## S06 reviewed advanced discovery

- [A08.1](08-advanced-discovery/A08.1/RESULTS.md): [D] Two exploratory regimes; March–October 2026 assigned to C0, January–February C1. Core counts C0=23/C1=49, extension 8/2. PCA explains 68.59% in two components; silhouette .339; COVID-exclusion ARI .869, block-balancing ARI 1.
- [A08.2](08-advanced-discovery/A08.2/RESULTS.md): [P] Zero of 20 link/model combinations meet the predeclared stable-positive gate. Ridge BEV share change→petrol demand change: validation mean gain +1.88%, 2025 +5.47%, 2026 −22.73%.
- [A08.3](08-advanced-discovery/A08.3/RESULTS.md): [A] Original Eurostat direct Russian crude import share peaks at 30.87% Nov 2022; reported zero Dec 2022–Aug 2026. Emergency-stock lag coefficient negative for both fuels in core and extended models.
- [A08.4](08-advanced-discovery/A08.4/RESULTS.md): [D] All-donor benchmark gross post gap 2022 petrol −21.21/diesel −25.14 cent/L; 2026 −9.33/−5.95. 2026 donor-set diesel range −29.56 to +.85.

Four additional reviewed analyses, 17 figure triples, 24 econometric specifications and 100 paired ML scores. All 85 archive files/80 manifest artifacts verified, publication PASS at 495ae6e. 19 market analyses, 142 figure triples, 222 econometric specifications (not independent experiments). No new causal/operational forecast claim.

S06 archive import (85 files) and push PASS at `495ae6e876568353e8d85cbe9d097aa6dc675dfe`; 80/80 declared artifact paths and sizes independently reconciled against remote tree. Remote byte-for-byte recomputation not performed for this extension. Original six-archive committed-byte gate remains valid.
