"""Build separate 2026 extension panels (*_2026.parquet) from outputs/extracts/*_2026.parquet. Main panels are untouched.
Only complete verified months: Jan-Oct 2026 (common to demand-preliminary, MASE, Ember main vintage for all 4 countries).
MIMIT is available to Sep (Oct stays NaN). EAFO 2026 is flagged partial/unverified -> excluded (NaN)."""
import json, os, sys
import numpy as np, pandas as pd
CC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
X, O = os.path.join(CC, "outputs", "extracts"), os.path.join(CC, "outputs")
MAIN = "901e40e7037a7dfa0900d8bca3823d700ac5a7b5bc4d43ee89ff7d31511cfd10"
LAST = pd.Timestamp("2026-10-01")
qa = {}

# demand + prices
d = pd.read_parquet(os.path.join(X, "demand_2026.parquet")); d["month"] = pd.to_datetime(d["month"])
d = d[(d.series_role == "preliminary_monthly_workbook") & (d.month >= "2026-01-01")]
d["fuel"] = d["product"].map({"petrol_auto_total": "petrol", "diesel_motors": "diesel"})
d = d.rename(columns={"value_tonnes": "consumption_tonnes", "source_id": "demand_source_id", "series_role": "demand_series_role"})[["month", "fuel", "consumption_tonnes", "demand_source_id", "demand_series_role"]]
assert not d.duplicated(["month", "fuel"]).any()
p = pd.read_parquet(os.path.join(X, "mase_2026.parquet")); p["month"] = pd.to_datetime(p.period_start)
p = p.rename(columns={"fuel_type": "fuel", "retail_price_eur_l": "mase_retail_price_eur_l", "net_price_eur_l": "mase_net_price_eur_l", "vat_eur_l": "mase_vat_eur_l", "excise_eur_l": "mase_excise_eur_l", "source_snapshot_sha256": "mase_snapshot_sha256"}).drop(columns="period_start")
m = pd.read_parquet(os.path.join(X, "mimit_2026.parquet")); m["month"] = pd.to_datetime(m.period_start)
m = m.rename(columns={"fuel_family": "fuel", "mean_eur_l": "mimit_price_eur_l", "n_eligible": "mimit_n_eligible"}).drop(columns="period_start")
df = d.merge(p, on=["month", "fuel"], how="left", validate="one_to_one").merge(m, on=["month", "fuel"], how="left", validate="one_to_one")
df = df[df.month <= LAST].sort_values(["fuel", "month"]).reset_index(drop=True)
assert len(df) == 20 and df.consumption_tonnes.gt(0).all()
df.to_parquet(os.path.join(O, "demand_it_monthly_2026.parquet"), index=False)
# scale consistency vs definitive 2025 (same months): preliminary/definitive
d25 = pd.read_parquet(os.path.join(O, "demand_it_monthly.parquet")); d25 = d25[d25.month >= "2025-01-01"]
r = df.assign(my=df.month.dt.month).merge(d25.assign(my=d25.month.dt.month)[["fuel", "my", "consumption_tonnes"]], on=["fuel", "my"], suffixes=("", "_2025"))
qa["demand_2026"] = {"rows": len(df), "months": "2026-01..2026-10", "series_role": "preliminary_monthly_workbook (kept separate from definitive)",
    "mimit_na_months": df[df.mimit_price_eur_l.isna()].month.dt.strftime("%Y-%m").unique().tolist(),
    "ratio_2026_to_2025_same_months_by_fuel": (r.groupby("fuel").consumption_tonnes.sum() / r.groupby("fuel").consumption_tonnes_2025.sum()).round(4).to_dict()}

