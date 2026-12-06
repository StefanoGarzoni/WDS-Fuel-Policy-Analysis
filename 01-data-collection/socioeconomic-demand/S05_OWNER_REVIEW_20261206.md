# Category 4 — S05 owner evidence reviewed and oil delta prepared (2026-12-06)

**Status:** owner gate PASS, independent evidence review PASS, oil revision normalization and local storage roundtrip PASS. No new SQL Server certification and no new S09. Historical physical profiling complete; table semantics and complete normalized dataset scope still pending.

## Evidence pins

Owner archive WDS_CAT4_S05_20261206-104802_EVIDENCE.zip (5,564,950 bytes), SHA-256 `87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda`. Owner commit 8793162f09c7d9b31809d893feb5f5eb786cfea9. Nine archive members, CRC PASS, all eight manifest output SHA/size identities independently checked. Owner oil self-test, real frozen/new comparison and 113-workbook profiling all exit 0. No repeated acquisition. Full archive private release publication pending; preserve immutable original, do not overwrite. Already pinned input archives remain unchanged.

[audit_owner_s05.py](audit_owner_s05.py) Git blob 62787d015fae6dba73f010c4d2432b357cd6f893, SHA256 8ecfec526603476b77c139ff8276b404c0f1e13fe89147de16a9f3ee40228146. Actual run [QA](s05_owner_review_qa.json) SHA256 14a2509adeae2a524cd7e8573b0211bd98881b6f150f288493d7f236aef872b8. Verifies all three pinned prior input archives, all evidence members, each original workbook SHA/size, cell coordinate and type census per sheet, every reported oil change against exact new original TSV raw token, row and month; complete new matrix numeric/missing census and transition totals. Old Git binary actual comparison was performed by owner, not independently rerun in reviewer; BIFF8 original bytes independently verified, legacy decoded values from owner parse, no independent xlrd reparse. Keep this distinction.

## Oil change census

| State | Stocks | Imports |
| --- | ---: | ---: |
| Identical raw cells (owner old/new proof) | 10817039 | 46707489 |
| Missing to numeric | 37915 | 112914 |
| Numeric value change | 450 | 243 |
| Other changes | 0 | 0 |
| New numeric total | 7972528 | 24498556 |
| New missing total | 2882876 | 22322090 |

57,676,050 physical positions, unchanged native series counts and month axes. 151,522 changed cells, all verified against actual new originals; 150,829 added numeric, 693 revisions. Among added values, 137,082 zeros and 13,747 nonzero values; among revisions 12 new zeros and 681 new nonzero values. No numeric deletion, new series or flag-only change. Actual changes only July–October 2026. IT: 1,647 stock missing-to-numeric, no import change; DE: none; ES: 1,728 stock and 5,177 import additions; FR: 1,728 stock and 4,195 import additions. No study-window (2019–2025) value changes in this refresh. Old and new data snapshots preserved; 32,320,255 frozen numeric facts, refreshed effective numeric count 32,471,084; do not append a second full numeric copy.

## Sparse normalization and local proof

[prepare_oil_delta.py](prepare_oil_delta.py), SHA256 b679913f849d34e0332e02a1e602cd97081f8fba9949758aa34fd07ca62d199d, Git blob 9b29661b980bbe94bb561db26a3e3a70f42f259b. Actual two independent runs on pinned evidence, both generated identical CSV.GZ 1,663,251 bytes SHA256 `4faf9c2965c984989fd1d8d6fdd382e0a1969c68df6d768662f54e4437dcbe24` and [QA](oil_delta_normalization_qa.json) SHA256 58c132b801555cda679d9b8f19b0081bc13db296a79531b586312df691402f41. 151,522 rows, native series and period, canonical source, old/new snapshot pins, old/new raw token, old state, numeric text, flag, row locators and exact DECIMAL(30,6) projection. Actual local SQLite all-row text readback exact; repeat INSERT OR IGNORE unchanged, duplicate rejection and rollback preserved count. This is a local storage check, not an actual SQL Server loader or full overlay readback. Future loader must reject conflicting replays instead of ignoring changed payloads.

