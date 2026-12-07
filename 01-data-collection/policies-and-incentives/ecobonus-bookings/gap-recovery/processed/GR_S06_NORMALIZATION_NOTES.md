# Gap recovery S06 normalization (2026-12-03)

Output: [gr_utilization_reported.csv](gr_utilization_reported.csv), 34 rows (R1 25, R2 9), built by `python build_gap_recovery.py`, together with [the loader](../load_gap_recovery_sqlserver.sql).

**Values**
- Values are the printed numbers. The Italian thousands separator is removed and the decimal comma becomes a point.
- No rescaling: "milioni" stays `EUR million`.
- Two words are stored as fractions: "metà" = 0.5 and "un quarto" = 0.25.

**Counts**

| Field | Count |
| --- | --- |
| Units | 17 percent, 8 bookings, 4 EUR million, 3 EUR, 2 fraction |
| Qualifiers | 28 EXACT, 3 OLTRE, 2 QUASI, 1 CIRCA |
| Rows with a reference date | 9 |

**Rules**
- Nothing is derived, estimated or imputed. Shares are never converted to counts.
- Rows overlap across scopes and segments, so never sum them.
- No correction was applied: [corrections.json](../../corrections.json) stays empty.
- EBB-010 concerns P1, which is not loaded.
