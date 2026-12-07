"""S07: generate load_opec_decisions_sqlserver.sql from the S06 exports in processed/ (offline, deterministic).

usage: python -I build_loader_opec_decisions.py build | roundtrip-sql | roundtrip <sql_output_file> | selftest
Same pattern as ../official-press/build_loader_official_press.py (read, never changed). The inputs must be the S06 exports
whose SHA-256 are recorded in processed/s06_quality_report.json (RESULT PASS). The snapshot rows are the files the rows
point to (release pages, linked PDFs, page images), each taken from a committed raw/SNAPSHOT_MANIFEST_*.csv row; the
OPEC files themselves stay on the owner's PC (D19) and are never read here. The loader runs in one transaction: it
registers the source, inserts missing rows of this source into wds.source_snapshots (001),
wds.market_event_snapshot_lineage, wds.market_events, wds.market_event_decisions and wds.market_event_quantities (073),
then compares every stored row with the exports (binary collation + DATALENGTH, NULL-safe; an empty CSV field is NULL)
and THROWs on any difference or unexpected count. A second run inserts nothing. wds.policy_events is never written.
The generated file is not committed (.gitignore); its SHA-256 is printed and recorded in processed/S07_SQL_RUN.log.
roundtrip-sql prints a query returning one SHA-256 per stored row (canonical text of every column); roundtrip compares
that output with the same hash computed from the CSVs and manifests (full-row comparison, every row of the 5 tables).
"""
import csv, hashlib, io, json, re, sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROC, RAW = HERE / "processed", HERE / "raw"
SRC = "EVENTS_AND_NEWS__OPEC_DECISIONS"
URL = "https://www.opec.org/"  # as in database/source_catalog.csv
REPO_DIR = "01-data-collection/events-and-news/opec-decisions/raw/"
STORAGE = "owner_local_only (D19)"
FILES = {"s06_market_events.csv": 240, "s06_market_event_decisions.csv": 142, "s06_market_event_quantities.csv": 2250}
N_SNAPSHOTS = 296

SNAP = {"source_id": "varchar(64)", "snapshot_sha256": "char(64)", "raw_file_path": "nvarchar(500)", "retrieved_at": "datetime2(0)"}
LIN = {"source_id": "varchar(64)", "snapshot_sha256": "char(64)", "url": "nvarchar(1024)", "kind": "varchar(16)",
       "linked_from": "nvarchar(500)", "bytes": "bigint", "saved_by": "nvarchar(128)", "saving_method": "varchar(64)",
       "snapshot_manifest": "nvarchar(256)", "storage": "varchar(32)"}
EV = {"source_id": "varchar(64)", "release_key": "varchar(64)", "url": "nvarchar(400)", "series": "varchar(32)",
      "headline": "nvarchar(512)", "meeting_body": "varchar(16)", "meeting_number": "int", "extraordinary": "bit",
      "published_date": "date", "available_from_date": "date", "event_date": "date", "event_date_phrase": "nvarchar(128)",
      "event_date_rule": "varchar(32)", "place": "nvarchar(128)", "retrieved_at_utc": "datetime2(0)",
      "source_snapshot_sha256": "char(64)", "snapshot_file": "nvarchar(500)", "attribution": "nvarchar(128)"}
DEC = {"source_id": "varchar(64)", "release_key": "varchar(64)", "decision_index": "int", "decision_type": "varchar(16)",
       "statement_text": "nvarchar(240)", "quantity_text": "nvarchar(64)", "unit_text": "nvarchar(64)", "quantity_value": "decimal(19,4)",
       "effective_from_phrase": "nvarchar(128)", "effective_from": "varchar(10)", "published_date": "date",
       "source_snapshot_sha256": "char(64)", "extraction_rule": "varchar(32)", "owner_review": "varchar(32)", "certifiable": "bit",
       "attribution": "nvarchar(128)"}
