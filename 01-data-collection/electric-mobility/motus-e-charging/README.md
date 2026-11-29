# Motus-E territorial charging reports

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S02 · Catalogued (2026-11-29); S03 acquisition pending.** [Source inventory](source_seeds.json) · [Recovery](gap-recovery/README.md) · [Discrepancies](DISCREPANCIES.md).

## Sources and scope

Seven official annual report landing pages, first observation September 2019; latest identified quarterly observation September 2026 (published October 26 / November 2, 2026). Six public full-report links and fifth-edition public executive summary; public infographics for editions IV–VII. Full fifth edition and purchased quarterly XLS/report products explicitly outside public acquisition; do not bypass access restrictions.

| Family | Intended extraction |
| --- | --- |
| National and regional stock | Installed public-access points, stations, pools/location, access/activation, regional distributions |
| Quarterly updates | Exact reference date and publication date, totals, additions and revisions |
| Power and motorway | Source-specific AC/DC and power classes, motorway points and service-area coverage |
| Territorial detail | City/province/region, coverage radii and density where numerical data actually published |
| Comparative data | Country, denominator, underlying source and vintage; separate from Motus-E primary observations |

Installed counts can include not-yet-operational points; do not automatically equate with EAFO. Pre-2019 Motus-E primary history not identified. Early observations irregular; no manufactured quarterly values. Publication dates in seed inventory are landing-page dates, not automatically observation dates.

## Acquisition

[acquire_motus.py](acquire_motus.py) downloads publicly linked source bytes from [seeds](source_seeds.json), checks basic file signatures, follows explicitly linked relevant public assets, discovers additional quarterly/market pages through bounded public sitemap/archive probes. Serial requests, 429 cooldown and Retry-After; HTTPS verification enabled, no login, reserved area or purchases. Original byte SHA-256, requested/final URL, retrieval UTC, parent URL, manifest and ZIP CRC. Python 3.11+ standard library only. Run `python acquire_motus.py --out <new-directory>`; fixture self-test is executed before downloads. Owner first run passed self-test and downloaded the first landing page (266,108 bytes), then stopped on a valueless HTML attribute. R1 fixes nullable anchor/image metadata and malformed URLs; eight isolated parser regression fixtures passed locally. R1 adds a partial ZIP checkpoint on unexpected discovery exceptions and retains nonzero exit status. Full live rerun and checkpoint execution pending. Reviewer direct HTTPS failed DNS; web discovery provides document links and selected previews, not immutable binaries. Sitemap endpoints are probes, not verified complete indexes; limits and failures remain explicit.

## Integration

Source ID `ELECTRIC_MOBILITY__MOTUS_E_CHARGING`. Reuse [039](../../database/schema/039_charging_infrastructure.sql) document provenance and infrastructure facts if compatible. EAFO implementation is real SQL verified; Motus-E PDF page/table/figure locators and non-CSV grain require profiling before mapping. Preserve original source token, publication and reference periods, geography, metric, unit, activation basis and vintage. No global schema change before source inspection. [ER](../../database/ER.md) · [registry](../../database/source_catalog.csv).

No original archive acquired, normalized data, real SQL test or redistribution permission claimed yet.
