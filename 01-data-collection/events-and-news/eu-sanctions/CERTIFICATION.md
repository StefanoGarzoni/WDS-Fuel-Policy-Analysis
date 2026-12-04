# EU energy sanctions (Russia, Iran) — S09 Certification

**Status: S09 · Analysis Ready (2026-12-04), version `eu-sanctions-S09-v1`, only for the scope and with the restrictions defined below.** This is not a claim that every EU act touching Russian or Iranian energy trade has been found.

Source ID `EVENTS_AND_NEWS__EU_SANCTIONS`. Source: Publications Office of the EU, EUR-Lex / Cellar (XHTML rendering of the OJ acts; only the printed OJ is authentic). Reuse terms: EUR-Lex legal notice, Decision 2011/833/EU, evidenced by the Category 2 snapshot cited in the [README](README.md#acquisition-s03-2026-12-03) (own snapshot blocked, EUS-002). Scope decision D5 ([category assessment](../S02_CATEGORY_ASSESSMENT_20261203.md#decisions-recorded)).

## Certified scope

| Table | Certified | Loaded |
| --- | ---: | ---: |
| `wds.policy_events` (this source) | 307 | 307 |
| `wds.sanction_energy_provisions` | 466 | 466 |
| `wds.sanction_act_regimes` | 310 | 310 |
| `wds.source_snapshots` (this source) | 307 | 307 |

- **Acts:** every stored English text of the Russia regime (Reg. (EU) 833/2014, Decision 2014/512/CFSP) and the Iran regime (Common Position 2007/140/CFSP, Reg. 423/2007, 961/2010, 267/2012, Decision 2010/413/CFSP), their amending, repealing and related acts, and their corrigenda with an English text, minus the EUS-010 exclusion ([corrections.json](corrections.json)).
- **Coverage (OJ publication dates):** Russia 146 events, 2014-07-31 to 2026-11-26; Iran 161 events, 2007-02-28 to 2026-07-31. History starts with the first act of each regime; nothing before it exists or is claimed (1970 floor not reached by the source).
- **Dates:** adoption, OJ publication and entry into force are read from the act text; 255 events carry an `effective_date` with its evidence hash. Retrieval time is in `wds.source_snapshots`. Forecasting joins use only `public_known_date` (OJ date), as the S08 objects enforce.

```sql
SELECT * FROM wds.sanction_events_known_at(@as_of);              -- events visible on @as_of
SELECT * FROM wds.sanction_energy_provisions_known_at(@as_of);   -- provisions of visible acts
SELECT * FROM wds.sanction_act_regimes_known_at(@as_of);
```

## Restrictions on certified rows (loaded, flagged, not corrected)

| Rows / columns | Restriction | Issue |
| --- | --- | --- |
| `measure_type` of every provision | Keyword screening label, not a legal classification; read `quoted_text` before relying on it | README S06 |
| `application_date` / `transition_end_date` | Set only from verbatim phrases (31 / 62 rows). NULL in 30 multi-date cases and for per-product dates; NULL never means "no date" | EUS-007 |
| 7 acts needed for a crude-oil analysis (5 Iran derogation date extensions, 32012R1067, 32024D2026) | Act events present; no provision row, because the energy term is only in recitals or amendments by reference | EUS-005 |
| 32013R0517 | `effective_date` NULL (conditional on Croatia's accession) | EUS-004 |
| 32009R0680 | `effective_date` 2009-07-01 precedes adoption and publication, as printed | EUS-009 |
| RU:32019R1163, RU:32022R0595, RU:32024R2465 | Belong to both regimes; the second regime is in `sanction_act_regimes` only | EUS-008 |
| 15 acts in force before publication | Not visible before their OJ date; never join on `effective_date` for forecasting | README S08 |
| `v_sanction_events_brent` | Descriptive alignment; EIA quote dates are not release times. RU:32026D2622 and RU:32026R2632 have no quote on or after their OJ date | README S08 |

## Not covered

- **Completeness of the act list.** Acts are enumerated from Cellar relations (`amends`, `repeals`, `corrected_by`, other links of the base acts) and two English-title searches; C9 explains 200 of 200 consolidated versions. An act with no Cellar link to a base act and neither title phrase would still be missed.
- 232 corrigenda without an English version (metadata only, EUS-001); 78 related works excluded with a reason in `processed/s03_related_acts_review.csv`; other sanctions regimes, listing-only regimes and Italian implementing acts (S01).
- Refined-product join (`refined-wholesale`): not run, no SQL-only loader.
- Persistent database deployment; the B03 integrated load does not include this source.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| S01-S03 | [Requirements, source assessment, acquisition](README.md); 11 manifests, `acquire_eu_sanctions.py verify`: **VERIFY PASS** (2026-12-04, S09 rerun) |
| S04-S06 | Offline replay `profile` → `validate` (**HARD CHECKS: PASS**, C1-C10) → `normalize` (**ALL ASSERTIONS PASS**): all 12 `processed/*.csv` byte-identical to the S06 outputs; `review_s08_open_cases.py` byte-identical |
| S07 | [S07 log](processed/S07_SQL_RUN.log): disposable SQL Server 2022 (RTM-CU28) 16.0.4325.4; 70 migrations; baseline of 16 Category 2 loaders (8 allowed B03D failures) and the current policy-timeline loader (290 events, 12/12 checks); 0 acts shared with 501 other-source events; loader pass 1 inserts 307/307/466/310, pass 2 inserts 0; 14/14 S07 checks; other sources unchanged; B03D fingerprint; 12-row round trip; 4 negative checks |
| S08 | [S08 log](processed/S08_SQL_RUN.log): full S07 proof again; Brent 9,132 and MASE 740 partner rows (second pass 0); 10/10 S08 checks (no leakage at 179 publication dates); both join views equal to values computed from the certified CSVs; other sources unchanged after S08 |
| S09 | Regression rerun above on the fingerprints below; discrepancy decisions EUS-001 to EUS-010 reviewed (restrictions above); ER, database README and category catalog synchronized |

## Review limits and conditions

- Extraction and the certification review were done by an AI agent. Earlier agent spot checks read 15 texts (36 fields) and 32 extracted dates against the stored XHTML.
- **Human review: Mattia Donghia, 2026-12-04, result: all OK.** Sample drawn with seed 2026:
  - 10 acts: adoption, OJ publication and entry-into-force dates;
  - 2 corrigenda: OJ date and corrected act;
  - 10 provisions: quoted text present in the act and about energy trade;
  - 4 provisions with a structured date: date equal to its phrase;
  - 5 exclusions in `s03_related_acts_review.csv`: reason holds.

  Also reviewed: the discrepancy decisions including the EUS-010 text, the coverage of known acts, and the S08 log. This is a sample review, not a check of every row.
- The S09 rerun used the policy-timeline loader as it stood on 2026-12-04 (290 events), so the logs replace the S07/S08 logs that used its earlier 276-event baseline.
- At certification the artifacts are not yet committed. The version is fixed by the fingerprints below; the commit that adds this file is the reproducible version. The loaders `load_eu_sanctions_sqlserver.sql` and `partner_s08_loader.sql` are not in Git ([.gitignore](.gitignore)): the runner rebuilds them, and the rebuilt bytes matched the hashes below.
- Any change to the files below, or a new source vintage, requires a new version and recertification.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [processed/policy_events.csv](processed/policy_events.csv) | `14f7b919145c7b59d2e6ff8220ce9ffae3e0a9ccd58a5e6abc8b391e16e1a9c4` |
| [processed/sanction_energy_provisions.csv](processed/sanction_energy_provisions.csv) | `864c650b8235a6d8f3d4d57e173b5835bdf5b98993e2122415c5c37148dc6cd8` |
| [processed/sanction_act_regimes.csv](processed/sanction_act_regimes.csv) | `e262bef06c2d67d503bba06f973657193363681d37f4dcb3c8a7932938bc9d40` |
| [processed/s06_date_extraction_log.csv](processed/s06_date_extraction_log.csv) | `db3ef720e164b36d23464a4cc5408e95f667f6328395711173d591dcf4ead455` |
| [processed/s06_date_review.csv](processed/s06_date_review.csv) | `5661963bfc3c44ff1919b916fa3ffc591d6cdeb0c8ede81bc42adcdce292c97a` |
| [processed/s06_review_acts.csv](processed/s06_review_acts.csv) | `e9ecc77b7159edc33dd3c37786e9eff0d577374a5ea8be168f2ee5b1369213db` |
| [processed/s08_open_case_review.csv](processed/s08_open_case_review.csv) | `c3dec6fd51fd53eca44730b44d928e93fc1de68a8077ce7e3d0e42fcb23e8480` |
| [processed/s05_act_checks.csv](processed/s05_act_checks.csv) | `d89725afbcdceca00e6cf115c4bb6a96974d920edff0121dbc1521da585947c7` |
| [processed/s05_consolidation_crosscheck.csv](processed/s05_consolidation_crosscheck.csv) | `8dc9686b930c7802bb8bb4c35a7a8353e9300d2fc799b010339f21a7bedd149b` |
| [processed/s04_act_profile.csv](processed/s04_act_profile.csv) | `6d4c8eec57d68a2f8f94d82d703a46694f9ebfe0fc276914e6930329c3633d0c` |
| [processed/s04_metadata_only_corrigenda.csv](processed/s04_metadata_only_corrigenda.csv) | `43fc0a4f272dd3b90845529ab8a9acb92ee1f3159f0465a731530618115e91c1` |
| [processed/s03_related_acts_review.csv](processed/s03_related_acts_review.csv) | `a0561f887c18d87f67d17e9cdc5de4d217d28205d56d44983b0a029a2390b51b` |
| [processed/S07_SQL_RUN.log](processed/S07_SQL_RUN.log) | `817343cb2e4ce73c5d6c9231f7559d994d3e741a774b91f041d054824d5fdc92` |
| [processed/S08_SQL_RUN.log](processed/S08_SQL_RUN.log) | `a36efe8401c7b8f0cbca1ea37f211325407b31cd694ccf6864661ef7c483a883` |
| [corrections.json](corrections.json) | `9155383acb8c355237a8d78a4f602bc56189429498b7a519f11d0ce93e88222b` |
| [acquire_eu_sanctions.py](acquire_eu_sanctions.py) | `c40baa20b0ade625ad8407088d4bfebd30f39fbb110c351f9b4381b0f90c21c4` |
| [profile_eu_sanctions.py](profile_eu_sanctions.py) | `cda802ed826fd591f1816133621869b74dad7d9b83384e291f6e22f2c85547a1` |
| [validate_eu_sanctions.py](validate_eu_sanctions.py) | `ea50e73fcecf861ff73b08eba6afe0433f7f3b22c78dadd364c88a7b9f09d036` |
| [normalize_eu_sanctions.py](normalize_eu_sanctions.py) | `78f5197e82be17e1cf46056ae58ccf1514565941e314b78add2f60144133edcf` |
| [review_s08_open_cases.py](review_s08_open_cases.py) | `48a084c8fb893562c112c7ae4b044d137ea12a59d778255ac4eaa003d1334a9c` |
| [build_loader_eu_sanctions.py](build_loader_eu_sanctions.py) | `415821791f1fc4293a3544595622211475df7e4e1763e9ea70a7f531857c05e1` |
| [build_partner_s08_loader.py](build_partner_s08_loader.py) | `a10e216b6cfac62014b6f73ed921af93774c7e44515ad69653cbe8158dec1302` |
| `load_eu_sanctions_sqlserver.sql` (generated, not in Git) | `525e59a33454595498b5768d884752cfff8ec7fc9a1192df1fa2dd61b5bdad54` |
| `partner_s08_loader.sql` (generated, not in Git) | `bbe7528ade112c116083708c2572ce8c1e77ace77494601aa42e0d4d6bc0e028` |
| [validate_eu_sanctions_s07.sql](validate_eu_sanctions_s07.sql) | `0f8bcb2fd0cb4e41b1631a79ecb2e7da43bd3d949062170d0a6b5ebdffcc4639` |
| [validate_eu_sanctions_s08.sql](validate_eu_sanctions_s08.sql) | `43944ca585438c04d994df7cc8a59eaf220015b8835536d7bf9294f919271bcc` |
| [run_sql_validation.sh](run_sql_validation.sh) | `886b88b989a6443319a274491ac3a0db36fd24a1ef58261891e9ce4b5e4f8095` |
| [raw/SNAPSHOT_MANIFEST_20261203T221412Z.csv](raw/SNAPSHOT_MANIFEST_20261203T221412Z.csv) | `9077a466182e4d7b75f5644e276027272e82487544775f3a70b8db6ea6803d97` |
| [raw/SNAPSHOT_MANIFEST_20261203T222226Z.csv](raw/SNAPSHOT_MANIFEST_20261203T222226Z.csv) | `39a96bdda9b46bce65d5379a611040284f3db1168e82f6c46fba981adf8b672a` |
| [raw/SNAPSHOT_MANIFEST_20261204T100843Z.csv](raw/SNAPSHOT_MANIFEST_20261204T100843Z.csv) | `1d6f1e29acbc38c7f0cea6151789a8073200749da295891d7f92e03172420a6b` |
| [raw/SNAPSHOT_MANIFEST_20261204T101728Z.csv](raw/SNAPSHOT_MANIFEST_20261204T101728Z.csv) | `240c0c5c2c5a069393f822febf14feec6c355b77b362046e9666608e226cac6e` |
| [raw/SNAPSHOT_MANIFEST_20261204T101831Z.csv](raw/SNAPSHOT_MANIFEST_20261204T101831Z.csv) | `97cda435bf9fcfd1e0261b19864423a100869e29686efcc174f61b4d99ae39a6` |
| [raw/SNAPSHOT_MANIFEST_20261204T102107Z.csv](raw/SNAPSHOT_MANIFEST_20261204T102107Z.csv) | `8a582a21c7f1c44e5a314b8d02fd646874b785d77d4d9c52f4c01ab945acb3fa` |
| [raw/SNAPSHOT_MANIFEST_20261204T102130Z.csv](raw/SNAPSHOT_MANIFEST_20261204T102130Z.csv) | `b386be6b611c3dc92bc90b6a2e7580b50a46223954ea29f7e0a5826fb0cb018d` |
| [raw/SNAPSHOT_MANIFEST_20261204T102154Z.csv](raw/SNAPSHOT_MANIFEST_20261204T102154Z.csv) | `51e23fa45a9c59979736a9ea12e028e8cf85819c74a2b473fb5c25eab291d8dd` |
| [raw/SNAPSHOT_MANIFEST_20261204T102224Z.csv](raw/SNAPSHOT_MANIFEST_20261204T102224Z.csv) | `cd0baa64c0527ac01e16b9ee0720c4780207b2e8fba8d518b61ef4e1666892f8` |
| [raw/SNAPSHOT_MANIFEST_20261204T102428Z.csv](raw/SNAPSHOT_MANIFEST_20261204T102428Z.csv) | `757d42fe0279a28f70042d8d26edc010f55f6593ac8eca436e5bc696ccb143a2` |
| [raw/SNAPSHOT_MANIFEST_20261204T102941Z.csv](raw/SNAPSHOT_MANIFEST_20261204T102941Z.csv) | `9e89a5a4cdabbbf6c507f331a13d15dc50633a8cf1e9417184a9f152566617ea` |
| [049_policy_events.sql](../../database/schema/049_policy_events.sql) | `e7cef859c4ab6f8c447afe3b161c57af76c6364e78f29ed8ae029a89b92000df` |
| [070_sanction_energy_provisions.sql](../../database/schema/070_sanction_energy_provisions.sql) | `b422a8c1baaa691546bf95503970903d1351099ffd088e708e373a0c87858318` |
