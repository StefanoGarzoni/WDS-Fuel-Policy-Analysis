# UNRAE R6 — fuel demand, mileage and historical CO2

**S06 selected normalization candidate, 2026-11-30; real SQL pending.** [Current R5 S09](CERTIFICATION_R5.md) · [Frozen contract](recovery_20261130/r6_contract.json).

## Native source selection

Pinned R3 review archive, asset 812472192. Reviewer independently verified the reattached archive SHA-256, CRC and all 31 member identities; GitHub Release metadata matches. Selected pages rendered and visually inspected. Native printed words and coordinate anchors only, no OCR or bar-height estimation. Nine existing contributor PDFs, no new originals or snapshots.

| Family | PDF locators | Positions |
| --- | --- | ---: |
| Fuel consumption levels and printed year-on-year changes | 227b92e9 p37; f9fb3191 p37; dd513b63 p40; c2287c2a p46; 90416d21 p46; ee4241fe p52; ecd32674 p53; fecbc861 p55 | 114 |
| Circulating passenger-car mileage and printed changes | cf624f91 p25; 227b92e9 p38; f9fb3191 p38; dd513b63 p41 | 48 |
| Passenger-car annual fuel consumption per vehicle and printed changes | cf624f91 p25 | 9 |
| Historical CO2 weighted mean, 2008–2012 | cf624f91 p22 | 5 |
| Total | 13 PDF pages; 14 table/series blocks | 176 |

## Scope and reconciliation

- National fuel consumption in thousand tonnes (MISE/MASE as credited), not pump prices, passenger-only litres or registrations. Exact printed levels and growth labels remain vintage-specific. Selected annual observations span 2008 and 2016–2025; missing intermediate years are not interpolated.
- Passenger mileage: Unione Petrolifera values for 2000, 2012, 2016–2018 (2018 explicitly estimated); NCBS for 2000, 2017, 2019. Keep provider-specific scopes; no splicing or claim of directly comparable denominators. The 2019 Book index says new cars, but the chart commentary explicitly describes circulating cars. Use the chart's population with the conflict recorded.
- 2012 per-vehicle consumption table is litres/car/year for the circulating passenger fleet, not litres/100 km. 2012 CO2 table is g/km for new registrations; measurement protocol not printed, not inferred.
- 34/34 percentage comparisons within displayed rounding; 15 exact scope/metric/label/year revision groups (12 national fuel levels, three Unione Petrolifera mileage levels). Preserve both 2019 PDF variants, not independent samples. No data replacement or averaging.

## QA and integration

176 numeric cells; two clean PyMuPDF 1.26.7 replays match all three frozen export hashes. 176 unique physical coordinates and cell IDs. All 58,518 certified prior CSV rows reviewed for table-key disjointness. Extension schema validation and five negative cases passed; Python compilation and handoff ZIP CRC passed. No Docker/SQL Server in reviewer environment. Owner real SQL required: joint baseline/R3–R6, 58,694 observations / 211 snapshots, double exact readback, zero reinserts, 51 R6 grouped SQL checks (technical checksums only), 40 MIT aggregates, 464 original view rows, 40 Ember / 80 MASE pairs and rollback. Existing 035/036 schema unchanged.

The frozen handoff package contains the normalizer, SQL runner and owner wrapper; its SHA and each script/export SHA are pinned in the contract. Owner wrapper publishes exact package, scripts, exports and real SQL evidence on an isolated candidate branch after PASS. The current certified main scope remains R5; S09 review/integration follows.

## Remaining recovery

223 acquired PDFs / 3,719 pages, 211 contributors, 12 unused PDFs, nine monthly observation gaps, 21 unresolved publication hints, 25 unverified contributing publication dates. No new historical gap claimed closed. The owner wrapper separately prepares a seven-original-PDF review bundle for the 15 baseline textless pages, retrieving the exact pinned original archive (asset 811775968 or hash-verified cache). Original bytes already retained in GitHub; the bundle is a review transport only. 28 other textless pages screened by topic only. Remaining supplementary material, full baseline PDF replay and integrated build/backup/restore stay open.
