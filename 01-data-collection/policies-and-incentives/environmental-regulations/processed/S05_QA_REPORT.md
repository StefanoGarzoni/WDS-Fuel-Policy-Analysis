# S05 - Data quality and verification (2026-12-01)

Command: `python test_environmental_regulations.py --report` - 22 tests, 0 failures ([machine-readable result](S05_QA_REPORT.json)).

| Check | Result |
| --- | --- |
| Raw integrity | All 74 files are in a manifest and match their SHA-256; processed files and loader rebuild byte-identically |
| Duplicates | Event codes, obligation IDs and natural keys unique |
| Traceability | Every quote occurs in its cited snapshot; every non-procurement application date is written inside its quote; every share is written inside its quote |
| Meaning | The verb in each quote matches the obligation type (second indents and Directive 98/69 art. 2(7)(b) inherit the verb of their paragraph lead) |
| Gaps in Italian wording history | Every acquired version of c. 3-bis, DL 121/2023 art. 1 c. 2 and c. 232 gives the same dates as the row in force on that date |
| Amending-act completeness | Cumulative Normattiva notes name the same acts for c. 3-bis and c. 232 as the extraction. For DL 121/2023 art. 1 each version's note was acquired; D.Lgs. 187/2021 art. 4 has one version |
| Entry into force | 7 acts (2005 onwards) match the n-th-day rule in their own text; the 8 earlier directives rest on Cellar only (ENV-004) |
| Repeal dates | Taken from the repealing act; disagreement with Cellar on two directives (ENV-003) |
| Cross-source | D.Lgs. 187/2021 periods equal Directive 2019/1161 periods; Directives 1999/96 and 2005/55 give the same B1/B2 dates |
| Outliers | One application date precedes publication (ENV-005); one Italian deadline sequence is non-monotonic (ENV-006) |
| Pipeline defect found and fixed | The first note parser read "D.L. date, n. X" also as a law, creating four non-existent acts. Found by reviewing the event list; fixed before release; regression test added |
| Source corrections | None |

**Limit:** the tests prove that dates and shares are printed in the quotes. The assignment of a date to a vehicle scope within a multi-date paragraph was read and transcribed by an AI agent and has no independent human review.
