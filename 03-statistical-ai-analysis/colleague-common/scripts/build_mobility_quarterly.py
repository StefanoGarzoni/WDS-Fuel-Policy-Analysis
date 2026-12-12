"""Build outputs/mobility_country_quarterly.parquet (key: quarter, iso3; ITA/DEU/FRA/ESP x 28 quarters 2019Q1-2025Q4).
Flows summed over the 3 months (shares recomputed from sums); charging = quarter-end stock (EAFO AFIR, from 2020Q1);
electricity = semester-level variable kept at its original period (not interpolated); ITA fuel price = mean of 3 monthly MASE values.
"""
import json
import sys
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from connect import connect

CC = Path(__file__).resolve().parents[1]
OUT, Q = CC / "outputs", CC / "queries"
KEYS = ["quarter", "iso3"]
ISO = {"italy": "ITA", "germany": "DEU", "france": "FRA", "spain": "ESP", "IT": "ITA", "DE": "DEU", "FR": "FRA", "ES": "ESP"}
audit = []


def run(sql_file):
    cur = connect().cursor().execute((Q / sql_file).read_text(encoding="utf-8"))
    df = pd.DataFrame.from_records([tuple(r) for r in cur.fetchall()], columns=[c[0] for c in cur.description])
    for c in df.columns:
        if df[c].map(lambda v: isinstance(v, Decimal)).any():
            df[c] = df[c].astype(float)
    return df


def merge(left, right, name, validate="one_to_one", **kw):
    out = left.merge(right, how="left", validate=validate, **kw)
    audit.append({"panel": "mobility_country_quarterly", "join": name, "left_rows": len(left), "right_rows": len(right),
                  "out_rows": len(out), "validate": validate})
    assert len(out) == len(left), name
    return out


# flows: monthly -> quarterly sums ------------------------------------------
mm = pd.read_parquet(OUT / "mobility_country_monthly.parquet")
mm["quarter"] = mm["month"].dt.to_period("Q").dt.start_time
cnt = ["bev_registrations", "phev_registrations", "ev_registrations", "all_registrations"]
g = mm.groupby(KEYS)
qp = g[cnt].sum().reset_index()
months = g["month"].nunique().reset_index(name="n_months")
assert (months["n_months"] == 3).all()  # complete quarters only
for k in ["bev", "phev", "ev"]:
    qp[f"{k}_share_pct"] = 100 * qp[f"{k}_registrations"] / qp["all_registrations"]
qp["ember_snapshot_sha256"] = g["ember_snapshot_sha256"].first().values
assert len(qp) == 4 * 28 and not qp.duplicated(KEYS).any()

# ITA fuel price: quarterly mean of monthly MASE (national, self-service)
pr = (mm[mm["iso3"] == "ITA"].groupby(KEYS)[["mase_retail_petrol_eur_l", "mase_retail_diesel_eur_l"]].mean().reset_index()
      .rename(columns=lambda c: c.replace("mase_retail_", "mase_retail_q_")))
qp = merge(qp, pr, "flows x ITA fuel prices", on=KEYS)

# charging stock at quarter end -----------------------------------------------
e = run("eafo_quarterly_points.sql")
e["iso3"] = e["geography"].map(ISO)
e["quarter"] = pd.to_datetime(dict(year=e["observation_year"], month=3 * e["observation_quarter"] - 2, day=1))
assert not e.duplicated(KEYS).any() and (e["quality_flag"].fillna("") == "").all()
e = e.rename(columns={"ac_points": "charging_ac_points", "dc_points": "charging_dc_points", "total_points": "charging_total_points",
                      "document_id": "eafo_document_id", "source_snapshot_sha256": "eafo_snapshot_sha256"})
e["charging_dc_share_pct"] = 100 * e["charging_dc_points"] / e["charging_total_points"]
qp = merge(qp, e[KEYS + ["charging_ac_points", "charging_dc_points", "charging_total_points", "charging_dc_share_pct",
                         "eafo_document_id", "eafo_snapshot_sha256"]], "flows x EAFO stock", on=KEYS)

# household electricity (semester level) --------------------------------------
h = run("household_electricity_semester.sql")
h["iso3"] = h["geo"].map(ISO)
h["semester_start"] = pd.to_datetime(h["period_start"])
assert not h.duplicated(["iso3", "semester_start"]).any()
h = h.rename(columns={"price_eur_kwh": "elec_household_price_eur_kwh", "source_snapshot_sha256": "elec_snapshot_sha256"})
qp["semester_start"] = qp["quarter"].apply(lambda d: pd.Timestamp(d.year, 1 if d.month <= 6 else 7, 1))
qp = merge(qp, h[["iso3", "semester_start", "elec_household_price_eur_kwh", "elec_snapshot_sha256"]], "flows x electricity (semester)",
           validate="many_to_one", on=["iso3", "semester_start"])
qp = qp.sort_values(KEYS).reset_index(drop=True)

# QA ---------------------------------------------------------------------------
s = qp.sort_values(KEYS).copy()
s["dstock"] = s.groupby("iso3")["charging_total_points"].diff()
drops = s[s["dstock"] < 0][["iso3", "quarter", "dstock"]]
qa = {
    "panel": "mobility_country_quarterly", "rows": len(qp), "keys_unique": not qp.duplicated(KEYS).any(),
    "quarters": int(qp["quarter"].nunique()), "quarter_min": str(qp["quarter"].min().date()), "quarter_max": str(qp["quarter"].max().date()),
    "charging_na_by_country": {k: int(v) for k, v in qp[qp["charging_total_points"].isna()].groupby("iso3").size().items()},
    "charging_first_valid_quarter": {k: str(v.date()) for k, v in qp.dropna(subset=["charging_total_points"]).groupby("iso3")["quarter"].min().items()},
    "charging_quarter_on_quarter_drops": [{"iso3": r.iso3, "quarter": str(r.quarter.date()), "delta": float(r.dstock)} for r in drops.itertuples()],
    "elec_na": int(qp["elec_household_price_eur_kwh"].isna().sum()),
    "elec_band": "KWH2500-4999, I_TAX (all taxes), semester level, same value for both quarters of the semester",
    "ranges": {c: [round(float(qp[c].min()), 3), round(float(qp[c].max()), 3)] for c in
               ["bev_share_pct", "ev_share_pct", "charging_dc_share_pct", "elec_household_price_eur_kwh"]},
    "note": "2026 EAFO quarters excluded (flagged partial/unverified); France EAFO NaN until 2021Q2 in source",
}
qp.to_parquet(OUT / "mobility_country_quarterly.parquet", index=False)
(OUT / "qa_mobility_country_quarterly.json").write_text(json.dumps(qa, indent=2), encoding="utf-8")
ja = OUT / "join_audit.csv"
old = pd.read_csv(ja)
pd.concat([old[old["panel"] != "mobility_country_quarterly"], pd.DataFrame(audit)]).to_csv(ja, index=False, encoding="utf-8")
print(json.dumps(qa, indent=2))
