"""One-off read-only extraction of small policy / UNRAE / MIMIT-charging objects into Parquet (outputs/extracts)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd
from connect import connect

OUT = os.path.join(os.path.dirname(__file__), "..", "outputs", "extracts")
Q = {
 "unrae_monthly_ev_counts": "SELECT * FROM wds.v_unrae_monthly_ev_counts",
 "policy_events": "SELECT * FROM wds.policy_events",
 "incentive_terms": "SELECT * FROM wds.v_incentive_terms",
 "incentive_funding": "SELECT * FROM wds.incentive_funding",
 "incentive_application_windows": "SELECT * FROM wds.incentive_application_windows",
 "incentive_utilization_reported": "SELECT * FROM wds.incentive_utilization_reported",
 "mimit_charging_exact_prices": "SELECT * FROM wds.v_mimit_charging_exact_prices",
 "mimit_charging_estimates": "SELECT * FROM wds.v_mimit_charging_estimates",
}
with connect() as c:
    for k, q in Q.items():
        df = pd.read_sql(q, c)
        for col in df.columns:
            if df[col].dtype == object:
                try: df[col] = pd.to_numeric(df[col])
                except Exception: df[col] = df[col].astype("string")
        df.to_parquet(os.path.join(OUT, k + ".parquet"), index=False)
        print(k, df.shape)
