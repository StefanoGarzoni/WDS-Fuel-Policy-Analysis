"""Read-only extraction of regional income and public recharging points (queries/*.sql) to inputs/*.csv."""
import os, sys, warnings
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "colleague-common", "scripts"))
warnings.filterwarnings("ignore", message="pandas only supports")
import pandas as pd
from connect import connect
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); os.makedirs(os.path.join(TASK, "inputs"), exist_ok=True)
c = connect()
for name, keys in [("regional_income_nuts2", ["geo", "year", "measure"]), ("regional_charging_nuts2", ["geo", "year"])]:
    t = pd.read_sql(open(os.path.join(TASK, "queries", name + ".sql"), encoding="utf-8").read(), c).sort_values(keys)
    assert len(t) and not t.duplicated(keys).any(), name
    t.to_csv(os.path.join(TASK, "inputs", name + ".csv"), index=False, lineterminator="\n")
    print(name, len(t), t.year.min(), t.year.max(), t.geo.nunique())
