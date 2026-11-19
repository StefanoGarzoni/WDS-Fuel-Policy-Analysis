"""
Script per creare la tabella Refineries e inserire i dati dal file 'docs/refineries'.
Prerequisiti: pip install pyodbc
"""

import re
import pyodbc

# --- Configurazione connessione ---
SERVER   = "127.0.0.1,1433"
DATABASE = "DB_WTS1"
USERNAME = "sa"
PASSWORD = "MySql123"

DATA_FILE = r"C:\Users\Utente\Desktop\uni\magistrale\2anno1sem\WDS\WDS-Fuel-Policy-Analysis\docs\refineries"

YEARS = [2025, 2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017, 2016, 2015, 2014, 2013, 2012, 2011, 2010, 2009]

# DDL --------------------------------------------------------------------

DROP_TABLE_SQL = """
IF OBJECT_ID('dbo.Refineries', 'U') IS NOT NULL
    DROP TABLE dbo.Refineries;
"""

CREATE_TABLE_SQL = """
CREATE TABLE dbo.Refineries (
    country                   NVARCHAR(255)  NOT NULL,
    year                      INT            NOT NULL,
    refineries                INT            NULL,
    primary_capacity_kbbl_cd  DECIMAL(14, 3) NULL,
    primary_capacity_mt_a     DECIMAL(14, 3) NULL,
    pct_eu_total              DECIMAL(7, 4)  NULL,   -- stored as 0.0155 (1.55%)
    biorefineries             INT            NULL,
    CONSTRAINT PK_Refineries PRIMARY KEY (country, year)
);
"""

INSERT_SQL = """
INSERT INTO dbo.Refineries
    (country, year, refineries, primary_capacity_kbbl_cd, primary_capacity_mt_a, pct_eu_total, biorefineries)
VALUES (?, ?, ?, ?, ?, ?, ?)
"""

# Helpers ----------------------------------------------------------------

def is_country_header(line: str) -> bool:
    """True if line looks like a country name (not a descriptor, number, pct, NaN, or undefined)."""
    s = line.strip()
    return bool(
        s
        and not s.startswith("-")
        and not re.fullmatch(r"[\d.]+", s)
        and not re.fullmatch(r"\d+(\.\d+)?%", s)
        and s not in ("undefined", "NaN")
    )


def to_int(v: str | None) -> int | None:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def to_dec(v: str | None) -> float | None:
    if v is None:
        return None
    s = v.strip()
    if s.lower() == "nan":
        return None
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return None


def pct_to_dec(v: str | None) -> float | None:
    if v is None:
        return None
    try:
        return round(float(v.strip().rstrip("%")) / 100, 6)
    except ValueError:
        return None


# Parsing ----------------------------------------------------------------

def parse_file(path: str) -> list[dict]:
    """
    Strategy:
    1. Split the file into country blocks by scanning for country-header lines.
    2. Within each block, skip the descriptor lines (start with '-').
    3. The remaining non-blank lines are data values.
       Each data 'row' consists of 4 values (+ optional biorefineries value):
           refineries / kbbl / mta / pct  [bioref]
       separated by a blank line.
    4. Assign years from the YEARS list in order; stop when data runs out.
    """
    with open(path, encoding="utf-8") as f:
        raw_lines = f.read().splitlines()

    lines = [l.rstrip("\r") for l in raw_lines]

    # --- Step 1: find country block boundaries ---
    country_starts: list[tuple[int, str]] = []
    for idx, line in enumerate(lines[1:], start=1):  # skip header row
        if is_country_header(line):
            country_starts.append((idx, line.strip()))

    # Add sentinel
    country_starts.append((len(lines), "__END__"))

    records = []

    for block_idx, (start, country) in enumerate(country_starts[:-1]):
        end = country_starts[block_idx + 1][0]
        block_lines = lines[start + 1: end]  # exclude the country-name line itself

        # Skip descriptor lines (lines starting with '-')
        has_bioref_col = any("Biorefin" in l for l in block_lines if l.strip().startswith("-"))
        data_lines = [l.strip() for l in block_lines if l.strip() and not l.strip().startswith("-")]

        # Group into rows of 4 values (or 5 if has_bioref_col)
        values_per_row = 5 if has_bioref_col else 4

        for year_idx, year in enumerate(YEARS):
            row_start = year_idx * values_per_row
            if row_start >= len(data_lines):
                break  # no data for this year

            chunk = data_lines[row_start: row_start + values_per_row]
            if len(chunk) < 4:
                break

            records.append({
                "country":       country,
                "year":          year,
                "refineries":    to_int(chunk[0]),
                "kbbl":          to_dec(chunk[1]),
                "mta":           to_dec(chunk[2]),
                "pct":           pct_to_dec(chunk[3]),
                "biorefineries": to_int(chunk[4]) if has_bioref_col and len(chunk) >= 5 else None,
            })

    return records


# DB helpers -------------------------------------------------------------

def get_connection() -> pyodbc.Connection:
    conn_str = (
        "DRIVER={SQL Server};"
        f"SERVER={SERVER};"
        f"DATABASE={DATABASE};"
        f"UID={USERNAME};"
        f"PWD={PASSWORD};"
    )
    return pyodbc.connect(conn_str)


def create_table(conn: pyodbc.Connection) -> None:
    cursor = conn.cursor()
    cursor.execute(DROP_TABLE_SQL)
    conn.commit()
    cursor.execute(CREATE_TABLE_SQL)
    conn.commit()
    cursor.close()
    print("✔  Tabella Refineries ricreata.")


def insert_records(conn: pyodbc.Connection, records: list[dict]) -> None:
    cursor = conn.cursor()
    inserted = skipped = errors = 0

    for rec in records:
        try:
            cursor.execute(INSERT_SQL, (
                rec["country"],
                rec["year"],
                rec["refineries"],
                rec["kbbl"],
                rec["mta"],
                rec["pct"],
                rec["biorefineries"],
            ))
            inserted += 1
        except pyodbc.IntegrityError as e:
            skipped += 1
            print(f"[SKIP] {rec['country']} {rec['year']} — {e}")
        except Exception as e:
            errors += 1
            print(f"[ERROR] {rec} — {e}")

    conn.commit()
    cursor.close()
    print(f"\n✔  Inseriti: {inserted}  |  Saltati: {skipped}  |  Errori: {errors}")


# Main -------------------------------------------------------------------

def main():
    print(f"Parsing file: {DATA_FILE} ...")
    records = parse_file(DATA_FILE)
    print(f"Record parsati: {len(records)}")
    countries = sorted(set(r["country"] for r in records))
    print(f"Paesi: {len(countries)} -> {countries}")

    print(f"\nConnessione a {SERVER} / {DATABASE} ...")
    with get_connection() as conn:
        print("Connesso.")
        create_table(conn)
        print("Avvio inserimento...")
        insert_records(conn, records)

    print("Done.")


if __name__ == "__main__":
    main()
