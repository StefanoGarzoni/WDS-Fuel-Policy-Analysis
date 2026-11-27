# ACI Italian vehicle fleet

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S03 · Indexed acquisition verified; S04 profiling in progress (2026-11-27).**

| Source | Acquired scope |
| --- | --- |
| [Autoritratto](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/autoritratto/) | 24 stock archives 2002–2025; 24 first-registration and 24 deregistration archives; 2025 user-based stock separately |
| [Annuario Statistico](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/annuario-statistico/) | 20 chapter-3 editions 2007–2026; 56 flow-support attachments |
| [Open Data](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/open-data/) | 7 Annuario and 7 Autoritratto bundles; CC BY 4.0 for this section |
| [OPV definitions](https://opv.aci.it/WEBDMCircolante/noteOPV.html) | Metadata HTML; interactive cube from 2015, export not yet acquired |
| [Historical recovery](gap-recovery/README.md) | Historical workbook 1921–2011 acquired (45 years); national detailed fuel evidence from 1995 and regional fuel counts from 1990; early-year gaps remain |

## Acquisition and profiling

[acquire_aci.py](acquire_aci.py) acquires official originals and manifests. Owner archive `WDS_ACI_20261126_205553.zip`, SHA-256 `89ece425a56aa7e5d3bdc4b641189b099aefea51169502be7f0bd9e92753e26e`. CRC and 236/236 manifest references verified; 4 indexes and 232 unique attachments, zero failures. Recursive archive inventory: 350 members, no ZIP/RAR read failures. [Profile evidence](processed/acquisition_profile_summary.json) · [Acquisition review](ACQUISITION_REVIEW.md).

[aci_profile.py](aci_profile.py) and [aci_inventory.py](aci_inventory.py) are preliminary Linux reviewer scripts (FreeXL and libarchive; use `python <script> <archive.zip> <output.json>`). They do not normalize records. 4,779 sheets observed in partial scan; seven historical Annuario XLS files and one ancillary ANFIA XLS are not readable by FreeXL. Nine old national category/fuel rows lack a total exposed by this reader. No inference of missing source data. Resolved for all eight early Annuario chapter-3 XLS editions using xlrd 2.0.2. Ancillary ANFIA not retested.

## Candidate integration

Source ID `ELECTRIC_MOBILITY__ACI_FLEET`; reuse `wds.vehicle_fleet` (logical candidate) and common provenance; [ER](../../database/ER.md), [source catalog](../../database/source_catalog.csv). Stock at 31 December, not actual road use or registration flows. Preserve table/source vintage, territory, vehicle class, fuel, Euro class, age/technical dimensions, owner/user basis, measure/unit and sheet/cell identity. Keep totals and overlapping margins separate; never invent joint distributions.

National fuel table: 2002–2012 aggregates other fuels; 2013–2018 explicit electric/hybrid combined; 2019 onward separate electricity/hybrid labels (do not infer PHEV vs HEV from generic hybrid). Additional older detail exists in methodological notes. Euro and geography definitions vary by year. [Discrepancies](DISCREPANCIES.md). No full cell census, schema migration, final normalized export or SQL verification yet.

## Verified S04 checkpoint

29,787 candidate cell positions across the two historical stock sheets, 24 owner national fuel matrices and regional Annuario count tables (20 editions). 28,291 nonnegative numeric values, one negative source count, 1,495 blank/dash/whitespace positions. 3,069 sum checks (940 partial-component checks), seven residuals. All ten overlapping national passenger-car totals 2002–2011 agree. [Checkpoint](processed/historical_recovery_summary.json) · [profile_recovered.py](profile_recovered.py) · [profile_core_fuels.py](profile_core_fuels.py) · [read_core.py](read_core.py). These are scoped intermediate extracts, not final ETL. Linux libarchive.so.13, Python 3.11+ and xlrd 2.0.2 required. Owner and user territorial matrices, Euro/age/technical tables, flow support, historical note extraction and ODS reconciliation remain pending. Candidate CSVs generated locally, not yet published.

## Territorial matrix checkpoint (2026-11-27)

[profile_territorial.py](profile_territorial.py) and [profile_legacy_copert.py](profile_legacy_copert.py) extract 139 selected sheets, 476,242 source-coordinate rows, 5,342,085 cell positions (4,141,694 numeric, 44,662 dash, 1,155,729 blank). Owner-based 2002–2025 and user-based 2025 category-by-province/municipality matrices; passenger-car COPERT across available geographic grains, engine/fuel/environmental classes. Historical 2003 sheet is a national pivot, not actual province-level counts. 2002 block hierarchy retained as source context, not harmonized. 133/133 identified national total candidates from modern-layout sheets equal owner national counts. One row sum residual; 434,996 partial-component checks. See [territorial review](processed/territorial_profile_summary.json). Raw hierarchy and historical geography still require semantic normalization; non-passenger COPERT, age/technical, model, other Annuario and ODS parity review remain open.

[ISTAT comparison](gap-recovery/README.md): table 14.4, printed p.276, 558 manually transcribed cells, 56 annual and six decade rows, 1926–1984 annual observations excluding 1943–1945. Kept separate from PRA stock. MIT 2004 original still unavailable (TLS trust failure); official online table used only as cross-check, not a normalized source snapshot. No SQL verification.
