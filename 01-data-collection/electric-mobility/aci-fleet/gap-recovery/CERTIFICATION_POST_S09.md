# ACI turnover — additive S09 and post-S09 closure (2026-12-02)

**S09 · P01–P07 closed for selected scope.** [Frozen stock certificate](../CERTIFICATION.md) · [Candidate](TURNOVER_FINAL_CANDIDATE_20261202.md) · [Review pins](final_20261202/s09_review.json) · [SQL evidence](final_20261202/sql_evidence.json) · [Originals, normalized exports and handoff](final_20261202/release_evidence.json).

| Verified layer | Count |
| --- | ---: |
| Existing typed stock facts (unchanged) | 30,485 |
| New source snapshots / native rows / populated cells | 49 / 28,197 / 294,195 |
| New typed workbook counts / Auto-Trend counts | 82,806 / 10,225 |
| Total new typed facts | 93,031 |
| Count view excluding flagged printed totals | 92,777 |
| Monthly Auto-Trend series | 25 × 322 months, Jan 2000–Oct 2026 |
| Annual Auto-Trend reconciliation | 725/725 |
| Stock-flow comparison pairs | 27 |

Owner SQL Server 2022 Developer 16.0.4325.4 at candidate `f9f0f58b1df7cbf0b15b511a9d7866c016c64a24`: 001/037/038 preserved, 062/063 applied, exact readback twice and zero repeat inserts for all three additive load tables; 82,806 workbook locators checked, three negative rollbacks. No full previous stock reload or integrated DB/restore claim. Owner xlrd 2.0.2 / openpyxl 3.1.5 / PyMuPDF 1.26.7 double replay matched exact decoded CSV hashes. Differences from preliminary FreeXL counts reflect reader/cached-cell coverage and 975 supplement PDF positions; final owner reader counts authoritative. No independent full xlrd replay or real SQL rerun claimed.

Original owner evidence ZIP SHA-256 `315f99a1ec3f8f29b1294e3126f334258eb343368fa891b77729511f252babfe`, CRC and internal hashes checked. Exact SQL/release JSON bytes in Git; normalized ZIP and supplement ZIP retained byte-identically as verified Release assets. Outer evidence ZIP envelope not duplicated in Git; all four constituent files preserved. Four Release asset metadata sizes/digests verified; no independent remote byte download. Retrieve original acquisition, supplement, normalized archive and pinned handoff using release evidence; verify SHA-256. Extract handoff and use its runner with original package, supplement as supported by runner, and frozen schema; exact decoded CSV hashes authoritative. Use normalized archive for integrated load; native rows and typed observations overlap, never sum them.

## Final materiality disposition

December 2022 recovered by January 2024 report; no monthly gap across the 25 selected Auto-Trend series. Retain all publication vintages; 366 differing overlap groups, not an automatic correction. 254 printed territorial annual totals in 2024–2025 flagged/excluded from filtered view only; original values remain. Annuario regional cohort ambiguity excluded from typed geography, source-native rows retained. Six early PRA years 1970, 1972–74, 1976–77 remain missing; tax-paid series is not equivalent. Existing 156 stock differing-value groups, source residuals and missing/negative values remain. No exhaustive ancillary workbook semantic mapping claimed. Revisit only material new evidence. Next Eurostat Charging. Category-wide B01–B06 integration still pending.
