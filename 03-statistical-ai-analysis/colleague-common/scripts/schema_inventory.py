"""Catalog inventory of the research-relevant wds objects (read-only).
Output: outputs/schema_inventory.csv (one row per column) and outputs/object_inventory.csv (one row per object).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from connect import connect

OUT = Path(__file__).resolve().parents[1] / "outputs"
OUT.mkdir(exist_ok=True)

PATTERNS = ["demand", "ev_", "charging", "incentive", "cat4", "hicp", "fuel_prices", "policy_events",
            "vehicle_fleet", "brent", "exchange", "household_electricity", "ember", "unrae", "eafo", "motus"]
like = " OR ".join(f"c.TABLE_NAME LIKE '%{p}%'" for p in PATTERNS)

cols = pd.read_sql(
    f"""SELECT c.TABLE_NAME AS object_name, t.TABLE_TYPE AS object_type, c.ORDINAL_POSITION AS pos,
               c.COLUMN_NAME AS column_name, c.DATA_TYPE AS data_type
        FROM INFORMATION_SCHEMA.COLUMNS c
        JOIN INFORMATION_SCHEMA.TABLES t ON t.TABLE_SCHEMA=c.TABLE_SCHEMA AND t.TABLE_NAME=c.TABLE_NAME
        WHERE c.TABLE_SCHEMA='wds' AND ({like})
        ORDER BY c.TABLE_NAME, c.ORDINAL_POSITION""",
    connect(),
)
cols.to_csv(OUT / "schema_inventory.csv", index=False, encoding="utf-8")
objs = cols.groupby(["object_name", "object_type"]).agg(n_columns=("column_name", "size")).reset_index()
objs.to_csv(OUT / "object_inventory.csv", index=False, encoding="utf-8")
print(objs.to_string(index=False))
