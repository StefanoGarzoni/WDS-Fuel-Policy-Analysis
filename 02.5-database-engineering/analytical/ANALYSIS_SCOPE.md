# Analytical profile — research coverage

| Analysis | Coverage |
| --- | --- |
| National / regional / provincial price trends | Supported, daily/weekly/monthly as available |
| Brent, FX, wholesale, taxes and pass-through | Supported at matching time/geographic grain; causal claims require suitable design |
| Provincial and regional price dispersion | Supported via persisted statistics; exact station-to-regional-mean outcomes may require Full |
| Weekly historical brand comparisons | Supported; no daily brand or within-station match |
| Event studies, daily shocks and weekend effects | Supported for provincial daily aggregate outcomes |
| EV registrations, infrastructure, incentive and demand models | Supported subject to actual compatible geography/time and covariates |
| Forecasting and aggregate ML | Supported; chronological validation |
| Individual station, station-level competition/entry/exit, daily brand/chain DiD, exact ST043 | Full or certified targeted raw extract required |

Preserve all original proposed analyses in [Phase 2 synthesis](../../02-literature-review/SYNTHESIS.md#handoff-to-phase-03). Analytical is not a replacement for designs requiring microdata or missing external sources. No exact replication is promised merely because a profile contains relevant variables.


**2026-12-11 OPT07A R2 PASS:** verified evidence archive, 107 tables, 43,069,215 physical rows, 70 views, 23 inline table-valued functions, 124 foreign keys; 52 OPT06B receipts and 182 MIMIT partitions reported PASS. OPT07B read-only core semantic/cross-source regression candidate implemented; runtime pending. See [current gate](OPT07B_SEMANTICS.md). Final delivery and Full certification remain open.

Comparability guard: regional V1 is region-only historical native-code attribution, unknown bucket retained; comparable price core excludes unclassified labels from family/unit pooling, not from storage. Brand queries use native labels. Historical microdata views are empty by profile design, not absence of original observations. See OPT07B documentation for grain and vintage limits.
