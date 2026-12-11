# Research design — Phase 3

2019–2025 core; pre-2019 historical comparisons and 2026 extension only with explicit coverage. Italy primary, DE/FR/ES comparators. Analytical backup `c99e4b9c40880527672db86fe2a6bcccbca91ccbc955f7f2717287a3505993d1`. [Literature synthesis](../02-literature-review/SYNTHESIS.md). P0 priority, P1 conditional. All hypotheses are open; correspondence is not an exact replication unless inputs and identification match.

| ID | Priority | Why / research question | Data | Method / how | Phase 2 |
|---|---|---|---|---|---|
| [A00](market-common/) / [colleague](colleague-common/) | P0 | Estrazione e QA | MIMIT, MASE, Oil Bulletin, Brent, ECB, eventi | Chiavi, copertura, momenti, provenienza; pannelli riutilizzabili | Supporto a tutte le repliche |
| [A01.1](01-market-eda/A01.1/) | P0 | Prezzi, stagionalità e volatilità | MIMIT daily/monthly, MASE | Serie, variazioni annuali, stagionalità detrended e volatilità giornaliera; baseline descrittiva | ST004, ST038 |
| [A01.2](01-market-eda/A01.2/) | P0 | Differenze territoriali | MIMIT monthly + crosswalk OPT07B | Prezzi regionali/provinciali, dispersione, coverage; confini storici non armonizzati | ST043 (alternativa aggregata, non replica) |
| [A01.3](01-market-eda/A01.3/) | P0 | Marchi e modalità di servizio | MIMIT weekly_brand, daily | Differenziali self/served e confronti top brand entro provincia-settimana-carburante-servizio; non causali | ST023 (contrasto aggregato), ST043 |
| [A01.4](01-market-eda/A01.4/) | P0 | Confronto europeo | Oil Bulletin | Livelli lordi/netti IT DE FR ES, gap e copertura settimanale | ST033, ST038, ST020 |
| [A01.5](01-market-eda/A01.5/) | P0 | Composizione prezzo | MASE monthly | Netto, accisa, IVA; quote e variazioni in cent/l | ST001, ST023, ST007 |
| [A02.1](02-price-determinants/A02.1/) | P0 | Correlazioni e ritardi | MASE, Brent, ECB, Oil Bulletin | Differenze/log-differenze, lag calendario; correlazione non causale | ST001, ST033, ST004, ST038 |
| [A02.2](02-price-determinants/A02.2/) | P0 | Regressioni e pass-through | MASE, Brent, ECB | DL/ARDL, HAC; ECM solo con diagnostica di cointegrazione | ST001, ST033, ST032 |
| [A02.3](02-price-determinants/A02.3/) | P0 | Asimmetria | MASE, Brent, ECB | Shock positivi/negativi, coefficienti cumulati e Wald; frequenze e periodo | ST004, ST032, ST001, ST033 |
| [A02.4](02-price-determinants/A02.4/) | P1 | Wholesale e margini | Quotazioni, margini, supply Eurostat | Serie omogenee per unità/grade; copertura e regressione incrementale | ST021 (proxy), ST001 |
| [A03.1](03-policy-and-events/A03.1/) | P0 | Accise e pass-through | MIMIT daily, MASE, Oil Bulletin, policy timeline | 2022, ripristino 2023; 2026 estensione; finestre e controfattuale | ST023, ST005, ST042 |
| [A03.2](03-policy-and-events/A03.2/) | P0 | Politiche europee | Oil Bulletin, fonti fiscali | Design comune settimanale e pretrend; sussidi distinti da tagli accise | ST020, ST042, ST005 |
| [A03.3](03-policy-and-events/A03.3/) | P0 | Sanzioni e OPEC | Policy events, OPEC, Brent, MIMIT | Finestre non sovrapposte, disponibilità e confondenti; associazioni | ST004, ST038 (contesto) |
| [A03.4](03-policy-and-events/A03.4/) | P1 | Comunicati NLP | Official press | Classi validate su campione; coverage dal 2022, no GDELT | Estensione originale, nessuna replica diretta |
| [A06.3](06-machine-learning/market/A06.3/) | P0 | Benchmark prezzi | Pannelli A00–A03 | Baseline lineare/regularizzata e alberi, split cronologici; spiegazione non forecasting | ST038, ST040 (protocollo) |
| [A06.4](06-machine-learning/market/A06.4/) | P0 | Interpretabilità prezzi | A06.3 | Permutation/ablation e SHAP se stabile; non causalità | ST038, ST040 (estensione) |
| [A04.1](04-fuel-demand/A04.1/) | P0 | Consumi e stagionalità | MASE demand | Serie, variazioni e stagionalità | ST016 |
| [A04.2](04-fuel-demand/A04.2/) | P0 | Elasticità domanda | MASE demand/prices, controlli | Log-log/dinamica, HAC e sensibilità | ST007, ST016, ST050 |
| [A04.3](04-fuel-demand/A04.3/) | P1 | Tasse vs mercato | MASE components/demand | Confronto elasticità, anticipazioni | ST007, ST050 |
| [A05.1](05-ev-adoption/A05.1/) | P0 | Evoluzione EV | Ember, UNRAE | Quote BEV/PHEV, denominatori e vintage | ST026, ST036 |
| [A05.2](05-ev-adoption/A05.2/) | P0 | Prezzo e EV | Ember, MASE/Oil Bulletin | Panel, lag e controlli | ST026 |
| [A05.3](05-ev-adoption/A05.3/) | P0 | Ecobonus | Incentivi, bookings, UNRAE | Scenari, date e finestre; non causalità automatica | ST036, ST030, ST047 |
| [A05.4](05-ev-adoption/A05.4/) | P0 | Ricarica e EV | EAFO, Ember | Panel trimestrale, AC/DC, coverage | ST048, ST026 |
| [A05.5](05-ev-adoption/A05.5/) | P0 | Costi per 100 km | Prezzi elettricità, MIMIT charging, MASE | Scenari e break-even, non TCO | ST026, ST047 |
| [A05.6](05-ev-adoption/A05.6/) | P1 | Territorio EV | ACI, Motus-E, reddito | Copertura regionale e associazioni | ST011, ST044, ST048 |
| [A06.1](06-machine-learning/colleague/A06.1/) | P0 | Benchmark domanda/EV | A04/A05 | Split temporali, baseline, alberi | ST040 (protocollo) |
| [A06.2](06-machine-learning/colleague/A06.2/) | P0 | Interpretabilità domanda/EV | A06.1 | Ablation e importanza fuori campione | ST040 (estensione) |
| [A07](07-scientific-synthesis/) | P0 | Sintesi e merge | Tutti gli output accettati | Confronto letteratura, limiti, figure e claim | Tutti gli studi pertinenti |

