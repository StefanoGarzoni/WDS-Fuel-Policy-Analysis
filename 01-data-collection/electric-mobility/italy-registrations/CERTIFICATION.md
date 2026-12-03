# UNRAE Italian registrations — S09 certification

**S09 · Analysis Ready, 2026-11-26, defined national-registration table scope.** Not a certificate of every acquired PDF table, complete 1970–present powertrain history, or open redistribution rights.

## Scope and immutable inputs

[Official archive](https://www.unrae.it/pubblicazioni/sintesi-statistica/5108/dati-storici) · [Four original archive hashes, coverage and exclusions](gap-recovery/README.md). 221 acquired PDFs, 199 used, 326 selected pages. 167 indexed monthly releases 2012-12–2026-10; 14 recovered legacy reports, annual summary and historical tables (18 vintages each). 50,755 original cell positions: 36,675 indexed, 1,120 legacy, 8,830 annual, 4,130 historical.

| Export (local, not redistributed) | SHA-256 |
| --- | --- |
| `unrae_cells.csv` | `d2fecd4fa8e7f860606a7c176780b1a3ff061fa1aec2588f3efb7f117c3a90a8` |
| `unrae_snapshots.csv` | `87448c5a87fea620af12b9d03698f2d42bc39d6dd3c4434e3e76072f7a03355f` |

## Verified gates

| Gate | Result |
| --- | --- |
| S01–S03 | Defined national tables; four owner-acquired originals, frozen hashes and documented gap recovery |
| S04–S05 | 50,011 nonblank physical token matches; 744 blank positions; no physical word reuse; exact source anomalies retained and flagged ([QA](processed/normalization_summary.json), [discrepancies](DISCREPANCIES.md)) |
| S06 | Independent reviewer replay and owner Windows replay both match exact export hashes; 199 snapshots and 50,755 cells |
| S07 | Real SQL Server 2022 Developer 16.0.4325.4; all fields checked twice, 199 + 50,755 initial inserts, zero second inserts; 50,755 lineage matches |
| S08 | 464 exact-label view rows; R1 binary collation verified; 40 Ember and 80 MASE 2026 matches against certified CSVs loaded in temporary SQL tables; fact mutation detected and rolled back |
| S09 | [Independent review](processed/s09_review.json), [owner proof](processed/sql_integration_evidence.json), verified candidate [commit](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/4723e20f94ccbcec73030b629d939c3a98c57b0a); canonical migrations 035–036 copied byte-identically; documentation and source registry synchronized |

## Usage limits

- 21 legacy publication hints unresolved; nine 2010–2012 months lack numeric monthly powertrain observations after comparison-column recovery. Historical 1943–1945 grouped missing interval. Earlier periods not extrapolated.
- 22 unused PDFs screened by filename/text, not all chart/table values extracted. Additional source families, vintages and disaggregations remain outside this certificate. See gap recovery.
- 222 monthly share, 20 monthly change, 31 annual share arithmetic exceptions, six one-unit total residuals, 80 shares lacking a usable counterpart, one printed source error and 26 provisional historical positions flagged; no corrections. Original exact values are evidence, not guaranteed error-free estimates.
- 22 used snapshots lack verified release dates: exclude from prospective/as-of analysis unless separately verified. UNRAE YTD differs from Ember cumulative sums of original monthly counts; 40/40 counts match, administrative revision reason unverified.
- Exact-label view is deliberately restricted (BEV and EV aggregate since 2020-07; PHEV since 2018-02; older source labels remain in fact table). It is not a complete 2019–2025 BEV analysis panel. Wider semantic mappings or new vintages require separate validation.
- Original PDFs and complete derived CSVs stay local pending reuse rights. Code, hashes and aggregate evidence published; no new CI, permanent database or exhaustive source-coverage claim.

## R3 additive S09 — 2026-11-30

[Separate certificate](gap-recovery/CERTIFICATION_R3.md): seven additional contributing PDFs / 930 positions, combined 51,685 positions and 206 snapshots. Real joint SQL, 464-view regression, 40 Ember/80 MASE pairs and rollback PASS; no schema change. Original certificate remains scoped to its 50,755 cells. Remaining recovery open.

## R4 additive S09 — 2026-11-30

[Separate certificate](gap-recovery/CERTIFICATION_R4.md): 1,635 additional positions and five new snapshots, combined 53,320 / 211. Full real SQL regression, lineage, idempotence and rollback PASS; unchanged 035/036. Original certificate remains scoped to 50,755 cells. Further recovery open.

## Current supplementary disposition — 2026-12-03

65,720 structured cells (65,465 domestic, 255 European), 241 contributing reports and 10,879 separate native PDF tokens under 067. Indexed coverage now through November 2026. Monthly view 468. [Post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md). Integrated B01–B06 pending.
