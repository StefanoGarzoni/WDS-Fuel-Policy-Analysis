"""Post-S09 P05: normalize Annex 1 of DGR 4843/2025 (LEZ-002) as an additive companion source.

Run from the dataset folder:  python -B gap-recovery/build_gap_recovery.py   (needs pdftotext, no network, no SQL)
Reuses the certified v1 parser (normalize_local_emission_zones.py) in memory only: no v1 file is changed.
Writes gap-recovery/processed/gr_*.csv and gap-recovery/load_gap_recovery_sqlserver.sql deterministically.
"""
import csv, hashlib, sys
from functools import lru_cache
from pathlib import Path

GR = Path(__file__).resolve().parent
DS = GR.parent
sys.path.insert(0, str(DS))
import normalize_local_emission_zones as n  # noqa: E402

SOURCE_ID = "POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES_GAP_RECOVERY"
SLUG = "local-emission-zones-gap-recovery"
STAMP = "20261203T161508Z"
COPY = "01_dgr-4843_2025-e-allegati.pdf"
COPY_URL = "https://baranzate-api.municipiumapp.it/s3/501/allegati/ufficio-tecnico/dgr-4843_2025-e-allegati.pdf"
ACT = "DGR_4843_2025"
PROCESSED = GR / "processed"
SQL_PATH = GR / "load_gap_recovery_sqlserver.sql"
MANIFEST = GR / "raw" / f"SNAPSHOT_MANIFEST_{STAMP}.csv"
EURO5 = (("M1", "per gli autoveicoli di categoria M1 (autovetture): dal 1° ottobre 2026", "2026-10-01"),
         ("M2_N1_N2", "N1 e N2 (autoveicoli adibiti al trasporto di merci fino a 12 tonn): dal 1° ottobre 2027", "2027-10-01"),
         ("N3_M3", "per tutti gli altri autoveicoli (cat. N3 e M3): dal 1° ottobre 2028", "2028-10-01"))
EURO5_AREA = "nelle aree urbane dei Comuni con popolazione superiore a 100.000 abitanti"


@lru_cache(maxsize=None)
def gr_manifest():
    with open(MANIFEST, encoding="utf-8", newline="") as handle:
        return {r["snapshot_file"]: r for r in csv.DictReader(handle) if r["status"] == "ok"}


def copy_meta():
    row = gr_manifest()[f"{STAMP}/{COPY}"]
    data = (GR / "raw" / row["snapshot_file"]).read_bytes()
    if (hashlib.sha256(data).hexdigest(), len(data)) != (row["sha256"], int(row["bytes"])):
        raise ValueError("gap-recovery snapshot differs from its manifest")
    return row


# Register the municipal copy with the v1 parser (in memory). Its path is relative to raw/<v1 snapshot>/.
n.FILES["ANNEX_4843"] = f"../../gap-recovery/raw/{STAMP}/{COPY}"
_v1_meta = n.meta
n.meta = lambda key: copy_meta() if key == "ANNEX_4843" else _v1_meta(key)
n.ANNEXES[ACT] = ("2025-07-28", "", "ANNEX_4843", "DGR_6846_2026", "")  # start = BURL publication, not acquired


def check_authenticity():
    """The official act in v1 raw must be the exact start of the municipal copy (whitespace-normalized text)."""
    official = n.flat("\f".join(n.pdf_pages("ACT_4843")))
    copy = n.flat("\f".join(n.pdf_pages("ANNEX_4843")))
    if not copy.startswith(official) or "ALLEGATO 1 alla DGR n. 4843/2025" not in copy[len(official):]:
        raise ValueError("municipal copy does not start with the official DGR 4843 act text")
    return len(official)


def relabel(row, number, flag):
    row.update(source_id=SOURCE_ID, restriction_id=f"G{number:03d}", quality_flag=flag,
               supporting_snapshot_sha256=_v1_meta("ACT_4843")["sha256"])
    return row


def rules():
    rows = [relabel(r, 0, "MUNICIPAL_COPY_ANNEX") for r in n.annex_rules(ACT)]
    a1 = n.subsections("ANNEX_4843")["A1"]
    extra = a1.split("ulteriori limitazioni")[1]
    if "“Euro 5/V diesel”" not in a1 or not extra.startswith(" della circolazione e dell’utilizzo " + n.DAY_HOURS + n.ALL_YEAR):
        raise ValueError("Euro 5 time regime not found")
    bullet = n.area_bullet("ANNEX_4843", r"autoveicoli Euro 5/V")
    if EURO5_AREA not in bullet or "Milano, Brescia, Monza e Bergamo" not in bullet:
        raise ValueError(f"Euro 5 area not supported by: {bullet}")
    page = n.page_of("ANNEX_4843", "A1", "“Euro 5/V diesel”")
    for category, text, date in EURO5:
        if text not in extra:
            raise ValueError(f"Euro 5 calendar text not found: {category}")
        rows.append(relabel(n.base_row(
            ACT, "ANNEX_4843", act_section="A1", record_type="ANNEX_SCHEDULED_RULE", vehicle_category=category,
            fuel="diesel", euro_class=5, euro_label_original="Euro 5/V diesel",
            area_code="URBAN_AREAS_OVER_100000_MILANO_BRESCIA_MONZA_BERGAMO", area_text_original=bullet,
            days_code=n.WEEKDAYS, all_day=0, time_from="07:30", time_to="19:30", season_from_mmdd="01-01",
            season_to_mmdd="12-31", enacted_date="2025-07-28", effective_date=date, effective_basis="STATED_RULE_CALENDAR",
            replaced_by_act="DGR_6846_2026", evidence_page=page), 0, "MUNICIPAL_COPY_PLANNED_DATE_LATER_CHANGED"))
    for number, row in enumerate(rows, 1):
        row["restriction_id"] = f"G{number:03d}"
    return rows


