# Motus-E post-S09 — additive S09 and recovery disposition (2026-12-01)

**PASS · P01–P07 closed for the selected recovery scope.** Baseline [certificate](../CERTIFICATION.md) · [P01–P04](POST_S09_REVIEW_20261201.md) · [P05 frozen design](POST_S09_CANDIDATE_20261201.md) · [SQL evidence](post_s09_20261201/sql_integration_evidence.json) · [independent review and artifact pins](post_s09_20261201/s09_review.json).

| Layer | Verified |
| --- | ---: |
| Snapshots / documents | 329 / 241 |
| Observations (baseline + 192) | 1,849 |
| Native workbook cells / exact numeric | 1,207 / 762 |
| New geography positions | 70 region / 59 province / 63 national |
| SQL load groups / repeat insertions | 4 / 0 |
| Annual cross-source comparison rows | 6 |
| New metric aggregate groups | 18 |
| Negative mutations with rollback | 3 |

Owner SQL Server 2022 Developer 16.0.4325.4, isolated instance; all fields read back exactly twice, exact view 1,849. No DDL change (001/039/041). The first handoff stopped before SQL due to dependency versions. The successful retry used an isolated venv, PyMuPDF 1.26.7, beautifulsoup4 4.14.3, pyodbc 5.5.0; same candidate, no data change.

Independent review: attached owner evidence ZIP CRC and SHA-256 verified; all eight member bytes retained separately in Git with exact SHA-256 and Git blob identities. Two fresh local normalizations of the 23-object source package matched retained observations, locators, normalization review and newly reconstructed original archive hash. Release asset 818795775 (three new originals, 1,494,201 bytes) remote size and digest verified; independent remote archive download not performed. All 20 reused originals remain in previously pinned archives. No independent real SQL rerun or second visual transcription claimed. [Release evidence](post_s09_20261201/release_evidence.json).

## Replay and load

Preserve baseline exports unchanged. Use additive [facts](post_s09_20261201/candidate/post_s09_observations.csv), [documents](post_s09_20261201/candidate/post_s09_documents.csv), [snapshots](post_s09_20261201/candidate/post_s09_snapshots.csv), [locators](post_s09_20261201/candidate/post_s09_locators.json). Append once using existing composite keys and exact native workbook view. The frozen [handoff](WDS_MOTUS_POST_S09_SQL_HANDOFF.zip) and its unpacked [runner](post_s09_20261201/motus_post_s09.py), [selection](post_s09_20261201/selection.txt), [contract](post_s09_20261201/post_s09_contract.json), [review manifest](post_s09_20261201/review_manifest.json) reproduce the selected scope from pinned R1/R2 and the new originals Release. Install pinned dependencies in a venv before replay. Use runner `--rebuild-package --new-originals <new-originals.zip> --dataset <dataset> --cache <cache> --out <new-dir>`, then `--package <reconstructed_review.zip> --preflight-only --dataset <dataset> --cache <cache> --out <another-new-dir>`. Logical reconstruction pins all 23 object bytes. Integrated loader must include the additive rows; B01–B06 remain separate.

## Final disposition

National 25/25 quarterly reference periods retained. Material additions improve partial regional/provincial coverage, power shares, activation and motorway indicators. Do not equate partial ranks with total territories or installed with active points. 217 repeat groups (25 differing-value groups) were retained as source-specific observations; no arbitrary revision choice or deletion. Unverified historical publication dates, remaining territorial gaps, paid 2023 full report, two earlier 404s, ambiguous June 2023 Campania date, map-only estimates, redundant headlines and marginal forecasts remain explicitly excluded/deferred per P01–P04. Revisit only on material new evidence. No blanket redistribution claim; private research retention. No further recovery or SQL handoff for Motus-E before category-wide integration unless new material evidence/failure.
