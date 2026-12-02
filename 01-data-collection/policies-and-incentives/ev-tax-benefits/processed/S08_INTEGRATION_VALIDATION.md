# S07/S08 — Database integration and analytical validation (ev-tax-benefits)

**Run:** `bash run_sql_validation.sh` on 2026-12-02, version `ev-tax-benefits-S09-v2`.

**Environment:**
- Throwaway container: Microsoft SQL Server 2022 (RTM-CU28) 16.0.4325.4, Developer Edition on Linux.
- The container is removed on exit.
- A random one-off password is used and never stored.

**Output:** [S07_S08_SQL_RUN_v2.log](S07_S08_SQL_RUN_v2.log). The v1 run is in [S07_S08_SQL_RUN.log](S07_S08_SQL_RUN.log). **No persistent database is implied.**

## S07 — executed schema and load

- **`wds_alone`:** 001 → 049 → 058 → 060 → loader. 22 `policy_benefits` and 12 `policy_events` are inserted and reconciled. 058 and 060 need only 001 and 049.
- **`wds_check`:** two passes of 001, 048–051, 058, 060, the ev-incentives loader and this loader.
  - Pass 1 inserts 22 + 12.
  - Pass 2 inserts 0 and reconciles 22 + 12, so the load is idempotent.
- **Negative checks:** the loader rejects an altered `payable_share` and an altered event `effective_date` ("reconciliation failed"), then reloads cleanly.

## S08 — checks (26/26 PASS)

| Check | Actual | Expected |
| --- | ---: | ---: |
| benefit / event rows | 22 / 12 | 22 / 12 |
| rows IT / DE / ES | 18 / 2 / 2 | 18 / 2 / 2 |
| untrusted or disabled constraints | 0 | 0 |
| rows whose snapshot is not registered | 0 | 0 |
| overlapping Italian national versions | 0 | 0 |
| overlapping regional versions (same region) | 0 | 0 |
| regions with a text in force on 2026-12-01 | 3 | 3 |
| Piemonte rows in force on 2005-01-01, 2014-01-01, 2016-06-01, 2019-01-01, 2024-06-01, 2026-12-01 (one each) | 6 | 6 |
| in force on 1960-01-01 / 2020-01-01 (IT on 2020-01-01) | 1 / 6 (4) | 1 / 6 (4) |
| undated current consolidations | 3 | 3 |
| visible before v1 retrieval / between v1 and v2 (15:00Z) / after v2 (leakage guard) | 0 / 14 / 22 | 0 / 14 / 22 |
| effective date without evidence | 0 | 0 |
| **ev-incentives events joined as-of to the national exemption** | 14 | 14 (= all dated ev-incentives events) |
| … of which meet a 5-year, zero-share exemption | 14 | 14 |
| sources sharing `wds.policy_events` | 2 | 2 |
| share CHECK, "current text cannot be backdated" CHECK and validity-basis CHECK reject bad updates | 1 / 1 / 1 | 1 / 1 / 1 |

**Join rules for analysis:**
- Join on `jurisdiction_code` and legal date through `wds.policy_benefits_in_force_on(@d)`.
- Rows with `validity_basis = 'CONSOLIDATED_CURRENT_AT_RETRIEVAL'` never enter an as-of join.
- Forecasting features use `wds.policy_benefits_known_at(@t)` (retrieval time).
- A row whose end date comes from a later snapshot carries that later retrieval time, so its end date cannot leak backwards.
