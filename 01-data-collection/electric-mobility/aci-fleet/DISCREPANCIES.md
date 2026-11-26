# Discrepancy register — aci-fleet

**S03 indexed acquisition verified; S04 preliminary checks.** No source corrections applied.

| ID | Risk / observed issue | Decision |
| --- | --- | --- |
| ACI-001 | Indexed stock 2002–2025; 2006 note has national passenger-car fuel detail 1997–2006 | Profile earlier publications; [gap recovery](gap-recovery/README.md). |
| ACI-002 | Administrative year-end PRA stock differs from observed road use | Keep stock definition and compatible denominators. |
| ACI-003 | Euro 5/6 subclasses from 2024; fuel classification evolves | Retain source labels; do not split combined electric/hybrid (2013–2018) or generic hybrid into BEV/PHEV/HEV without evidence. |
| ACI-004 | 2025 user-based stock differs from owner-based geography | Separate basis and no double counting. |
| ACI-005 | Release years vs observation years; revisions/overlapping tables | Preserve original vintages and publication evidence. |
| ACI-006 | Seven old Annuario XLS and one ancillary ANFIA XLS failed FreeXL; nine national fuel-row totals unavailable through that reader | Alternate XLS reader before declaring missing; no formula recalculation silently substituted. |
| ACI-007 | Open Data CC BY 4.0; ACI transparency metadata states CC BY 3.0 for Autoritratto | Archive metadata and record applicability/attribution per publication. |
| ACI-008 | Binary acquisition blocked in reviewer environment | Indexed owner archive verified: 232/232 attachments. Targeted historical recovery remains open. |
| ACI-009 | 2006 methodological note, p.7 table 3: 2002, 2003, 2004 printed totals below component sums by 9,302, 8,373, 8,553 respectively (exact ALTRO values) | Preserve source totals and flag; compare other editions, no silent replacement. |
| ACI-010 | Trailers/semitrailers under 3.5t excluded since 2009 | Preserve break in definition; no assumption that stock changes equal net flows. |

[OPV definitions](https://opv.aci.it/WEBDMCircolante/noteOPV.html) · [Autoritratto](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/autoritratto/) · [Open Data](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/open-data/).
