# Traffic and tourism R3 — selected statistical acquisition and structural gate (2026-12-06)

**Status:** all ten selected statistical dataflows acquired; five Eurostat matrices independently reprofiled against exact DSDs/codelists, all five ISTAT tourism flows previously native-key audited. S03 selected statistical scope complete; S04 statistical structural audit PASS, broader document profiling, semantic reconciliation, rights, publication and SQL still pending. No claim of complete historical/provider coverage or S09.

## Immutable inputs
| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip | 175879045 | 629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b |
| WDS_CAT4_TRAFFIC_TOURISM_R2_20261206-094832_EVIDENCE.zip | 20736055 | e256ab420da9ab89525ff8f47795e4f5a005259f45e1f2daca0738bbf29faee9 |

Owner R2 source integrity, regional self-test and 66-object baseline check PASS. R2 acquired 8 new distinct originals (regional Eurostat matrix and 7 ANAS PDFs); 7 failed receipts remain, no statistical flow missing. Independent reviewer verified archive SHA, CRC, manifest/receipt equality, all raw SHA/size identities and raw inventory, 66+8=74 objects (392,341,769 raw bytes) with no identical paths across inputs. Two complete audit runs yielded byte-identical [QA](traffic_tourism_r3_qa.json) SHA-256 `5f0df2623fddd4c4a85fadecc7bb81af0092b384a14c6048e6df3030aa0be5d2`. [Runner](audit_traffic_tourism_r3.py) SHA-256 `6180ef8f10d864fe8c46450e206b9a4e4aca72c586ed7ec19736fc2ed801299c`, Git blob `fb9bd3de84d70eb75cc43d0a69db0b7d015fd9e1`. Reproduce:
```sh
python audit_traffic_tourism_r3.py --base WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip --delta WDS_CAT4_TRAFFIC_TOURISM_R2_20261206-094832_EVIDENCE.zip --out audit.json
```

## Actual Eurostat statistical scope
| Code | Numeric | Missing | Native first–last |
| --- | ---: | ---: | --- |
| road_go_ta_tott | 67,673 | 30,499 | 1999–2025 |
| road_go_tq_tott | 267,171 | 260,049 | 1990-Q1–2026-Q1 |
| tour_occ_arm | 305,015 | 592,245 | 1990-01–2026-10 |
| tour_occ_nim | 311,871 | 581,595 | 1990-01–2026-09 |
| tour_occ_nin2m | 576,724 | 372,236 | 2020–2025 |
| Total | 1,528,454 | 1,836,624 | Native scopes distinct |

3,365,078 physical matrix cells independently parsed; all five exact owner count/flag/period/dimension profiles match; no duplicate native series and no unknown dimension codes. Regional flow has 158,160 native series, 827 geo codes, FREQ=A, month dimension M01–M12/TOTAL and annual time axis. 72 distinct actual calendar months for explicit M01–M12 positions, not proof of each series covering all months. Never turn TOTAL into another month. Retain all five regional units NR/PCH_PRE/PC_TOT/P_KM2/P_THAB, separate counts/rates/density. Do not mix tonnes, tonne-km and vehicle-km, annual and quarterly totals, or aggregate geographic levels.

National nights overlap diagnostic: compare only NR, I551-I553, DOM/FOR/TOTAL and IT/DE/FR/ES with actual calendar month in both tour_occ_nim and tour_occ_nin2m. 864 common numeric keys (216/country), 675 equal numeric, 644 exact value token and flag, 189 differing numeric (IT 0, DE 0, FR 97, ES 92). Equal values alone do not prove semantic identity; preserve source-specific provenance and select a documented authority rather than SUM or UNION as independent additive facts. Not a complete cross-provider concordance. Earlier [ISTAT native audit](tourism_native_r1_qa.json) remains valid (1,110,101 positions, 625,547 distinct native keys, 484,554 equal repeats); do not add Eurostat and ISTAT totals as if independent. S05 cross-provider matching and report/workbook extraction still open.

## Remaining failures and source rights
- Three CKAN requests HTTP 503 persist (2015 November TGM shapefile, resource metadata, package metadata). Shapefile is a single-month station-level resource, not a substitute for longitudinal national traffic. Preserve gap and source URLs; no immediate identical retries.
- Three historical ISTAT PDF requests still return non-PDF; historical index still HTTP 500. R1 actual historic workbook, 2009/2010 tables, survey metadata and five native flows remain available. No assumption of missing historical years being zero. Bounded complementary research at P01–P07; revisit materiality before certification.
- Seven new ANAS monthly documents: 2024-12, 2025-04/06/07/08/09/11. Together with R1 2024-09/11, nine PDFs, each 30 pages, actual text contains 'Informazione ad uso interno'. Rights restriction uncertain: quarantine all nine original PDFs from redistributable packages and any canonical facts requiring them until explicit clarification. Public direct access alone does not establish redistribution permission. Keep URLs, SHA, coverage and disposition. Do not require owner-local/quarantined files to rebuild certified selected scope.
- [MIT legal terms](https://www.mit.gov.it/note-legali) default CC BY 3.0 unless otherwise stated; [ISTAT legal terms](https://www.istat.it/note-legali/) default CC BY 4.0 unless otherwise stated, [ISTAT open data](https://www.istat.it/dati/open-data/). Individual document exceptions and third-party rights still require review. Publication bundle to be filtered and checked; do not upload R1/R2 archives wholesale. Source licence evidence and attribution must accompany approved originals.

## Next gate
No further immediate owner retrieval needed for selected statistical flows. Continue S04 document audit and S05 source-native normalization, exact revision comparisons for oil reuse, common macro design, additive DDL and real SQL. Publish only approved original objects and necessary metadata/replay manifests. Current 1/7 S09 unchanged; main checked `c1e7e1ee0607fbae1901d8ba59e99ad0962fb431`; no main edits or DDL in this commit. Resolve MASE migration number collision before combined integration.
