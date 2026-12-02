# S05 — Quality and verification report (ev-tax-benefits)

**Command:** `python -I test_ev_tax_benefits.py -v`

**Last run:** 2026-12-02, version `ev-tax-benefits-S09-v2`.

**Result:** 17 tests, OK. In v1 the suite had 13 tests.

| Test | What it proves |
| --- | --- |
| `test_manifest_hashes_and_files` | Exactly two snapshot folders exist. Each holds 32 files that match their manifest SHA-256, and no unlisted file. |
| `test_access_blocks_documented_not_bypassed` | Each run records exactly 3 blocked hosts (Légifrance, NormeLombardia, recht.bund.de) and no other failure. |
| `test_outputs_are_reproducible` | `processed/*.csv` and the SQL loader equal a fresh build. |
| `test_row_counts_and_keys` | 22 benefits (IT 18, DE 2, ES 2; regional IT-21 6, IT-23 2, IT-TN 1) and 12 events. Codes and natural keys are unique. |
| `test_every_text_is_an_exact_cut_of_its_snapshot` | Each `text_original` part is a substring of its snapshot. The retrieval time equals the manifest. The two rows whose end date comes from a later snapshot are known only from that later retrieval. |
| `test_no_correction_applied` | `corrections.json` is empty. |
| `test_typed_values_are_stated_in_the_text` | Each typed share, percentage and duration is stated by a phrase in the text: 5 years as "cinque anni"/"esenzione quinquennale", 3 years as "per ulteriori tre anni". § 3d Abs. 4 keeps duration and cap empty. |
| `test_ambiguous_or_unknown_values_stay_empty` | The Piemonte duration is NULL on the 4 rows with the "cinque annualità" wording (DISC-EVT-001). Current consolidations are undated. |
| `test_version_intervals_are_contiguous` | DPR 39/1953 (3 versions) and L. 449/1997 (6) form gap-free chains. The 1953 text is retained. |
| `test_regional_chains_are_contiguous` | Piemonte runs 2004-05-18 → open (5 dated rows) and Valle d'Aosta runs 2019-10-23 → open (2 rows), each without gap or overlap. |
| `test_arianna_timeline_is_contiguous_and_matches_the_gazette` | The 20 Arianna versions are gap-free. V8 starts 2016-04-01 and its letter g equals the 2015 gazette text. V0 (2003) names no electric vehicle. |
| `test_letter_g_is_cut_at_the_next_letter` | Regression for DISC-EVT-006: letter g is no longer truncated at its own reference to letter g bis. |
| `test_l449_wording_unchanged_across_versions` | Comma 5 lett. b is identical in all 6 versions. |
| `test_cross_provision_consistency` | L. 449/1997 refers to the five-year art. 20 exemption in force on 1998-01-01. |
| `test_dates_are_ordered_and_evidenced` | enacted ≤ gazette ≤ effective. An effective date always has an evidence SHA. No announcement date is invented. |
| `test_amending_acts_match_the_versions_they_introduce` | National amending acts start art. 20 v2/v3. The Piemonte acts (9/2004, 31/2015, 18/2017, 33/2023) and the Valle d'Aosta acts start their rows. l.r. 28/2023 repeals l.r. 16/2019 art. 12 on its own entry into force. |
| `test_spanish_enactment_date_from_boe_metadata` | The ES event takes 2004-03-05 / 2004-03-09 / 2004-03-10 from the BOE metadata snapshot (DISC-EVT-004). |

**Failures during v2 development, before any certification:**
- The Arianna version texts failed the first build: letter g in the 2003 wording has no following "g bis)", so the end marker now also accepts "h)".
- The first Valle d'Aosta anchor ("La presente legge") was not unique, so a unique anchor is used.
- No value changed in either case. In v1, a first run failed for the Piemonte lead-in; that fix is unchanged.

**Other checks:**
- **Duplicates:** none.
- **Gaps:** none inside acquired chains. Coverage gaps are scope limits; see [DISCREPANCIES](../DISCREPANCIES.md) and [S02](../S02_SOURCE_ASSESSMENT.md).
- **Outliers:** not applicable to legal shares. All values lie in [0, 1] or [0, 100], and the SQL checks enforce this again.
