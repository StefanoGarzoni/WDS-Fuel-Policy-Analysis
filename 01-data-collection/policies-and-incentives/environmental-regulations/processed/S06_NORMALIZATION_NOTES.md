# S06 - Normalization (2026-12-01)

`python normalize_environmental_regulations.py` rebuilds these outputs from `raw/` only.

| Output | Rows |
| --- | ---: |
| [environmental_regulation_events.csv](environmental_regulation_events.csv) | 35 legal events (15 EU base, 2 EU amendments checked, 18 Italian), acts dated 1970-03-20 to 2026-11-19 |
| [environmental_regulation_obligations.csv](environmental_regulation_obligations.csv) | 65 obligation wordings (51 EU, 14 IT), application dates 1992-07-01 to 2031-07-01; one null |
| [act_inventory.csv](act_inventory.csv) | 85 acts: 15 with obligations, 6 setting an extracted wording, 14 event only, 50 not extracted |
| [load_environmental_regulations_sqlserver.sql](../load_environmental_regulations_sqlserver.sql) | Generated transactional loader |

Rules:

- Act dates are parsed from snapshots. Obligations are transcribed in the script as an anchor and an end phrase; the quote is cut from the snapshot and the build fails if the anchor or a date is missing.
- Quotes keep the original Italian wording, spelling and Normattiva `(( ))` marks. Whitespace is collapsed. Scope labels and notes are curator summaries in English.
- Dates are ISO. A future application date is a legal date stated by a published act, not an observation.
- A null `application_date` (D.Lgs. 187/2021 first period) means the cited provision states no start date.
- `wording_valid_from`/`to` exist only for Italian rows and describe the text version that introduced the values.
- `public_known_date` is the latest Gazzetta date named by the version's amendment note (the act's own date for original text). For a decree-law later converted this can be later than the first publication of a wording, never earlier than the acts the note names. Day precision only.
- No imputation, no source correction.
