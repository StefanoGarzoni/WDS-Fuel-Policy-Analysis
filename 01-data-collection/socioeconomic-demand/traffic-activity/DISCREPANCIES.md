# Discrepancy Register — traffic-activity

**Audit status: NOT YET COMPLETED.** No claim of zero discrepancies is made merely because this file is empty.

| Issue ID | Source observation / period | Field | Original | Verified replacement | Evidence URL | Status |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — | Initial placeholder superseded by evidence/dispositions below |

## Resolution protocol
1. Record discrepancies from source reconciliation, duplicate keys, unit/period mismatch, source revisions or invalid values.
2. Distinguish **suspected** from **independently verified**; link dated primary evidence and record exact affected key and original value.
3. Do not alter immutable files in `raw/`. Apply only reviewed, exact-key corrections to derived data via an auditable correction manifest or script.
4. Keep unresolved data clearly flagged; exclude it from affected analysis where necessary.
5. Confirm the fix with a new quality report and regression test.

- TA-A01: ANAS average daily traffic and IMR, concession motorway vehicle-km, road freight tonnes/tonne-km/vehicle-km and forecasts are distinct; no inferred levels or double aggregation. TA-A02: November 2015 PANAMA shapefile is a single-month snapshot. Historical CNIT coverage and ANAS archive availability pending. Reuse existing ACI/fuel/macro facts, not duplicated CNIT report copies. See [batch](../TRAFFIC_TOURISM_BATCH_20261205.md).

- TA-A03: R1 MIT Q2 2024 alternate report available; irrelevant article excluded. ANAS old index HTTP 404 and TGM resource HTTP 503; R2 direct PDF/CKAN recovery staged, rights review pending. [Audit](../TRAFFIC_TOURISM_R2_20261205.md).

- TA-A04: both Eurostat matrices independently verified; CKAN 503 persists on all 3 requests. Nine acquired ANAS PDFs all marked internal use; exclude originals and dependent facts from redistributable/certified scope until rights clarified. MIT/CNIT table-level review pending. [R3](../TRAFFIC_TOURISM_R3_20261206.md).

- TA-A04: 260 printed road percentage cells from 8 tables of 4 MIT reports; 85 candidate comparison keys, 17 discordant across editions. Source variants preserved, no automatic revision selection or level reconstruction. [Review](../S05_MIT_ROAD_SUMMARY_20261206.md).

- TA-A05: [road supplement](../S06_ROAD_SUPPLEMENT_AND_FIXED_PC_INPUTS_20261206.md): 573 equal cross-edition CNIT keys, 645 distinct keys; preserve original publications without summing. Five reported total/component differences of one unit of printed scale retained; eight MIT table 3.1 unit-conflict positions excluded from analytical use; 16 stock/share context positions not imported as duplicate ACI facts. Local selected normalization PASS; canonical SQL and overall audit pending.

[Road rights disposition R2](../CAT4_ROAD_RIGHTS_R2_20261207.md): two CNIT historical PDFs and 326 pre-2009 positions held; seven PDFs and 1131 road supplement positions staged for publication and canonical SQL (81149 document positions total). Original statistical evidence archive verified on Git. Owner R2 pending; no S09 increment.


## S09 disposition — 2026-12-08

Keep native freight and printed road metrics/units/network and benchmark distinct; quarter and YTD not equivalent. 17 summary comparison-key disagreements and six later report differences retained, eight unit-conflict and 16 stock-context cells excluded from candidate view. 120 IT quarterly slots among nonempty freight series, other countries 222 quarterly and 24 annual missing slots; earlier 2020–2021 MIT gaps not claimed filled. 9 ANAS and 2 CNIT rights holds plus 326 derived historic positions and third-party AISCAT annexes excluded from certified publication.

[Certificate](CERTIFICATION.md), [shared evidence](../CAT4_S09_CERTIFICATION_20261208.md). Restrictions on analytical use, not corrections of original values.


## M2 unit reconciliation — 2026-12-08

The eight held MIT Table 3.1 mileage values match ISTAT 2021 Prospetto 1; correct scale is million vehicle-km, not the printed MIT thousand. Original MIT records remain held. The ISTAT primary report (published 2025-06-05) and new 2023/updated 2021 release (published 2026-09-04) are candidate primary source vintages. [Review and exact printed candidate values](../../gap-audit/M2_OWNER_ALERTS_REVIEW_20261208.json). Original-byte acquisition and replay pending; no S09 increment, no new DDL, no duplication of ACI stock. MIT Q3 2021 original acquired but plotted weekly curves not reconstructed as data; explicit narrative percentages are contextual only.


## M2 original replay — 2026-12-08

[Primary ISTAT mileage review](../../gap-audit/M2_MILEAGE_REVIEW_20261208.md). Five originals verified, 48 statistical sheets, 4753 exact physical positions, 4559 numeric and 194 explicit dashes. 8/8 first-edition XLSX/PDF rounding matches confirm MIT unit hold; do not overwrite MIT source or sum versions. Revised 2021 and 2023 comparable only on new methodology and compatible classifications. 34 unlabelled positions held in context; 52 Tav 1 generic-view candidates; other breakdowns remain queryable via explicit source dimensions. 2021 fuel-sales adjustment is an endogeneity caveat. Candidate source-specific SQL and remote publication pending; existing scoped S09 unchanged. No new physical table.

Mileage owner additive SQL and publication PASS; prior MIT held rows unchanged. [Review](../../gap-audit/M2_MILEAGE_OWNER_PASS_20261208.md).
