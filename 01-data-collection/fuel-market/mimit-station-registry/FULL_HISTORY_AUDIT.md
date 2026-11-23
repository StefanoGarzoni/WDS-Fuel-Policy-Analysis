# Full MIMIT 2015–2026 source coverage (S04)

**47 of 47 original quarterly price/anagrafica pairs have been source-audited**, preserving all **94** immutable SHA-256 pinned GitHub Release archives. The previous 28 quarter-pairs (2019–2025) are complemented by **19 actual-original CI audits** for 2015–2018 and 2026 Q1–Q3. See [all-quarter QA](processed/2015_2026_full_source_s04_qa.json), the [underlying CI run](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45151628581) and [format/duplicate original-source forensic checks](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45153257839).

| Full historical source | Source rows |
| --- | ---: |
| Raw price lines | 385,935,353 |
| Parseable price observations | 385,935,347 |
| Raw anagrafica lines | 94,610,645 |
| Structurally parseable anagrafica | 94,580,637 |
| Malformed original anagrafica | 30,008 |
| Same-day price-to-registry matches | 384,942,997 |
| Prices without same-day registry | 992,350 |

This is **S04 source coverage, not S09**. No historical full-source normalization, SQL integration or exact SQL reconciliation has been certified. The **2015** original contains exactly duplicated station-day rows (source bytes retained); malformed CSV structures and source date gaps require S05 treatment and lossless evidence. The dataset cannot yet be used as an entirely SQL-integrated analysis-ready source. The 1970 minimum collection horizon is constrained by original historical source availability starting in 2015.
