# EAFO gap recovery

[Dataset](../README.md) · [Discrepancies](../DISCREPANCIES.md).

**R1 partial acquisition verified.** 13 infrastructure pages missing; 250 of 303 discovered CSV URLs missing. Missing HTML and missing CSV are separate.

- Metadata (January 2025) states alternative-fuel infrastructure data available from 2012; verify start/end by country, frequency, indicator and counting regime.
- Default chart exports may show annual or quarterly points; inspect controls and underlying response series for additional monthly or historical views. Preserve original values and revisions.
- [EEA EAFO-derived charging indicator](https://www.eea.europa.eu/en/analysis/publications/sustainability-of-europes-mobility-systems-2026/energy-infrastructure/publicly-accessible-charging-points-by-type-of-charger): candidate independent publication vintage, not independent primary measurement; binary export not yet acquired.
- [CEAP explorer](https://alternative-fuels-observatory.ec.europa.eu/markets-and-policy/policy-support/common-european-access-point/data-explorer): national access sources for targeted recovery; current locations do not establish historical totals.
- Motus-E and Eurostat charging are separate planned datasets; do not silently use them as EAFO values.

After capture: audit manifest and object hashes; enumerate chart/series and all period keys; distinguish absent, explicit null, real zero, and unsupported historical geography; search verified original links for gaps. Record evidence and separate source lineage before deriving any comparison series.

## R2 direct recovery

[recover_eafo_csv.py](recover_eafo_csv.py) reads and validates the exact R1 archive and optional previous recovery ZIPs. Parses public HTML chart JSON `dataset.source` links, requests missing country HTML from the captured index, follows observed target-tracker links, and downloads only missing declared CSV URLs. Sequential default 8-second delay, minimum 5 seconds, HTTP 429 cooldown respecting Retry-After, stops on persistent 429; no identity rotation, concurrent requests or TLS bypass. Preserves response bytes, hashes, original URLs, failures and partial checkpoints. `--plan-only` is offline; `--previous` takes prior recovery ZIPs for continuation. Runtime chart CSVs are not substituted for original HTTP bytes. Owner R2 completed; see results below. Target coverage restricted to EU members and EU aggregate candidate; non-member missing links not automatically errors. Map data already captured separately; other map sources and filters require subsequent inspection.

## R2 result — 2026-11-27

Two verified archives, 34/34 infrastructure pages and 27 member target pages. 466/491 declared URLs acquired plus four map CSVs. 25 missing exact URLs are listed in [candidate manifest](../processed/sql_candidate_manifest.json): 14 HDV and 11 other-graphs comparisons, each returned 404 twice. Extended comparison files are available for all 11 corresponding families but are not claimed byte-equivalent or same-vintage replacements. EU aggregate tracker lacked CSV config. Source metadata identifies 2012 as earliest infrastructure history. Monthly updates do not establish public historical monthly CSV availability; frozen AFIR series is quarterly, latest quarter partial. No verified original monthly export discovered. [EEA indicator](https://www.eea.europa.eu/en/analysis/publications/sustainability-of-europes-mobility-systems-2026/energy-infrastructure/publicly-accessible-charging-points-by-type-of-charger) is a different EAFO-derived vintage, not substituted. No further repetitive 404 acquisition; retain explicit gaps and revisit on new primary evidence.

**S09 closure (2026-11-29):** [certificate](../CERTIFICATION.md) covers the frozen 470 CSV occurrences only. Missing HDV/comparison URLs, unverified actual installed power, monthly historical detail and undated comparisons are not resolved by certification. Keep both original archives and derived export hashes in durable storage; revisit gaps only with new source evidence.


## R3 — targeted independent recovery (2026-11-30)

New official evidence: [FAQ downloads](https://alternative-fuels-observatory.ec.europa.eu/general-information/frequently-asked-questions) expose HDV April 2026, AFIR power-class 2020–May 2026, and fleet/share workbooks. [HDV April publication](https://alternative-fuels-observatory.ec.europa.eu/general-information/news/april-2026-heavy-duty-vehicle-charging-data-published-eafo) reports 373 locations, 2,405 points, 1,225 stations in 21 countries; [first HDV publication](https://alternative-fuels-observatory.ec.europa.eu/general-information/news/new-public-hdv-recharging-infrastructure-data-now-live-eafo) says latest-vintage updates rather than historical series. [Q1 2024 power analysis](https://alternative-fuels-observatory.ec.europa.eu/general-information/news/eafo-analysis-trends-ev-charging-infrastructure-across-europe) provides actual total power output, points and LDV PEV fleet by country. Fresh comparison, national HDV, EU target tracker, map and monthly-news pages are targeted. Do not conflate pools, stations, points, reference months and vintage. EEA-derived indicator remains a separate candidate; no verified direct export in this checkpoint.

[acquire_eafo_r3.py](acquire_eafo_r3.py) reads both GitHub originals, checks the frozen 666 references / 470 CSV / 25 missing census and captures fresh public pages, explicit official workbooks/PDF and newly declared relevant CSV routes only. Old exact URLs retried at most once if freshly redeclared. Sequential delay >=5 seconds, no bypass; 403/429 stops with partial evidence. Captures inline JSON configurations without executing code, original response bytes, headers, hashes and URL/status. Alternative publication or new token is not evidence of equality to the previous vintage. Run with Python 3.11+ `--repo <fresh checkout> --out <new-directory>`; `--plan-only` checks baseline without network; `--self-test` runs parser fixtures. Network download from reviewer environment blocked by DNS; owner capture required. Code reviewed, embedded fixtures not yet executed on owner. No new data or DDL claim yet.

## R3 partial result — 2026-11-30

[Handoff review](HANDOFF_REVIEW_20261130_R3.md): 32/32 original objects and archive integrity independently verified. Three workbooks, 28 HTML pages, one PDF; 429 stopped before any of 42 CSV requests. New native power data: 33 Q1 2024 table rows, 66/66 ratio checks; EU27 tracker 27 actual + 27 target values, dated fleet Q1 2026/infrastructure May 2026. Fleet-workbook formula differs for all 27 reported targets; preserve both. R4 bounded continuation and original retention pending owner branch. No new S09 yet.

## R4 and selected extension — 2026-11-30

[R4 / extraction review](R4_AND_EXTRACTION_20261130.md): two fresh HDV URLs 404, Greece 429; no new objects, 53 candidates remain. R3/R4 originals and scripts now pinned in GitHub ([manifest](recovery_20261130/r3_r4_archive_manifest.json)). New selected normalization candidate: 5,841 physical positions / five documents; three identical replays. 1,113 native shares require wider companion precision, proposed 046. Real SQL and remaining offline material review pending; frozen S09 unchanged.

## Additive S09 — 2026-11-30

[Certificate](CERTIFICATION_R3_EXTENSION.md) · [SQL evidence](recovery_20261130/extension/sql_integration_evidence.json) · [Review](recovery_20261130/extension/s09_review.json). 5,841 selected new observations, 17,424 combined; exact readback twice, zero reinsert, 046 applied twice, 952-row quarterly regression PASS. 143/153 comparable annual totals agree, ten residuals, eight previous NULL totals with separate workbook sums; 32/32 Q1 2024 counts agree, Malta new 101 vs NULL. Preserve distinct vintages. Remaining offline extraction next; no further direct requests now.

## Residual offline review — 2026-11-30

[Review](RESIDUAL_REVIEW_20261130.md) · [Contract](recovery_20261130/residual_contract.json). 28 HTML, 266 configurations, 44 PDF pages inventoried; 136 selected literal observations from eight documents, 27/27 printed 2025 totals match workbook. Two final replays identical. 87 map URLs require comparison with frozen corpus; November HDV workbook link identified but not downloaded. No new HTTP requests. Real SQL and final recovery disposition pending; existing 17,424 certified observations unchanged.

## Selected residual S09 and round disposition — 2026-11-30

[Certificate](CERTIFICATION_RESIDUAL.md) · [Final round disposition](RECOVERY_DISPOSITION_20261130.md) · [SQL proof](recovery_20261130/residual/sql_integration_evidence.json) · [Review](recovery_20261130/residual/s09_review.json). 136 additional literal positions, 17,560 combined. All fields twice, zero reinsert, full 952-row quarterly regression, both mutation rollback checks. Map reconciliation: 87 paths, zero exact URLs, four path matches, 83 new paths vs original CSV corpus. Current selected round complete; source restrictions and incomplete extraction carry forward to final category audit. No further direct requests now.
