# EAFO acquisition review — 2026-11-27

R1 archive `WDS_EAFO_20261127_140004.zip`, SHA-256 `3172170c7a9c08052546d7338540e7c17be08ebc9098a7fa4f63f741e5fd0f56`, 2,191,137 bytes. CRC PASS, 221/221 manifest reference hash/size matches. Chrome fallback succeeded. 35/57 pages captured; 21/34 infrastructure pages; 22 navigation failures with HTTP 429; 40 reported failures including missing target links and Edge launch fallback. 220 rendered charts, 58 nonempty, 2,352 runtime points. 57 original HTTP data responses, 53 match 303 declared CSV URLs, four additional map files. Matched CSVs contain 864 data rows, 2,342 value positions, 449 blanks. Metadata PDF captured. Empty charts not evidence of absent data. [R2 recovery](gap-recovery/README.md).

## R2 and source inspection

Recovery ZIP `WDS_EAFO_RECOVERY_20261127_140923.zip`, SHA-256 `c4566b34e3beae72eb6f0b852b2f40edd478a15e54e743094f22d3616cc082e4`: CRC PASS, 445 references (413 CSV responses, 32 HTML), 445/445 exact hashes and sizes. Combined 666/666 references verified. R2 completed despite cooldowns; 51 logged failures = 25 repeated 404 pairs + one EU27 target page without CSV configuration. 470 actual CSV URL occurrences including 4 map files; 436 unique hashes, 6,305 data rows, 11,583 value positions. No source bytes altered. Two complete local normalizer runs generated identical CSV bytes; final SQL preflight regenerated and verified exact hashes. Original R1 lacked per-response retrieval timestamp; do not invent one. [QA](NORMALIZATION_REVIEW.md).

## Final review — 2026-11-29

Both retained archives and all 666 manifest references reverified independently; CSV census and per-family states match owner normalization report. [S09 certificate](CERTIFICATION.md) covers acquired source-labelled periods and explicit gaps, not all possible EAFO exports. No second network retrieval claimed.
