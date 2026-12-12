"""A05.4 2026 sensitivity: the main quarterly model extended with provisional EAFO quarters (2026Q1-Q2; Q3 as a further check)."""
import os, sys, time, warnings
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); MAIN = os.path.abspath(os.path.join(TASK, "..", ".."))
sys.path.insert(0, os.path.join(MAIN, "..", "..", "colleague-common", "scripts"))
warnings.filterwarnings("ignore", message="pandas only supports")
from wds_utils import *
from connect import connect
import statsmodels.formula.api as smf
t0 = time.time()
e = pd.read_sql(open(os.path.join(TASK, "queries", "eafo_2026.sql"), encoding="utf-8").read(), connect())
e["iso3"] = e.geography.map({"italy": "ITA", "germany": "DEU", "france": "FRA", "spain": "ESP"})
e["quarter"] = pd.to_datetime(dict(year=e.y, month=3 * e.q - 2, day=1))
e = e.sort_values(["iso3", "quarter"]).reset_index(drop=True)
a = panel("mobility_country_quarterly"); b = panel("mobility_country_quarterly_2026")
cols = ["iso3", "quarter", "bev_share_pct", "charging_total_points"]
link = e[e.y == 2025].merge(a[cols], on=["iso3", "quarter"])
assert len(link) == 4 and (link.total_points == link.charging_total_points).all(), "2025Q4 does not match the main panel: vintage changed"
new = b[b.quarter >= "2026-01-01"][cols[:3]].merge(e[["iso3", "quarter", "total_points"]].rename(columns={"total_points": "charging_total_points"}), on=["iso3", "quarter"])
full = pd.concat([a[a.quarter >= "2020-01-01"][cols], new]).sort_values(["iso3", "quarter"]).reset_index(drop=True)
assert not full.duplicated(["iso3", "quarter"]).any()
g = full.groupby("iso3")
full["dlog_points"] = np.log(full.charging_total_points).groupby(full.iso3).diff(); full["d_bev_share_pp"] = g.bev_share_pct.diff()
full["qoy"] = full.quarter.dt.quarter
rows = []
for tag, end in [("to_2025Q4", "2025-10-01"), ("to_2026Q2_provisional", "2026-04-01"), ("to_2026Q3_check", "2026-07-01")]:
    z = full[full.quarter <= end].dropna(subset=["d_bev_share_pp", "dlog_points"])
    for mid, d, f in [("panel_countryFE_qoy", z, "d_bev_share_pp ~ dlog_points + C(iso3) + C(qoy)"), ("italy_qoy", z[z.iso3 == "ITA"], "d_bev_share_pp ~ dlog_points + C(qoy)")]:
        kw = dict(cov_type="cluster", cov_kwds={"groups": d.quarter.factorize()[0]}) if mid.startswith("panel") else dict(cov_type="HAC", cov_kwds={"maxlags": 2})
        m = smf.ols(f, d).fit(**kw); lo, hi = m.conf_int().loc["dlog_points"]
        rows.append(est_row("A05.4", f"{mid}_{tag}", "d_bev_share_pp", "dlog_points", m.params["dlog_points"], m.bse["dlog_points"], lo, hi, m.pvalues["dlog_points"],
                            int(m.nobs), "pp per log point", tag, "as main P1 / I1", "provisional" if "2026" in tag else "ok"))
est = pd.DataFrame(rows, columns=EST_COLS)
write_csv(e, TASK, "eafo_2026_points.csv"); write_csv(est, TASK, "coefficients_2026.csv")
run_manifest(TASK, "A05.4x26", [os.path.join(COMMON_OUT, "mobility_country_quarterly.parquet"), os.path.join(COMMON_OUT, "mobility_country_quarterly_2026.parquet")],
             "2020Q1..2026Q3", "same as main; 2026 charging from queries/eafo_2026.sql", len(full), len(est), t0)
print(est[["model_id", "estimate", "ci_low", "ci_high", "p_value", "n_obs"]].to_string()); print(e.pivot(index="quarter", columns="iso3", values="total_points").to_string())
