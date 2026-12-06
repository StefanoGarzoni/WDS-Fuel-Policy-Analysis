# MIT selected road summary extraction — 2026-12-06

**Status:** S05 partial, 8 reviewed tables / 260 physical numeric cells. No S09, no SQL Server execution. Four frozen MIT reports from traffic/tourism R1; no ANAS internal-use bulletin published or used here. Scope restricted to road rows of the two explicitly printed annual percentage-change tables per report, not all document data or an absolute traffic series.

| Edition | Pages (1-based PDF) | Latest period | Values |
| --- | --- | --- | ---: |
| 2025 Q3 | 15, 16 | Jan–Sep 2025 | 60 |
| 2025 Q4 | 17, 18 | Full 2025 | 60 |
| 2026 Q1 | 16, 17 | Jan–Mar 2026 | 70 |
| 2026 Q2 | 16, 17 | Jan–Jun 2026 | 70 |

All four source PDFs verified against exact full SHA-256 and size, receipts/manifest equality and R1 archive SHA verified. Pages rendered and road portions visually checked. Extract only five printed road rows (light/heavy motorway and ANAS; bus ANAS), checking title, table ID, year pairs, partial-period header, number of cells, labels, word geometry, column direction and consistency of PDF text and word tokens. No OCR, graph estimates, conversion to levels, or unrelated rail/air/fleet facts. Values are reported percent changes; underlying measures vehicle-km and TGM distinct. Each row preserves PDF SHA, report edition, page/table, raw percent token and bounding box in PDF points. Original order switches between 2025 and 2026 (ANAS/motorway versus motorway/ANAS); exact version-specific mapping visually verified. Latest period comparisons use like partial-year benchmarks indicated by table header, while historical years use full-year comparisons. Keep reference year and month in key.

Actual two complete runs yielded identical CSV (SHA-256 4e0705bf6476e1f784e8012d73a1243fdc9157c48b103c8597d5f09b25b6c668), exact serialized readback and identical QA (SHA-256 07b86e7c31dab729372d7ba6f86738a6c7a2adec48f6692c925cb3aae3cacea1). 260 distinct physical edition/table keys, 85 candidate common comparison keys (network, vehicle, year/month and reference year/month), 68 with consistent reported values, 17 with differing values across reports. All variants retained; no implicit selection of latest or assertion that differences are necessarily revisions rather than changing scope/rounding. Never aggregate the percentage changes or sum TGM and vehicle-km. The two benchmark tables can report the same comparison for 2020/2019; preserve source evidence, do not treat as additional independent traffic. Published PDF is exact provenance for MIT reports of ANAS-derived statistics, not an assertion of rights for separately acquired ANAS-marked documents.

Replay with PyMuPDF:
```sh
python extract_mit_road_summary.py --archive WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip --out mit_summary
```
[Runner](extract_mit_road_summary.py) blob ef2d0cd462559bb4f928781923b7ff81c5e8412e, SHA-256 e4a96a8b78c68fe7882699926e6a143692bebc986a43bbab0ec238fa9c2da984. [QA](mit_road_summary_qa.json). Exact source geometry depends on compatible PDF parser version; do not silently waive pins. Full document review, older MIT/CNIT, historical tables, unresolved ANAS rights, publication and physical SQL still pending. No new migration; main checked c1e7e1ee0607fbae1901d8ba59e99ad0962fb431, no main edits. Category 4 1/7 S09.
