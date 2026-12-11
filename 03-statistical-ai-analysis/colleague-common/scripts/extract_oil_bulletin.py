"""Read-only extraction of the EU Oil Bulletin weekly prices into outputs/extracts/oil_bulletin_weekly.parquet (+ QA print)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd
from decimal import Decimal
from connect import connect
here = os.path.dirname(__file__)
sql = open(os.path.join(here, "..", "queries", "oil_bulletin_weekly.sql"), encoding="utf-8").read()
with connect() as c:
    cur = c.cursor().execute(sql); df = pd.DataFrame.from_records([tuple(r) for r in cur.fetchall()], columns=[x[0] for x in cur.description])
for col in df.columns:
    if df[col].map(lambda v: isinstance(v, Decimal)).any(): df[col] = df[col].astype(float)
df["period_start"] = pd.to_datetime(df.period_start)
assert not df.duplicated(["period_start", "geography_code", "product_code"]).any()
df.to_parquet(os.path.join(here, "..", "outputs", "extracts", "oil_bulletin_weekly.parquet"), index=False)
print(df.shape, df.period_start.min(), df.period_start.max(), df.source_snapshot_sha256.unique())
print(df.groupby(["geography_code", "product_code"]).agg(n=("period_start", "size"), wt_min=("with_tax_eur_l", "min"), wt_max=("with_tax_eur_l", "max"), nt_min=("without_tax_eur_l", "min"), nt_max=("without_tax_eur_l", "max"), nulls=("with_tax_eur_l", lambda s: s.isna().sum())))
print(df.period_start.dt.dayofweek.value_counts().to_dict(), (df.with_tax_eur_l - df.without_tax_eur_l - df.tax_component_eur_l).abs().max())