QTY = {"source_id": "varchar(64)", "release_key": "varchar(64)", "table_ref": "nvarchar(128)", "row": "int", "col": "int", "page": "int",
       "table_role": "varchar(40)", "row_label": "nvarchar(128)", "entity_type": "varchar(16)", "country_code": "char(3)",
       "group_code": "varchar(16)", "column_label": "nvarchar(256)", "measure": "varchar(32)", "period_label": "nvarchar(128)",
       "period_start": "char(7)", "period_end": "char(7)", "effective_from": "varchar(10)", "period_rule": "varchar(32)",
       "value_text": "nvarchar(64)", "value_numeric": "decimal(19,4)", "unit": "nvarchar(16)", "unit_source": "varchar(8)",
       "reading": "varchar(32)", "file_sha256": "char(64)", "flag": "nvarchar(128)", "note": "nvarchar(256)", "certifiable": "bit",
       "attribution": "nvarchar(128)"}
TABLES = {"source_snapshots": (SNAP, ["source_id", "snapshot_sha256"]),
          "market_event_snapshot_lineage": (LIN, ["source_id", "snapshot_sha256"]),
          "market_events": (EV, ["source_id", "release_key"]),
          "market_event_decisions": (DEC, ["source_id", "release_key", "decision_index"]),
          "market_event_quantities": (QTY, ["source_id", "release_key", "table_ref", "row", "col"])}
TEXT = ("n", "var", "char")
NULL_MARK = "␀"  # canonical text of a NULL / empty CSV field in the round trip


def val(types, k, v):
    """CSV value -> literal text for SQL; datetime2 drops the 'Z' of the UTC ISO form (stored as UTC)."""
    return v[:-1] if types[k].startswith("datetime2") and v.endswith("Z") else v


def lit(v):
    return "NULL" if v is None or v == "" else "N'" + v.replace("'", "''") + "'"


def canon(types, row):
    """Canonical text of one row as roundtrip-sql renders it from SQL Server (unit separator between columns)."""
    out = []
    for k, t in types.items():
        v = str(row[k])
        if v == "":
            out.append(NULL_MARK)
        elif t.startswith("decimal"):
            d = Decimal(v); q = d.quantize(Decimal("0.0001"))
            assert q == d, (k, v)  # scale 4 holds the printed number exactly
            out.append(format(q, "f"))
        else:
            out.append(v)
    return "\x1f".join(out)


def canon_sql(types, a="t"):
    def c(k, t):
        if t == "date":
            x = f"CONVERT(nvarchar(10), {a}.{k}, 23)"
        elif t.startswith("datetime2"):
            x = f"CONVERT(nvarchar(19), {a}.{k}, 126) + N'Z'"
        elif t.startswith(TEXT):
            x = f"CONVERT(nvarchar(max), {a}.{k})"
        else:
            x = f"CONVERT(nvarchar(40), {a}.{k})"
        return f"ISNULL({x}, NCHAR(9216))"
    return "CONCAT(" + ", NCHAR(31), ".join(c(k, t) for k, t in types.items()) + ")"


def same(types, a="s", b="t"):
    # NULL-safe, binary comparison of every column (INTERSECT treats NULLs as equal). Text columns also compare
    # DATALENGTH: SQL Server string equality ignores trailing spaces (policy-timeline PT-016)
    def c(x, col):
        return f"{x}.{col} COLLATE Latin1_General_BIN2, DATALENGTH({x}.{col})" if types[col].startswith(TEXT) else f"{x}.{col}"
    return f"EXISTS (SELECT {', '.join(c(a, k) for k in types)} INTERSECT SELECT {', '.join(c(b, k) for k in types)})"


def block(table, types, rows, key, chunk=500):
    cols = list(types)
    out = [f"DECLARE @{table} TABLE ({', '.join(f'{k} {types[k]}' for k in cols)});"]
    for i in range(0, len(rows), chunk):
        out.append(f"INSERT @{table} ({', '.join(cols)}) VALUES\n" + ",\n".join(
            "(" + ", ".join(lit(val(types, k, str(r[k]))) for k in cols) + ")" for r in rows[i:i + chunk]) + ";")
    on = " AND ".join(f"t.{k}=s.{k}" for k in key)
    out.append(f"INSERT wds.{table} ({', '.join(cols)}) SELECT {', '.join('s.' + k for k in cols)} FROM @{table} s\n"
               f" WHERE NOT EXISTS (SELECT 1 FROM wds.{table} t WHERE {on});")
    out.append(f"PRINT CONCAT('inserted {table}=', @@ROWCOUNT);")
    out.append(f"IF EXISTS (SELECT 1 FROM @{table} s LEFT JOIN wds.{table} t ON {on} WHERE t.source_id IS NULL OR NOT {same(types)})\n"
               f"  THROW 51000, 'Stored row differs from normalized file: wds.{table}', 1;")
    out.append(f"IF (SELECT COUNT(*) FROM wds.{table} WHERE source_id='{SRC}')<>{len(rows)}\n"
               f"  THROW 51001, 'Unexpected row count in wds.{table}', 1;")
    return out


