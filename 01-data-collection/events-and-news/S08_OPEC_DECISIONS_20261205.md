# Category 5: `opec-decisions` S08 decisions (2026-12-05)

[Category](README.md) · [opec-decisions](opec-decisions/README.md) · [S08 log](opec-decisions/processed/S08_SQL_RUN.log) · [D21/D22](S06_OPEC_DECISIONS_20261205.md)

**D23: settled 2026-12-05 by the project owner ("tutte consigliate": the recommended option for every question).**

1. **OD-022, repeated decisions: option (a).** `repeat_rule_v1` is confirmed. Decision counts and features use first publications only (`is_first_publication = 1`); repeated rows stay loaded and visible. No owner list for paraphrased repeats (`307-06-jun-2020` #2 stays counted; documented limit).
2. **OD-025, units: option (a).** `kbd` is read as another spelling of `tb/d` (thousand barrels per day): no numeric conversion. Those cells enter the country-month target view through a new additive migration; the printed unit stays `kbd` in the facts. `t/b` stays out.
3. **OD-021 / OD-025, period ranges and undated headers: option (a).** Cells covering several months or with no single stated month stay out of the country-month view. No expansion rule.
4. **Signed changes in the monthly view: option (a).** One sum per printed unit; decisions in other units are counted, not converted.
