# UNRAE R3 — owner archive review and selected extraction (2026-11-30)

**Historical S06 checkpoint; subsequently certified in [additive S09](CERTIFICATION_R3.md).** [Original S09](../CERTIFICATION.md) · [Research](HISTORICAL_GAP_RECOVERY_20261130.md) · [Contract](recovery_20261130/r3_contract.json).

## Archive and inventory

Owner run from [5518820](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/5518820b16d8fa25895953dedc9fcc77c4ab8c60) passed all four original archive SHA-256 checks, both base export pins and native PDF profiling. Received review ZIP `WDS_UNRAE_GAP_R3_20261130-120903.zip`, 89,050,817 bytes, SHA-256 `2bd443b0180fc80096513ed924c90604b1523b4fdf68ce94b1b37b03fa568f3b`; independent CRC and all 31 manifest member size/hash checks passed. Unique page coordinates: 3,715, with 50,755 selected base cells on 326 pages. Reviewer independently re-extracted native text for all 1,178 pages of all 22 supplementary originals, equal to owner inventory. The other 199 PDF bytes were not copied into review ZIP; their page inventory is owner evidence, not an independent byte replay. 43 pages in the original corpus lack native text. Legacy log confirms no baseline monthly numeric row for the nine target months. Two Book 2013 PDF variants have identical extracted text on 54/54 pages; not byte-identical, not proof of equal non-text content. Two Book 2019 variants differ in extracted text on 69/69 pages; no exact duplicate claim.

Two new Pocket originals acquired, distinct from all 221 original hashes: Q1 2011 SHA-256 `4c6823d911ca28448f4f7da616dcf5d3e8be5bb0e63d59bf480f3cf0a71bc1e5` (365,979 bytes, two pages); 2012 SHA-256 `524d6ab93c8bed01ebea3a45b233b51aa43ad1664fc94ae389ffcd10e02d5b5a` (167,983 bytes, two pages). Both official URLs, acquisition time/headers and exact bytes in review ZIP. Total acquired corpus 223 PDFs / 3,719 pages; no new exact monthly powertrain original. HTTP Last-Modified not treated as publication date. Both Pocket snapshot dates left unverified pending captured article-to-file evidence.

## Selected native tables

| Source | Tables | Positions |
| --- | ---: | ---: |
| Pocket Q1 2011 and year 2012 (page 1 each) | 2 | 48 |
| Book 2012 page 7 (printed page 6) | 1 | 40 |
| Books 2022–25 channel/fuel mix (pp24/24/24/26) | 4 | 480 |
| Books 2022–25 auto-registrations (pp26/26/26/28) | 4 | 362 |
| Total | 11 | 930 |

Seven newly contributing PDFs, 928 numeric/2 original blank positions (Book 2022 hydrogen auto-registration counts for 2021/22). Selected tables visually reviewed; original token, page, table, row, column and PDF bounding box retained. Each numeric token read back from its coordinate. Two complete normalization replays yielded all three exports byte-identical. 2010–2012 annual counts in Book 2012 sum exactly in all three years; electric registrations 116/307/524; hybrids 4,843/5,162/6,771. Pocket annual share comparisons using Book counts: 15/32 agree within 0.005 percentage points; 17 outside tolerance, no assumed reason. Q1 shares are rounded, not exact monthly counts. All 179 auto-registration share/count checks within 0.05 percentage points; 13 vintage-year category sums equal reported total (11 complete, two with missing hydrogen count, not inferred zero). 53 exact-label/parent/period/metric auto-registration groups have differing numeric values across vintages. Preserve source values. ECV overlaps BEV/PHEV and hybrid child categories overlap parent; never sum twice. Channel left block gives fuel mix within channel; right block channel mix within fuel. Distinct metrics preserve both denominators; rounding deviations up to 0.1 percentage point. No full registration count inferred from rounded shares.

## Integration and preservation

Reuse 035/036 unchanged: family annual, explicit market_scope/table_key, exact label and parent, separate annual/Q1 periods and channel metric names. No new table or DDL. Expected combined 51,685 facts / 206 snapshots; restricted 464-row monthly EV view must remain exactly equal. Real SQL runner checks baseline certified export hashes (not a fresh full 199-PDF normalization), both loads twice, exact readback, lineage, negative mutation rollback, 40 Ember and 80 MASE pairs. Windows/Docker test pending. Handoff retains original review ZIP once via private GitHub Release (89 MB), pinned by server SHA-256 digest; code/exports/evidence/historical handoff in Git candidate. No archive upload or SQL success yet.

## Remaining scope

Nine monthly powertrain gaps, 21 publication hints and 22 base unknown dates unchanged. Only selected 11 tables certified after a successful SQL review; 17 remaining unused original PDF identities plus unselected pages of contributing documents, all 43 textless pages and other country/channel/model/emissions/vehicle tables remain review targets. New Pocket remaining panels inventoried by original page content, not all mapped. No claim of exhaustive extraction; retain existing S09 and all gaps. Next: review owner candidate and continue supplementary recovery.
