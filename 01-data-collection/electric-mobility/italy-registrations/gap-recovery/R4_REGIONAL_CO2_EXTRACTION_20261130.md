# UNRAE R4 — selected regional and CO2-channel tables

**Historical S06 checkpoint, 2026-11-30; subsequently certified in [R4 S09](CERTIFICATION_R4.md).** [R3 S09](CERTIFICATION_R3.md) · [Frozen contract](recovery_20261130/r4_contract.json).

## Sources and native coordinates

Reuse exact R3 review archive (private Release asset 812472192, 89,050,817 bytes, SHA-256 in contract). All 31 manifest members verified; selected nine original PDF bytes independently hashed. Nine pages rendered and inspected. No new acquisition, no OCR, no inference from graph heights.

| Book variant prefix | PDF page | Years | Positions |
| --- | ---: | --- | ---: |
| 227b92e9 / f9fb3191 (2019 variants) | 32 each | 2018–2019 | 210 |
| dd513b63 (2020) | 35 | 2018–2020 | 147 |
| c2287c2a (2021) | 40 | 2019–2021 | 189 |
| 90416d21 (2022) | 40 | 2019–2022 | 252 |
| ee4241fe (2023) | 45 | 2019, 2022–2023 | 189 |
| ecd32674 (2024) | 45 | 2019, 2023–2024 | 126 |
| fecbc861 (2025) | 47 | 2019, 2024–2025 | 126 |
| 6dca7b66 (October 2026 combined report) | 3 | October and Jan–Oct 2026 | 396 |
| Total | 9 pages / 11 tables | distinct publication vintages | 1,635 |

Each regional table contains all 20 regions and the published national total. Counts, shares and changes retain their native column meanings. Geo=IT is the enclosing national market; original region name is in label, with explicit book_regional_all_fuels scope and regional metric. These are all-fuel registrations, not regional EV counts or residence-based demand. Two distinct 2019 variants contain equal regional table values; preserve their original physical positions without interpreting them as independent measurements.

CO2 matrices contain 11 printed band/aggregate labels × 12 channel/period columns × count/share/change. Keep October vs Jan–Oct separate; change compares 2025. The <=60 band is an overlapping subtotal, not an extra category; n.d.* explicitly means WLTP data unavailable. Zero-emission band is a reported band, not a powertrain label. One original blank: October 1–20 g/km, NBT count. Preserve NULL even though displayed share is 0.0 and arithmetic residual of present cells is zero. Combined report first-publication date remains unverified, not inferred from 31 October data cutoff.

## Extraction QA

1,634 numeric positions, one blank. Every numeric token and bbox matched an independent sorted native word extraction; explicit column anchors for ragged CO2 row. 357 regional share, 231 regional change and 131 CO2 share checks all within printed rounding. 23 regional sum, 24 CO2 column sum and 22 CO2 row sum checks: all present-value residuals zero; three checks include absent cell, not evidence of a printed zero. 124 regional count semantic key revision groups; exact competing values preserved in QA. Two complete deterministic replays identical on all three exports. Local R3/R4 key check: 2,565 distinct IDs and physical coordinates across 12 contributing PDF hashes; no collisions. Width, decimal and period checks pass on local R4 exports.

## Integration and outstanding scope

Same 035/036 and provenance tables; four R3 snapshots reused and five new snapshots, including one with unknown date. Expected 53,320 observations and 211 report snapshots, 25 unknown dates and 12 still-unused original PDFs; current certified baseline remains 51,685/206. SQL runner loads baseline, R3, R4 separately, verifies exact field equality twice and zero second inserts for each, unchanged 464-row monthly view, lineage, invalid negative count rollback and 40 Ember/80 MASE pairs. No new table or DDL. Full preflight with repository baseline and real SQL remain owner-side pending. Handoff downloads the exact existing private Release again and publishes candidate only after SQL PASS; does not re-upload originals.

Nine missing historical monthly fuel observations and 21 unresolved original publication hints unchanged. Other province, emissions history, model, stock and fuel-specific graphs, all 43 original textless pages and unselected tables remain review targets. R4 is a selected scope, not exhaustive recovery. No new S09 claim or permanent database.
