# A05.1 RESULTS - BEV/PHEV evolution, Italy vs Europe ([D])

## 1. Question
How fast did the plug-in share of new registrations grow in Italy in 2019-2025 and how does it differ from Germany, France and Spain?

## 2. Data and coverage
Ember monthly flows, 4 countries x 84 months = 336 rows, no missing values; UNRAE Italy 84 months (PHEV/All) and 66 months (BEV/EV, from 2020-07).

## 3. Method
METHODOLOGY.md.

## 4. Results (`outputs/registrations_annual.csv`, `country_gap.csv`, `source_reconciliation.csv`)
- [D] Italy: BEV share 0.55% (2019) -> 6.17% (2025); PHEV 0.36% -> 6.46%; BEV+PHEV 0.90% -> 12.63% (+5.11 pp vs 7.52% in 2024). 2025 volume 1.54 M registrations (BEV 94,973; BEV registrations +43.9% in 2025).
- [D] Italian EV share was flat in 2022-2024 (9.29% in 2021, 8.78, 8.61, 7.52%): BEV share 4.59% (2021) -> 4.18% (2024) while PHEV fell from 5.07% to 3.34% (2022-2024) before the 2025 rebound after the 2024 Ecobonus.
- [D] Gaps 2025 (Italy minus comparator, pp of BEV share): vs Germany -12.9, vs France -13.7, vs Spain -2.6; BEV+PHEV: -17.3, -13.9, -6.7. In 2019 the gaps were small (-1.2, -1.4, -0.2 pp BEV): the gap opened because Germany/France grew faster in 2020-2022. Spain is the closest comparator.
- [D] Comparators 2025: BEV 19.08% DEU, 19.90% FRA, 8.75% ESP; BEV+PHEV 29.97%, 26.49%, 19.30%. Germany's PHEV share fell from 13.66% (2022) to 6.18% (2023) (end of German PHEV subsidy is plausible but not tested here).
- [D] Ember vs UNRAE (Italy): All, BEV, PHEV and BEV+PHEV counts are identical in every one of 84 / 66 / 84 / 66 overlapping months (max difference 0, share difference 0 pp). The two series are therefore not independent evidence: Ember's Italian monthly counts coincide with UNRAE's. PHEV+REx perimeter differences could not be examined because no difference exists.

## 5. Economic meaning
Italy started from a similar low base but the plug-in share did not follow the German/French trajectory; the PHEV share is a large part of Italian adoption in 2021-22 and 2025. Flow shares can also move because total registrations change (Italy: 1.92 M in 2019, 1.54 M in 2025).

## 6. Robustness and limits
Ember vintage check passed (second vintage identical). Registrations are flows, not stock. Italy's UNRAE BEV series starts in 2020-07. No statement about causes.

## 7. Literature
Context for ST026 (EU-27 determinants of EV adoption) and ST048; no replication in A05.1.

## 8. Links
`outputs/*.csv`, `figures/A05.1_fig01..05`, `scripts/run_a051.py`, `outputs/run_manifest.json`. 2026: `extensions/2026/RESULTS.md`.
