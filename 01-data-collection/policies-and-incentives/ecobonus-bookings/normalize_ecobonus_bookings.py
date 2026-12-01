"""Manual transcription of the owner screenshots; builds processed/ CSV and the SQL loader.

The raw files are images, so the printed values are typed here once and checked by
test_ecobonus_bookings.py against the identities the report itself implies.
"""
import csv
import hashlib
import io
from pathlib import Path

ROOT = Path(__file__).parent
SOURCE_ID = "POLICIES_AND_INCENTIVES__ECOBONUS_BOOKINGS"
PAGE_URL = "https://ecobonus.mimit.gov.it/dati-e-numeri"
AS_OF = "2026-12-01 06:19:28"  # printed on capture 172808 only; zone not stated
CSV_PATH = ROOT / "processed" / "ecobonus_bookings_observations.csv"
SQL_PATH = ROOT / "load_ecobonus_bookings_sqlserver.sql"
COLUMNS = ["source_id", "source_snapshot_sha256", "observation_id", "program_code", "funding_year",
           "report_scope", "geography_level", "geography_name", "dimension", "entity_label",
           "booking_status", "measure_code", "value_count", "unit", "published_share_pct",
           "report_as_of", "report_as_of_basis", "retrieved_at_utc", "extraction_method", "quality_flag"]

# capture 172808: (label, status, count, printed share)
HEADLINE = [("Veicoli prenotati", "all", 19567, ""), ("Attive", "active", 9314, "47.6"),
            ("Completate", "completed", 10253, "52.4")]
# capture 172843
CATEGORIES = [("vehicle_group", "MOTOCICLI E CICLOMOTORI", 15763), ("vehicle_group", "VEICOLI COMMERCIALI", 3804)]
CATEGORIES += [("vehicle_subcategory", k, v) for k, v in
               [("L3", 8791), ("L6", 3642), ("L1", 1531), ("L7", 1369), ("L2", 235), ("L5", 183), ("L4", 12),
                ("N1", 3707), ("N2", 97)]]
# capture 172901: region, Attive, Completate, Totale
REGIONS = """Abruzzo,233,147,380
Basilicata,145,74,219
Calabria,188,171,359
Campania,785,548,1333
Emilia-Romagna,799,663,1462
Friuli-Venezia Giulia,89,78,167
Lazio,1313,1312,2625
Liguria,173,387,560
Lombardia,1591,2217,3808
Marche,293,211,504
Molise,12,4,16
Piemonte,509,567,1076
Puglia,504,214,718
Sardegna,113,121,234
Sicilia,887,1423,2310
Toscana,546,774,1320
Trentino-Alto Adige,292,622,914
Umbria,142,244,386
Valle d'Aosta,37,41,78
Veneto,663,435,1098"""
# capture 172930: (dimension, label, status, count)
RETROFIT = [("total", "Veicoli prenotati", "all", 9637), ("total", "Attiva", "active", 5771),
            ("total", "Completata", "completed", 3866), ("fuel", "Gpl", "all", 9628), ("fuel", "Metano", "all", 9)]


