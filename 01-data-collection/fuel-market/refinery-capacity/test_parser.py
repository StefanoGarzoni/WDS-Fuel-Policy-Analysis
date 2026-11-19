"""Smoke tests for the extracted refinery text parser; no SQL Server required."""
from pathlib import Path
from load_to_sqlserver import parse_file, DEFAULT_FILE, YEARS


def test_real_file():
    rows = parse_file(DEFAULT_FILE)
    keys = {(r["country"], r["year"]) for r in rows}
    assert len(keys) == len(rows), "Duplicate country-year keys"
    assert not any(r["country"].lower() == "undefined" for r in rows)
    italy = [r for r in rows if r["country"] == "Italy"]
    assert len(italy) == len(YEARS), f"Expected {len(YEARS)} Italy years, found {len(italy)}"
    assert {r["year"] for r in italy} == set(YEARS)
    current = next(r for r in italy if r["year"] == 2025)
    assert current["refineries"] == 10
    assert current["biorefineries"] == 2
    assert 0 <= current["pct_eu_total"] <= 1


if __name__ == "__main__":
    test_real_file()
    print("Refinery extraction smoke tests passed.")
