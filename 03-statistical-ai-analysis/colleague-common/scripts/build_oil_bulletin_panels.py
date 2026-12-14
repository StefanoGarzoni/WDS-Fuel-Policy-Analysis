"""Add EU Oil Bulletin price columns (ob_*) to the monthly (main + 2026) and quarterly (main + 2026) mobility panels. Existing columns are unchanged.
Rules: weekly Oil Bulletin observation dated Monday; monthly value = simple mean of the weekly observations whose Monday falls in the month (n_weeks reported;
flag if < 4 weeks); quarterly value = simple mean of the weekly observations whose Monday falls in the quarter (equivalent to the n_weeks-weighted mean of
monthly values); euro95 is labelled petrol. EUR/l verified (values 0.98-2.46, with_tax - without_tax - tax_component = 0). Idempotent: ob_* columns are dropped and rebuilt."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from wds_utils import *
ob = pd.read_parquet(os.path.join(COMMON_OUT, "extracts", "oil_bulletin_weekly.parquet"))
SHA = ob.source_snapshot_sha256.unique(); assert len(SHA) == 1
ob["iso3"] = ob.geography_code.map({"IT": "ITA", "DE": "DEU", "FR": "FRA", "ES": "ESP"}); ob["fuel"] = ob["product_code"].map({"euro95": "petrol", "diesel": "diesel"})
ob["month"] = ob.period_start.dt.to_period("M").dt.start_time; ob["quarter"] = ob.period_start.dt.to_period("Q").dt.start_time
def agg(key):
    g = ob.groupby(["iso3", key, "fuel"]).agg(with_tax=("with_tax_eur_l", "mean"), without_tax=("without_tax_eur_l", "mean"), n_weeks=("period_start", "nunique")).reset_index()
    w = g.pivot(index=["iso3", key], columns="fuel", values=["with_tax", "without_tax"]); w.columns = [f"ob_{f}_{t}_eur_l" for t, f in w.columns]
    n = g.groupby(["iso3", key]).n_weeks.min().rename("ob_n_weeks"); out = w.join(n).reset_index()
    out["ob_flag_lt4_weeks" if key == "month" else "ob_flag_lt12_weeks"] = out.ob_n_weeks < (4 if key == "month" else 12)
    out["ob_snapshot_sha256"] = SHA[0]; return out
M, Q = agg("month"), agg("quarter")
Q = Q.rename(columns={c: c.replace("ob_", "ob_q_") if c.startswith("ob_") and c != "ob_snapshot_sha256" else c for c in Q.columns})
ja_rows = []
qa = {"snapshot_sha256": SHA[0], "weeks_total": int(ob.period_start.nunique()), "month_n_weeks_min_max": [int(M.ob_n_weeks.min()), int(M.ob_n_weeks.max())], "months_flag_lt4": int(M.ob_flag_lt4_weeks.sum()), "files": {}}
for name, key, add in [("mobility_country_monthly", "month", M), ("mobility_country_monthly_2026", "month", M), ("mobility_country_quarterly", "quarter", Q), ("mobility_country_quarterly_2026", "quarter", Q)]:
    p = os.path.join(COMMON_OUT, name + ".parquet"); d = pd.read_parquet(p)
    d = d.drop(columns=[c for c in d.columns if c.startswith("ob_")]); n0 = len(d); cols0 = list(d.columns)
    d[key] = pd.to_datetime(d[key]).astype("datetime64[ns]"); add = add.copy(); add[key] = add[key].astype("datetime64[ns]")
    d = d.merge(add, on=["iso3", key], how="left", validate="one_to_one"); assert len(d) == n0 and list(d.columns[:len(cols0)]) == cols0
    obc = [c for c in d.columns if c.startswith("ob_") and c != "ob_snapshot_sha256" and "flag" not in c]; assert d[obc].notna().all().all(), name
    ja_rows.append(dict(panel=name, join="panel x oil_bulletin (" + key + ")", left_rows=n0, right_rows=len(add), out_rows=len(d), validate="one_to_one"))
    d.to_parquet(p, index=False); qa["files"][name] = {"rows": n0, "ob_columns": [c for c in d.columns if c.startswith("ob_")], "ob_nulls": int(d[obc].isna().sum().sum())}
# cross-check Oil Bulletin Italy vs MASE self-service (different concepts: OB = weekly surveyed national average incl. all taxes; MASE = monthly national self-service)
m = panel("mobility_country_monthly"); it = m[m.iso3 == "ITA"]
chk = {}
for f in ["petrol", "diesel"]:
    gap = (it[f"ob_{f}_with_tax_eur_l"] - it[f"mase_retail_{f}_eur_l"])
    chk[f] = dict(mean_gap_eur_l=float(gap.mean()), sd=float(gap.std()), min=float(gap.min()), max=float(gap.max()), corr_levels=float(it[f"ob_{f}_with_tax_eur_l"].corr(it[f"mase_retail_{f}_eur_l"])),
                  corr_monthly_changes=float(it[f"ob_{f}_with_tax_eur_l"].diff().corr(it[f"mase_retail_{f}_eur_l"].diff())))
qa["ob_it_vs_mase_self_service_with_tax"] = chk
ja = os.path.join(COMMON_OUT, "join_audit.csv"); J = pd.read_csv(ja); J = J[~J["join"].str.contains("oil_bulletin")]; pd.concat([J, pd.DataFrame(ja_rows)]).to_csv(ja, index=False)
write_json(qa, os.path.join(COMMON_OUT, "qa_oil_bulletin.json")); print(json.dumps(qa, indent=1, default=str))
