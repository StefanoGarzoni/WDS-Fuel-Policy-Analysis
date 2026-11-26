# UNRAE acquisition review — 2026-11-26

**S03 in progress.** Base archive verified, no final coverage claim.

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
