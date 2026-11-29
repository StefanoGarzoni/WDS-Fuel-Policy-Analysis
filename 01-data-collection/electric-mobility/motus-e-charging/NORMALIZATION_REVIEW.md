# Motus-E normalization review — 2026-11-29

**S06 historical checkpoint; S07–S09 subsequently passed.**

| Check | Result |
| --- | --- |
| Archive SHA/CRC and manifest objects | 2/2, 359/359; 326 distinct byte hashes |
| Workbooks | 12 / 22 sheets, 1,207 raw cells, 792 mapped positions; 762 exact numeric source tokens, 30 blanks; 37 formula cells overall (two external references) |
| R1 workbook sums | 31/31 within 1e-8; 26 exact |
| HTML | 234 summary positions, 204 explicit month labels, 30 undated; six conflicting period/metric combinations |
| PDF/figure selected observations | 631 across 27 source objects and 85 sections; 345 PDF / 286 image |
| Selected visual arithmetic | 77 checks; 72 pass (including display-rounding checks), five retained nonzero residuals |
| Unknown-power footnotes | 302 (2022-12), 173 (2023-06), 313 (2023-09); all 16 selected infographic class sums reconcile including explicit unknowns |
| Region AC/DC table sums | 8/8 printed column sums agree; 2025 headline differs by one for both installed and active |
| Key uniqueness | 1,657 unique mapped positions; 1,207 raw workbook coordinates; 192 documents |
| Precision | 117 explicit decimal(20,4) projections; original tokens unchanged, exact decimal(38,20) retained for 762 mapped workbook numeric positions |
| Reproducibility | Two complete original-to-export runs identical; frozen preflight PASS |
| SQL expected | 326 snapshots, 192 documents, 1,657 infrastructure and 1,207 raw workbook cells (3,382 rows); 1,657 exact-view positions and six 2020–2025 Motus/EAFO/Ember annual comparisons |

Source images manually reviewed, selected printed numeric labels transcribed once; not independent double transcription. Regional 2024/25 and power table 2024 checked against embedded PDF text and rendered table; city table text retained as printed (2024 has nine rows despite top-ten framing). 2023 map colors not converted into exact counts. Earlier image table reference labels inferred only from matching national totals, explicitly flagged, not used for strict time-aligned analysis. HTML conflicts retained, not resolved by assumed article dates. Installed versus active and differing provider scopes remain distinct. No unverified publication dates assigned. [Frozen manifest](processed/sql_candidate_manifest.json). Pipeline and detailed QA now versioned. Owner SQL test subsequently passed.

## Final review

Owner SQL proof at candidate commit: 3,382 rows exact twice, 0 second imports, 1,657 exact-view positions, 762 native numeric values, six annual cross-source rows and constraint rollback PASS. Reviewer re-executed the full pipeline from both original ZIPs, reproduced the five export and five profile hashes and byte-identical tested manifest, reran the preflight on the handoff, and matched six Python and four published profile hashes against Git; all three DDL hashes match the owner CRLF and canonical LF bytes. EAFO reference CSV independently verified against its frozen original recovery archive. No independent second SQL run or independent double visual transcription. [Review](processed/s09_review.json).
