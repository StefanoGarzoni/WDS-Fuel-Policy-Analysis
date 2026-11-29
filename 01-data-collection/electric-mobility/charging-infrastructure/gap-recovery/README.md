# EAFO gap recovery

[Dataset](../README.md) · [Discrepancies](../DISCREPANCIES.md).

**R1 partial acquisition verified.** 13 infrastructure pages missing; 250 of 303 discovered CSV URLs missing. Missing HTML and missing CSV are separate.

- Metadata (January 2025) states alternative-fuel infrastructure data available from 2012; verify start/end by country, frequency, indicator and counting regime.
- Default chart exports may show annual or quarterly points; inspect controls and underlying response series for additional monthly or historical views. Preserve original values and revisions.
- [EEA EAFO-derived charging indicator](https://www.eea.europa.eu/en/analysis/publications/sustainability-of-europes-mobility-systems-2026/energy-infrastructure/publicly-accessible-charging-points-by-type-of-charger): candidate independent publication vintage, not independent primary measurement; binary export not yet acquired.
- [CEAP explorer](https://alternative-fuels-observatory.ec.europa.eu/markets-and-policy/policy-support/common-european-access-point/data-explorer): national access sources for targeted recovery; current locations do not establish historical totals.
- Motus-E and Eurostat charging are separate planned datasets; do not silently use them as EAFO values.

After capture: audit manifest and object hashes; enumerate chart/series and all period keys; distinguish absent, explicit null, real zero, and unsupported historical geography; search verified original links for gaps. Record evidence and separate source lineage before deriving any comparison series.

## R2 direct recovery

[recover_eafo_csv.py](recover_eafo_csv.py) reads and validates the exact R1 archive and optional previous recovery ZIPs. Parses public HTML chart JSON `dataset.source` links, requests missing country HTML from the captured index, follows observed target-tracker links, and downloads only missing declared CSV URLs. Sequential default 8-second delay, minimum 5 seconds, HTTP 429 cooldown respecting Retry-After, stops on persistent 429; no identity rotation, concurrent requests or TLS bypass. Preserves response bytes, hashes, original URLs, failures and partial checkpoints. `--plan-only` is offline; `--previous` takes prior recovery ZIPs for continuation. Runtime chart CSVs are not substituted for original HTTP bytes. Owner R2 completed; see results below. Target coverage restricted to EU members and EU aggregate candidate; non-member missing links not automatically errors. Map data already captured separately; other map sources and filters require subsequent inspection.

## R2 result — 2026-11-27

Two verified archives, 34/34 infrastructure pages and 27 member target pages. 466/491 declared URLs acquired plus four map CSVs. 25 missing exact URLs are listed in [candidate manifest](../processed/sql_candidate_manifest.json): 14 HDV and 11 other-graphs comparisons, each returned 404 twice. Extended comparison files are available for all 11 corresponding families but are not claimed byte-equivalent or same-vintage replacements. EU aggregate tracker lacked CSV config. Source metadata identifies 2012 as earliest infrastructure history. Monthly updates do not establish public historical monthly CSV availability; frozen AFIR series is quarterly, latest quarter partial. No verified original monthly export discovered. [EEA indicator](https://www.eea.europa.eu/en/analysis/publications/sustainability-of-europes-mobility-systems-2026/energy-infrastructure/publicly-accessible-charging-points-by-type-of-charger) is a different EAFO-derived vintage, not substituted. No further repetitive 404 acquisition; retain explicit gaps and revisit on new primary evidence.

**S09 closure (2026-11-29):** [certificate](../CERTIFICATION.md) covers the frozen 470 CSV occurrences only. Missing HDV/comparison URLs, unverified actual installed power, monthly historical detail and undated comparisons are not resolved by certification. Keep both original archives and derived export hashes in durable storage; revisit gaps only with new source evidence.
