# A05.3 RESULTS - Ecobonus timing ([D])

## 1. Question
After an Ecobonus change, do monthly BEV/PHEV registrations show a temporary or persistent jump?

## 2. Data and coverage
Italy, Ember monthly counts (= UNRAE), complete 2019-2025; 3 events with complete -6..+6 windows (39 event-months, no missing). Booking opening dates come from `inputs/external_booking_dates.csv` (press sources, not in the DB): 2020-09-01, 2022-05-25, 2024-06-03. Funds for electric cars ran out only in 2024 (CO2 0-20 g/km, on the opening day; MIMIT: under 9 hours, 25,273 bookings). The other two entries have different evidence for the period covered.

| Event | Electric-car funds | Source |
|---|---|---|
| 2020 | Original 2019 fund (0-20 and 21-60 g/km): EUR 111.55 million of 200 left on 9 Nov. Extra DL 104 fund for the same bands: about EUR 4 million of 150 left on 14 Dec | [alVolante 9 Nov](https://www.alvolante.it/news/incentivi-esauriti-fondi-auto-61-e-90-gkm-co2-371087), [14 Dec](https://www.alvolante.it/news/incentivi-auto-esauriti-fondi-2020-si-pensa-al-2021-371599) |
| 2022 | 0-20 g/km: about EUR 127 million unused (reported as cited by the minister in the Chamber) | [Chamber of Deputies, sitting 83](https://documenti.camera.it/leg19/resoconti/assemblea/html/sed0083/stenografico.pdf), [Rinnovabili](https://www.rinnovabili.it/mobilita/automotive/auto-elettriche-2022-italia/), [QuiFinanza](https://quifinanza.it/fisco-tasse/bonus-fiscali/video/stop-incentivi-auto-elettriche-proposta-governo/701092/) |
| 2024 | 0-20 g/km exhausted 3 June | MIMIT, press |

The November and December reports refer to separate 2020 funds. The December report does not establish a closing balance on 31 December. The 2022 balance is corroborated by the parliamentary record.

## 3. Method
METHODOLOGY.md (event windows, YoY share change, Welch intervals).

## 4. Results (`outputs/event_windows.csv`, `event_estimates.csv`, `grant_scenarios.csv`)
- [D] Statutory grant (CO2 0-20 g/km): 4,000 EUR (no scrappage) / 6,000 + 2,000 = 8,000 EUR with scrappage in 2020 (+1,000/+2,000 from 15 Aug 2020); 3,000 / 5,000 EUR in 2022 (price cap 35,000 EUR); 6,000 / up to 11,000 EUR in 2024.
- [D] ECO2020_DL104: BEV registrations averaged 1,601/month in the six pre months (Feb-Jul 2020, pandemic) and 3,839 in months 0..+6 (ratio 2.4); PHEV 1,091 -> 4,016 (3.7x). The pre-window is the lockdown, so this mostly reflects the rebound; seasonally controlled (YoY pp) BEV share changed by -0.96 pp [-5.13, 3.20] and PHEV +1.44 pp [0.24, 2.63].
- [D] ECO2022_DPCM: BEV registrations 4,593 -> 4,364/month (ratio 0.95), PHEV 5,631 -> 5,667; YoY share change fell, BEV -2.64 pp [-4.40, -0.88], PHEV -1.53 pp [-2.45, -0.61]: no jump after the new decree (the pre-window includes a high 2021 base and anticipation is plausible).
- [D] ECO2024_DPCM: BEV registrations 5,236 -> 6,214/month (ratio 1.19; month -1: 3,208), PHEV 4,874 -> 4,280 (0.88). YoY BEV share change +0.47 pp [-1.41, 2.34], PHEV +0.34 pp [-0.18, 0.87]. The jump is not detectable within six months of the effective date; the share rises later (see extension: +1.67 pp at +7..+12, +3.45 pp at +19..+24).
- Sensitivity (excluding partial month 0, -3..+3 window, t0 = first full month) leave the main readings similar (differences within 0.4 pp), except the short -3..+3 window, where ECO2020 BEV flips to +0.93 pp and ECO2022 BEV shrinks to -0.60 pp (n = 3+4 months per event; `event_estimates.csv`).

## 5. Economic meaning
The 2024 allocation sold out on opening day. Monthly registrations cannot reveal how many bookings translated into new purchases or how long deliveries took.

There is no clean, immediate and persistent jump after the three documented changes in the first six months; responses (if any) are delayed and mixed with the booking process, supply and the pandemic. Maximum grant, typical grant, funds and actual take-up are different objects and are not equated.

## 6. Robustness and limits
Few months, descriptive Welch intervals ignoring autocorrelation; mid-month effective dates (exposure 0.23-0.55); bookings opened after the effective date (2020: 2.5 weeks, 2022: 9 days, 2024: 9 days), so month 0 is largely or wholly without bookings; the existing `t0 = first full month` sensitivity coincides with the opening month for 2020 and 2024 and, for 2022, falls one month after it; registrations also lag bookings; ECO2020 confounded by the pandemic; overlap with other measures; no control group.

## 7. Literature
ST036 (DiD of eco vehicles incl. all hybrids vs conventional, 2019 onward: +209,268 eco registrations per year, pre-trend F p = 0.38) uses a broader definition and annual DiD, so it is a benchmark, not comparable to our BEV/PHEV monthly event windows, which detect no immediate jump. ST030 (31 countries: +EUR 1,000 one-time incentive raises BEV registration share by 7.2-7.8% relative) is a cross-country level effect; our grant steps (+1,000 to +3,000 EUR) show no clear change within 6 months. ST044 (regional incentives and NO2 in Italy) is not comparable (different outcome).

## 8. Links
`outputs/*.csv`, `figures/A05.3_fig01..05`, `scripts/`, `outputs/run_manifest.json`, `outputs/ecobonus_event_calendar.csv` (sources: `legal_event_code`, snapshot hashes). 2026: `extensions/2026/RESULTS.md`.
