# Category 4 — S05 reconciliation checkpoint and owner gate (2026-12-06)

**Status:** partial S05 scope review, not normalization complete. All selected statistical originals acquired; MASE remains the only S09 in this category. No SQL execution or new numbered DDL in this commit.

## 1. Quarterly ISTAT national accounts

Actual full comparison of DCCN_SQCQ and DCCN_PILQ, frozen baseline archive SHA 66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47. [Runner](compare_quarterly_accounts.py) SHA 41a3c37664c5d8a3c75ab41ccb33d4b32921572f5c15590e8a01ca2e5f1a4269; [full report](quarterly_accounts_qa.json) SHA e24697604e1d60c9315fda4eb056b590eee7bcde91e6d40ae8d708b6014c1680. Actual source parse, no synthetic result.

| Scope | Count |
| --- | ---: |
| Resources/uses positions | 191331 |
| GDP positions | 82809 |
| Common full dimension/code + period keys | 12969 |
| Exact numeric equality | 12969 |
| Exact value token and all series/obs attributes | 12615 |
| Note-only difference | 354 |
| Resources/uses only | 178362 |
| GDP only | 69840 |

Only common measure B1GQ_B_W2_S1, gross domestic product at market prices; bilingual measure labels match in the two different measure codelists. Other dimension codelist references equal. Unit/multiplier/base attributes equal on all common keys. All 354 nonexact payloads differ only in NOTE_VALUATION. Actual CL_CONTAB_NOTE labels for VAL__V_N1 and VAL__V_N3 both describe current prices; English text identical, Italian wording differs. Retain both note codes and source locators. Candidate rule: one analytical GDP value for these exact proven common keys (prefer GDP flow for primary reference), both evidence sources retained. Do not generalize to other measure codes, editions, territory, valuation, seasonal adjustment or historical SEC95. Actual semantic selection and SQL tests remain pending.

## 2. Oil revisions

[Exact native-cell comparator](audit_oil_revisions.py), SHA 14935fc21212adf685b894c7d09c40c398c69f65cae3a8fa5d553fad133fce9d, Git blob d764515887a5902631ccacc362e8c1ded332fa18. Frozen old Git blobs pinned at 5d3ad237ba8512bc58aff7f2bdccb1c10411a779, official 2026-11-22 source SHA pins; new data from published Eurostat macro archive SHA 55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1. Full outer match by exact native series codes and actual month, regardless of row order or time-axis order. Explicit absent/missing/numeric transitions, value, flag, numeric token and whitespace differences; changed original tokens and original row locators emitted in gzip CSV. Verify both numeric count deltas and full outer position census. No SQL changes. Actual local self-comparison of both new matrices checked 57,676,050 positions, zero differences, new numeric/missing census exact; self-compare report SHA 6b4e5ffa9a4c374214ad5490af4066d082c25f740ad3a88f5d95d42f590ee42a. Two fixture tests pass, including reordered time axis, added period, value/flag changes, missing transitions, series added/removed. Real old/new comparison not run: old private Git binaries unavailable in reviewer container; no current CI proof (latest visible historical jobs failed before steps). Owner local Git object retrieval avoids reacquisition. Never replace frozen certified rows; old PK lacks snapshot in native key, so revision overlay/additive schema requires explicit design after diff.

## 3. Historical workbooks

[Physical inventory and profiler](profile_historical_istat.py), SHA 5dac4541d092755b68a9383f4429d89a2ff43c09f3415cf5d9fcdf0061fc3845, blob b2e8fa64c64729a6bc61af84386a83e88f10ffd8. Verified archive SHA and nested original identities; 113 workbooks (9 economics, 104 tourism), 111 XLS + 2 XLSX. Actual complete local XLSX subset: Tav2.21.xlsx (2 sheets, 934 nonempty cells), storie-dati-turismo.xlsx (8 sheets, 1325 nonempty cells). Total 2259 cells. Subset QA SHA 6e0f8dbc32459fbe95782f046442a210ea7e59bfd4a82b243a61147e89eaf86c; gzip JSONL SHA 0cbd1515807e8fd16afced1adc28f17e5b4d03ed9c39cc8c90e9f2b686c3c6fe. Full legacy BIFF8 parse pending because xlrd absent and package download unavailable locally. Owner use existing Python 3.11 environment, xlrd 2.0.2 wheel pinned to official PyPI SHA ea762c3d29f4cca48d82df517b6d89fbce4db3107f9d78713e48cd321d5c9aa9 if needed, openpyxl for XLSX. Workbook original SHA, parent archive SHA, native member/sheet/cell locator, cell type, numeric binary64 hex and text, number format, merged ranges; XLSX formula and cached values separate, BIFF8 cached cell values only (no formula recovery). No fact count or table semantics inferred from physical cells. Profile entire workbook, then select quantitative scopes, avoid unrelated ACI/fuel/macro duplication. No redistributing ANAS PDFs in this step.

## 4. Owner gate and next work

Run both scripts locally against existing pinned files, with no change to repo working tree, database, or certified originals. Return one QA/evidence ZIP (oil changes + QA, historical cell profile + QA). No repeat of prior data downloads. Review actual diff and historical workbook inventory before S05 decisions, then construct native normalization and physical storage tests according to [model contract](MACRO_MODEL_CONTRACT_20261206.md). Traffic report extraction and rights disposition, exact tourism/Eurostat semantic overlaps, MASE/UNRAE reuse audit, and SQL remain open.

Main checked c1e7e1ee0607fbae1901d8ba59e99ad0962fb431; latest inspected schema 077_policy_timeline_monthly_view_act_key.sql. Number 069 on main is already occupied. Do not choose final future migration number until reconciliation; preserve tested MASE DDL bytes and validate complete combined sequence. No main modifications.

Owner gate completed 2026-12-06, all three exit 0. [Independent evidence review and normalized oil delta](S05_OWNER_REVIEW_20261206.md) supersedes pending owner run. Full original old/new compared by owner; independent reviewer checks new exact cells and all workbook member hashes/physical coordinates. No new acquisition required.
