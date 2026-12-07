# Category 5: `opec-decisions` S05 decisions (2026-12-05)

[Category](README.md) · [opec-decisions](opec-decisions/README.md) · [DISCREPANCIES](opec-decisions/DISCREPANCIES.md) · [S05 quality report](opec-decisions/processed/s05_quality_report.json)

**D20: settled 2026-12-05 by the project owner, who chose the recommended option for each question. These decisions apply from the S03 complement and the S04 revision onwards.**

1. **OD-011, coverage: yes.** The owner saves the 5 missed releases manually in a new snapshot folder, following the D2 (a) protocol. They are listed in [DOWNLOAD_LIST_20261205_COMPLEMENT.csv](opec-decisions/DOWNLOAD_LIST_20261205_COMPLEMENT.csv): `316-05-mar-2020`, `307-06-jun-2020`, `212-05-jul-2021`, `210-17-jul-2021`, `30-05-dec-2024`.
2. **OD-012, event date: option (a), `event_date_rule_v1`.** An event date is taken only from an "on <date>" phrase in the intro paragraph. The date must fall 0-3 days before publication (0-45 days for Conference resolutions, which are published after the meeting). In every other case the event date stays empty; the publication date is always kept. The verbatim phrase is stored with the date.
3. **OD-014, rounding: option (a).** Values and stated totals are kept as printed. Differences of up to 3 tb/d (3,000 b/d in tables printed in b/d) are documented as source rounding, not corrected, and not recomputed.
4. **OD-015, unit: option (a).** A table that prints no unit gets `tb/d` (thousand barrels per day) with `unit_source = inferred`, based on the size of the figures and the 2019 table printed in `tb/d`. A unit printed in the table is used as printed (`unit_source = printed`). Nothing is converted.
5. **OD-006 / OD-009, image tables: option (a).** The curator transcribes the 41 image tables (40 release images 2024-2026 and the 13th ONOMM PDF) from the saved files. Each transcribed table is checked against its stated totals. The owner checks a sample against the images. Transcribed cells are marked `reading = transcribed_from_image`, and a table that fails its sums is not used.
6. **OD-013, Iran 2016: option (a).** The row is kept as printed, flagged and excluded from certification. No correction.
