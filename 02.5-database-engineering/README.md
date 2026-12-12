# Phase 2.5 — Database engineering

The [analytical database](analytical/README.md) is the research input. Its compressed SQL Server backup was restored into a separate database on the same instance and checked against the source inventory, schema, row counts and analytical queries. [Acceptance](analytical/DELIVERY_FINAL.md) · [Setup](SETUP_DATABASE.md) · [SQL client](SQL_GUI_GUIDE.md) · [Python](PYTHON_DB_GUIDE.md)

## Why aggregate?

MIMIT has 385,935,154 historical price records and 94,609,790 station-day records across 47 quarters. Loading and indexing every record costs time and disk space. The three historical summaries contain 19,592,220 rows in total.

| Provincial summary | Rows | Research use |
| --- | ---: | --- |
| Day, all brands | 12,750,038 | Event windows and short-term changes |
| ISO week, by brand | 6,418,780 | Brand comparisons |
| Month, all brands | 423,402 | Demand and registration panels |

Keep fuel, unit and service mode distinct. Use counts and sums to recompute weighted means. Never add counts across these three summaries. Station histories, daily brand comparisons and exact pooled medians require granular extracts. The [full profile](full/README.md) describes that alternative and has no certified restore.

HICP series retain values, flags and missing positions through reversible packing. Oil series encode consecutive reported zeros separately from missing cells. These choices preserve information. Historical MIMIT aggregation removes individual station detail from the default database.

[Aggregation rules](analytical/AGGREGATION_METHODOLOGY.md) · [Coverage](analytical/ANALYSIS_SCOPE.md) · [Physical schema](analytical/ER.md) · [Architecture](ARCHITECTURE.md) · [Resource estimates](RESOURCE_PLAN.md) · [Encoding choices](OPTIMIZATION_REVIEW_20261209.md)
