# Python access — analytical profile

Install Python 3.11, ODBC Driver 18 and pinned pyodbc via requirements-delivery.txt manually. Create the read-only login using [SQL GUI guide](SQL_GUI_GUIDE.md). Use environment variables for server endpoint/database/user, prompt for password (never hardcode secrets):

```python
import os
import getpass
import pyodbc
server = os.environ["WDS_SQL_SERVER"]
database = os.environ["WDS_SQL_DATABASE"]
user = os.environ.get("WDS_SQL_USER", "wds_research_reader")
password = getpass.getpass("SQL password: ")
def quoted(s):
    return "{" + s.replace("}", "}}") + "}"
cs = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    f"SERVER={quoted(server)};DATABASE={quoted(database)};"
    f"UID={quoted(user)};PWD={quoted(password)};"
    "Encrypt=yes;TrustServerCertificate=yes;"
)
with pyodbc.connect(cs, autocommit=True) as conn:
    cur = conn.cursor()
    for row in cur.execute("""
        SELECT TOP (10) period_start, province_source, fuel_family,
               eligible_count, eligible_sum_milli
        FROM wds.fuel_prices_province_monthly
        ORDER BY period_start
    """):
        print(tuple(row))
```

For Pandas/Jupyter install separately in a research virtual environment; use parameterized SQL and bounded result sets. Prefer database-side filtering/aggregation; don't load 43 million rows into RAM. Exact moments and source vintage/units must be respected. ODBC read-only runtime test PASS, including actual UPDATE denial, on the accepted restored database. The exact sample above and GUI interaction were not separately exercised. Temporary test login removed; configure a dedicated permanent reader. No full rebuild or Full profile claimed.
