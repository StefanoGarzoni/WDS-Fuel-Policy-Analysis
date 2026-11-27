# EAFO gap recovery

[Dataset](../README.md) · [Discrepancies](../DISCREPANCIES.md).

**Discovery only.** No actual missing-cell census until the first original capture.

- Metadata (January 2025) states alternative-fuel infrastructure data available from 2012; verify start/end by country, frequency, indicator and counting regime.
- Default chart exports may show annual or quarterly points; inspect controls and underlying response series for additional monthly or historical views. Preserve original values and revisions.
- [EEA EAFO-derived charging indicator](https://www.eea.europa.eu/en/analysis/publications/sustainability-of-europes-mobility-systems-2026/energy-infrastructure/publicly-accessible-charging-points-by-type-of-charger): candidate independent publication vintage, not independent primary measurement; binary export not yet acquired.
- [CEAP explorer](https://alternative-fuels-observatory.ec.europa.eu/markets-and-policy/policy-support/common-european-access-point/data-explorer): national access sources for targeted recovery; current locations do not establish historical totals.
- Motus-E and Eurostat charging are separate planned datasets; do not silently use them as EAFO values.

After capture: audit manifest and object hashes; enumerate chart/series and all period keys; distinguish absent, explicit null, real zero, and unsupported historical geography; search verified original links for gaps. Record evidence and separate source lineage before deriving any comparison series.
