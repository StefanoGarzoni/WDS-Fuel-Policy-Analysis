"""A05.6 coverage audit (read-only DB queries via the reader login). Documents why the regional EV analysis cannot be run on the delivered DB."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
from connect import connect
t0 = time.time(); TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
c = connect(); q = lambda s: pd.read_sql(s, c)
FL = "wds.vehicle_fleet WHERE source_id='ELECTRIC_MOBILITY__ACI_FLEET' AND vehicle_category='AUTOVETTURE'"
rows = []
# 1. ACI passenger-car stock by fuel and geography level: is a regional BEV stock available?
a = q(f"SELECT geography_level, fuel_label, MIN(period_start_year) first_year, MAX(period_start_year) last_year, COUNT(*) n_rows, COUNT(DISTINCT geography_label) n_geographies FROM {FL} AND (fuel_label LIKE 'ELETTRIC%' OR fuel_label IN ('IBRIDE','TOTALE','CON ALTRE ALIMENTAZIONI')) GROUP BY geography_level, fuel_label")
for r in a.itertuples():
    rows.append(dict(item="ACI passenger-car stock", geography_level=r.geography_level, category=r.fuel_label, first_year=r.first_year, last_year=r.last_year, n_rows=r.n_rows, n_geographies=r.n_geographies))
reg_bev = int(((a.geography_level.isin(["region", "province"])) & a.fuel_label.str.startswith("ELETTRIC")).sum())
# 2. Eurostat regional charging points (NUTS)
e = q("SELECT MIN(observation_year) y0, MAX(observation_year) y1, COUNT(DISTINCT geo) g, COUNT(*) n FROM wds.v_eurostat_regional_charging WHERE geo LIKE 'IT%'").iloc[0]
rows.append(dict(item="Eurostat regional charging points", geography_level="NUTS (IT)", category="road_if_rchcat/rchden/rchtot", first_year=e.y0, last_year=e.y1, n_rows=e.n, n_geographies=e.g))
# 3. regional BEV registrations (Ember ev_registrations): geographic detail for Italy
r = q("SELECT COUNT(DISTINCT area) n_areas FROM wds.ev_registrations WHERE iso3='ITA'").iloc[0].n_areas
rows.append(dict(item="Ember/IEA EV registrations", geography_level="country only", category="area", first_year=np.nan, last_year=np.nan, n_rows=np.nan, n_geographies=r))
# 4. income / GDP regional
t = q("SELECT COUNT(*) n FROM information_schema.tables WHERE table_schema='wds' AND (table_name LIKE '%income%' OR table_name LIKE '%gdp%' OR table_name LIKE '%reddito%')").iloc[0].n
rows.append(dict(item="Regional income / GDP", geography_level="none", category="tables found", first_year=np.nan, last_year=np.nan, n_rows=t, n_geographies=0))
cov = pd.DataFrame(rows); write_csv(cov, TASK, "coverage.csv")
qa = {"regional_bev_stock_available": bool(reg_bev), "regional_income_available": bool(t), "regional_ev_registrations_available": bool(r > 1), "regional_charging_nuts_years": [int(e.y0), int(e.y1)],
      "decision": "BLOCKED: regional BEV stock/registrations and income are not in the delivered DB; no imputation" if not (reg_bev and t) else "check"}
write_json(qa, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A05.6", [], "coverage audit", "queries on vehicle_fleet, v_eurostat_regional_charging, ev_registrations, information_schema", len(cov), len(cov), t0)
print(cov.to_string()); print(qa)
