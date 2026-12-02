# Eurostat electricity — final cumulative S06 candidate (2026-12-02)

[Baseline certificate](../CERTIFICATION.md) · [P01–P04](POST_S09_REVIEW_20261202.md) · [Complementary acquisition](COMPLEMENTARY_CANDIDATE_20261202.md) · [Final pins and QA](final_candidate.json) · [Cumulative runner](electricity_final.py).

Both exact historical metadata annexes recovered (HTTP 200, gzip/ZIP and SHA-256 verified); two legacy API codes remain 404. Historic source header uses product=6000 and consom codes, 40 periods 1985-S1–2007-S2. Household 1,461 series / 58,440 positions / 25,326 numeric; non-household 1,884 / 75,360 / 31,908. All original dimensions, tokens, flags and missing cells retained. The annexes include historic currencies, obsolete EU aggregates and variants of industrial standard consumers not present in merged sources. Non-household diagnostic comparison for nine suffix-0 standard-consumer codes yields 13,608 exact numeric matches, 14,646 absent numeric in corresponding current keys (including NAC and retired geo aggregates), 3,654 unmerged variant positions, zero differing matched values. The household comparison is computed against the pinned raw 204 at owner replay; not independently completed here. Candidate historical mapping is diagnostic only; not a normative code correspondence, no automatic coalescing, no currency conversion, no treating source-vintage duplicates as independent data. Historic annexes cannot supply modern-band missing Italian observations in 2008–2010; no imputation.

| Source grain | Cells | Numeric |
| --- | ---: | ---: |
| 204 frozen household | 239,085 | 83,925 |
| 205 non-household | 287,133 | 95,895 |
| 204_c household annual components | 114,336 | 65,486 |
| 205_c non-household annual components | 153,414 | 78,997 |
| Two historical annexes | 133,800 | 57,234 |
| Total source positions (not independent observations) | 927,768 | 381,537 |

Two fresh offline replays of all five additions match exact decoded CSV pins; 688,683 independently checked reverse locators (value, raw token, dimensions and period), five source-hash negative fixtures pass, Python compile passes. Distinct from initial raw-dimension-order exports, final exports have canonical table column order and source IDs, new decoded hashes intentionally pinned. No source-value changes. Existing 030/031 untouched. Proposed 056/057 on candidate branch, **not certified**: separate non-household semester fact, annual component fact with consumer class derived from source ID, historical annex fact with original codes. EUR modern nonhousehold and annual component views separate from original household view. No unit invented for component source; do not aggregate overlapping component categories or treat business price as actual public charging tariff. Expected SQL view counts 28,309 and 50,027, baseline 7,805; 444 baseline MASE comparisons. SQL runner uses same disposable database for baseline and all five new source snapshots, full readback twice and zero repeat inserts per fact load, mutation rollback per source and three FK negative checks. Original releases and normalized archive publication follow SQL. Actual SQL and remote publication pending; integrated category build/restore not tested.

**Final owner gate**: fetch candidate branch, run `python electricity_final.py --dataset <dataset> --package <complementary.zip> --historical <historical.zip> --out <new-directory> --target <commit>` using Python 3.11, pyodbc, ODBC18, Linux Docker and authenticated gh. No further source downloads. Original packages and generated normalized archive are published to private GitHub Releases with verified digest. Evidence ZIP contains SQL, replay QA, overlap diagnostics and Release pins. Keep baseline files unchanged. All new data remain S06 until evidence review. Other price datasets (volumes and network split) deferred as documented, no further marginal acquisition intended.

## Post-freeze outcome

[Additive S09 certificate](CERTIFICATION_POST_S09.md): real SQL and independent additive replays passed; three Release assets verified. The preceding text records the frozen candidate.
