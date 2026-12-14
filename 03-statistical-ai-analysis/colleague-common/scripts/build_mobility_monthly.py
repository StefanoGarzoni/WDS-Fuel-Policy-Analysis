"""Build outputs/mobility_country_monthly.parquet (key: month, iso3; ITA/DEU/FRA/ESP x 84 months).
Main Ember vintage: newest snapshot covering the whole window (901e40e703..., source_date up to 2026-11);
the older vintage 3b118fc2f7... is identical on this window (checked) and kept only as sensitivity.
Prices in this script: Italy MASE only (national source). Harmonised EU Oil Bulletin prices for ITA/DEU/FRA/ESP are added afterwards by build_oil_bulletin_panels.py (columns ob_*); the MASE columns stay NaN for DEU/FRA/ESP (= not available from MASE).
"""
import json
import sys
from decimal import Decimal
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from connect import connect

CC = Path(__file__).resolve().parents[1]
OUT, Q = CC / "outputs", CC / "queries"
MAIN, ALT = "901e40e703", "3b118fc2f7"
KEYS = ["month", "iso3"]
LABEL = {"Battery electric": "bev", "Plug-in hybrid": "phev", "All drivetrains": "all",
         "Electric vehicle (BEV+PHEV)": "ev_published"}


def run(sql_file, *params):
    cur = connect().cursor().execute((Q / sql_file).read_text(encoding="utf-8"), *params)
    df = pd.DataFrame.from_records([tuple(r) for r in cur.fetchall()], columns=[c[0] for c in cur.description])
    for c in df.columns:
        if df[c].map(lambda v: isinstance(v, Decimal)).any():
            df[c] = df[c].astype(float)
    return df


def wide(vintage):
    d = run("ember_registrations_monthly.sql", vintage + "%")
    assert not d.duplicated(["iso3", "period_start", "drivetrain"]).any()
    sha = d["source_snapshot_sha256"].unique()
    assert len(sha) == 1
    w = d.pivot(index=["iso3", "period_start"], columns="drivetrain", values="registrations").rename(columns=LABEL)
    return w.reset_index().rename(columns={"period_start": "month"}), sha[0]


m, sha_main = wide(MAIN)
alt, _ = wide(ALT)
assert len(m) == 4 * 84 and not m.duplicated(KEYS).any()
cmp_cols = ["bev", "phev", "all", "ev_published"]
same_alt = bool(m.sort_values(KEYS)[cmp_cols].reset_index(drop=True).equals(alt.sort_values(KEYS)[cmp_cols].reset_index(drop=True)))

m["month"] = pd.to_datetime(m["month"])
m = m.rename(columns={"bev": "bev_registrations", "phev": "phev_registrations", "all": "all_registrations"})
m["ev_registrations"] = m["bev_registrations"] + m["phev_registrations"]
gap = (m["ev_registrations"] - m["ev_published"]).abs().max()
assert gap == 0 and (m["all_registrations"] > 0).all() and (m["ev_registrations"] <= m["all_registrations"]).all()
for k in ["bev", "phev", "ev"]:
    m[f"{k}_share_pct"] = 100 * m[f"{k}_registrations"] / m["all_registrations"]
m = m.drop(columns="ev_published")
m["ember_snapshot_sha256"] = sha_main

# cross-check against the published combined share (view)
v = run("ember_ev_share_view.sql", MAIN + "%")
v["month"] = pd.to_datetime(v["period_start"])
chk = m.merge(v, on=KEYS, validate="one_to_one")
assert len(chk) == len(m)
view_gap = float((chk["ev_share_pct_x"] - chk["ev_share_pct_y"]).abs().max()) if "ev_share_pct_x" in chk else float((chk["ev_share_pct"] - chk["ev_share_pct"]).abs().max())

# Italy MASE prices (monthly, self-service), from the demand panel
dp = pd.read_parquet(OUT / "demand_it_monthly.parquet")
pr = dp.pivot(index="month", columns="fuel", values="mase_retail_price_eur_l").add_prefix("mase_retail_").add_suffix("_eur_l")
pr = pr.reset_index().assign(iso3="ITA")
n0 = len(m)
m = m.merge(pr, on=KEYS, how="left", validate="one_to_one")
assert len(m) == n0
m = m.sort_values(KEYS).reset_index(drop=True)

qa = {
    "panel": "mobility_country_monthly", "rows": len(m), "keys_unique": not m.duplicated(KEYS).any(),
    "countries": sorted(m["iso3"].unique().tolist()), "month_min": str(m["month"].min().date()),
    "month_max": str(m["month"].max().date()), "main_vintage_sha256": sha_main,
    "alt_vintage_prefix": ALT, "alt_vintage_identical_on_window": same_alt,
    "bev_plus_phev_vs_published_ev_max_abs_gap": float(gap),
    "ev_share_vs_view_max_abs_gap_pp": view_gap,
    "na_counts": {c: int(m[c].isna().sum()) for c in m.columns if m[c].isna().any()},
    "ranges_pct": {c: [round(float(m[c].min()), 3), round(float(m[c].max()), 3)] for c in ["bev_share_pct", "phev_share_pct", "ev_share_pct"]},
    "note": "mase_retail_* columns exist for ITA only (national MASE source); harmonised EU Oil Bulletin prices for all four countries are added by build_oil_bulletin_panels.py (ob_* columns)",
}
m.to_parquet(OUT / "mobility_country_monthly.parquet", index=False)
(OUT / "qa_mobility_country_monthly.json").write_text(json.dumps(qa, indent=2), encoding="utf-8")
ja = OUT / "join_audit.csv"
old = pd.read_csv(ja)
old = old[old["panel"] != "mobility_country_monthly"]
rows = [{"panel": "mobility_country_monthly", "join": "ember x ember_view (check)", "left_rows": n0, "right_rows": len(v), "out_rows": len(chk), "validate": "one_to_one"},
        {"panel": "mobility_country_monthly", "join": "ember x mase prices (ITA)", "left_rows": n0, "right_rows": len(pr), "out_rows": len(m), "validate": "one_to_one"}]
pd.concat([old, pd.DataFrame(rows)]).to_csv(ja, index=False, encoding="utf-8")
print(json.dumps(qa, indent=2))
print(m[m.month.isin([pd.Timestamp("2025-12-01")])].round(2).to_string(index=False))
