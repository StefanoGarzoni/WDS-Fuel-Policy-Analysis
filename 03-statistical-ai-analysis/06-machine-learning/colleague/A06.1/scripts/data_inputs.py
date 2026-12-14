"""Assemble ML inputs from saved Parquet panels (no DB). 2026 rows are included in the frames but are only used by the separate 2026 evaluation."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from ml_common import *


def load():
    mob = pd.concat([panel("mobility_country_monthly"), panel("mobility_country_monthly_2026")], ignore_index=True)
    dem = pd.concat([panel("demand_it_monthly"), panel("demand_it_monthly_2026")], ignore_index=True)
    q = panel("mobility_country_quarterly")
    e1 = q[["iso3", "semester_start", "elec_household_price_eur_kwh"]].drop_duplicates().rename(columns={"elec_household_price_eur_kwh": "price"})
    x = pd.read_parquet(os.path.join(COMMON_OUT, "extracts", "electricity_2026.parquet"))
    x = x[x.period_start >= pd.Timestamp("2026-01-01").date()] if x.period_start.dtype == object else x[pd.to_datetime(x.period_start) >= "2026-01-01"]
    e2 = pd.DataFrame({"iso3": x.geo.map({"IT": "ITA", "DE": "DEU", "FR": "FRA", "ES": "ESP"}), "semester_start": pd.to_datetime(x.period_start), "price": x.price_eur_kwh})
    el = pd.concat([e1, e2], ignore_index=True); el["semester_start"] = pd.to_datetime(el.semester_start).astype("datetime64[ns]"); assert not el.duplicated(["iso3", "semester_start"]).any()
    cal = pd.read_csv(os.path.join(COMMON_OUT, "ecobonus_event_calendar.csv"), parse_dates=["t0_month"])
    mob["month"] = pd.to_datetime(mob.month).astype("datetime64[ns]"); dem["month"] = pd.to_datetime(dem.month).astype("datetime64[ns]")
    q["quarter"] = pd.to_datetime(q.quarter).astype("datetime64[ns]")
    return mob, dem, q, el, cal.t0_month.tolist()


def datasets():
    mob, dem, q, el, ev = load()
    out = {}
    d, g = build_bev(mob, q, el, ev); out["bev_share_panel"] = (d, g)
    for f in ["petrol", "diesel"]:
        d, g = build_demand(dem, f); out[f"demand_{f}"] = (d, g)
    return out
