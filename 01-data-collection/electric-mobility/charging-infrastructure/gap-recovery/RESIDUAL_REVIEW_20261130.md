# EAFO residual source review — 2026-11-30

**Historical extraction checkpoint; subsequently certified in [Residual S09](CERTIFICATION_RESIDUAL.md).** [R3 additive S09](CERTIFICATION_R3_EXTENSION.md) remains unchanged. [Contract](recovery_20261130/residual_contract.json).

## Offline inventory

Exact R3 archive reopened and verified. 28 HTML pages, 266 original JSON configurations: 150 chart CSV references, 87 map CSV references, one already certified inline tracker, 28 search configurations. Actual HTML parsed again; declared source paths matched the frozen configuration inventory. 313 numeric-containing paragraph occurrences inventoried (not 313 facts). Five distinct binary download links. Map source URLs include tokens; 87 unique paths were omitted by the previous chart-only R4 plan. Compare them with frozen 470 CSV occurrences on owner before declaring a missing source. Same path is not byte/vintage equivalence. No HTTP request made. The previous 25 old URLs and 53 R4 jobs remain open.

One newly identified official link in the November HDV article: [HDV November 2025 XLSX](https://alternative-fuels-observatory.ec.europa.eu/system/files/documents/2025-12/HDV%20data%20November%202025.xlsx). No new binary acquired; next permitted access only after normal rate limit recovery or through publisher contact. No claim of nonexistence.

## Selected exact reported observations

| Source | Positions | Interpretation |
| --- | ---: | --- |
| Five news flashes (July–November publications) | 25 | June–October 2026 monthly reference, five public infrastructure totals/growth and three companion metrics each; registration subset varies 13/12/13/14/13 reporting countries; Belgium incomplete in September. June infrastructure geography from EU context flagged. No full EU registration total claim. |
| October/November 2025 HDV articles | 26 | First EU27 publication 1,512 stations, 1,369 mixed/143 exclusive; publication date only. November Europe 937 locations (313 at least 350 kW, 624 below), 2,988 stations (2,516 mixed, 472 exclusive), country/operator counts. These populations differ from April 2026 compliant workbook. |
| Webinar PDF p30 | 27 | Exact printed 2025 counts; all 27 equal class sums in R3 workbook. 2024 bars have no printed numeric labels; no geometric estimates. |
| PDF p31 | 29 | Printed power ratios, average and target; title per BEV, legend per EV; denominator and observation date unverified, not compliance facts. |
| PDF p32 | 16 | Printed top-five AC/DC/L1-L2 shares and explicit Netherlands DC headline; date unknown. |
| PDF p37 | 13 | Printed EU27 compliant HDV points Dec 2025 1,634 / Jan 2026 2,063 / Feb 2026 2,166; subtitle January conflicts with February chart. Ten printed operator shares undated. |
| Total | 136 | 121 infrastructure, 15 companion; eight source documents. |

June–October published infrastructure counts: 1,170,493; 1,157,551; 1,159,838; 1,176,554; 1,200,802. June-to-July decrease retained, no smoothing. May and earlier news schedules do not provide the equivalent summary table. All 44 PDF pages screened via native text, selected pages visually inspected (no OCR). PDF source locator is page number + reviewed label ordinal, not an original tabular cell. Vehicle charts pp6–24 routed to registration/fleet review; charging price pp33–34 retained for cost review with printed EUR/kW ambiguity; unlabelled chart bars/maps not estimated. Maritime/context slides outside road-infrastructure quantitative scope. Country-level prose and other pertinent printed labels remain inventoried rather than fully normalized; no exhaustive extraction claim.

## Verification and next action

Two final replays byte-identical for three exports, 136 unique physical locators and no overlap with five R3 certified documents/snapshots. Existing 039/040/046 tables reused without new DDL. Offline checks on new rows and workbook match passed; actual baseline replay, SQL and map comparison pending owner. Handoff `WDS_EAFO_RESIDUAL_SQL_HANDOFF.zip` SHA-256 `ab3f76651631997e0294f324d930ac3e2bb9cafb847ca8247a2707db11359649`. Requires PyMuPDF 1.26.7, ODBC18, Docker Linux. Candidate wrapper publishes exact scripts, three exports, comparison, proof and handoff on isolated branch only after real SQL pass. Expected combined 17,560 observations (12,162 infrastructure / 5,398 companion), 483 documents, 449 snapshots, unchanged 952 quarterly view rows. Pending final review; no additional S09 claim or persistent database.