def snapshots():
    """capture suffix -> manifest row, after re-hashing the raw bytes."""
    out = {}
    with open(ROOT / "raw" / "SNAPSHOT_MANIFEST.csv", encoding="utf-8", newline="") as f:
        for m in csv.DictReader(f):
            path = ROOT / m["raw_file_path"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != m["sha256"]:
                raise SystemExit(f"raw file changed: {path}")
            out[path.stem[-6:]] = m
    return out


def build():
    snap = snapshots()
    rows = []

    def add(capture, scope, level, geo, dimension, label, status, value, share=""):
        retrofit = scope == "RETROFIT"
        dated = capture == "172808"
        rows.append(dict(zip(COLUMNS, [
            SOURCE_ID, snap[capture]["sha256"], f"O{len(rows) + 1:03d}", "MIMIT_ECOBONUS",
            "" if retrofit else "2026", scope, level, geo, dimension, label, status, "bookings", str(value),
            "vehicles", share, "" if retrofit else AS_OF,
            "NOT_SHOWN" if retrofit else "SHOWN_ON_CAPTURE" if dated else "TIED_BY_TOTALS",
            snap[capture]["retrieved_at_utc"].replace("T", " ").rstrip("Z"), "MANUAL_SCREENSHOT_TRANSCRIPTION",
            "AS_OF_AND_FUNDING_YEAR_NOT_SHOWN" if retrofit else "" if dated else "AS_OF_TIED_BY_TOTALS"])))

    for label, status, value, share in HEADLINE:
        add("172808", "VEHICLES", "country", "Italia", "total", label, status, value, share)
    for dimension, label, value in CATEGORIES:
        add("172843", "VEHICLES", "country", "Italia", dimension, label, "all", value)
    for line in REGIONS.splitlines():
        region, *values = line.split(",")
        for label, status, value in zip(["Attive", "Completate", "Totale"], ["active", "completed", "all"], values):
            add("172901", "VEHICLES", "region", region, "total", label, status, int(value))
    for dimension, label, status, value in RETROFIT:
        add("172930", "RETROFIT", "country", "Italia", dimension, label, status, value)
    return rows


def csv_text(rows):
    out = io.StringIO()
    w = csv.DictWriter(out, COLUMNS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


def lit(value):
    return "NULL" if value == "" else "N'" + value.replace("'", "''") + "'"


def sql_text(rows):
    cols = ",".join(COLUMNS)
    values = ",\n".join("(" + ",".join(lit(r[c]) for c in COLUMNS) + ")" for r in rows)
    snaps = "\n".join(
        f"IF NOT EXISTS(SELECT 1 FROM wds.source_snapshots WHERE source_id=@s AND snapshot_sha256='{m['sha256']}')\n"
        f" INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES(@s,'{m['sha256']}',"
        f"{lit(m['raw_file_path'])},'{m['retrieved_at_utc'].rstrip('Z')}');"
        for m in snapshots().values())
    return f"""-- Generated by normalize_ecobonus_bookings.py. Insert-only; a differing stored row aborts the load.
SET NOCOUNT ON; SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @s varchar(64)='{SOURCE_ID}';
IF NOT EXISTS(SELECT 1 FROM wds.data_sources WHERE source_id=@s)
 INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES(@s,'policies-and-incentives','ecobonus-bookings','{PAGE_URL}');
{snaps}
SELECT TOP 0 {cols} INTO #in FROM wds.incentive_utilization;
INSERT #in({cols}) VALUES
{values};
INSERT wds.incentive_utilization({cols})
SELECT {cols} FROM #in i WHERE NOT EXISTS(SELECT 1 FROM wds.incentive_utilization t
 WHERE t.source_id=i.source_id AND t.source_snapshot_sha256=i.source_snapshot_sha256 AND t.observation_id=i.observation_id);
PRINT CONCAT('inserted=',@@ROWCOUNT);
-- full-column reconciliation in both directions (EXCEPT treats NULLs as equal)
IF EXISTS(SELECT {cols} FROM #in EXCEPT SELECT {cols} FROM wds.incentive_utilization WHERE source_id=@s)
 OR EXISTS(SELECT {cols} FROM wds.incentive_utilization WHERE source_id=@s EXCEPT SELECT {cols} FROM #in)
 THROW 51200, 'ecobonus-bookings reconciliation failed', 1;
DECLARE @n int=(SELECT COUNT(*) FROM #in);
PRINT CONCAT('reconciled=',@n);
COMMIT;
"""


if __name__ == "__main__":
    data = build()
    CSV_PATH.write_bytes(csv_text(data).encode("utf-8"))
    SQL_PATH.write_bytes(sql_text(data).encode("utf-8"))
    print(f"rows={len(data)}")
