# MIMIT charging costs — post-S09 additive certificate (2026-12-02)

**S09 · P01–P07 closed for the selected recovery scope.** [Frozen baseline](../CERTIFICATION.md) · [Coverage audit](POST_S09_REVIEW_20261201.md) · [October candidate](OCTOBER_CANDIDATE_20261201.md) · [Final independent review](october_20261202/s09_review.json).

| Verified layer | Result |
| --- | ---: |
| Reports / snapshots | 15 / 15 |
| Physical facts | 4,188 (4,143 + 45) |
| Exact prices / estimates / headlines / survey views | 174 / 696 / 75 / 79 |
| Target monthly series | 32 x 24 months (2024-11–2026-10) |
| Exact all-field readback | Twice; zero second-load inserts |
| Same-edition geometry / PUN / extrema groups | 90 / 228 / 192, zero failures |
| MASE retrospective comparison pairs | 48 |
| Negative mutation / rollback | PASS |

Owner real SQL Server 2022 Developer 16.0.4325.4 at tested commit `93afaaaf789f59541c3f856790f89aae8bbbe0ed`; existing 001/044, no DDL change. Baseline full canonical replay matched frozen exports, two October replays matched pins. Independent review of the attached 13,210-byte evidence ZIP verified SHA-256, CRC, all eight members and exact identities; two fresh October normalizations from the acquired original reproduced all four October files. Remote original Release asset 821114966 size/digest match the verified local package (no independent remote byte download). No independent second SQL execution or second manual visual transcription claimed. Full integrated build/restore remains separate.

## Reproduction and load

Preserve frozen baseline files. Append only the new [snapshot](october_20261202/october/october_snapshots.csv), [report](october_20261202/october/october_reports.csv) and [45 facts](october_20261202/october/october_observations.csv) by existing keys. [QA](october_20261202/october/october_qa.json) · [SQL proof with all 48 fuel pairs](october_20261202/sql_integration_evidence.json) · [exact original evidence ZIP](october_20261202/WDS_MIMIT_OCT_20261202-082136_EVIDENCE.zip) · [generated runner](october_20261202/generated_sql_runner.py). Retrieve the original PDF/index/manifest package using [Release evidence](october_20261202/release_evidence.json), SHA-256 verified. Extract [frozen handoff](WDS_MIMIT_OCTOBER_SQL_HANDOFF.zip); with PyMuPDF 1.26.7, `python mimit_october.py --package <original-archive> --out <new-directory>` regenerates the additive files. The handoff reproduces the combined SQL gate; no additional run needed for this certificate.

## Final disposition

The 40 repeated-vintage raster charts are retained in original archives but deferred: the 32 target series have complete retrospective monthly coverage; no exhaustive historical revision audit claimed. The 45 October positions preserve printed labels, geometric uncertainty, PUN replicas, survey and cost semantics; no extrapolation or source correction. Five archived capture original URLs still 404, both November probes 404 and November unindexed at refresh; no claim of nonexistence. No equivalent machine-readable historical public tariff series verified. Household electricity and retail fuel are complementary, not substitutes. Revisit only on material new evidence. No further marginal recovery before category-wide integration.
