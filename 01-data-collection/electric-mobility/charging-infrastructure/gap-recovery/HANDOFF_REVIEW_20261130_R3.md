# EAFO R3 — acquisition handoff review (2026-11-30)

**Partial acquisition; original and workbook inventory independently verified. No additive S09 yet.** [Recovery](README.md) · [Discrepancies](../DISCREPANCIES.md) · [Central register](../../gap-recovery/DISCREPANCIES.md).

## Archive and attempt census

Owner captured `WDS_EAFO_GAP_R3_20261130-105407.zip` under tested base [ae6a225](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/ae6a2258e664a972bea1dc095091073059533b8c). SHA-256 `2c92042ede36ccd08e376af18d9f3ab13271b77bfd768e3ec6bfb6750f960ee3`; CRC and all 32 original object paths, sizes and hashes independently passed; no unlisted ZIP member except manifest. Acquisition stopped on HTTP 429 after 28 of 41 HTML pages, three workbooks and one PDF. 266 chart configurations, 42 new CSV candidate URLs (20 same paths with fresh declared tokens, 22 alternate routes/vintages), zero CSV requests made. None of the 25 exact old URLs recovered. 13 pages not acquired, including the interrupted page (R3 stop log does not retain exact URL). The 42 unattempted CSVs are not failures. No rate-limit bypass. The new ZIP and scripts must be published through owner candidate before claiming retention.

## Workbook inventory (native XLSX XML)

| Publication | Data rows | Native coverage | Findings |
| --- | ---: | --- | --- |
| HDV April 2026 | 33 | 21 countries, two pool-use labels | Unique country/pool-type keys. Sum 373 pools, 2,405 points, 1,225 stations agrees with official HTML; Italy 4/32/17. AFIR 350 kW-compliant operational subset, not all HDV infrastructure. |
| AFIR power-class 2020–May 2026 | 1,229 | EU27, seven AC/DC classes | Unique country/class/year keys, no blank/zero count rows. Missing category rows not zero. Italy sums 11,564 / 21,365 / 30,855 / 41,113 / 58,189 / 70,039 / 78,134 for 2020–26. 2024/25 match prior certified Italy totals; compare all common keys before selecting vintages. 2026 partial. |
| BEV/PHEV fleet through Q1 2026 | 2,147 | EU27, 2008–2026, M1/N1/M2&M3/N2&N3 | Unique country/class/year/drivetrain keys; 271 share positions absent, 288 original numeric share zeros. Preserve native fraction and style, no imputation. |

Workbook SHA-256: HDV `ae10c9baf058d1eeec0f3b8536329c96125beaa78f44621e7fe1057bb2e7f060`; AFIR `65b914a0ea07315bb4f40a826b94012d1a67db521128aa4101be9c154ef8b73f`; fleet `15ec77f89aa096b8d49a4f0cf5967c88dbfb4fc0fa51af4377d1d495b7640e3e`. Original publication labels verified in captured FAQ. No new facts loaded.

## Native HTML data and discrepancy

- Q1 2024 actual-power table: 33 country rows, five numeric fields each; all 66 power/point and power/fleet ratio checks agree within 0.005 (displayed two decimals). Italy 1,493,972 kW / 44,429 points / 534,981 LDV PEV, ratios 33.63 and 2.79. Preserve original comma-decimal tokens and physical HTML cells.
- EU27 tracker: inline chart index 1, 27 country labels and two 27-value series (Target kW and Total power (kW) output). Page says fleet Q1 2026 and infrastructure May 2026. This is a new native source family, despite no CSV configuration.
- Compare all 27 published targets to 1.3 × (M1/N1 BEV) + 0.8 × (M1/N1 PHEV) from the captured workbook. All four fleet keys present for every country; 0/27 exact matches. Italy target 1,047,280.9 kW vs workbook formula 901,212.8 kW, actual as reported 2,904,106 kW. Preserve all original values; do not assert the reason, scale conversion, equivalent fleet vintage or compliance result.
- HDV October/November 2025 and April 2026 publications describe different subsets/measures; not a continuous equivalent series. November 2026 news cites October 2026 charging reference; fleet coverage differs by country. Remaining news/prose, chart configurations and PDF require actual extraction review.

## Reproducible profile and next capture

Reviewer ran native XML/HTML profile twice; output SHA-256 `c08fb712932578ce0791dd13fdcdc90d5e9d9bb9cb98f7737c1ed2573057e3d1`, byte-identical. Profile script SHA `f9cd5d7dafee7f9cf1d1111e4e1ac36c331d2421a3d02916cd903941d8997a7c`. R4 resume script SHA `a2ac6d8087e279b7e0b1a18f7debebde944c61eb1e28f07d7be8e7e83ecf7a66`; offline plan 55 remaining jobs (20 same-path CSV, five priority HDV pages, 22 alternate CSV, eight other pages); mock successful CSV, HTTP 404 and 429 stop/resume passed. Max 20 requests in next handoff, 20-second serial spacing; respect restrictions and resume only when ordinary access available. Owner handoff first publishes exact R3 archive, profile, scripts and historical wrapper, then optionally captures and publishes R4 partial/full archive. Windows wrapper not yet executed. No actual new HTTP attempts or SQL test claimed by reviewer.

Next: verify candidate artifact bytes and R4 manifest, profile all relevant acquired source data, reconcile overlapping keys, select compatible schema/units and perform additive real SQL regression. No scientific or category closure claim.
