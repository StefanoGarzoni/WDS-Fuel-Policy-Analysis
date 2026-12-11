# Resource and time planning

**All estimates are provisional, not validated full-build benchmarks.** Wall-clock compute time excludes human scientific interpretation. Initial assumptions: fixed PC i9-10850K (10C/20T), 32 GB RAM, Windows/Docker Desktop/SQL Server 2022 Developer, laptop reported comparable but sustained performance, free disk and network not yet measured. Machines are in different locations.

## Measured baseline

- B03E2: 13,748,528 rows; SQL data allocation about 8.6 GB (decimal) before historical MIMIT.
- [B03F0 pilot](../01-data-collection/database/b03f0_review_20261208.json): 10,408,803 historical rows; PAGE allocation 0.868 GB, uncompressed 7.747 GB; projected complete MIMIT history PAGE allocation 40.43 GB and compressed history backup 22.67 GB. Projection does not include other sources, work files or restore headroom.
- Reported DB02 observed pace about 7,576 rows/s for one completed quarter; not a whole-pipeline or isolated price-only benchmark.
- Category 4: 47,522,741 numeric and 27,360,381 missing native positions; still required in both profiles. Missing positions need not be physically one row per cell; use certified native encoding.

## Planning scenarios

| Mode / hardware | Build + validation + backup/restore, indicative | Notes |
| --- | --- | --- |
| Full, fixed PC | 34–50 h | Existing cumulative strategy; additional Analytical summaries may add time |
| Full, two PCs | 21–33 h | Conditional on efficient independent preparation and final load; SQL master may remain bottleneck |
| Analytical, fixed PC | 12–24 h | Original scan/join/aggregation plus non-MIMIT integration; benchmark pending |
| Analytical, two PCs | 8–18 h | Independent quarter packages; transfer and merge included as planning allowance, not guaranteed |
| Full, rented dedicated server | 4–8 h load target, plus setup/validation/backup/restore | Only after optimized bulk-load benchmark; 3–4 h total not promised |
| Analytical, rented dedicated server | Measure after pilot | No initial rental planned |

Recommended planning free disk (not measured requirements): Full at least 150 GB, preferably 250 GB or more; Analytical at least 100 GB, preferably 150 GB or more. Check actual physical host disk, Docker VHDX, SQL data/log, temp, cache, backups and independent restore simultaneously before execution. Use a fail-closed capacity gate based on measured pilot peaks. Do not rely on Docker virtual free space. Retain reserve, not just expected final size.

| Hardware | Recommended use |
| --- | --- |
| Existing fixed PC | 10C/20T, 32 GB RAM, local NVMe/SSD; master DB and final validation |
| Comparable laptop | Independent partitions; adapt parallelism to measured cooling, memory, disk and WAN |
| Recommended single Full-build workstation | 24–32+ physical cores, 128 GB RAM, 1–2 TB fast NVMe |
| Optional rented bare metal | 32–64 physical cores, 128–256+ GB RAM, at least 1 TB NVMe, Linux; verify SQL Server Developer nonproduction terms, hourly availability and actual price before order |

Previous planning rental estimate ~1.86 EUR/h excl. VAT (not a current quotation); 24 h at that assumed rate ~44.64 EUR excl. VAT. Existing PC energy illustration at 150–250 W average and 0.30 EUR/kWh: Full 34–50 h ~1.53–3.75 EUR; Analytical 12–24 h ~0.54–1.80 EUR. Not measured electricity or incremental costs; two-PC consumption depends on total machine-hours, not just elapsed wall time. No rental authorization or purchase implied.

## Benchmark protocol

Run identical 2019 Q1 original assets on each PC (then representative larger quarter and boundary week). Report wall time, process CPU, peak RSS, physical disk/spool/log peaks, read/join/aggregate/load/QA times, artifact compressed bytes, counts and exact reconciliation. Measure upload/download separately. Compare against B03F0/DB02 under declared settings; benchmark aggregate queries against Full equivalents. Recompute estimates before committing to full rebuild or server rental.

## Current decision (2026-12-09)

Fixed PC only; two-PC and rental scenarios are historical alternatives. HICP packed storage may significantly reduce C4 physical insert load, but no new total-time forecast is justified until MIMIT and HICP benchmarks. Use pre-history checkpoint as independent Analytical base and preserve DB02 stopped candidate.

The fixed-PC pilot uses 8 DuckDB threads and a 12 GiB DuckDB memory limit as a starting setting, not a process-wide hard cap. Review host free RAM and scratch peaks before full build. Do not schedule simultaneous heavy SQL/normalization jobs until capacity measured.

## Measured fixed-PC owner pilot (2026-12-09)

2019Q1 8,398,152 prices + 2,010,651 registry rows. Existing normalized CSV reuse: pin stage 3.777 s, DuckDB through boundary export 37.487 s (about 41.264 s total before receipt). 253,684 daily, 127,519 weekly-preview, 8,540 monthly groups. Prior DB02 ~29 min per quarter included normalization and granular SQL writes/checks: not a like-for-like benchmark. Five HICP packer flows PASS with 182,712 series and 66,243,344 positions; runtime not reported in terminal. Actual independent evidence ZIP review pending. Remaining MIMIT source normalization still required for noncached quarters; two bounded prefetch jobs (each runs the two certified normalizers) and one DuckDB aggregation on fixed PC. 35 GiB minimum physical free, preserve all prior data; no new final wall-time guarantee until cumulative normalization measurements. SQL bulk integration, validation and restore remain separate.

## Measured analytical delivery (2026-12-11)

Accepted database allocation 20,216,545,280 bytes (~20.22 GB); compressed backup 5,335,990,272 bytes (~5.34 GB), 10 chunks. Backup/verification/packaging measured 138.315 s; independent download/reassembly/restore/regression measured 975.701 s; final reader/access and Release promotion measured 6.95 s. Restore measured on the fixed PC with a separate database on the same SQL instance. These are not source-rebuild benchmarks. Setup checks 40 GiB host free space and separate container restore headroom; original build scenarios above are historical estimates. [Final certificate](analytical/DELIVERY_FINAL.md).
