# Discrepancy Register — eu-co2-standards

**Audit status: completed for the certified subset on 2026-12-02** ([certificate](CERTIFICATION.md)). No source value was corrected; `corrections.json` is empty. The items below are scope limits and open questions, each restricting only the observations named.

| Issue ID | Source observation / period | Field | Original | Verified replacement | Evidence | Status |
| --- | --- | --- | --- | --- | --- | --- |
| EUC-001 | All 23 events | `announced_date` | Not in acquired sources | — | Commission proposals (COM documents) not acquired | Open: NULL, never imputed |
| EUC-002 | Reg. 2019/631 Art. 1(7) (ZLEV 35 % / 30 % from 2030) | `wds.fleet_co2_targets_known_at` | Deleted by Reg. 2023/851 Art. 1(1)(d) | — | Found during S06: the deletion is not a row, so a first `known_at` version still returned both rows after 2023-04-25 | Resolved in migration 061: `wording_ended_known_date` (= 2023-04-25, OJ publication of 2023/851) hides them from that date; S08 check `deleted_zlev_2030_benchmarks_dropped_when_2023_851_published` passes |
| EUC-003 | Annex I formulas, Art. 4 phase-in (2012-2015), super-credits, eco-innovation caps, derogations, 2012-2018 tiered premium of 443/2009 Art. 9 and 510/2011 Art. 9 | not normalized | — | — | Outside the defined subset | Scope limit |
| EUC-004 | Reg. 2019/631 Art. 1(4), 1(5), 1(5a) | absolute g CO2/km for 2025/2030/2035 | Stated as % reduction of the 2021 target | — | Absolute 2021 reference values are set by Commission implementing decisions not acquired | Scope limit: values kept as printed (%) |
| EUC-005 | EEA manufacturer monitoring data | dataset | — | — | Different grain (manufacturer-year performance) | Excluded; candidate separate dataset |
| EUC-006 | 1970-01-01 to 2009 | history | No EU fleet CO2 regulation before 443/2009 in Cellar's amendment chain | — | Non-binding precursors (Commission Recommendation 1999/125/EC on the ACEA commitment) not acquired | Scope limit; no rows fabricated |
| EUC-008 | `raw/20261202T150718Z/eurlex_legal_notice.html` | reuse-terms evidence | EUR-Lex returned a JavaScript bot-check page, not the notice | — | Not bypassed; the same notice fetched on 2026-12-01 is stored in `../afir-charging-mandates/raw/20261201T224430Z/eurlex_legal_notice.html` (SHA-256 `de23f6cdd6ded4bbc607aad0d37ed85003c0c712a9d7a1f5a6263cb588c4ba54`) and states reuse under Decision 2011/833/EU | Accepted: cross-folder evidence; re-fetch in a later snapshot |
| EUC-007 | After Reg. 2025/1214 | amendments | Cellar amenders query on 2026-12-02 returned none later | — | `raw/20261202T150718Z/eu_sparql_amenders.csv` | Re-run acquisition to detect later adopted acts; proposals are not acts |

Measurement basis: Reg. 2019/631 Art. 1(2) states NEDC measurement until 2020-12-31 and WLTP from 2021-01-01; values are stored as printed and never converted between procedures.

Repository finding (outside this folder): the category catalog row for this dataset carried the afir-charging-mandates status text ("S09 · Analysis Ready (defined scope: 17 events, 87 obligations)") since commit `bcd0573`, while this folder held only README.md and DISCREPANCIES.md. Reported to the main session for correction.

## Resolution protocol
1. Record discrepancies from source reconciliation, duplicate keys, unit/period mismatch, source revisions or invalid values.
2. Distinguish **suspected** from **independently verified**; link dated primary evidence and record exact affected key and original value.
3. Do not alter immutable files in `raw/`. Apply only reviewed, exact-key corrections to derived data via an auditable correction manifest or script.
4. Keep unresolved data clearly flagged; exclude it from affected analysis where necessary.
5. Confirm the fix with a new quality report and regression test.
