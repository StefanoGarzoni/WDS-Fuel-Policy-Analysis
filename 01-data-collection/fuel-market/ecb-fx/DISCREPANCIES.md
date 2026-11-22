# ECB EUR/USD — Discrepancy Register

**Audit status:** Entire real original ECB historical ZIP audited for S09 on 2026-11-22. No arbitrary original data edits or time-series imputation. See [certification](CERTIFICATION.md) and [real-data SQL run](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45055698229).

| Issue ID | Observation / concern | Verified decision | Status |
| --- | --- | --- | --- |
| ECB-HISTORY-01 | Project lower boundary 1970-01-01; ECB EUR reference history in real original file begins **1999-01-04** | Provider-specific historical unavailability 1970–1998, no fabricated dates | Documented source-limited coverage |
| ECB-CALENDAR-01 | 7,141 business-day/reference-date observations between 1999-01-04 and 2026-11-20; holidays and weekends omitted | Preserve original quote dates exactly, no interpolation or forward fill | Verified as observed-source panel |
| ECB-DIRECTION-01 | ECB original column USD expresses USD per one EUR | Preserve original column as `usd_per_eur`; derive EUR per USD by Decimal reciprocal, not claim a separately observed market quotation | Verified mapping |
| ECB-TIME-01 | Quote date does not establish availability before that day's ECB fixing; monthly aggregation is not known until the observations are published | Explicit restriction on strict as-of forecasting joins | Open scientific-use limitation |
| ECB-VERSION-01 | 2026-11-22 original ZIP: SHA-256 `e9eb14dc6b891d182675809374bcc34f2afb3418d1142a3e05fa0bd13637804e` | Exact byte-reproducible source snapshot; future source revisions require new version/QA/SQL audit | Versioned and verified |

**Original data QA:** 7,141 parsed CSV rows, 7,141 strictly valid USD rates, **no invalid/doubled dates detected**, all values positive, no rates reconstructed for unquoted dates. SQL Server verified every retained value, 335 monthly aggregates, 668 MASE joins, clean idempotency and rollback of a deliberately corrupted observation.

The coverage limitation is not a data-cleaning failure; it is a restriction imposed by the date of introduction of ECB euro reference fixing. A later official snapshot may contain updates and must not silently replace this one.
