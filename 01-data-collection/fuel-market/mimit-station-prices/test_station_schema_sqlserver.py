#!/usr/bin/env python3
"""Test canonical station-price DDL on a disposable SQL Server (S04 design only).

Uses deliberately synthetic prices. Does NOT import historical MIMIT archives.
"""
from __future__ import annotations

import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
SCHEMA = REPO_ROOT / "01-data-collection" / "database" / "schema"
MONTHLY = HERE.parent / "mase-monthly-prices"
sys.path.insert(0, str(MONTHLY))
from load_canonical_sqlserver import connect_sqlserver

SOURCE = "FUEL_MARKET__MIMIT_STATION_PRICES"
SHA = "a" * 64


def main():
    if os.getenv("WDS_DB_INTEGRATION_TEST") != "1" or "test" not in os.getenv("WDS_DB_NAME", "").lower():
        raise SystemExit("Only dedicated WDS SQL test databases are allowed")
    conn = connect_sqlserver()
    try:
        cur = conn.cursor()
        for name in ("001_provenance.sql", "007_station_fuel_prices.sql",
                     "007_station_fuel_prices.sql"):
            cur.execute((SCHEMA / name).read_text(encoding="utf-8"))
        cur.execute("""
            SELECT name FROM sys.columns WHERE object_id=OBJECT_ID('wds.station_fuel_prices')
        """)
        cols = {r[0] for r in cur.fetchall()}
        expected = {"source_id", "source_snapshot_sha256", "archive_member", "snapshot_date",
                    "station_id", "source_fuel_label", "fuel_type", "price_eur_per_unit",
                    "price_unit", "is_self", "last_communicated_at", "price_anomaly"}
        if cols != expected:
            raise AssertionError(f"Station SQL column contract mismatch: {cols ^ expected}")

        cur.execute("""
            INSERT INTO wds.data_sources
            (source_id, category, dataset_slug, official_url)
            VALUES (?, 'fuel-market', 'mimit-station-prices', 'https://www.mimit.gov.it/')
        """, SOURCE)
        cur.execute("""
            INSERT INTO wds.source_snapshots
            (source_id, snapshot_sha256, raw_file_path)
            VALUES (?, ?, 'ci/synthetic-archive.tar.gz')
        """, SOURCE, SHA)

        rows = [
            (SOURCE,SHA,"prezzo_alle_8-20190101.csv","2019-01-01",1001,
             "Benzina","petrol","1.519","L",1,"2018-12-31 22:30:00",0),
            (SOURCE,SHA,"prezzo_alle_8-20190101.csv","2019-01-01",1001,
             "Gasolio","diesel","1.432","L",0,"2018-12-31 22:30:00",0),
        ]
        insert = """
            INSERT INTO wds.station_fuel_prices
            (source_id,source_snapshot_sha256,archive_member,snapshot_date,station_id,
             source_fuel_label,fuel_type,price_eur_per_unit,price_unit,is_self,
             last_communicated_at,price_anomaly)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        cur.executemany(insert, rows)
        cur.execute("""
            SELECT source_id, source_snapshot_sha256, station_id, source_fuel_label,
                   is_self, price_eur_per_unit, price_anomaly
            FROM wds.station_fuel_prices ORDER BY source_fuel_label
        """)
        found = cur.fetchall()
        if len(found) != 2 or {str(r[5]) for r in found} != {"1.519", "1.432"}:
            raise AssertionError("Two synthetic source records not stored intact")
        if any(r[0] != SOURCE or r[1] != SHA or r[6] != 0 for r in found):
            raise AssertionError("Lost source lineage or price anomaly marker")
        cur.execute("""
            SELECT kc.name FROM sys.key_constraints kc
            WHERE kc.parent_object_id = OBJECT_ID('wds.station_fuel_prices') AND kc.type='PK'
        """)
        if cur.fetchone()[0] != "PK_wds_station_fuel_prices":
            raise AssertionError("Missing source-aware station-price primary key")
        cur.execute("""
            SELECT name FROM sys.foreign_keys
            WHERE parent_object_id=OBJECT_ID('wds.station_fuel_prices')
        """)
        if "FK_wds_station_prices_snapshot" not in [r[0] for r in cur.fetchall()]:
            raise AssertionError("Missing original archive FK")
        # Registry schema is grounded in the 2019-Q1 original CSV headings.
        # Register its distinct immutable snapshot and test same-day-only joins.
        cur.execute((SCHEMA / "008_station_registry_snapshots.sql").read_text(encoding="utf-8"))
        cur.execute((SCHEMA / "008_station_registry_snapshots.sql").read_text(encoding="utf-8"))
        cur.execute((SCHEMA / "009_station_price_registry_view.sql").read_text(encoding="utf-8"))
        cur.execute((SCHEMA / "009_station_price_registry_view.sql").read_text(encoding="utf-8"))

        registry_source = "FUEL_MARKET__MIMIT_STATION_REGISTRY"
        registry_sha = "b" * 64
        cur.execute("""
            INSERT INTO wds.data_sources
            (source_id, category, dataset_slug, official_url)
            VALUES (?, 'fuel-market', 'mimit-station-registry', 'https://www.mimit.gov.it/')
        """, registry_source)
        cur.execute("""
            INSERT INTO wds.source_snapshots
            (source_id, snapshot_sha256, raw_file_path)
            VALUES (?, ?, 'ci/synthetic-registry-archive.tar.gz')
        """, registry_source, registry_sha)
        cur.execute("INSERT INTO wds.stations (station_id) VALUES (1001)")
        cur.execute("""
            INSERT INTO wds.station_registry_snapshots
            (source_id, source_snapshot_sha256, archive_member, snapshot_date, station_id,
             source_manager, source_brand, source_station_type, source_station_name,
             source_address, source_municipality, source_province,
             source_latitude, source_longitude, latitude, longitude, coordinate_anomaly)
            VALUES (?, ?, 'anagrafica_impianti_attivi-20190101.csv', '2019-01-01', 1001,
                    'Gestore di prova', 'AGIP', 'Altro', 'Impianto test',
                    'via 1', 'Milano', 'MI', '45.4642030001', '9.1900000001',
                    45.4642030001, 9.1900000001, 0)
        """, registry_source, registry_sha)
        cur.execute("""
            INSERT INTO wds.station_registry_snapshots
            (source_id, source_snapshot_sha256, archive_member, snapshot_date, station_id,
             source_manager, source_brand, source_station_type, source_station_name,
             source_address, source_municipality, source_province,
             source_latitude, source_longitude, latitude, longitude, coordinate_anomaly)
            VALUES (?, ?, 'anagrafica_impianti_attivi-20190102.csv', '2019-01-02', 1001,
                    'Gestore di prova', 'Q8', 'Altro', 'Impianto test',
                    'via 1', 'Milano', 'MI', '45.4642030001', '9.1900000001',
                    45.4642030001, 9.1900000001, 0)
        """, registry_source, registry_sha)

        # The third price station is missing in the registry: it must NOT
        # disappear from the analytical view, nor be auto-geocoded.
        cur.execute(insert, (SOURCE, SHA, "prezzo_alle_8-20190101.csv", "2019-01-01", 9999,
                             "Benzina", "petrol", "1.500", "L", 1,
                             "2018-12-31 21:00:00", 0))
        cur.execute("""
            SELECT station_id, source_brand, has_same_day_registry, source_province
            FROM wds.v_station_prices_with_registry
            ORDER BY station_id, source_fuel_label
        """)
        joined = [tuple(r) for r in cur.fetchall()]
        if len(joined) != 3:
            raise AssertionError(f"Expected 3 price observations after LEFT JOIN: {joined}")
        matched = [r for r in joined if r[0] == 1001]
        unmatched = [r for r in joined if r[0] == 9999]
        if len(matched) != 2 or not all(r[1] == "AGIP" and r[2] == 1 and r[3] == "MI"
                                        for r in matched):
            raise AssertionError(f"Exact-day historic brand/province join failed: {matched}")
        if len(unmatched) != 1 or unmatched[0][1] is not None or unmatched[0][2] != 0:
            raise AssertionError(f"Unmatched price row was lost or falsely geocoded: {unmatched}")
        cur.execute("""
            SELECT COUNT(*) FROM wds.station_registry_snapshots WHERE source_id=?
        """, registry_source)
        if cur.fetchone()[0] != 2:
            raise AssertionError("Unexpected registry daily history row count")

        print("S04 schema verified on disposable SQL Server: three synthetic station price "
              "rows, two registry snapshots, source+snapshot PK/FK, idempotent DDL, "
              "same-day historic join and unmatched-price preservation")
    finally:
        conn.rollback()
        conn.close()


if __name__ == "__main__":
    main()
