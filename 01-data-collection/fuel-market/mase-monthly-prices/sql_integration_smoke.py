"""Run destructive-free SQL integration checks on an isolated TEST database only.

Use after supplying WDS_DB_* settings and WDS_DB_INTEGRATION_TEST=1.
A second import must skip all rows; exact SQL values and provenance are verified.
"""
from __future__ import annotations

import os
from datetime import date
from decimal import Decimal

from load_canonical_sqlserver import connect_sqlserver, run_database, validated_rows, verify


def main() -> None:
    if os.getenv("WDS_DB_INTEGRATION_TEST") != "1":
        raise SystemExit("Set WDS_DB_INTEGRATION_TEST=1; use an isolated SQL test database")
    name = os.getenv("WDS_DB_NAME", "")
    if "test" not in name.lower():
        raise SystemExit("Refusing integration smoke test outside a database with 'test' in its name")
    records, _ = validated_rows()
    first = run_database("apply", records)
    if first["db_rows"] != 740 or first["study_rows"] != 168:
        raise AssertionError(f"First import failed: {first}")
    second = run_database("apply", records)
    if second["inserted"] != 0 or second["skipped"] != 740:
        raise AssertionError(f"Idempotency failed: {second}")
    checked = run_database("check", records)
    if checked["view_rows"] != 740:
        raise AssertionError(f"SQL view lost rows: {checked}")

    # Deliberately introduce an otherwise valid financial discrepancy in a
    # rollback-only transaction to ensure SQL versus CSV comparison catches it.
    conn = connect_sqlserver()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE wds.fuel_prices
            SET retail_price_eur_l = retail_price_eur_l + 0.01,
                net_price_eur_l = net_price_eur_l + 0.01
            WHERE source_id='MASE_MONTHLY_FUEL_PRICES'
              AND period_start=? AND fuel_type='petrol'
        """, date(2019, 1, 1))
        if cursor.rowcount != 1:
            raise AssertionError("Could not select exactly one test record")
        try:
            verify(cursor, records)
        except ValueError as exc:
            if "monetary value mismatch" not in str(exc):
                raise
        else:
            raise AssertionError("Audit failed to detect modified database row")
        # Test that another source can coexist on the same time/fuel key
        # without overwriting the MASE observation. Transaction is rolled back.
        synthetic_source = "CI_SECOND_FUEL_SOURCE"
        synthetic_sha = "f" * 64
        original = records[0]
        cursor.execute("""
            INSERT INTO wds.data_sources(source_id, category, dataset_slug, official_url)
            VALUES (?, 'fuel-market', 'ci-synthetic', NULL)
        """, synthetic_source)
        cursor.execute("""
            INSERT INTO wds.source_snapshots
            (source_id, snapshot_sha256, raw_file_path, retrieved_at, published_at)
            VALUES (?, ?, 'ci/test-only', NULL, NULL)
        """, synthetic_source, synthetic_sha)
        cursor.execute("""
            INSERT INTO wds.fuel_prices
            (source_id, source_snapshot_sha256, country_code, period_start,
             frequency, fuel_type, fuel_grade, service_mode, source_product_code,
             retail_price_eur_l, net_price_eur_l, vat_eur_l, excise_eur_l)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, synthetic_source, synthetic_sha, *original[2:])
        cursor.execute("""SELECT COUNT(*) FROM wds.v_fuel_prices_monthly
                          WHERE period_start=? AND fuel_type=?""",
                       original[3], original[5])
        if cursor.fetchone()[0] != 2:
            raise AssertionError("Different sources on the same month/fuel were not kept separate")
        cursor.execute("""SELECT COUNT(*) FROM wds.v_fuel_prices_monthly
                          WHERE source_id='MASE_MONTHLY_FUEL_PRICES'""")
        if cursor.fetchone()[0] != 740:
            raise AssertionError("Shared-table test changed the MASE source boundary")
    finally:
        conn.rollback()
        conn.close()
    after = run_database("check", records)
    assert after["db_rows"] == 740
    print("SQL integration PASS: 740 rows, 168 study, re-import 0 inserts, audited view, conflict rollback")


if __name__ == "__main__":
    main()
