# UNRAE acquisition review — 2026-11-26

**S03 verified for indexed scope; earlier discovery open.** Chronological acquisition history follows.

| Check | Result |
| --- | --- |
| Base SHA-256 | `d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f` |
| ZIP members / CRC | 400 / PASS |
| Manifest references verified (SHA-256 and byte size) | 406/406 |
| Distinct referenced files | 399 (192 PDF + 207 HTML) |
| PDF pages | 3,547 |
| PDF classification by associated article | 155 monthly; 20 annual summary; 16 annual book; 1 seed |
| Distinct monthly hints with acquired PDF and detectable powertrain section | 153/167 (2012-12–2026-10) |
| Missing hints | 2012-12–2013-04; 2026-01–2026-09 |
| Other article failures | 4484, 5862, 7215, 5424; no PDF link found by initial runner |

Original October 2026 report contains both whole-market and excluding-rental tables. PHEV+REx year-to-date whole market = 139,511; excluding rental = 56,603. Scope and parent/subcategory hierarchy must be preserved (including alternative HEV decompositions). Do not combine pages or double-count. Exact table and publication vintage validation pending.

Recovery URLs identified from official UNRAE pages; network fetch from reviewer failed with DNS error. [Recovery script](recover_unrae.py) will be executed by owner against the immutable base ZIP. No full extraction or SQL gate claimed. Public availability does not establish an open redistribution license; retain originals locally pending permissions.

## Recovery round 1

- Archive SHA-256 `bfd40abe2be8b8118d98fb11f902680a731cd67e55b4c7791ccb67eacae7820a`; CRC PASS; all 31 recorded article/attachment references match size and SHA-256; 8 new unique PDFs.
- Seven recovered monthly documents contain an identifiable powertrain section (five early reports and January/September 2026). 2023 Annual Report: 131 pages. Document-level coverage is now 160/167, not a completed cell census.
- Remaining seven PDFs: February–August 2026, exact attachments found in official mobile pages but all returned HTTP 404. Main/apex host alternatives preserve the full path. Reviewer curl to main host failed DNS, so alternative success must be verified by owner.
- Four attachmentless notices: 4484 links to acquired Book 2018 (4483); 5862 links to acquired annual summary 2021 (5861); 5424 links to acquired May 2021 structure (5419); 7215 links to the 2023 summary announcement (6789), and the direct 2023 Annual Report PDF was recovered. No additional monthly gap attributable to these four pages.
- [Targeted host retry](recover_unrae_mobile_pdfs.py) accepts only the frozen first recovery and its exact seven failed attachment records; preserves original and attempted URLs and publishes a separate local ZIP. No live test or completion claim yet.

## Recovery round 2 and indexed scope closure

Final archive SHA-256 `3ea06cb934a6eb51250063d4c3fe5643e369c9840611022548388f5d51f57b27`, CRC PASS, all seven references match size and SHA-256. Across three frozen archives: 207 distinct PDFs, 3,701 pages, 444/444 manifest references verified. All 167 indexed monthly publication hints (December 2012–October 2026) contain a detectable powertrain table. This closes the indexed document gap, not all historical availability. [Profiling review](PROFILING_REVIEW.md).

A directly indexed [April 2011 report](https://unrae.it/files/apr11_strut_merc.pdf) shows earlier monthly publications exist. The legacy filename probe covers 35 candidate months, maximum three guessed paths per month, with pacing, original hashes and explicit failures. Its local self-test passed; actual network execution pending. Negative probes are not evidence that no reports exist. Earlier annual totals are identified in the 2025 statistical summary (1928–2025, 1943–1945 collectively missing).

## Bounded legacy probe

Archive `WDS_UNRAE_LEGACY_20261126_162522.zip`, SHA-256 `0d4387846b6626b156b13946c4c2a2015ddd6f6e479c2a00bc2e9d47f1c33ca1`; CRC and 14 PDF hashes/sizes verified. 83 attempts, 35 month hints, 14 valid single-page reports with correct printed month, 21 unresolved. 2009 comparison columns extend observations before the first recovered 2010 publication. Do not interpret unsuccessful filename probes as proof of missing publications. Total frozen corpus: 221 PDFs, 3,715 pages; selected extraction uses 199 PDFs, 326 pages. [Normalization review](NORMALIZATION_REVIEW.md).

[Final gap and scope review](gap-recovery/README.md) distinguishes original publication gaps from missing observation months and records the excluded complementary PDFs. [S09 certificate](CERTIFICATION.md) covers the selected national tables only.
