# Full Database profile

**Design only.** Full means every certified physical source scope, including 385,935,154 historical MIMIT prices and 94,609,790 historical station registry facts, plus the same aggregated outputs and non-MIMIT data as Analytical. Excluded/rights-held data remain outside scope as documented in Phase 1.

## Contents and reuse

- Preserve all 81 existing migrations and certified source routes, B03E2 checkpoint and DB02 loader/receipts. Reuse verified cache, source pins, and completed evidence.
- Apply additive analytical migrations; source grains and original keys stay intact.
- Planned Python `build_database.py` delegates to reused loaders, shared retrieval and SQL verification. Planned `schema/`, `tests/`, `manifests/`, `evidence/` hold profile-specific code and measured results only after implementation.
- [ER](ER.md), [scientific scope](ANALYSIS_SCOPE.md), [resource requirements](../RESOURCE_PLAN.md), [setup](../SETUP_DATABASE.md).

Estimated full build on fixed PC 34–50 h (additional aggregate processing may extend this); two-machine estimate 21–33 h conditional. Prefer local NVMe with measured capacity, 32 GB usable at existing baseline, 128 GB and 24–32+ cores recommended for faster standalone build. Full restore and backup not yet certified. Do not delete the running database or completed historical work.

Current execution policy: fixed PC only; comparative hardware/time scenarios remain estimates. Full retains canonical 080 HICP, Analytical uses packed lossless HICP. Both retain identical certified HICP information; see optimization review.
