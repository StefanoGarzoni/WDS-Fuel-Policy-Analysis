# Motus-E post-S09 P01–P04 checkpoint — 2026-12-01

Baseline `767d302c8d163b1e6bfe993f359700f1bf346eb6`. [Audit](post_s09_audit.json) · [Consolidated plan](post_s09_targets.json) · [Collector](collect_post_s09.py) · [Project protocol](../../../POST_S09_RECOVERY.md).

| Check | Result |
| --- | ---: |
| Positions / unique physical keys | 1,657 / 1,657 |
| Numeric / blank / undated positions | 1,627 / 30 / 30 |
| Numeric zero values | 0 |
| Explicit national point and station quarters, 2020-09–2026-09 | 25/25 each |
| Core count comparison groups / repeat groups / differing-value groups | 635 / 217 / 25 |
| Territorial direct count coverage | Full 20 regions on nine quarters; five regions 2023-12; no other direct region totals |
| AC/DC regional split | 20 regions at 2024-12 and 2025-12 |

Comparison keys cover six core metrics, explicit month, geography, unit and regime. Differing values are candidate source-vintage, rounding or labeling discrepancies, not proven erroneous records. Preserve source evidence and original tokens. Do not equate physical uniqueness with independent semantic samples.

## One consolidated review package

23 official source targets, 20 already in pinned original archives (reuse exact bytes), three URLs not in the archived inventory (September 2022 article, September 2023 infrastructure PDF, March 2024 infrastructure PDF). Source period is a hint, not an assigned observation date. Public press articles supply explicit regional counts, activation and motorway metrics; partial ranks must not be interpreted as full regional coverage. Annual tables can add territorial granularity and charging availability. The three online candidates were identified in official search results, not downloaded or certified. The collector self-test passed on Python locally (fixture archive, hash rejection, URL guard, acquisition and 429 stop); real archived package and HTTP outcomes remain pending.

Materiality: no more duplicated national headline extraction. Retain paid 2023 full report and spreadsheets as restricted; earlier irregular dates remain documented unless exact evidence. The 2025 White Book (https://www.motus-e.org/wp-content/uploads/2025/09/IT_2025.07.23_Libro-bianco-Motus-E.pdf) is deferred because the selected annual/quarterly primary documents target the same motorway indicators more directly; revisit only if a material series gap persists. Forecast 2030, condominium guide and ancillary EV-registration prose deferred/out of selected infrastructure scope. Do not download repeated marketing pages or infer from map color. Preserve provenance for cost scenarios, if used, separately from observed tariffs. Review 039/041: current shared charging observation schema supports additional count/share/ratio series and explicit territory and period; reuse existing entities unless a genuinely incompatible measure is identified. No DDL or S09 increment now.

**Owner gate:** one package from cache or authenticated Release plus three bounded public downloads; attach resulting ZIP. No SQL yet. After actual source review, one cumulative normalization and real SQL gate. Original S09 remains valid.
