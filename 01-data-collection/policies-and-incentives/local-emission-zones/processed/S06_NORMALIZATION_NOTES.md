# S06 — Cleaning and normalization (2026-12-01)

Reproduce: `python -B normalize_local_emission_zones.py` (needs `pdftotext`; built with 4.00). It writes three CSV files and the SQL loader; the tests compare them byte for byte.

| Output | Rows | How produced |
| --- | ---: | --- |
| [access_restrictions.csv](access_restrictions.csv) | 67 | Manual transcription in the script, checked against the text at build time |
| [access_restriction_conditions.csv](access_restriction_conditions.csv) | 23 | Mechanical cut of each annex at its section headings |
| [access_restriction_zone_municipalities.csv](access_restriction_zone_municipalities.csv) | 560 | Mechanical parsing of the two lists |

- No source corrections. Original labels, area wording and condition texts stay in Italian.
- Text normalization only: line breaks and runs of spaces collapsed; standalone page numbers and signature footers removed.
- Codes (`vehicle_category`, `fuel`, `area_code`, `days_code`) are derived; the printed class label and area bullet are kept next to them.
- One row per fuel where the annex prints several fuels for a class.
- `season_from_mmdd`/`season_to_mmdd` are `01-01`/`12-31` only where the annex says all year; all-day rules have null clock times.
- Unknown values stay empty (SQL NULL). A repeated rule in a later act is a new version row, not a new restriction: **do not count rows across acts**.
- Conditions are not applied to rule rows. A vehicle matching a rule may be excluded or derogated.
