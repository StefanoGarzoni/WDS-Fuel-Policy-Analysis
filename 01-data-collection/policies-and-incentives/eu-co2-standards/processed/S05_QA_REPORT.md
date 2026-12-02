# S05 QA report — eu-co2-standards (2026-12-02)

Command: `python -I test_eu_co2_standards.py` → **15 tests, OK**. Mutation check: changing one stored value (`55` → `56`) in `eu_co2_fleet_targets.csv` made `test_outputs_are_byte_identical` fail; rebuilding restored a pass.

| Check | Result |
| --- | --- |
| Raw manifests: 38 files re-hashed, no unlisted files, stored SPARQL query text equals the regenerated one | Pass |
| Act list = 3 base regulations + every amender in the stored Cellar result (20) | Pass (23 events) |
| Rebuild byte-identical (3 CSVs + SQL loader); `corrections.json` = `[]` | Pass |
| Event dates: signature = Cellar document date (23/23); OJ date = printed header and = Cellar where present (20/20); entry into force computed from the act's rule and among Cellar dates (23/23); enacted ≤ published ≤ in force; `announced_date` NULL | Pass |
| Every quote is an exact cut of the enacting terms of its snapshot; every printed value and target year occurs in the quote (or, for figure-only amendments, in the amended provision); value = printed number | Pass (27/27) |
| Natural key and `target_id` unique | Pass |
| Wording versions per key: no gap, no overlap; ended wordings end on the publication of exactly one loaded act | Pass |
| The 16 Commission acts never mention fleet-wide targets, the premium or the ZLEV benchmark in their enacting terms | Pass |
| **Independent cross-check** against EUR-Lex consolidated texts: every wording still valid at the last consolidation appears verbatim (figures for 2023/851 Art. 1(5)); replaced wordings (`37,5 %`, `31 %`, ZLEV 35 %/15 % wording, 443/2009 and 510/2011 original 2020-target wording) are absent | Pass |
| Headline values checked by hand against the acts (130/95 g cars, 175/147 g vans, 37,5 → 55 % and 31 → 50 % for 2030, 100 % for 2035, EUR 95 premium) | Pass |

Discrepancy decisions: [DISCREPANCIES.md](../DISCREPANCIES.md). No source value needed correction.
