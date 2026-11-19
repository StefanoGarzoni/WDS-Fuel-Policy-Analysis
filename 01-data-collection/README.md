# Phase 01 — Data Collection & Integration

## Purpose
Collect, audit and integrate **Italian** fuel prices, global petroleum drivers, mobility policies, electric-vehicle uptake, demand factors and dated external events. A compact European benchmark supports context only. Core period: **2019–2025**, with extra historical market observations for forecasting.

## Source catalog
| Category | Role | README |
| --- | --- | --- |
| Fuel Market | Pump prices, oil, currency, refining and wholesale | [Fuel Market](fuel-market/README.md) |
| Policies & Incentives | Excise, VAT, EV support and environmental law | [Policies](policies-and-incentives/README.md) |
| Electric Mobility | BEV/PHEV sales, fleet, charging and electricity cost | [Mobility](electric-mobility/README.md) |
| Socioeconomic & Demand | Fuel deliveries, income, activity, traffic | [Controls](socioeconomic-demand/README.md) |
| Events & News | Verified policy, geopolitical and media timelines | [Events](events-and-news/README.md) |

Each category links to individual **source directories** with a dedicated README. A source folder gets `raw/`, `fetch.py` or `parse.py` only when those assets are real. Source folders are not duplicated between Italy and EU datasets.

## Method
**Register → Acquire → Preserve → Parse → Validate → Integrate.**
1. Register original URL, institution, version, license, intended columns, frequency and coverage.
2. Acquire a dated immutable snapshot or use a documented, rate-limited official API; respect scraping restrictions.
3. Parse with explicit mappings. Keep original labels and original units; record any corrections.
4. Validate uniqueness, ranges, continuity, missingness, tax arithmetic, timestamp alignment and comparable sources.
5. Publish normalized atomic facts and quality summaries, with source/release/retrieval metadata.
6. Materialize derived **country-week** and **country-month** views without overwriting original observations.

## Logical entities (atomic facts)
- `fuel_prices`: source, location, period, product, price type, service mode, EUR/litre.
- `oil_market`: commodity (Brent/refined), market, date, original currency and unit.
- `currency_rates`: FX pair, date, quote convention, rate.
- `policy_events`: instrument, jurisdiction, announced/approved/effective/expiry dates and measurable terms.
- `ev_registrations` and `ev_fleet`: period, location, powertrain, count.
- `charging_infrastructure`: geography, period, installed/active points, power class.
- `fuel_demand`: product, period, reported volume and unit.
- `macro_controls`: geography, period, indicator, value and unit.
- `news_events`: source, publish time, verified event type and source link.

**Crucial distinctions:** registrations are flows, vehicle/charger counts are stocks; a station differs from a charging point; price with taxes differs from ex-tax price; reported petrol deliveries differ from actual consumer use.

## Intended research
H1 prices versus Brent, refined fuels, FX and lag; H2 fiscal pass-through around legal effective dates; H3 EV policies versus registrations, vehicle stock and fuel demand; H4 charging and EV adoption; H5 external events; H6 time-aware forecast improvement. These are **testable hypotheses**, not effects already established.

## QA and readiness
- Coverage matrix for each selected variable for Italy 2019–2025; optional DE/FR/ES data identified clearly.
- Original units and dates known; stable keys and no duplicates.
- Missing periods and revisions documented; no future information leakage.
- Monthly averages use explicit aggregation, preserving raw frequency.
- Fiscal variables from price series cross-checked with legal source, not summed twice.
- Repeatable acquisition or a provenance record for each manual import.

## Legacy
Existing `docs/` and `scripts/` remain in place until separately reviewed and migrated. MASE JSON uses month codes **1–12** for real months and **13–17** for annual/quarterly aggregates; do not treat them as additional months. Existing SQL scripts need credential removal, relative paths and non-destructive ingestion.