def load():
    """S06 exports (hash-checked) and the snapshot + lineage rows of every file they reference."""
    s06 = json.loads((PROC / "s06_quality_report.json").read_text(encoding="utf-8"))
    assert s06["RESULT"] == "PASS", s06["RESULT"]
    data = {}
    for name, n in FILES.items():
        raw = (PROC / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == s06["outputs"][name]["sha256"], f"{name} is not the S06 export"
        data[name] = list(csv.DictReader(io.StringIO(raw.decode("utf-8"), newline="")))
        assert len(data[name]) == n == s06["outputs"][name]["rows"], (name, len(data[name]))
    ev, dec, qty = (data[k] for k in FILES)
    for rows, types in ((ev, EV), (dec, DEC), (qty, QTY)):
        assert all(r["source_id"] == SRC and list(r) == list(types) for r in rows)
    for rows in data.values():  # sqlcmd would read these as scripting variables, commands or batch ends inside a literal
        for r in rows:
            for v in r.values():
                assert "$(" not in v and not any(re.fullmatch(r"(?i)\s*(go\b.*|:.*|!!.*)", ln) for ln in v.split("\n")), v[:80]
    man = {}
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        for r in csv.DictReader(m.open(encoding="utf-8", newline="")):
            man.setdefault(r["sha256"], []).append(dict(r, manifest=m.name))
    shas = sorted({e["source_snapshot_sha256"] for e in ev} | {d["source_snapshot_sha256"] for d in dec} | {q["file_sha256"] for q in qty})
    assert all(len(man.get(s, [])) == 1 for s in shas), [s for s in shas if len(man.get(s, [])) != 1][:3]  # one manifest row each
    man = {s: man[s][0] for s in shas}  # shared site assets (CSS, fonts) repeat across pages; none of them is referenced
    for e in ev:  # each event is its release page: same file and retrieval time as the manifest row
        m = man[e["source_snapshot_sha256"]]
        assert (m["kind"], m["snapshot_file"], m["saved_at_utc"], m["url"]) == ("release_page", e["snapshot_file"], e["retrieved_at_utc"], e["url"]), e["release_key"]
    snaps, lins = [], []
    for s in shas:
        m = man[s]
        assert m["kind"] in ("release_page", "attachment", "page_asset") and int(m["bytes"]) > 0, s
        snaps.append({"source_id": SRC, "snapshot_sha256": s, "raw_file_path": REPO_DIR + m["snapshot_file"], "retrieved_at": m["saved_at_utc"]})
        lins.append({"source_id": SRC, "snapshot_sha256": s, "url": m["url"], "kind": m["kind"], "linked_from": m["linked_from"],
                     "bytes": m["bytes"], "saved_by": m["saved_by"], "saving_method": m["saving_method"],
                     "snapshot_manifest": m["manifest"], "storage": STORAGE})
    assert len(snaps) == N_SNAPSHOTS, len(snaps)
    return {"source_snapshots": snaps, "market_event_snapshot_lineage": lins, "market_events": ev,
            "market_event_decisions": dec, "market_event_quantities": qty}


def build():
    rows = load()
    sql = ["-- Generated by build_loader_opec_decisions.py from the S06 exports in processed/. Do not edit.",
           "SET XACT_ABORT ON;", "SET NOCOUNT ON;", "SET QUOTED_IDENTIFIER ON;", "BEGIN TRANSACTION;",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SRC}')",
           f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{SRC}','events-and-news','opec-decisions',N'{URL}');",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SRC}' AND category='events-and-news' AND dataset_slug='opec-decisions' AND official_url=N'{URL}')",
           "  THROW 51000, 'Stored row differs: wds.data_sources', 1;"]
    for t, (types, key) in TABLES.items():
        sql += block(t, types, rows[t], key, chunk=100 if t == "market_event_quantities" else 500)
    sql += ["IF EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id='" + SRC + "')",
            "  THROW 51002, 'opec-decisions must not write wds.policy_events', 1;",
            "COMMIT;", "PRINT 'LOADED " + " ".join(f"{t}={len(rows[t])}" for t in TABLES) + "';", ""]
    out = HERE / "load_opec_decisions_sqlserver.sql"
    out.write_bytes("\n".join(sql).encode("utf-8"))
    print(out.name, " ".join(f"{t}={len(rows[t])}" for t in TABLES), "sha256=" + hashlib.sha256(out.read_bytes()).hexdigest())
    return 0


