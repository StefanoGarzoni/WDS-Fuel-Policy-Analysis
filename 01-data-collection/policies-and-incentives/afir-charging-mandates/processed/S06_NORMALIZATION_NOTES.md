# S06 - Normalization (2026-12-01)

`python normalize_afir_charging_mandates.py` rebuilds these outputs from `raw/` only (stdlib; run from this folder).

| Output | Rows |
| --- | ---: |
| [afir_events.csv](afir_events.csv) | 17 legal events: 11 EU acts (Directive 2014/94/EU and 10 Regulations; signed 2014-10-22 to 2025-04-02) and 6 Italian acts (DL 83/2012, L. 134/2012, D.Lgs. 257/2016, DL 76/2020, D.Lgs. 199/2021, D.Lgs. 210/2021; signed 2012-06-22 to 2021-11-08) |
| [afir_obligations.csv](afir_obligations.csv) | 87 obligation rows: 76 EU and 11 IT; 57 with a numeric metric, 30 without (dates, qualitative duties, act application and repeal) |
| [act_inventory.csv](act_inventory.csv) | 48 rows: 22 acts (17 with an event, 5 acquired for a relevance check) and 26 excluded provision groups, each with a reason |
| [load_afir_charging_mandates_sqlserver.sql](../load_afir_charging_mandates_sqlserver.sql) | Generated transactional loader |

Rules:

- Act dates are parsed from the snapshots. Obligations are transcribed in the script as an anchor and an end phrase; the quote is cut from the snapshot and the build fails if an anchor, a value text, a deadline text or a date is not literally inside the quote or its lead-in.
- Quotes keep the original wording, spelling, decimal comma and Normattiva `(( ))` marks; whitespace is collapsed. Scope, addressee and metric labels and notes are curator summaries in English. A lead-in sentence that carries a deadline or distance for several sub-points is quoted in `condition_note` after "Lead-in:".
- Dates are ISO. `announced_date` is empty for every event (no proposal text acquired). `deadline_date` holds "by <date>", `application_date` holds "from <date>"; a row never has both. A relative deadline is not converted: metric `RELATIVE_DEADLINE`, unit stating the reference, flag `RELATIVE_DATE_NOT_COMPUTED`/`RELATIVE_DEADLINE_NOT_COMPUTED`.
- Values keep the original unit (`kW`, `km`, `% of the length of the TEN-T road network`, `recharging points`, months, days) and the printed spelling in `target_text`; `target_value` is the number only.
- `wording_valid_from`/`to` exist only for Italian rows, from "Testo in vigore dal / al" of the Normattiva versions that carry the wording. `public_known_date` is the publication date of the setting act (OJ or Gazzetta), day precision.
- Flags: `OJ_TEXT_AS_ADOPTED` (EU act as published), `NON_AUTHENTIC_CONSOLIDATED_TEXT` (every Italian row), `NO_NUMERIC_TARGET`, `NO_DATE_STATED`, `WORDING_REPLACED`, `WORDING_REPEALED`.
- No imputation and no source correction: [corrections.json](../corrections.json) is empty.
