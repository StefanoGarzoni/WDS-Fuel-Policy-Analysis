"""S07: generate load_policy_timeline_sqlserver.sql from processed/ and the raw manifests (offline, deterministic).

usage: python -I build_loader_policy_timeline.py
The loader runs in one transaction: it registers the source and every referenced snapshot, inserts missing rows
into wds.policy_events (049) and wds.fuel_excise_rates (069) for this source only, then compares every stored row with
the normalized files (binary collation, NULL-safe) and THROWs on any difference or unexpected count. A second run
inserts nothing. Rows of other sources are never touched.
"""
import csv, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, PROC = HERE / "raw", HERE / "processed"
SRC = "EVENTS_AND_NEWS__POLICY_TIMELINE"
REPO_DIR = "01-data-collection/events-and-news/policy-timeline/raw/"
EV = ["source_id", "source_snapshot_sha256", "event_code", "program_code", "event_type", "event_title", "event_url",
      "document_date", "announced_date", "enacted_date", "effective_date", "gazette_publication_date",
      "site_publication_date", "mimit_list_date", "public_known_date", "public_date_basis", "date_evidence_sha256",
      "effective_evidence_sha256"]
NOT_EXPORTED = {"program_code", "site_publication_date", "mimit_list_date"}  # no evidence for this source: NULL
RT = ["source_id", "source_snapshot_sha256", "event_code", "rate_index", "rate_value_as_printed",
      "rate_unit_as_printed", "context_as_printed"]
EV_TYPES = {"source_id": "varchar(64)", "source_snapshot_sha256": "char(64)", "event_code": "varchar(128)",
            "program_code": "varchar(128)", "event_type": "varchar(64)", "event_title": "nvarchar(1024)",
            "event_url": "nvarchar(1024)", "public_date_basis": "varchar(32)", "date_evidence_sha256": "char(64)",
            "effective_evidence_sha256": "char(64)"}
RT_TYPES = {"source_id": "varchar(64)", "source_snapshot_sha256": "char(64)", "event_code": "varchar(128)",
            "rate_index": "smallint", "rate_value_as_printed": "nvarchar(64)", "rate_unit_as_printed": "nvarchar(64)",
            "context_as_printed": "nvarchar(1024)"}


def lit(v):
    return "NULL" if v is None or v == "" else "N'" + v.replace("'", "''") + "'"


def same(cols, types, a="s", b="t"):
    # NULL-safe, binary comparison of every column (INTERSECT treats NULLs as equal). SQL Server ignores trailing
    # spaces in string comparison even under a binary collation, so the byte length of every text column is compared too.
    text = [k for k in cols if types.get(k, "date").startswith(("n", "var", "char"))]
    def c(x):
        return ", ".join([f"{x}.{k} COLLATE Latin1_General_BIN2" if k in text else f"{x}.{k}" for k in cols]
                         + [f"DATALENGTH({x}.{k})" for k in text])
    return f"EXISTS (SELECT {c(a)} INTERSECT SELECT {c(b)})"


def block(table, cols, types, rows, key):
    decl = ", ".join(f"{k} {types.get(k, 'date')}" for k in cols)
    out = [f"DECLARE @{table} TABLE ({decl});"]
    for i in range(0, len(rows), 500):
        out.append(f"INSERT @{table} ({', '.join(cols)}) VALUES\n" + ",\n".join(
            "(" + ", ".join(lit(r.get(k)) for k in cols) + ")" for r in rows[i:i + 500]) + ";")
    on = " AND ".join(f"t.{k}=s.{k}" for k in key)
    out.append(f"INSERT wds.{table} ({', '.join(cols)}) SELECT {', '.join('s.' + k for k in cols)} FROM @{table} s\n"
               f" WHERE NOT EXISTS (SELECT 1 FROM wds.{table} t WHERE {on});")
    out.append(f"PRINT CONCAT('inserted {table}=', @@ROWCOUNT);")
    out.append(f"IF EXISTS (SELECT 1 FROM @{table} s LEFT JOIN wds.{table} t ON {on} WHERE t.source_id IS NULL OR NOT {same(cols, types)})\n"
               f"  THROW 51000, 'Stored row differs from normalized file: wds.{table}', 1;")
    out.append(f"IF (SELECT COUNT(*) FROM wds.{table} WHERE source_id='{SRC}')<>{len(rows)}\n"
               f"  THROW 51001, 'Unexpected row count in wds.{table}', 1;")
    return out


def main():
    events = list(csv.DictReader((PROC / "policy_events.csv").open(encoding="utf-8")))
    rates = list(csv.DictReader((PROC / "fuel_excise_rates.csv").open(encoding="utf-8")))
    for e in events:
        assert e["source_id"] == SRC and not (NOT_EXPORTED & set(e))
        e.update({k: None for k in NOT_EXPORTED})
    # every referenced snapshot: event source, date evidence and effective-date evidence
    shas = sorted({e[k] for e in events for k in ("source_snapshot_sha256", "date_evidence_sha256", "effective_evidence_sha256") if e[k]}
                  | {r["source_snapshot_sha256"] for r in rates})
    where = {}
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):  # sorted by UTC stamp: the latest copy wins, as in the profile
        for r in csv.DictReader(m.open(encoding="utf-8", newline="")):
            if r["status"] == "ok":
                where[r["sha256"]] = (REPO_DIR + r["snapshot_file"], r["retrieved_at_utc"].replace("Z", ""))
    missing = [s for s in shas if s not in where]
    assert not missing, f"snapshot not in any manifest: {missing[:3]}"
    snaps = [dict(source_id=SRC, snapshot_sha256=s, raw_file_path=where[s][0], retrieved_at=where[s][1]) for s in shas]
    sql = ["-- Generated by build_loader_policy_timeline.py from processed/ and raw manifests. Do not edit.",
           "SET XACT_ABORT ON;", "SET NOCOUNT ON;", "BEGIN TRANSACTION;",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SRC}')",
           f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{SRC}','events-and-news','policy-timeline',N'https://www.normattiva.it/');",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SRC}' AND category='events-and-news' AND dataset_slug='policy-timeline' AND official_url=N'https://www.normattiva.it/')",
           "  THROW 51000, 'Stored row differs: wds.data_sources', 1;"]
    sql += block("source_snapshots", ["source_id", "snapshot_sha256", "raw_file_path", "retrieved_at"],
                 {"source_id": "varchar(64)", "snapshot_sha256": "char(64)", "raw_file_path": "nvarchar(500)", "retrieved_at": "datetime2(0)"},
                 snaps, ["source_id", "snapshot_sha256"])
    sql += block("policy_events", EV, EV_TYPES, events, ["source_id", "source_snapshot_sha256", "event_code"])
    sql += block("fuel_excise_rates", RT, RT_TYPES, rates, ["source_id", "source_snapshot_sha256", "event_code", "rate_index"])
    sql += ["COMMIT;", f"PRINT 'LOADED snapshots={len(snaps)} events={len(events)} rates={len(rates)}';", ""]
    out = HERE / "load_policy_timeline_sqlserver.sql"
    out.write_text("\n".join(sql), encoding="utf-8", newline="\n")
    print(out.name, f"snapshots={len(snaps)} events={len(events)} rates={len(rates)}")


if __name__ == "__main__":
    main()
