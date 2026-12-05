# Category 5: `opec-decisions` S06 decision (2026-12-05)

[Category](README.md) · [opec-decisions](opec-decisions/README.md) · [D20](S05_OPEC_DECISIONS_20261205.md)

**D21: settled 2026-12-05.** The curator proposed option (a) as the recommended one; the project owner replied "vai" (go) without choosing another option, so the recommended option is recorded.

- **Availability for forecasting: option (a).** An OPEC release is usable from the day after its publication date (Europe/Rome), as for `official-press` (D15). `available_from_date = published_date + 1 day`. Forecasting joins use only this date; event, effective and retrieval dates are never used for joins.

**D22: settled 2026-12-05 by the project owner ("1b, 2 consigliata, 3a"), after the S06 run.**

1. **OD-020, decision statements: option (b).** The curator first revises the extraction rules: only statements with a decision verb about production; graduated 2025-2026 "production adjustment of X" increases typed as `increase`; market outlooks and reminders of earlier decisions excluded or typed separately. Then a new review sample goes to the owner. Until it is reviewed, decision rows stay `certifiable = false`.
2. **OD-018, the 6 tables without an independent check (`557`, `563`, `566`, `569`, `583`, `587`): stay restricted** (72 cells, `certifiable = false`). No owner sample check.
3. **Catalog vs ER status: option (a).** `source_catalog.csv` keeps `design_status = candidate` until DDL exists at S07, then `ddl_defined`, as for `official-press`. `ER.md` keeps "Logical".
