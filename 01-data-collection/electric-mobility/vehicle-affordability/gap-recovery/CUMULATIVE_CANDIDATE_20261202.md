# IEA Vehicle Affordability — P05 supplementary candidate (2026-12-02)

**P01–P04 verified for the selected acquisition frontier; P05 native candidate verified. P06 real SQL and P07 certification pending.** Existing 043/045/065 unchanged. [Acquisition plan](POST_S09_REVIEW_20261202.md) · [Original certificate](../CERTIFICATION.md).

## Acquisition and baseline

Owner ZIP `WDS_IEA_AFFORDABILITY_POST_S09_20261202-211353.zip`, 53,688,419 bytes, SHA-256 `00f24230742a3d642809137f8993f6a8bd902a350598b03c8f4def7bccdb81c2`. Independent CRC and 20 new object hash/size checks PASS; two transfer objects (companion archive and annual CSV) pins match. 48 request records: 20 retrieved (15 chart pages, four metadata pages, one official corrigendum), 28 reused references, zero failures/deferred. Owner full baseline census: 48,589 annual physical rows, 26,007 CSV + 22,582 XLSX, 22,582 common keys exact, zero physical duplicates/zeros. 2020 absent; IT/FR end 2022, ES absent, DE through 2025. No comparable national MSRP replacement identified; no aggregate/estimated TCO substitution.

## Native candidate

20 additional contributing snapshots/documents: 15 chart originals, four previously archived report PDFs under the affordability source identity, one corrigendum. 985 positions: 832 CSV matrix positions (823 present + nine explicitly ragged), 102 scalar option components (51 native points), 27 selected printed claims, 24 original/corrected printed labels. 822 numeric, 90 blank, 56 explicit missing, nine ragged absent, eight text (payback ranges); 45 negative and 29 zero native numeric tokens. Preserve signs, axes, plot geometry, dummy zeros and possible -1 battery-series plotting placeholders; these are not harmonized observations. Announced model values and repeated year labels retained without asserting observed history. No pixel estimates.

Seven already-certified cross-category 065 charts (624 native positions) referenced by exact snapshot hash through a view; the tariff chart (74 positions) excluded and left for policy scope. No duplicate fact loading.

TCO chart: 27 source rows, 26 distinct country labels, duplicate Slovakia (two rows flagged), missing Estonia. No reassignment. Modelled five-year BEV-minus-ICE TCO, EUR 2025 MER, and payback years, without subsidies. Focus pairs IT (5545,12.3), DE (3736,9.5), FR (1745,6.6), ES (4889,10.4). Running-cost savings 2020–2025 chart covers China, US, UK, not focus-country MSRP. Source axes, notes, original tokens and qualifiers kept.

27 selected report text claims anchored to original page text: 2020 global approximate BEV/PHEV prices and spending, 2021 sales-weighted prices in global/regional scopes, German 2024/25 price premiums, EU April 2026 scenario at 30,000 km/year. Approximate/inequality qualifiers retained; no harmonization with 2025 USD MSRP. Four companion PDFs (790 pages) screened by candidate; selected claims only, not exhaustive extraction of all available reports or figure values.

## Corrigendum disposition

Nine-page notice addresses report pp18,26,85,108,109,209. The archived 2026 report contains corrected p109 operating-cost labels and corrected p209 year 2035, verified by exact text anchors. Notice pp1–2 visually inspected: 24 printed values, 12 original/corrected pairs, eight changed (US/EU four each). Gasoline absolute annual cost and signed BEV cost difference remain separate; e.g. EU home charging difference -740 to -710 USD/year. No OCR or unlabelled figure pixel inference. Other replacement figures preserved in original notice; no exhaustive figure-by-figure equivalence or blanket annual revision asserted. No changes to previously certified annual facts.

## Replay and real SQL gate

Two byte-identical full normalizations and third manifest-checked replay PASS; independent reverse native chart coordinate audit 934/934, exact text anchors and visually verified corrigendum labels. Local equivalent SQLite evaluation of all seven actual CHECK predicates zero violations, four negative predicate fixtures PASS, declared string widths, keys, FK census and exact decimal capacity PASS. SQL Server and PowerShell not locally executed.

| Candidate artifact | SHA-256 |
| --- | --- |
| aff_supp_cells.csv | 57efb29463db47e4ee642690b61b10d9cc9a17ca06161c7be30617249d7a1943 |
| aff_supp_documents.csv | b8e02e1cd8fa2499742803026aaed99c2ebe579ad3240dfe269e1e6b750cff09 |
| aff_supp_qa.json | a590a0e2dfeac85489a69fd00f5f5df2a9eac3eb72033b3698f82eb44eb6ccbf |
| aff_supp_snapshots.csv | 7420ba5b4b784a306f75f94c06d02c04684f3eca8cc21abac0995a7024a893cf |
| candidate_manifest.json | 6228a4e0057853d63e166824dcbf702f83fc0780fa960f0ff4661f9eca682f44 |

Normalizer SHA-256 `7c655a1a5f14c4fa7b542ae8defc2812cf9f34282b17b8846214bf503cde7822`; runner `1470f589dd0a6a73baabf92430ea49b800d427b5654e8719c11ef913e57d6226`; verifier `8b15e8ed3d6ca80ec4d8923ab49a037de16c428982e5025279fec99c5d7ecd9e`; reviewer audit `3721be36d267f1794885600383932f3dc6733648708022dcb050ab7ea775f8ff`; proposed 066 DDL `163a5bbebb1d6f812f558d585cca96adba9a2928af02f9104d2223bb1bff47ed`; handoff ZIP `7498d664d77e80012107d7fc1bdd11fb9420ffd4a21cbd36f297c0840a3c1b0a`.

Real gate: pinned baseline `a7c51df615a7ce0188e41a3b8de338c2f0520ae5`, independently replay 065 from both prior original archives and frozen manifest; load 217 previous source snapshots, 108,874 annual positions, 33 original affordability chart documents/1,551 positions, 176 trend supplement documents/35,051 positions. Apply additive 066 twice, full typed staging and all seven CHECK definitions before bulk loads. 20 additive snapshots/documents and 985 native cells, expected 237 total snapshots, 137,684 numeric wire values. Ten logical load groups exact twice, zero repeat inserts, all 12 old views and definitions unchanged, six negative rollbacks, trusted keys and exact full post-rollback readback. Five new views expected: 934 chart native positions, 27 printed claims, 24 revision values, 27 TCO rows, 624 shared 065 references. Owner SQL gate followed by private Release and fresh verified retrieval of two assets; no schema on main yet and no P07 claim. Integrated B01–B06 remains separate.

## Final result

P06/P07 PASS for selected scope; [certificate](CERTIFICATION_POST_S09.md). Ten logical load groups exact twice, 12 prior views and definitions unchanged, six rollback tests, trusted keys and both private assets verified. Proposed 066 is now certified; no permanent deployment.