Replay from the owner archive:
```sh
python prepare_oil_delta.py --evidence WDS_CAT4_S05_20261206-104802_EVIDENCE.zip --out oil_delta
```
Original owner comparison replay from frozen Git and published macro original still available via audit_oil_revisions.py. Do not treat generated CSV.GZ local-only dependency as canonical; reconstruct from pinned published original/evidence. Full evidence publication pending.

### Additive SQL contract (design only)

Keep existing 017/018 tables and view unchanged. Candidate revision scope pins canonical source plus dataset and base/new snapshot SHA, expected count and explicit complete/verified state; revision rows key by dataset + native series + period + new SHA, FK to exact pair and both source snapshots. Only selected certified pair visible in a separate named vintage view: base observed rows not present in the delta UNION ALL new delta numeric values. Never expose a partially loaded refresh. Preserve physical provenance old SHA for inherited rows, new SHA for changed rows, separate selected vintage SHA for both. Do not claim inherited old TSV coordinate as new original physical locator; prove full refreshed original readback separately. Missing remains absent; replace old observed value for the 693 revisions rather than append a duplicate. SQL gate: old scope check, all changed old values/flags/coordinates or absent status checked against base, exact delta readback twice and second load zero, actual whole effective view compared to all 32,471,084 source numeric observations; exact key, value, flag, counts, no duplicate keys/orphans and rollback conflict. Only after real gate promote candidate DDL, with number chosen at reconciled main. No new canonical SQL migration now.

## Historical physical review and new disposition

113 original workbooks, 526 sheets, 368,779 nonempty physical cells. Counts: national accounts 8 workbooks/56 sheets/115,261 cells; labour 1/13/19,193; tourism 2009 51/222/114,908; 2010 52/227/118,092; historical editorial 1/8/1,325. All workbook parent/member SHA and byte size independently matched, all cell coordinates unique/in bounds, every sheet type census and numeric binary64 representation checked. Owner xlrd 2.0.2 and openpyxl 3.1.5. Physical cell export SHA c8e578e6928adf635fb88bbe9ca22fe3820840b3f441226aba8d5b9fb256f47c; profile SHA a918a8147a523966b8df61178c4b1f463a6ac246680058cbb14add2aa61b11ed. Do not count years, notes, formulas and labels as economic observations.

Additional actual scan of labour workbook Misure del lavoro_ediz2011.xls (SHA 470941ed45890506c0289f36ec34e48b3f768f2c193b6f937381da1bb096822d) identifies 12 measure sheets, each 37 activity rows x 41 annual columns 1970–2010, 18,204 measure positions. First three tables Tav.1.1–1.3 are hours, each has 370 explicit zero cells in 1970–1979 (1,110 total). The original methodological PDF SHA eacb933fa7c471bf7fbaf2ef43e1023e654d36e0c0f2b13974cd45ab8e95ce34 title specifies hours worked 1980–2010. Preserve all those zero literals as physical evidence but mark out-of-published-scope for analytical selection, not genuine zero hours or invented missing raw value. This rule only applies to those three hours tables before 1980, not employment, positions or labour units (other nine tables 1970–2010), or actual post-1980 zeros. 17,094 remaining in-scope measure positions before semantic comparison, not final unique facts. Preserve separate source-vintage, NACE Rev.1.1 versus modern NACE, total/dipendenti/indipendenti not additive together. Historical tourism figure 1 title says millions of nights while underlying values appear scaled differently; don't infer conversion until official chart/table and notes reconciled. Other historical measures and cross-provider/source equivalence open. No ANAS restricted documents published here.

## Integration

Main checked c1e7e1ee0607fbae1901d8ba59e99ad0962fb431; latest previously inspected migration 077. No main modifications or new numbered migration. MASE 069 collision still pending. Category 4 remains 1/7 S09. Continue semantic normalization of historical tables, macro and tourism native facts, traffic report extraction and rights assessment, exact UNRAE/MASE cross-category audit and joint SQL gate. Evidence ZIP can be published in next necessary owner intervention, no repeated manual run now.
