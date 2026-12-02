# Eurostat charging — regional recovery P05 candidate (2026-12-02)

**P05 candidate normalized and independently checked; P06 real SQL and private archive publication pending.** National 042 S09 unchanged. [P01–P04 plan](POST_S09_REVIEW_20261202.md). Frozen baseline `6dce5a0464c1f8642404c4c6a7a18dec07f0f117`.

## Acquisition

Owner archive `WDS_EUROSTAT_CHARGING_POST_S09_20261202-182006.zip`, 1,571,898 bytes, SHA-256 `0efe53691c5d45652e3c4b3b00eb3b85b081362b6e83275631186f0b03a16964`. ZIP CRC and 8/8 object hashes verified. Both national refreshes byte-identical to frozen originals; 19/28 focus national country-years unchanged. Five original regional cubes plus three methodology pages retrieved. Seven HTTP 404 requests: two representations of road_if_rchtrat; two of tran_r_evehst (tran_r_elvehst fallback successful); three separate metadata pages (road_if_rchcat, road_if_rchtrat, road_if_rchden). Shared road_if, road_if_rchtot and tran_r metadata acquired. [Historical travel time table](https://ec.europa.eu/eurostat/databrowser/view/road_if_rchtrat/default/table?lang=en) described only Belgium, Netherlands and Slovakia in 2021; not material to the four focus countries, deferred after two official 404s. No third-party substitution or national backfill.

| Native cube | Period | Positions | Numeric | Flagged missing | Zeros |
| --- | --- | ---: | ---: | ---: | ---: |
| road_if_rchtot | 2023–2025 | 17,532 | 16,803 | 0 | 625 |
| road_if_rchcat | 2023–2025 | 136,152 | 131,280 | 0 | 47,750 |
| road_if_rchden | 2023–2025 | 15,444 | 15,369 | 0 | 84 |
| tran_r_vehst | 1990–2025 | 375,840 | 142,665 | 296 | 257 |
| tran_r_elvehst | 2005–2025 (2011 not on axis) | 51,840 | 16,673 | 200 | 1,351 |
| Total | | 596,808 | 322,790 | 496 | 50,067 |

274,018 total missing positions, 273,522 unflagged. Zero negative values or duplicate native keys. Max numeric decimal scale 6. Preserve complete native coordinate grids, geography labels, source flags, decimal strings, original bytes and source publication vintage. Dataset-level updates are not first-publication dates. No NUTS-vintage harmonization claim; do not aggregate nested geographies, access classes, unit or source variants.

## Reconciliation and replay

5,601 public access totals vs restricted + unrestricted, 16,410 totals vs eight power classes, 3,038 car share comparisons at 0.005 percentage-point tolerance, 5,752 count bounds vs total stock; zero residuals/violations in these selected checks. Code/period comparisons only, not a validated NUTS harmonization or independent provider agreement. All common geography labels match in the comparable raw cubes. Two complete normalizations produced identical hashes; independent reverse-index census checked every coordinate, value, flag and state for 596,808 cells. CSV SQL type census and corrupted archive negative gate PASS.

## Candidate delivery

Candidate manifest SHA-256 `f75617a5b992212ab4d5c1f65a8c70ce817d83cc4697763ab782ce0ec0f3ee0a`.
Runner SHA-256 `9a523dcd793b26500572e92566e174def44e146a5515b46f0f072d1888b3a249`.
Proposed migration 064 SHA-256 `a587aa4a481ff53cb5b312ba95f4e22ced4ef12c8301b5dabfc261c7e15b318d`.
Handoff ZIP SHA-256 `70a2983d7e87b4f7770b7d174e1c9a5bbb08a32e35e9e012bf8851d686e81958`. The owner handoff includes pinned runner, proposed DDL and manifest; real SQL, candidate branch, raw/normalized Release assets and fresh retrieval proof are pending. Do not treat this report as S09 or apply candidate migration as part of main until verified. Intended Release tag `eurostat-charging-regional-20261202`.

| Normalized candidate export | SHA-256 |
| --- | --- |
| regional_cells.csv | d543c3fd6452c54c218a8d7b9ed28613dffbc9a33f188064d147e6df4659c09c |
| regional_dimensions.json | 9f7330015d81ad9f38e1570e94a5ec7cb94b3d83583c381654aca5cb27eb6087 |
| regional_qa.json | 0bc463cabeac828bf6a03574b7a99a5119e0768a81897068b18d5d17e05483e1 |
| regional_snapshots.csv | f56d3e46888ef8d7f55656f13f346d631d9c8465fed864e22c764c451bd3a132 |

P06: disposable SQL Server 2022, shared registry, seven source snapshots, unchanged 4,270 national positions and 316 national view rows, additive 596,808 regional positions, 163,452 charging and 159,338 vehicle-stock numeric view rows. Two exact loads, zero repeats, independent SQL reconciliation, negative rollback and baseline regression. P07 requires independent review and published archive/replay evidence. Integrated B01–B06 remains separate.
