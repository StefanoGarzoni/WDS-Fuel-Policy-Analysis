# EAFO charging infrastructure

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S02 catalogued; S03 partial acquisition (2026-11-27).** R1 browser capture verified, rate-limited. R2 direct CSV recovery prepared.

| Source | Discovery scope |
| --- | --- |
| [Road country index](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road) | 33 individual countries (EU27 + six) and two aggregates; no inferred data coverage |
| [Italy infrastructure](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/italy/infrastructure) / [EU27](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/european-union-eu27/infrastructure) | Legacy estimated recharging points and growth through 2019; AFIR AC/DC points, growth and power classes from 2020; current HDV subset; H2/CNG/LNG/LPG and vehicle-to-point ratios |
| [Country comparison](https://alternative-fuels-observatory.ec.europa.eu/node/40) / [extended comparison](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/eu27-uk-norway-iceland-switzerland-turkey-liechtenstein) | Cross-sectional indicators, overlapping series to reconcile |
| [AFIR target tracker](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/italy/target-tracker) | Actual vs required public power output; reference periods for fleet and infrastructure differ; policy targets distinct from observations |
| [Metadata](https://alternative-fuels-observatory.ec.europa.eu/system/files/documents/2025-03/Annex%20III%20for%20MOVE%20-%20EAFO_v2%20250117.pdf) / [FAQ](https://alternative-fuels-observatory.ec.europa.eu/general-information/frequently-asked-questions) | AF infrastructure available from 2012 according to metadata (January 2025); actual per-series coverage pending |

## Acquisition

[acquire_eafo.py](acquire_eafo.py) captures official page HTML, rendered DOM, publicly returned same-site data responses, default chart runtime (Highcharts when exposed), native chart CSV strings when supported, series options/points, axis categories, tables and controls. Distinguish original HTTP response bytes from browser-native exports and reviewer-generated runtime JSON. Preserve both; no claim that runtime JSON is the underlying provider database. SHA-256 content-addressed objects, manifest and ZIP CRC verification. Explicit errors and missing chart/target links. No login, disabled TLS checks, or undocumented backend API assumptions.

Python 3.11+ with Playwright; installed Edge or Chrome preferred, fallback Playwright Chromium. Run `python acquire_eafo.py --out <new-local-directory>` outside Git. Optional `--only italy germany france spain` limits country acquisition; default all. Local fixture self-test and Python compile passed. Direct HTTPS in reviewer environment failed DNS; alternate download failed. Owner first launch reached the browser but failed before navigation (Playwright 1.65.2 cannot wrap builtin list.append). R1 uses one normal Python callback for registration and removal. Original error reproduced locally with Playwright 1.57.0; registration, synthetic event dispatch, removal and three repeated cycles passed on a real Chromium page. Live network navigation was blocked locally; owner R1 capture still pending. Chart engine availability, all filters and complete time coverage remain unverified. Capture default graph state first; inventory controls and pursue missing frequency/period exports in [gap recovery](gap-recovery/README.md). R1 original ZIP SHA-256 `3172170c7a9c08052546d7338540e7c17be08ebc9098a7fa4f63f741e5fd0f56`; 221 manifest references verified, 21/34 infrastructure pages, 58/220 populated charts. 57 HTTP data responses, 303 distinct declared CSV URLs, 53 acquired from those declarations (250 missing); four additional map CSVs. See [acquisition review](ACQUISITION_REVIEW.md) and [R2 recovery](gap-recovery/README.md). No final normalized dataset yet.

## Candidate integration

Source ID `ELECTRIC_MOBILITY__CHARGING_INFRASTRUCTURE`; reuse logical `wds.charging_infrastructure` for EAFO, Motus-E and Eurostat where semantics compatible, plus common provenance. [ER](../../database/ER.md) · [source registry](../../database/source_catalog.csv). Candidate grain: source/snapshot, chart or series, geography, reference period/frequency, infrastructure type, access/scope, current type, power class, measure/unit, methodology and original cell identity. Keep points, connectors, stations/pools and power measures distinct; preserve nulls, published totals and aggregate geography separately. No inferred monthly values from quarters, no sum across overlapping AC/DC/HDV aggregates. DDL after profiling. Compare with vehicle stock and registrations only at compatible dates/geographies; no causal or prospective claim.

[Discrepancies](DISCREPANCIES.md). Reuse rights for third-party EAFO data not yet established; retain originals locally pending review.
