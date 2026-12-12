# A05.6 - Territorial EV adoption

Status: RUN_PASS. Electric-car share of the passenger-car stock across 20 Italian regions, 2019-2025, against disposable income and public recharging points.

[Research design](../../RESEARCH_DESIGN.md) - [Output contract](../../OUTPUT_CONTRACT.md) - [Method](METHODOLOGY.md) - [Results](RESULTS.md).

Run from this folder:

```
python scripts/run_a056.py                      # offline, from inputs/
python scripts/extract_regional.py              # rebuild income and charging inputs (reader login)
python scripts/extract_aci_region_fuel.py <asset.csv.gz>   # rebuild ACI input (release asset, see script header)
```

Outputs: `outputs/regional_panel.csv`, `associations.csv`, `income_gap.csv`, `qa.json`, `run_manifest.json`; figures F1-F2 with `outputs/chart_data/`.