**Limits:** station-level designs (ST023/ST005/ST043), foreign station controls and proprietary quotes are not available in Analytical. No exact replication claim. No GDELT. Same-period explanation is not a forecast. See per-analysis methods for exclusions and actual sample.

**Ownership:** A01–A03 and A06.3–4 Stefano; A04–A05 and A06.1–2 colleague; A00 in separate common folders; A07 joint. All methods are planned, subject to actual coverage and diagnostics.

**2026 scope clarification (2026-12-11):** [EXTENSION_2026.md](EXTENSION_2026.md). 2019–2025 remains reference; 2026 mandatory where certified comparable observations exist, with matched YTD and extended model windows. No partial annual comparison.

P3-S02B operational method: matched 2026 YTD coverage and calendar-aware dynamic robustness are implemented in [EXTENSION_2026.md](EXTENSION_2026.md). Results pending runtime and scientific acceptance.

2026 coverage refinement: matched national month-day sensitivity (271 days), observed-month territorial/service estimates and 36 common complete brand ISO weeks. See extension scope and decisions P3-D22–24.

P3-S03 baseline implementation uses certified Italian effective dates, literature-sourced comparison boundaries, descriptive daily/weekly contrasts and monthly sanctions/OPEC associations. See A03.1–3 individual methodology files. Stronger causal identification and daily OPEC event windows require additional evidence; results pending.

P3-S04: ten market-price series, identical samples and chronological validation, six model families, test 2025–available 2026. A06.4 exact finite-background grouped Shapley, ablation and permutation sensitivity. Explanatory prediction, not operational forecast. See A06.3/A06.4 methods. Results pending.

P3-S05 targeted closure: A02.4 refined quotation incremental association and native margins; A03.1/2 sensitivity; A03.3 nonoverlapping OPEC quote windows; A03.4 rule-label NLP and separate independent review sample. No new data acquisition or causal claim. See local methods.

## Advanced discovery (P3-S06)

A08.1–4: A08.1 Market regimes and anomalies; A08.2 Cross-domain lag discovery; A08.3 Oil supply sensitivity; A08.4 Synthetic fiscal benchmarks. Separate exploratory results, not causal claims; 2026 remains a projection/stress window or source-specific extension. See [methods](08-advanced-discovery/README.md).
