"""S07/S08 integration tests in disposable SQL Server DB only."""
import os
from datetime import date
from decimal import Decimal

from load_weekly_sqlserver import (
    SOURCE_ID, connect_sqlserver, run_database, validated_rows, verify,
)

MONTHLY_SOURCE_ID = "MASE_MONTHLY_FUEL_PRICES"


def main():
    if os.getenv("WDS_DB_INTEGRATION_TEST") != "1" or "test" not in os.getenv("WDS_DB_NAME", "").lower():
        raise SystemExit("Run only on a dedicated SQL test database with WDS_DB_INTEGRATION_TEST=1")
    wanted, report = validated_rows()
    first = run_database("apply", wanted)
    if first["db_rows"] != 2206 or first["study_rows"] != 726:
        raise AssertionError(f"Initial SQL import failed: {first}")
    second = run_database("apply", wanted)
    if second["inserted"] != 0 or second["skipped"] != 2206:
        raise AssertionError(f"Second import inserted duplicate rows: {second}")
    verified = run_database("check", wanted)
    if verified["view_rows"] != 2206:
        raise AssertionError("Weekly view failed validation")

    conn = connect_sqlserver()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT COUNT(*) FROM wds.v_fuel_prices_monthly
            WHERE source_id=?
        """, MONTHLY_SOURCE_ID)
        if cur.fetchone()[0] != 740:
            raise AssertionError("Weekly schema migration changed 740 MASE monthly observations")
        cur.execute("SELECT COUNT(*) FROM wds.fuel_prices WHERE source_id IN (?,?)",
                    MONTHLY_SOURCE_ID, SOURCE_ID)
        if cur.fetchone()[0] != 2946:
            raise AssertionError("Shared canonical fuel price table lost or merged source rows")
        cur.execute("""
            SELECT COUNT(*) FROM wds.fuel_prices
            WHERE source_id=? AND period_start IN ('2019-12-16', '2019-12-23')
        """, SOURCE_ID)
        if cur.fetchone()[0] != 0:
            raise AssertionError("Missing weekly observations were fabricated")

        # Check that a valid-looking altered price is rejected by the audit,
        # then rollback completely without changing any committed data.
        cur.execute("""
            UPDATE wds.fuel_prices
            SET retail_price_eur_l=retail_price_eur_l+0.01
            WHERE source_id=? AND period_start='2019-01-07' AND fuel_type='petrol'
        """, SOURCE_ID)
        if cur.rowcount != 1:
            raise AssertionError("Expected one targeted weekly price record")
        try:
            verify(cur, wanted)
        except ValueError as exc:
            if "mismatch" not in str(exc):
                raise
        else:
            raise AssertionError("SQL audit failed to detect changed price")
    finally:
        conn.rollback()
        conn.close()
    if run_database("check", wanted)["db_rows"] != 2206:
        raise AssertionError("Transaction rollback did not preserve all weekly observations")
    print("SQL PASS: monthly 740 + weekly 2206 = 2946 in one source-aware table; "
          "weekly reimport 0 inserts; missing weeks absent; drift detected and rolled back")


if __name__ == "__main__":
    main()
