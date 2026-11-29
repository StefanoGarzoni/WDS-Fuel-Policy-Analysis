# Motus-E territorial charging reports

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S03 · Verified initial acquisition; S04 profiling and targeted gap recovery in progress (2026-11-29).** [Acquisition](ACQUISITION_REVIEW.md) · [Source inventory](source_seeds.json) · [Recovery](gap-recovery/README.md) · [Discrepancies](DISCREPANCIES.md).

| Source family | Acquired |
| --- | --- |
| Annual reports I–VII | 7 landing pages and 7 PDFs (V public executive summary) |
| Additional PDFs | Q2 2024 market supplement and condominium guide |
| Workbooks | 16 URL occurrences / 10 distinct byte hashes, 20 sheets; 9 reference months 2020-05–2022-06 |
| Articles | 142; 85 explicit charging summary blocks |
| Images | 71; figures and ancillary illustrations |
| Discovery | 45 archive pages, 10 sitemaps, robots.txt |

301/301 references verified, 294 distinct byte hashes. [Frozen initial evidence](processed/acquisition_r1_summary.json). Two 404 PDFs and 58 additional linked assets pending review/recovery; four article URL aliases without trailing slash are already represented.

## Intermediate profile

- [Workbook profiler](profile_motus_workbooks.py): 1,157 populated/formula cells (34 formula cells; 2 with external references), 764 selected measure positions including 520 regional positions and 30 explicit missing positions. Original XML numeric tokens, formula caches and coordinates kept; no recalculation. 129 nonintegral count tokens, including floating-point artifacts; do not round.
- [HTML profiler](profile_motus_html.py): 234 national summary positions, 204 dated by their own headings, 30 unresolved periods; 25 quarterly headings from 2020-09 to 2026-09. Six conflicting period/metric combinations retained. JSON-LD publication candidates are not verified historical block release dates.
- Both profiles replayed byte-identically. Nine PDFs opened, 249 pages, 244 pages with extractable text; numerical PDF/figure extraction still pending. See [profile](PROFILE_REVIEW.md).

Python 3.11+ standard library for XLSX profile and gap recovery; HTML profile also uses beautifulsoup4==4.14.3. Inputs/exports remain local pending reuse-rights review.

## Integration

Source ID `ELECTRIC_MOBILITY__MOTUS_E_CHARGING`; reuse [039](../../database/schema/039_charging_infrastructure.sql) where compatible. EAFO DDL verified; Motus-E requires source-specific sheet/page/block and publication-vintage lineage, exact numeric tokens beyond decimal(20,4), and explicit installed/active scope. Schema extension decision after all original figures and workbooks are profiled. Separate locations, stations, points, private access, motorway and comparative figures. No total across overlapping vintages or unverified active/installed equivalence. [ER](../../database/ER.md) · [registry](../../database/source_catalog.csv).

Public fifth-edition summary only; paid full report and paid XLS excluded. No complete historical coverage, final normalized export, SQL execution or redistribution permission claimed.
