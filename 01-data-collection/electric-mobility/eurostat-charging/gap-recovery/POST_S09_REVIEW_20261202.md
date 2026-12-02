# Eurostat charging — bounded post-S09 review (2026-12-02)

**P01 complete, P02–P04 acquisition pending.** [Frozen national certificate](../CERTIFICATION.md) · [Raw cube audit](post_s09_audit.json) · [Collector](collect_post_s09.py).

Independent census of the two Git-published raw JSON-stat cubes, decoding all 4,270 native coordinates: 1,667 numeric, 2,603 missing, 129 genuine zeros, no negative values or physical duplicates. Prior QA retains 158 equal overlapping totals and 28 arithmetic residuals, 22 fractional Swiss count values and two flagged missing values. These are not new independent observations or source corrections.

| National point totals (both cubes agree on this target) | Numeric years 2019–2025 | Missing |
| --- | ---: | --- |
| Italy | 2/7 | 2019–2023 |
| Germany | 6/7 | 2025 |
| France | 5/7 | 2019–2020 |
| Spain | 6/7 | 2019; six available values flagged i |

Total 19/28 distinct country-year keys. Spain's imputation flags, original decimals, stock definitions and residuals retained. Italy AC >22 kW 737→18,457 (2024→2025) is a source classification discontinuity candidate, not proof of an error. Bounded public search confirms the official national browser still reports 2019–2025 and October 2026 update dates; no independently verified compatible revision or historical fill identified. Refresh both official full cubes once and compare exact keys and source metadata. Do not treat EAFO/Motus-E or regional experimental totals as equivalent national backfill. No pre-2019 national collection.

## Material complementary scope

Official [regional charging statistics under development](https://ec.europa.eu/eurostat/web/statistics-under-development/topics/recharging-points), [road infrastructure methodology](https://ec.europa.eu/eurostat/cache/metadata/en/road_if_esms.htm) and [regional transport methodology](https://ec.europa.eu/eurostat/cache/metadata/en/tran_r_esms.htm) identify the following material sources. Acquire full unfiltered originals, then inspect actual dimensions, period, NUTS vintages and units before normalization.

| Dataset | Purpose |
| --- | --- |
| [road_if_rchtot](https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchtot) | Regional recharging point counts by access |
| [road_if_rchcat](https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchcat) | Power classes and access |
| [road_if_rchtrat](https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchtrat) | Average/maximum travel time between recharging points |
| [road_if_rchden](https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchden) | Regional density by access |
| [tran_r_evehst](https://ec.europa.eu/eurostat/databrowser/view/tran_r_evehst) (fallback [tran_r_elvehst](https://ec.europa.eu/eurostat/databrowser/view/tran_r_elvehst)) | Regional EV stock by vehicle category; official publications use both codes; verify actual source identity, no duplicate alias acquisition |
| [tran_r_vehst](https://ec.europa.eu/eurostat/databrowser/product/view/tran_r_vehst) | Regional overall fleet denominator for EV adoption shares |

Charging coverage, power classes, access conditions, travel time and regional EV share help study spatial disparities in adoption and infrastructure. Regional sources may share EAFO/Eco-Movement input and are experimental, not independent validation or replacements for national figures. Do not sum parent and child NUTS levels, access total and subdivisions, or count and density; geographic harmonization and same-period denominator checks before joins. Regional EV stock complements ACI and national registration flow; stock is not new registrations. No verified regional stock tables found in existing Git tree under these codes. [GISCO geographic accessibility](https://ec.europa.eu/eurostat/en/web/gisco/geodata/geographic-accessibility) (fine-grid and local driving-distance indicators) exists but is deferred: regional access/density/travel-time series already address the research scale; fine-grid spatial preprocessing would add substantial complexity, revisit only for a specific accessibility question. No further marginal searches planned.

## One acquisition batch

[Collector](collect_post_s09.py): standard-library JSON-stat validation, TSV fallback, exact byte hashes and CRC, no re-storage of byte-identical frozen national JSON, bounded 429 stop, relevant official metadata. Fixture self-test (valid JSON/TSV, negative source/index, duplicate-baseline suppression, rate-limit stop) and compilation PASS. Source SHA-256 `c2400d8865a6fc0a1636012a7d48df61a9220ba1f84a5ce6d9ae15d5d28e2668`; exact tested Git blob `04c974ea74f5ccb0e9651a65b113ec1992b8223a`. Reviewer live request failed DNS. Owner acquisition is required; no new source data acquired or SQL executed in this checkpoint. The package success signal means archive integrity, not necessarily every request succeeded: review manifest individually. No DDL change yet. Preserve 042 national schema and plan separate native regional charging and stock grain after actual source review, then one cumulative real SQL gate. Integrated category build remains separate.
