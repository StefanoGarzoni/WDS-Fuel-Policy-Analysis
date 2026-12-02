# Eurostat electricity prices — additive S09 and post-S09 closure (2026-12-02)

**S09 · P01–P07 closed for the selected scope.** [Frozen household certificate](../CERTIFICATION.md) · [Final candidate and design](FINAL_CANDIDATE_20261202.md) · [Review and exact evidence pins](final_20261202/s09_review.json) · [Exact owner evidence ZIP](final_20261202/WDS_ELECTRICITY_FINAL_20261202-132947_EVIDENCE.zip) · [Release manifest](final_20261202/release_manifest.json).

| Grain | Physical cells | Numeric |
| --- | ---: | ---: |
| Household semester (030/031 unchanged) | 239,085 | 83,925 |
| Non-household semester | 287,133 | 95,895 |
| Annual components (household and non-household) | 267,750 | 144,483 |
| Historical household and non-household annexes | 133,800 | 57,234 |
| Total source positions, not independent observations | 927,768 | 381,537 |

Owner real SQL Server 2022 Developer 16.0.4325.4, candidate `df698a4c203b458622eceab40961d37f05a18006`. Same disposable DB: 6 sources/snapshots, exact readback twice and zero repeat inserts for baseline and all five additions; three new tables, exact EUR views 28,309/50,027 and unchanged household 7,805; 444 retrospective MASE pairs; six mutations detected and rolled back, three FK negatives rejected. No persistent or integrated database claim.

Independent review: attached 13,453-byte evidence ZIP SHA-256/CRC and six member hashes checked; exact ZIP retained in Git. Two fresh local additive replays from both verified original archives match all five decoded CSV pins and QA byte for byte; non-household overlap exact, household overlap owner result and detailed counts reconciled, no independent rerun of household overlap or second real SQL execution. All three remote asset sizes/digests match owner evidence; no independent remote byte download. Use the [Release manifest](final_20261202/release_manifest.json) to retrieve the two original archives and the normalized archive; verify SHA-256. [Runner](electricity_final.py) reproduces the five exports from pinned sources using `--package <original-zip> --historical <historical-zip> --dataset <dataset> --out <new-directory> --offline-only`; decoded CSV hash contract is authoritative across gzip implementations. The full runner reuses the baseline SQL test and applies 056/057. Source registry includes five separate source IDs; integrated loader must include these and the three new grains without duplicating baseline data.

## Materiality disposition

Historical diagnostic: household 16,299 exact matches, 9,027 absent corresponding numeric; non-household 13,608 exact, 14,646 absent corresponding numeric and 3,654 unmerged variants; no differing matched values. These include historical currency and retired aggregate coverage, not automatically comparable modern-band observations. Keep both annexes and do not coalesce or count repeated vintages as independent. Forty early Italian modern-band nulls remain (2007-S2 and X_TAX through 2010-S1). Study-period household EUR target 900/900. Non-household highest DE band three missing at 2019-S1; DE VAT missing 2017/18. Keep exact source flags, missing, zeros, negatives and distinct units/currencies; no imputation. Two legacy API 404s superseded by successful exact annex retrieval; volume and transmission/distribution detail deferred on materiality grounds, see P01–P04. Revisit only on material evidence. No additional acquisition or dataset-level SQL gate required before integrated category build.
