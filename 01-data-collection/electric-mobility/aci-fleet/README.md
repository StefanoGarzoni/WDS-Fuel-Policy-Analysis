# ACI Italian vehicle fleet

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S02 · Catalogued (2026-11-26).** Official indexes reviewed, acquisition runner prepared and locally self-tested; binary source acquisition pending.

| Source | Discovery scope |
| --- | --- |
| [Autoritratto](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/autoritratto/) | 24 stock archives indexed (reference years 2002–2025), latest user-based stock separately; first registrations, deregistrations and methodological notes for reconciliation |
| [Annuario Statistico](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/annuario-statistico/) | 20 chapter-3 spreadsheet editions (2007–2026), supporting chapters 2 and 4 and methodological notes; release year differs from observation year |
| [Open Data](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/open-data/) | Seven recent archives each of Annuario and Autoritratto; explicit CC BY 4.0 for this section |
| [Open Parco Veicoli](https://opv.aci.it/WEBDMCircolante/) | Interactive stock tables from 2015; [definitions](https://opv.aci.it/WEBDMCircolante/noteOPV.html) archived; no cube export yet |
| [Historical recovery](gap-recovery/README.md) | Earlier official ACI series to locate, ISPRA candidate for cross-check |

Index counts are discovery baselines, not a verified year-by-variable census. No claim of exhaustive 1970–present coverage.

## Acquisition

[acquire_aci.py](acquire_aci.py) saves official HTML and original attachments by SHA-256, with URL, retrieval date, HTTP metadata, content checks, failures and discovery count comparison. ZIP/XLSX/ODS CRC verified; RAR/OLE/PDF signatures are preliminary (full member/workbook checks after acquisition). Source originals stay immutable. Python 3.11+ standard library only. Run outside Git: `python 01-data-collection/electric-mobility/aci-fleet/acquire_aci.py --out <new-local-directory>`. The reviewer cannot fetch binaries (DNS and alternate download failure); owner acquisition required. Live index parser not yet tested. See [discrepancies](DISCREPANCIES.md).

## Candidate integration

Source ID `ELECTRIC_MOBILITY__ACI_FLEET`; reuse `wds.vehicle_fleet` (existing logical candidate) and common provenance; [ER](../../database/ER.md), [source catalog](../../database/source_catalog.csv). Stock at 31 December from PRA, not observed road usage or registration flows. Preserve source vintage, observation date, territory level/code/label, category, original drivetrain and Euro classes, tabulation dimensions (age, technical classes), ownership/user basis, measure/unit and physical sheet/cell identity. Separate overlapping totals and marginal tables; never invent joint distributions. Scope and DDL await S04 profiling; no SQL run or deployment.

Use first registrations/deregistrations as supporting flow evidence, not interchangeable with stock or UNRAE new-car counts. Separate original stock from Ember modelled estimates. Historical source recovery and full licensing review before publication.
