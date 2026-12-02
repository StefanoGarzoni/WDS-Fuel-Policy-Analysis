# Eurostat household electricity prices — S09 Certification

**Status: S09 · Analysis Ready** for all original cells in the frozen `nrg_pc_204` snapshot received 2026-11-26. No certification of separately unacquired historic annexes or other electricity datasets.

## Scope and original evidence

- [Official Eurostat dataset](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204/default/table?lang=en) · [Original unfiltered API](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/nrg_pc_204?format=TSV&compressed=true).
- [Original gzip](raw/nrg_pc_204_2026-11-26.tsv.gz), SHA-256 `ae6f67aaaeac9351f325baa363b2ea030641ee928a2aad0b9f726629630c0ec3`.
- [Normalized CSV gzip](processed/electricity_prices_all.csv.gz), SHA-256 `ec931d47e7271f3a36c3293393992623be61469c5080ef29940910c5c6625578`; decoded CSV SHA-256 `0c019834e236980214afce3e56cc8965f04f39ba6dfafc0500d8c7288b229ee5`.
- Owner-executed real SQL Server 2022 Developer 16.0.4325.4, tested base `f9d39d1db790b8354481892eafbc5fbc03582762` plus handoff artifacts, captured in [candidate commit af60768](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/af6076850aa988df923aeb3656f75602deafb1e6). [SQL evidence](processed/sql_integration_evidence.json) · [independent review](processed/s09_review.json).

| Source / SQL conservation | Count |
| --- | ---: |
| Period columns (1985-S1–2026-S1) | 77 |
| Original series / geography codes | 3,105 / 43 |
| Original numeric / explicit missing | 83,925 / 155,160 |
| Original negative / numeric zero | 102 / 0 |
| First SQL load / second SQL load | 239,085 / 0 |
| Exact field comparisons and lineage | 239,085 |
| Modern EUR/kWh tax-inclusive view | 7,805 |
| MASE monthly CSV input / same-semester pairs | 740 / 444 |

## Gate evidence

| Gate | Evidence |
| --- | --- |
| S01–S02 | Domestic charging-cost proxy, all source codes/geographies/periods; official metadata and statistical limits |
| S03 | Original owner-acquired unfiltered gzip, verified hash and integrity |
| S04–S05 | Full source profile, no duplicate series; [quality report](processed/source_quality.json), [discrepancies](DISCREPANCIES.md); missing, negative, flags and historic definitions preserved |
| S06 | [Parser](prepare_electricity.py), deterministic double replay and independent full-cell comparison, published CSV |
| S07 | Real SQL Server 2022 executed provenance, table and view DDL; 239,085 original cells loaded |
| S08 | Exact all-field equality twice, source lineage, view set equality, 444 MASE comparisons against certified CSV in temporary SQL table, mutation detected and rolled back |
| S09 | Independent replay and artifact identity review, immutable evidence, registry/ER and parent status synchronized |

## Constraints

The [official methodology](https://ec.europa.eu/eurostat/cache/metadata/en/nrg_prc_e_sims.htm) distinguishes historical standard consumers and modern consumption bands. The [October 2026 navigation note](https://ec.europa.eu/eurostat/databrowser-backend/api/public/explanatory-notes/get/Info_note_NRG_20260917.pdf) lists `nrg_pc_204` in the new tree, not the previous historic code; exact equality to legacy annexes was not independently checked. No fabricated 1970–1984 values. Geography aggregates, currencies, tax basis, negative observations and flags remain source-defined. The MASE join is retrospective and does not establish historical publication availability. No persistent database or new hosted CI execution.

Canonical [030](../../database/schema/030_electricity_prices.sql) and [031](../../database/schema/031_electricity_prices_view.sql) are byte-identical copies of the tested local DDL, retained in place for reproducibility. The owner proof is immutable; its pending-review stage describes the execution date, not the current certification status. New snapshots require separate acquisition, diff and recertification.

## Additive certificate — 2026-12-02

[Post-S09 closure](gap-recovery/CERTIFICATION_POST_S09.md), 927,768 physical positions / six snapshots. Original certificate remains immutable in scope; additive proof and Release manifest linked separately.
