# Gap Recovery / Coverage Extension

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md)

## Purpose and scope

Shared Category 1 workspace for finding inaccessible publications, extending source coverage toward 1970–latest, preserving originals, extracting structured observations, validating provenance and resolving discrepancies. This is organized like a dataset folder but is **not a fourteenth dataset, a new source ID, or an independent SQL table**. The 13 existing S09 certificates retain their frozen scope. Candidate observations here are not certified facts and must not be double-loaded.

## Recovery campaign: CIF MED / retail margins — 2026-11-25

The previous certification had 24 unavailable MIMIT monthly report vintages and two inaccessible FIGISC attachments, plus historical coverage limitations. We searched alternate publisher domains, direct PDF attachment paths, archive.org replay and official IEA/OPEC archives. The owner ran the collector on Windows; the acquired archive was independently inspected.

| Family | PDFs acquired / attempted | What was recovered | Intended destination / status |
| --- | ---: | --- | --- |
| MIMIT | 22/24 | Archived original monthly dashboards, 2024–2025 | [refined-wholesale](../refined-wholesale/README.md) and [retail-margins](../retail-margins/README.md); chart extraction and reconciliation pending |
| FIGISC national | 4/4 | Monthly Jan 2000–May 2024; annual 1996–2025, across four editions | 2,262 quote cells + 754 margin cells normalized in the candidate export; final SQL validation pending |
| FIGISC network | 3/3 | Network/service-specific margins, 2015–2025 and monthly subperiods | [retail-margins](../retail-margins/README.md); preserve separate gross/net-of-biofuel basis, brand/network and service dimensions; extraction pending |
| IEA | 11/22 | Annual report bundles 2001–2011, Mediterranean spot quotations | [refined-wholesale](../refined-wholesale/README.md), separate benchmark series if validated; FOB, grade and currency/unit not equivalent to CIF MED; extraction pending |
| OPEC | 105/108 | Monthly reports 2003–2011, older regional spot grades | [refined-wholesale](../refined-wholesale/README.md), separately identified grades/markets if validated; extraction pending |
| Total | 145/161 | 24 of 26 previously missing Italian PDFs recovered; new international historical candidates | 3,016 candidate structured cells so far, not yet additional S09 rows |

All 189 archive checksums matched; 145 distinct PDFs, 18 HTML and 25 JSON lookup records, 13,940 PDF pages (64 without extractable text). The actual contents, original titles, URLs, discrepancy decisions, period coverage and extraction status are documented in the detailed audit rather than inferred from filenames.

## Folder navigation

| File | Role |
| --- | --- |
| [HISTORICAL_GAP_RECOVERY_20261125.md](HISTORICAL_GAP_RECOVERY_20261125.md) | Search plan, candidate sources and URLs, unsuccessful paths and decisions |
| [RECOVERY_HANDOFF_REVIEW_20261125.md](RECOVERY_HANDOFF_REVIEW_20261125.md) | Verified acquired documents, actual contents and first extraction results |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Unresolved gaps, mismatches and disposition |
| [recover_cif_gaps.py](recover_cif_gaps.py) | Original-source acquisition, SHA and attempt manifest |
| [extract_figisc_historical.py](extract_figisc_historical.py) | Reproducible extraction of the four national FIGISC publications |
| [recovery_20261125/inventory.json.gz](recovery_20261125/inventory.json.gz) | PDF inventory and relevant keyword-page index |
| [recovery_20261125/figisc_historical_observations.csv.gz](recovery_20261125/figisc_historical_observations.csv.gz) | Candidate normalized observations, with original unit/value and source locator; not certified |
| [recovery_20261125/figisc_historical_qa.json](recovery_20261125/figisc_historical_qa.json) | Coverage, count, consistency and discrepancy evidence |

## Original archive retention

- Base original archive: [certified Release](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/cif-med-original-handoff-20261124), unchanged.
- Recovery archive: `WDS_CIF_MED_GAP_RECOVERY.zip`, 228,289,667 bytes, SHA-256 `2013a6f03188f42d2a62b604a70cf8e4695ac36c90823f8656c90d7dd72c3375`. Owner local copy verified; 189/189 internal hashes independently passed in prior review.
- Planned [recovery Release](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/cif-med-gap-recovery-20261125) (not yet available): tag `cif-med-gap-recovery-20261125`, target `a9842b408199d26be17b97f846aca9610c03d9a8` (acquisition/extraction checkpoint). Owner's initial create-with-upload returned HTTP 504; subsequent view reported release not found. Live Release enumeration confirmed absent. Separate metadata creation and asset upload; verify server SHA-256, uploaded state and exact size. Do not overwrite an existing asset. The failed upload is a retention blocker, not a failed extraction.

## Routing and certification

Source-specific processed exports and final certification belong in the existing `refined-wholesale/` and `retail-margins/` directories. Shared acquisition, originals manifest, candidate extraction, QA and recovery run evidence stay here. Keep source URLs, SHA-256, page/cell locator, original units, period, vintage and semantic dimensions in every observation. Distinguish exact recovered vintages from compatible supplementary series and non-equivalent benchmarks. Do not substitute FOB for CIF, blend service/brand categories, fill missing values from chart geometry or claim exhaustive historical coverage.

The existing schema 026 needs additive provenance/unit and semantic dimensions for expanded sources; update the global ER and source mapping when that schema is actually implemented. Final steps: durable archive retention, remaining extraction, reconciliation against the frozen base (no duplicates or silent conflicts), real SQL Server 2022 checks and separate additive source certification. No hosted Actions. No database deployment or new certification claimed in this organizational change.

## Alternative original archive retention (2026-11-25)

The owner retried Release creation without assets (HTTP 500), pushed the exact tag successfully, and retried creation with `--verify-tag` (HTTP 500). The graphical file upload also failed. Live API verification confirms the original tag points to the intended checkpoint, but neither the Release nor the archive branch exists yet. The alternative is [archive_recovery_git.py](archive_recovery_git.py): split the unchanged ZIP into seven binary pieces (32 MiB maximum), with per-piece and full SHA-256 manifest, and retain it in the separate `archive/cif-med-gap-recovery-20261125` Git branch. No Git LFS, no force push, no change to main data, no hosted Actions. The script verifies a fresh remote checkout, not just the upload response; local synthetic Git roundtrip, idempotent retry and corruption rejection passed. Real upload and server roundtrip are still pending. Ordinary full repository clones may download the archival branch; future clones can use `--single-branch --branch main`. The original tag remains untouched; do not claim the failed Release exists. The archive branch and its pinned commit will be documented after actual verification.