# Ember
e = pd.read_parquet(os.path.join(X, "ember_2026.parquet")); e = e[e.source_snapshot_sha256 == MAIN]; e["month"] = pd.to_datetime(e.period_start)
ember_cov = e.groupby("iso3").month.max().dt.strftime("%Y-%m").to_dict()
e = e[e.month <= LAST]
w = e.pivot_table(index=["iso3", "month"], columns="drivetrain", values="registrations", aggfunc="sum").rename(columns={"All drivetrains": "all_registrations", "Battery electric": "bev_registrations", "Plug-in hybrid": "phev_registrations", "Electric vehicle (BEV+PHEV)": "ev_published"}).reset_index()
assert not w.duplicated(["iso3", "month"]).any() and len(w) == 40
w["ev_registrations"] = w.bev_registrations + w.phev_registrations
qa["bev_plus_phev_vs_published_ev_max_abs_gap"] = float((w.ev_registrations - w.ev_published).abs().max())
for k in ["bev", "phev", "ev"]: w[f"{k}_share_pct"] = 100 * w[f"{k}_registrations"] / w.all_registrations
w["ember_snapshot_sha256"] = MAIN
pr = df.pivot(index="month", columns="fuel", values="mase_retail_price_eur_l").rename(columns=lambda c: f"mase_retail_{c}_eur_l").reset_index()
w = w.merge(pr.assign(iso3="ITA"), on=["iso3", "month"], how="left", validate="one_to_one")
w = w.drop(columns="ev_published").sort_values(["iso3", "month"]).reset_index(drop=True)
w.to_parquet(os.path.join(O, "mobility_country_monthly_2026.parquet"), index=False)
qa["mobility_monthly_2026"] = {"rows": len(w), "ember_last_month_by_country_in_main_vintage": ember_cov, "kept_months": "2026-01..2026-10 (ITA 2026-11 dropped: not available for DEU/FRA/ESP)"}

# quarterly 2026: Q1-Q3 (complete months); EAFO excluded; electricity as-of semester
w["quarter"] = w.month.dt.to_period("Q").dt.start_time
q = w.groupby(["iso3", "quarter"]).agg(n_months=("month", "nunique"), bev_registrations=("bev_registrations", "sum"), phev_registrations=("phev_registrations", "sum"), ev_registrations=("ev_registrations", "sum"), all_registrations=("all_registrations", "sum")).reset_index()
q = q[q.n_months == 3]
for k in ["bev", "phev", "ev"]: q[f"{k}_share_pct"] = 100 * q[f"{k}_registrations"] / q.all_registrations
q["ember_snapshot_sha256"] = MAIN
for c in ["charging_ac_points", "charging_dc_points", "charging_total_points", "charging_dc_share_pct"]: q[c] = np.nan
q["eafo_status"] = "EXCLUDED_2026_partial_or_unverified_cutoff"
el = pd.read_parquet(os.path.join(X, "electricity_2026.parquet")); el["semester_start"] = pd.to_datetime(el.period_start)
el = el[el.semester_start >= "2026-01-01"].assign(iso3=lambda x: x.geo.map({"IT": "ITA", "DE": "DEU", "FR": "FRA", "ES": "ESP"}))
q["semester_start"] = q.quarter.dt.year.astype(str) + "-" + np.where(q.quarter.dt.month <= 6, "01-01", "07-01"); q["semester_start"] = pd.to_datetime(q.semester_start)
q = q.merge(el[["iso3", "semester_start", "price_eur_kwh"]].rename(columns={"price_eur_kwh": "elec_household_price_eur_kwh"}), on=["iso3", "semester_start"], how="left", validate="many_to_one")
q = q.drop(columns="n_months")
q.to_parquet(os.path.join(O, "mobility_country_quarterly_2026.parquet"), index=False)
qa["mobility_quarterly_2026"] = {"rows": len(q), "quarters": sorted(q.quarter.dt.strftime("%Y-%m").unique().tolist()), "eafo": "excluded (flag 2026_partial_or_unverified_cutoff; FRA Q4 == Q3)", "electricity_2026S2": "not available (S1 only)", "elec_na_rows": int(q.elec_household_price_eur_kwh.isna().sum())}
json.dump(qa, open(os.path.join(O, "qa_panels_2026.json"), "w"), indent=2, default=str)
print(json.dumps(qa, indent=2, default=str))
