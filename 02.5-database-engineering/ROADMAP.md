# Implementation roadmap

**OPT01 documentation delivered; OPT02/03 candidate schema and quarter pilot committed. OPT04 owner execution pending.** Phase 1 source certification and previous SQL tests are reused, not relabeled as new profile certification.

| Gate | Deliverable / acceptance |
| --- | --- |
| OPT01 | Freeze dual-profile contract, current source pins, document rationale, literature matrix and recovery strategy |
| OPT02 | New ER/data dictionary, actual numbered SQL migrations, analytical grain/keys/units, profile capability registry, exact QA/lineage contracts |
| OPT03 | Implement shared asset retrieval and resumable quarter engine, profile-specific Python runners, deterministic Parquet packaging, bulk SQL integration, fixtures |
| OPT04 | Actual 2019 Q1 benchmark on fixed PC and laptop; raw-to-aggregate count/sum/distribution reconciliation, ISO boundary and missingness cases; choose worker settings |
| OPT05 | Run disjoint quarter jobs; combine and certify all 47 pairs, cross-quarter weeks and all analytical grain outputs; no double counting |
| OPT06 | Integrate remaining C4/C5 using exact existing load routes; validate all 42 active datasets, both profiles' declared capabilities and full non-MIMIT scope |
| OPT07 | Exact aggregate equivalence against full/scoped references, regression joins, schema, constraints, query benchmarks, repeat-zero and failure/restart tests |
| OPT08 | Root Python entry point, pinned dependencies, manual setup, GUI/Python guides, profile backup manifests, publish verified chunks only |
| OPT09 | Independent clean-clone download and actual restore for each profile; verify schema, census, lineage, profile, query access and docs; close only validated deliverables |

Full implementation can reuse existing DB02 and B03 checkpoint path. Preserve live run/cache/volume; no destructive migration or reset. Analytical can be delivered first; Full may remain implementation-ready but not certified until actual build and independent restore pass. Distinguish design, implementation, run and release status.
 
The first owner gate is [2019Q1 pilot](analytical/PILOT_2019Q1.md). Final territory/brand mappings, cross-quarter weekly merge, SQL load and independent restore remain open.

Revised OPT03/04: fixed PC only, run MIMIT pilot first and five-flow HICP lossless packer next. OPT06 must test 083 SQL bulk loading and filtered expansion before activation; Full uses 080. [Decision and review](OPTIMIZATION_REVIEW_20261209.md).

2026-12-09 owner terminal OPT04: MIMIT and five HICP flows PASS, evidence ZIP reported but not supplied for independent byte review. OPT05 global runner candidate committed; owner fixture and cumulative execution pending. The prior 2019Q1 pilot is reused only after exact artifact, source and boundary readback. All 47 source-label partitions and global weekly reconciliation required before SQL; province/brand/fuel mapping inventory remains a downstream gate.
