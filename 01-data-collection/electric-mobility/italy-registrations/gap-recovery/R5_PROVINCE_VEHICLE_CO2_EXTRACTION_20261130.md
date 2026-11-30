# UNRAE R5 — province/brand, vehicle fuel and CO2 series

**Historical S06 candidate, 2026-11-30; subsequently certified for the selected scope.** [R5 S09](CERTIFICATION_R5.md). [R4 S09](CERTIFICATION_R4.md) · [Frozen contract](recovery_20261130/r5_contract.json).

## Native source selection

Same 89,050,817-byte private review Release asset 812472192, verified all 31 member hashes and exact selected PDF bytes. Nine already-contributing PDFs; no new originals or snapshots. Rendered all selected table/graph pages and inspected layouts. Native words, explicit coordinates and reported tokens only; no OCR or bar-height estimation.

| Family | PDF locators | Positions |
| --- | --- | ---: |
| MIT province of owner residence × brand, October 2026 | 6dca7b66 pp14–15 | 4,320 |
| Commercial vehicles per fuel | dd513b63 p64; c2287c2a p65; 90416d21 p72; ee4241fe p81; ecd32674 p79; fecbc861 p83 | 432 |
| Industrial vehicles per fuel | same editions pp71/70/77/86/84/89 | 360 |
| CO2 printed chart labels | 227b92e9 and f9fb3191 p35; c2287c2a pp43/66; 90416d21 pp43/73; ee4241fe pp49/82; ecd32674 pp50/80; fecbc861 pp52/84 | 86 |
| Total | 26 PDF pages; 28 table/series blocks | 5,198 |

MIT: 107 distinct province labels + national total, 38 named brand groups + ALTRE + Totale. Explicit rotated header mapping, numeric right-edge anchors, wrapped labels recovered. 404 blank positions, 3,916 numeric. All 108 row and 40 column present-value sums agree; 86 row and 28 column sums contain blanks, **not inferred zeros**. National total 131,921. Source is a MIT table reproduced within UNRAE report, not regional EV counts. Province label in label field, exact header mapping in QA and distinct metric per brand; owner residence explicitly named, not necessarily household residence or demand.

Commercial: 2019–2025; industrial: 2018–2025; source-native printed vehicle scope and edition retained, >3.5t explicit from 2023 in selected industrial headings. ECV subtotal and GNL children not added again. Early industrial source categories/definitions not silently harmonized. Year-specific printed provisional labels retained; 2025 commercial table footnote has no clear year marker, flagged rather than assigning provisional status to a specific year. Eight blank cells and five printed dashes retained. All 334 fuel share and 103 change checks within printed rounding; 37 sum checks zero present-value residual, six partial. 44 commercial and 28 industrial exact-label/period count revision groups recorded, not necessarily like-for-like across changing vehicle definitions.

CO2: 86 printed values, no chart-height estimates. Passenger 2008–2025; commercial 2012–2025, protocol-specific coverage. 2019 Book chart protocol not explicit; do not infer NEDC. Book 2021 explicitly NEDC/WLTP split; later selected charts WLTP. Eight revision groups between WLTP editions; no averaging or concatenating across protocols. Book 2020 graph and remaining historical chart material not selected in this checkpoint.

## QA and integration

4,781 numeric, 412 blank, five dash. Every nonblank coordinate/token independently read back through sorted native word extraction. Two complete replays identical for all three exports. Local R3/R4/R5 7,763 physical positions, 12 snapshot identities, no collisions; width, date, decimal and cell-state checks against 035 passed. Existing 035/036 and provenance reused. Expected combined 58,518 positions, 211 report snapshots, 464 original monthly view rows unchanged; R5 snapshot export header-only. Runner calls frozen R4 preflight, loads baseline, R3, R4, R5 separately, exact readback twice and zero repeat inserts including no R5 snapshot inserts, 40 SQL MIT column aggregates and national total, lineage, negative count rollback, 40 Ember and 80 MASE pairs. At candidate freeze owner real SQL and repository-baseline preflight were pending; both subsequently passed (see R5 S09); full base PDF replay remains final audit work. Handoff downloads exact private Release; no re-upload of originals.

## Residual material disposition

12 unused PDF identities remain (seven Books 2013–18 including two 2013 variants, four press documents and one financing report); exact list in QA. 43 original textless pages: 28 from two Book 2013 variants visually screened, 15 from seven baseline PDFs require original bytes from the base archive (not included in review bundle). The 14 topic panels per 2013 variant cover cover/methodology, buyer sex, territory rankings and buyer geography, body types, used market, exports, turnover, consumer credit, scenario and forecast; not a new exact monthly fuel table. Both variants have same topic sequence; rendered pixels differ at 0.7x in all 14 corresponding pages, so no exact image equivalence or original deduplication claim. Relevant image-only table extraction still open. Full original PDF/page census remains 223/3,719. Nine monthly observation gaps, 21 historic publication hints, 25 unverified contributing publication dates, remaining country/model/stock/price/older fuel charts and unselected tables remain explicit; no exhaustive recovery claim or persistent database.
