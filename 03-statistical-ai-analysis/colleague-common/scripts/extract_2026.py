"""Read-only extraction of 2026 (Jan-Dec 2026 as available) raw rows into outputs/extracts/*_2026.parquet for the 2026 extension."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd
from decimal import Decimal
from connect import connect
OUT = os.path.join(os.path.dirname(__file__), "..", "outputs", "extracts")
MAIN = "901e40e7037a7dfa0900d8bca3823d700ac5a7b5bc4d43ee89ff7d31511cfd10"
Q = {
 "demand_2026": ("SELECT [month], product, family, value_tonnes, source_id, series_role FROM wds.v_fuel_demand_core_monthly WHERE [month] >= '20250101' AND product IN ('petrol_auto_total','diesel_motors')", []),
 "mase_2026": ("SELECT period_start, fuel_type, retail_price_eur_l, net_price_eur_l, vat_eur_l, excise_eur_l, source_snapshot_sha256 FROM wds.fuel_prices WHERE period_start >= '20260101' AND country_code='IT' AND frequency='month' AND source_id='MASE_MONTHLY_FUEL_PRICES' AND service_mode='self_service' AND fuel_grade='source_defined' AND fuel_type IN ('petrol','diesel')", []),
 "mimit_2026": ("SELECT period_start, fuel_family, SUM(CONVERT(bigint,eligible_count)) AS n_eligible, CAST(SUM(CONVERT(decimal(38,0),eligible_sum_milli)) AS float)/NULLIF(SUM(CONVERT(bigint,eligible_count)),0)/1000.0 AS mean_eur_l FROM wds.fuel_prices_province_monthly WHERE period_start >= '20260101' AND price_unit='L' AND is_self=1 AND ((fuel_family='petrol' AND fuel_label='Benzina') OR (fuel_family='diesel' AND fuel_label='Gasolio')) GROUP BY period_start, fuel_family", []),
 "ember_2026": ("SELECT iso3, period_start, drivetrain, registrations, source_snapshot_sha256 FROM wds.ev_registrations WHERE frequency='Monthly' AND iso3 IN ('ITA','DEU','FRA','ESP') AND period_start >= '20260101' AND drivetrain IN ('Battery electric','Plug-in hybrid','All drivetrains','Electric vehicle (BEV+PHEV)')", []),
 "eafo_2026": ("SELECT geography, observation_year, observation_quarter, ac_points, dc_points, total_points, document_id, source_snapshot_sha256, quality_flag FROM wds.v_eafo_quarterly_public_points WHERE geography IN ('italy','germany','france','spain') AND observation_year >= 2025", []),
 "electricity_2026": ("SELECT geo, period, period_start, price_eur_kwh, consumption, tax, source_snapshot_sha256 FROM wds.v_household_electricity_eur_kwh WHERE geo IN ('IT','DE','FR','ES') AND consumption='KWH2500-4999' AND tax='I_TAX' AND period_start >= '20250101'", []),
}
with connect() as c:
    for k, (q, p) in Q.items():
        cur = c.cursor().execute(q, *p)
        df = pd.DataFrame.from_records([tuple(r) for r in cur.fetchall()], columns=[x[0] for x in cur.description])
        for col in df.columns:
            if df[col].map(lambda v: isinstance(v, Decimal)).any(): df[col] = df[col].astype(float)
        df.to_parquet(os.path.join(OUT, k + ".parquet"), index=False); print(k, df.shape)
