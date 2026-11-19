# Fuel Market & Petroleum Prices

Explains short/medium-term changes in Italian petrol/diesel prices via crude, refinery, retail, taxation and FX. Analyze petrol and diesel separately; confirm €/1,000L → €/L conversions; keep higher-frequency data for forecasting.

## Dataset cards
- [mase-monthly-prices](./mase-monthly-prices/README.md)
- [mimit-station-prices](./mimit-station-prices/README.md)
- [eu-oil-bulletin](./eu-oil-bulletin/README.md)
- [brent-crude](./brent-crude/README.md)
- [ecb-fx](./ecb-fx/README.md)
- [refinery-capacity](./refinery-capacity/README.md)

## Category workflow
1. Inspect the official source and confirm historical availability, terms and schema.
2. Save an immutable snapshot or documented download query; normalize to the shared data contract.
3. Verify units, primary keys, gaps, date/release chronology, source revisions and comparable measures.
4. Publish validated atomic records with provenance, then derive period-aligned analytical views.

Never create empty `raw/` folders solely for decoration; add them with the first actual snapshot.
