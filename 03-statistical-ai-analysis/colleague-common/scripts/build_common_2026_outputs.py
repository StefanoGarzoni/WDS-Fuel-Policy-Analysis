"""Coverage and source manifest for the 2026 extension panels (separate files; main coverage.csv untouched)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from wds_utils import *
rows = []
for name, key, cols in [("demand_it_monthly_2026", "month", ["consumption_tonnes", "mase_retail_price_eur_l", "mimit_price_eur_l"]),
                        ("mobility_country_monthly_2026", "month", ["all_registrations", "bev_registrations", "phev_registrations", "bev_share_pct", "mase_retail_petrol_eur_l", "ob_petrol_with_tax_eur_l", "ob_diesel_with_tax_eur_l"]),
                        ("mobility_country_quarterly_2026", "quarter", ["bev_registrations", "charging_total_points", "charging_dc_share_pct", "elec_household_price_eur_kwh"])]:
    d = panel(name); grp = "fuel" if "fuel" in d.columns else "iso3"
    for c in cols:
        for g, s in d.groupby(grp):
            v = s[s[c].notna()]
            rows.append(dict(panel=name, variable=c, group=g, n_rows=len(s), n_valid=len(v), pct_missing=round(100 * (1 - len(v) / len(s)), 2), first_period=v[key].min().date() if len(v) else None, last_period=v[key].max().date() if len(v) else None))
pd.DataFrame(rows).to_csv(os.path.join(COMMON_OUT, "coverage_2026.csv"), index=False)
sm = {"extension": "2026 (separate panels)", "ember_vintage_sha256": panel("mobility_country_monthly_2026").ember_snapshot_sha256.iloc[0],
      "demand_series_role": "preliminary_monthly_workbook (THS_T converted to tonnes), kept separate from definitive",
      "months_kept": "2026-01..2026-10 (MASE to 2026-10, MIMIT to 2026-09, Ember common to 2026-10, ITA Ember also 2026-11 not used)",
      "oil_bulletin_snapshot_sha256": panel("mobility_country_monthly_2026").ob_snapshot_sha256.iloc[0], "eafo_2026": "excluded: quality_flag 2026_partial_or_unverified_cutoff; FRA Q4 equals Q3", "electricity_2026": "2026-S1 only",
      "panel_sha256": {n: sha256(os.path.join(COMMON_OUT, n + ".parquet")) for n in ["demand_it_monthly_2026", "mobility_country_monthly_2026", "mobility_country_quarterly_2026"]}}
write_json(sm, os.path.join(COMMON_OUT, "source_manifest_2026.json")); print(pd.DataFrame(rows).to_string())
