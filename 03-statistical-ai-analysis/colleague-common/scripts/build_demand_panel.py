"""Build outputs/demand_it_monthly.parquet (key: month, fuel; 84 months x 2 fuels) + QA/audit rows."""
import json
import sys
from decimal import Decimal
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from connect import connect

CC = Path(__file__).resolve().parents[1]
OUT, Q = CC / "outputs", CC / "queries"
KEYS = ["month", "fuel"]
audit = []


def run(sql_file):
    cur = connect().cursor().execute((Q / sql_file).read_text(encoding="utf-8"))
    df = pd.DataFrame.from_records([tuple(r) for r in cur.fetchall()], columns=[c[0] for c in cur.description])
    for c in df.columns:  # pyodbc returns SQL decimal as Decimal objects
        if df[c].map(lambda v: isinstance(v, Decimal)).any():
            df[c] = df[c].astype(float)
    return df


def merge(left, right, name, **kw):
    out = left.merge(right, validate="one_to_one", **kw)
    audit.append({"panel": "demand_it_monthly", "join": name, "left_rows": len(left), "right_rows": len(right),
                  "out_rows": len(out), "validate": "one_to_one"})
    assert len(out) == len(left), f"{name}: row count changed"
    return out


# demand (tonnes) ---------------------------------------------------------
d = run("demand_it_consumption.sql")
d["month"] = pd.to_datetime(d["month"])
d["fuel"] = d["product"].map({"petrol_auto_total": "petrol", "diesel_motors": "diesel"})
d = d.rename(columns={"value_tonnes": "consumption_tonnes", "source_id": "demand_source_id",
                      "series_role": "demand_series_role"})[
    KEYS + ["consumption_tonnes", "demand_source_id", "demand_series_role"]]
assert len(d) == 168 and not d.duplicated(KEYS).any() and d["fuel"].notna().all()

# MASE prices -------------------------------------------------------------
p = run("mase_prices_monthly.sql")
p["month"] = pd.to_datetime(p["period_start"])
p = p.rename(columns={"fuel_type": "fuel", "source_id": "mase_source_id",
                      "source_snapshot_sha256": "mase_snapshot_sha256"}).drop(columns="period_start")
assert len(p) == 168 and not p.duplicated(KEYS).any()

# MIMIT prices (sensitivity) ----------------------------------------------
m = run("mimit_prices_monthly.sql")
m["month"] = pd.to_datetime(m["period_start"])
m = m.rename(columns={"fuel_family": "fuel", "mean_eur_l": "mimit_price_eur_l",
                      "n_eligible": "mimit_n_eligible"}).drop(columns="period_start")
assert len(m) == 168 and not m.duplicated(KEYS).any()

df = merge(d, p, "demand x mase", on=KEYS)
df = merge(df, m, "panel x mimit", on=KEYS)
df = df.rename(columns={"retail_price_eur_l": "mase_retail_price_eur_l", "net_price_eur_l": "mase_net_price_eur_l",
                        "vat_eur_l": "mase_vat_eur_l", "excise_eur_l": "mase_excise_eur_l"})
df["month"] = df["month"].dt.date.astype("datetime64[ns]")
df = df.sort_values(KEYS).reset_index(drop=True)

# QA ----------------------------------------------------------------------
num = ["consumption_tonnes", "mase_retail_price_eur_l", "mase_net_price_eur_l", "mase_vat_eur_l",
       "mase_excise_eur_l", "mimit_price_eur_l"]
qa = {
    "panel": "demand_it_monthly", "rows": len(df), "keys_unique": not df.duplicated(KEYS).any(),
    "months": int(df["month"].nunique()), "fuels": sorted(df["fuel"].unique().tolist()),
    "month_min": str(df["month"].min().date()), "month_max": str(df["month"].max().date()),
    "na_counts": {c: int(df[c].isna().sum()) for c in df.columns if df[c].isna().any()},
    "ranges": {c: [float(df[c].min()), float(df[c].max())] for c in num},
    # identity check: retail = net + vat + excise (tolerance 0.5 cent)
    "max_abs_price_identity_gap_eur_l": float((df["mase_retail_price_eur_l"] - df["mase_net_price_eur_l"]
                                               - df["mase_vat_eur_l"] - df["mase_excise_eur_l"]).abs().max()),
    "max_abs_mase_vs_mimit_gap_eur_l": float((df["mase_retail_price_eur_l"] - df["mimit_price_eur_l"]).abs().max()),
}
assert (df["consumption_tonnes"] > 0).all() and df["mase_retail_price_eur_l"].between(0.5, 3.5).all()

df.to_parquet(OUT / "demand_it_monthly.parquet", index=False)
(OUT / "qa_demand_it_monthly.json").write_text(json.dumps(qa, indent=2), encoding="utf-8")
ja = OUT / "join_audit.csv"
old = pd.read_csv(ja) if ja.exists() else pd.DataFrame()
old = old[old.get("panel", pd.Series(dtype=str)) != "demand_it_monthly"] if len(old) else old
pd.concat([old, pd.DataFrame(audit)]).to_csv(ja, index=False, encoding="utf-8")
print(json.dumps(qa, indent=2))
print(df.head(4).to_string())