def roundtrip_sql():
    print("SET NOCOUNT ON;\n" + "\nUNION ALL\n".join(
        f"SELECT '{t}', CONVERT(char(64), HASHBYTES('SHA2_256', {canon_sql(types)}), 2) FROM wds.{t} t WHERE t.source_id='{SRC}'"
        for t, (types, _) in TABLES.items()) + ";")
    return 0


def roundtrip(path):
    rows = load()
    want = sorted((t, hashlib.sha256(canon(types, r).encode("utf-16-le")).hexdigest()) for t, (types, _) in TABLES.items() for r in rows[t])
    got = sorted((t, h.lower()) for t, h in (ln.split() for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()))
    by = lambda xs, t: sum(1 for x in xs if x[0] == t)
    for t in TABLES:
        print(f"{t}: stored {by(got, t)}, files {by(want, t)}")
    if got != want:
        print("FAIL: round trip differs:", sorted(set(want) ^ set(got))[:5]); return 1
    print(f"PASS: round trip, all {len(got)} stored rows equal to the CSVs and manifests (every column, SHA-256 of UTF-16LE)")
    return 0


def selftest():
    assert lit("") == "NULL" and lit("O'Neil") == "N'O''Neil'"
    assert val(EV, "retrieved_at_utc", "2026-12-04T23:07:13Z") == "2026-12-04T23:07:13" and val(EV, "url", "Z") == "Z"
    r = {"source_id": "S", "release_key": "k", "decision_index": "1", "decision_type": "increase", "statement_text": "x",
         "quantity_text": "", "unit_text": "", "quantity_value": "0.411", "effective_from_phrase": "", "effective_from": "",
         "published_date": "2025-05-31", "source_snapshot_sha256": "a" * 64, "extraction_rule": "r", "owner_review": "o",
         "certifiable": "1", "attribution": "©"}
    c = canon(DEC, r).split("\x1f")
    assert c[5] == NULL_MARK and c[7] == "0.4110" and c[-1] == "©" and len(c) == len(DEC)
    try:
        canon(DEC, dict(r, quantity_value="1.23456")); raise AssertionError("scale loss accepted")
    except AssertionError as e:
        assert e.args[0] == ("quantity_value", "1.23456"), e
    sq = canon_sql(EV)
    assert sq.count("NCHAR(31)") == len(EV) - 1 and "CONVERT(nvarchar(19), t.retrieved_at_utc, 126) + N'Z'" in sq
    assert "CONVERT(nvarchar(10), t.published_date, 23)" in sq and "CONVERT(nvarchar(40), t.meeting_number)" in sq
    assert "DATALENGTH(s.headline)" in same(EV) and "DATALENGTH(s.meeting_number)" not in same(EV)
    b = block("market_events", EV, [dict.fromkeys(EV, "1") | {"source_id": SRC, "retrieved_at_utc": "2026-01-01T00:00:00Z"}], ["source_id", "release_key"])
    assert "N'2026-01-01T00:00:00'" in b[1] and b[-1].endswith("THROW 51001, 'Unexpected row count in wds.market_events', 1;")
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    sys.exit(roundtrip(sys.argv[2]) if cmd == "roundtrip" else {"build": build, "roundtrip-sql": roundtrip_sql, "selftest": selftest}[cmd]())
