# Motus-E post-S09 selected recovery — P05 (2026-12-01)

**S06 additive candidate; P06 real SQL and original archive publication pending.** Existing S09 remains 1,657 positions / 326 snapshots. [P01–P04](POST_S09_REVIEW_20261201.md) · [Frozen replay handoff](WDS_MOTUS_POST_S09_SQL_HANDOFF.zip).

## Acquisition and selection

Owner acquisition 23/23, 20 archived originals + three new source objects, zero failures. Review ZIP 36,816,870 bytes, SHA-256 `c29cdb1b94ed792feab3615f670b5e542c7d57ce2ca7a53bdbfcdbb457e6bcc3`; CRC and every original SHA/size independently verified. Three new original objects: September 2022 article, September 2023 infrastructure PDF (p6), March 2024 infrastructure PDF (p12). Public URLs; the latter contains an INTERNAL marking; private research retention only, no public redistribution permission asserted.

| Layer | Addition | Expected cumulative |
| --- | ---: | ---: |
| Observations | 192 | 1,849 |
| Regional / provincial / national | 70 / 59 / 63 | — |
| New source snapshots | 3 | 329 |
| New document sections | 49 | 241 |
| Workbook native cells | 0 | 1,207 |

20 contributing source objects in this selection. 110 installed point counts, 19 active/current-type province counts, 13 power-share positions and 50 other activation/motorway indicators. 15 quarterly dates with new regional printed counts, eight quarters of provincial installed counts, annual 2024/25 provincial active counts. Regional and provincial ranks are partial, never full-coverage claims; map colors excluded. September 2022 and March 2024 provide new availability/power measures. Exact printed token, locator, source SHA, normalized geography label, period, metric, series and scope retained; fractions use 0–1. 2024 high-power DC and 2025 DC labels distinguished. Existing 25/25 national count quarters not duplicated. Source vintage differences, approximate/incompatible scopes and known baseline 25 differing-value comparison groups remain explicit. June 2023 Campania paragraph has duplicated March date; omitted rather than assigning a speculative quarter. Three already archived PDFs contribute no selected additions in this batch (existing covered measures or lower-value/repeated material). New source internal-marker and all prior paid/404 limits retained.

## Replay and tests

Frozen ZIP contains `motus_post_s09.py`, `selection.txt`, `post_s09_contract.json`, `review_manifest.json`. SHA-256 `66093343ca8a9af122e6d0999317f6ab220ece0b1f351a0a80cd69ec992dcb74`; Git blob `6bc6e6afe2ce4510181d85722f062eb22fd95713`. Two independent normalization replays identical; final portability/reconstruction revision also reproduces pinned exports. Five negative fixtures reject bad token, repeated semantic key, invalid fraction, invalid locator and bad package. Synthetic lineage extension and logical package reconstruction fixtures PASS; not actual database tests. Actual baseline SQL runner unchanged (all five injection anchors verified). Candidate normalization uses PyMuPDF 1.26.7 / beautifulsoup4 4.14.3. Power share reconciliation conforms for both charts. No new DDL: existing 001/039/041, exact workbook view unchanged. Full baseline archive preflight and cumulative real SQL to be run by owner; do not claim independent real SQL or integrated database build.

## One final handoff

Extract frozen ZIP, run `python motus_post_s09.py --package <owner-review.zip> --out <new-directory> --dataset <dataset-directory> --cache <Downloads> --target <candidate-commit>`. It verifies both original archives, existing certified exports, source review and candidate pins; retains exact readback twice and idempotence, six cross-source annual comparisons, native workbook regression, technical additive aggregates and negative rollback checks. Only after SQL PASS publishes a small archive of three new originals to a private Release and verifies its digest; returns one evidence ZIP. Reconstruct the review inputs later from original R1/R2 and the three-new-original archive plus frozen review manifest; the original review ZIP container byte hash is recorded, equivalent reconstructed packaging must match the manifest and all 23 object hashes. Avoid storing duplicate bytes for the 20 reused originals. Existing S09 remains until final review. No further marginal acquisition round intended; once P06/P07 pass, move on with explicit territorial, date, and source-access limits.

## Post-freeze outcome

[Additive S09 and closure](CERTIFICATION_POST_S09.md). Real SQL and independent replay passed; three new originals published. Frozen design above records pre-test scope.
