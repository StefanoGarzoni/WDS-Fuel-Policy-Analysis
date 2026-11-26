# Ember monthly EV sales

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S02 · Catalogued.** Full original acquisition pending; no raw or SQL evidence claimed.

## Source and acquisition scope

- [Official dataset and CSV downloads](https://ember-energy.org/data/monthly-ev-sales-data/) · [tracker and CC BY 4.0 terms](https://ember-energy.org/data/ev-sales-tracker/) · [provider methodology (October 2026)](https://storage.googleapis.com/emb-prod-bkt-publicdata/public-downloads/transport/outputs/ember_ev_sales_methodology.pdf).
- Dataset page checked 2026-11-26, last updated 2026-11-24: 56 countries plus EU and World; starts vary between 2005 and 2024. The methodology describes 57 countries plus aggregates and quarterly exceptions. Actual file coverage must be profiled.
- Preserve all available periods, areas, drivetrains, flags, measures and grouping columns, not just 2019–2025 or IT/DE/FR/ES. Record provider vintage and raw SHA-256; do not infer historical first-release timestamps.

| Original artifact | Scope |
| --- | --- |
| `monthly_ev_sales.csv` | Full registrations/sales series and published derived metrics |
| `monthly_ev_fleet_impact.csv` | Companion latest-period estimates of EV fleet, electricity demand and oil displacement; retain separately from sales |
| `ember_ev_sales_methodology.pdf` | Source definitions, national-provider notes, coverage and model assumptions |

The companion file is part of this source acquisition, not an additional catalogued dataset or certified historical fleet series. Its normalized destination is subject to profiling.

## Candidate SQL contract

| Property | Mapping |
| --- | --- |
| Source ID | `ELECTRIC_MOBILITY__EV_REGISTRATIONS` ([registry](../../database/source_catalog.csv)) |
| Sales target | `wds.ev_registrations` (candidate; shared with UNRAE/IEA only where semantics match) |
| Proposed identity | Source + snapshot + original area code/type + frequency + observation period + vehicle scope + drivetrain + measure definition |
| Measures | Counts, shares, YoY, YTD, rolling measures; preserve reported precision, nulls and original field identity |
| Companion estimates | Separate fact grain and units; never merge current fleet stock with new registration flows |
| Deployment | Not verified; [ER](../../database/ER.md) |

Keep provider aggregate categories and individual drivetrains distinct. Do not mix monthly and quarterly data, add region totals to members, or treat reported zeros as independently observed zeros. World sales and fleet-impact estimates must remain distinguishable from national observed data.

## Next gate

Acquire original CSVs and PDF from provider; verify headers, dates, source hashes and licensing; profile actual geographic/frequency coverage and national measurement exceptions. Compare aggregate identities and reported shares at source precision; reconcile with independent national releases. Then design physical SQL, normalize, execute real SQL Server 2022 and certify the documented acquired scope. See [discrepancies](DISCREPANCIES.md).
