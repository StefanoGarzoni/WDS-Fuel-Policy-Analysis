# Category 5: `gdelt-news` closure decision (2026-12-04)

[Category](README.md) · [S01 decisions (D11)](S01_DECISIONS_OFFICIAL_PRESS_GDELT_20261204.md) · [S02 decisions (D12)](S02_GDELT_DECISIONS_20261204.md) · [gdelt-news](gdelt-news/README.md)

**D13: settled 2026-12-04 by the project owner. `gdelt-news` is closed after the S03 pilot, and no full run is acquired.**

This resolves D12 Q5. After the measured pilot ([README](gdelt-news/README.md), "Acquisition (S03 phase 1 and pilot)"), the owner considered three options:
1. F1 only (sanctions/OPEC events);
2. F2 restricted in time;
3. closing the dataset.

The owner chose option 3.

- **Reasons:**
  - The owner stated that the full F2 run (about 7.18 TB compressed) is not needed for the project's purpose.
  - Without F2, the dataset would only serve RQ2 and RQ3, which are controls and cross-checks.
  - Sanctions are already covered by the certified `eu-sanctions` dataset, which uses Official Journal publication dates.
  - A GDELT event is a machine-coded media description, not a confirmed event.
- **Consequences:**
  - RQ1-RQ3 of `gdelt-news` are out of the project's scope.
  - OPEC supply decisions now depend only on `opec-decisions`, which is still blocked by D2.
- **What stays:**
  - Everything already in `gdelt-news/`: the phase 1 documentation snapshots, `filter_spec_v1.json`, the pilot manifests and filtered extracts, `acquire_gdelt.py` and the discrepancy register GN-001 to GN-011.
  - These files are the evidence for the decision. They are not a dataset: they do not proceed to S04, they are not loaded to SQL and they are not used in analysis.
- **Superseded:** the Release upload of the two master file lists (D12 Q4 a) is no longer planned. Their SHA-256 values stay in the phase 1 manifest.
- **Local cache** (`WDS_GDELT_CACHE`, outside Git):
  - deleted: the pilot zips, which can be downloaded again from GDELT by URL and SHA-256 / MD5 from the manifests, and the truncated extracts of the interrupted runs, which are hashed in GN-009;
  - kept outside Git: the two master lists, until the owner decides otherwise.
- **Reopening** the dataset would need a new owner decision and a new acquisition step. The pilot measures (throughput and volume per day) can serve as the starting point.