def conditions():
    meta = copy_meta()
    return [dict(source_id=SOURCE_ID, source_snapshot_sha256=meta["sha256"], jurisdiction_code="IT-25", act_code=ACT,
                 section_letter=text[0], condition_type=n.CONDITION_TYPES.get(name, name), text_original=text,
                 enacted_date="2025-07-28", retrieved_at_utc=meta["retrieved_at_utc"].rstrip("Z"))
            for name, text in n.sections("ANNEX_4843").items() if name != "A"]


TABLES = (("access_restrictions", n.RULE_COLUMNS, ("restriction_id",), rules),
          ("access_restriction_conditions", n.CONDITION_COLUMNS, ("act_code", "condition_type"), conditions))


def snapshots():
    """(sha, raw path relative to the dataset folder, retrieved) of every snapshot the rows reference."""
    act = _v1_meta("ACT_4843")
    copy = copy_meta()
    return [(copy["sha256"], f"gap-recovery/raw/{copy['snapshot_file']}", copy["retrieved_at_utc"].rstrip("Z")),
            (act["sha256"], f"raw/{act['snapshot_file']}", act["retrieved_at_utc"].rstrip("Z"))]


def sql_text(data):
    lit = n.literal
    parts = [f"""-- Generated by gap-recovery/build_gap_recovery.py. Additive companion source; insert-only; a differing row aborts.
SET NOCOUNT ON; SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @s varchar(64)='{SOURCE_ID}', @n int;
IF NOT EXISTS(SELECT 1 FROM wds.data_sources WHERE source_id=@s)
 INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES(@s,'policies-and-incentives','{SLUG}','{COPY_URL}');
"""]
    for sha, path, retrieved in sorted(snapshots()):
        parts.append(f"IF NOT EXISTS(SELECT 1 FROM wds.source_snapshots WHERE source_id=@s AND snapshot_sha256='{sha}')\n"
                     f" INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) "
                     f"VALUES(@s,'{sha}',{lit(path)},'{retrieved}');\n")
    for number, (table, columns, keys, _) in enumerate(TABLES):
        cols, temp, rows = ",".join(columns), f"#gr{number}", data[table]
        values = ",\n".join("(" + ",".join(lit(r[c]) for c in columns) + ")" for r in rows)
        match = " AND ".join(f"t.{k}=i.{k}" for k in ("source_id", "source_snapshot_sha256") + keys)
        parts.append(f"""SELECT TOP 0 {cols} INTO {temp} FROM wds.{table};
INSERT {temp}({cols}) VALUES
{values};
INSERT wds.{table}({cols})
SELECT {cols} FROM {temp} i WHERE NOT EXISTS(SELECT 1 FROM wds.{table} t WHERE {match});
PRINT CONCAT('{table} inserted=',@@ROWCOUNT);
IF EXISTS(SELECT {cols} FROM {temp} EXCEPT SELECT {cols} FROM wds.{table} WHERE source_id=@s)
 OR EXISTS(SELECT {cols} FROM wds.{table} WHERE source_id=@s EXCEPT SELECT {cols} FROM {temp})
 THROW 51420, 'local-emission-zones gap recovery reconciliation failed: {table}', 1;
SET @n=(SELECT COUNT(*) FROM wds.{table} WHERE source_id=@s);
IF @n<>{len(rows)} THROW 51421, 'local-emission-zones gap recovery row count differs: {table}', 1;
PRINT CONCAT('{table} reconciled=',@n);
""")
    parts.append("COMMIT;\n")
    return "".join(parts)


def build():
    check_authenticity()
    return {table: builder() for table, _, _, builder in TABLES}


def outputs(data):
    files = {PROCESSED / f"gr_{table}.csv": n.csv_text(data[table], columns) for table, columns, _, _ in TABLES}
    files[SQL_PATH] = sql_text(data)
    return files


if __name__ == "__main__":
    built = build()
    PROCESSED.mkdir(exist_ok=True)
    for path, content in outputs(built).items():
        path.write_bytes(content.encode("utf-8"))
    print({table: len(rows) for table, rows in built.items()})
