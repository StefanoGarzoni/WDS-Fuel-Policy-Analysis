"""S07: generate load_eu_sanctions_sqlserver.sql from processed/ and the raw manifests (offline, deterministic).

usage: python -I build_loader_eu_sanctions.py
Same pattern as policy-timeline/build_loader_policy_timeline.py. The loader runs in one transaction: it registers the
source and every referenced snapshot, inserts missing rows into wds.policy_events (049), wds.sanction_energy_provisions
and wds.sanction_act_regimes (070) for this source only, then compares every stored row with the normalized files
(binary collation, NULL-safe) and THROWs on any difference or unexpected count. A second run inserts nothing.
Rows of other sources are never touched. The generated file (about 20 MB, the full provision texts) is not
committed: rebuild it with this script; its SHA-256 is printed and recorded in processed/S07_SQL_RUN.log.
"""
import csv, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, PROC = HERE / "raw", HERE / "processed"
SRC = "EVENTS_AND_NEWS__EU_SANCTIONS"
URL = "https://eur-lex.europa.eu/eli/reg/2014/833/oj/eng"  # as in database/source_catalog.csv
REPO_DIR = "01-data-collection/events-and-news/eu-sanctions/raw/"
EV = ["source_id", "source_snapshot_sha256", "event_code", "program_code", "event_type", "event_title", "event_url",
      "document_date", "announced_date", "enacted_date", "effective_date", "gazette_publication_date",
      "site_publication_date", "mimit_list_date", "public_known_date", "public_date_basis", "date_evidence_sha256",
      "effective_evidence_sha256"]
NOT_EXPORTED = {"program_code", "site_publication_date", "mimit_list_date"}  # no evidence for this source: NULL
EV_TYPES = {"source_id": "varchar(64)", "source_snapshot_sha256": "char(64)", "event_code": "varchar(128)",
            "program_code": "varchar(128)", "event_type": "varchar(64)", "event_title": "nvarchar(1024)",
            "event_url": "nvarchar(1024)", "public_date_basis": "varchar(32)", "date_evidence_sha256": "char(64)",
            "effective_evidence_sha256": "char(64)"}
PR = ["source_id", "source_snapshot_sha256", "event_code", "provision_ref", "measure_type", "product_terms", "cn_codes",
      "dated_phrases", "application_date", "application_date_phrase", "transition_end_date", "transition_end_date_phrase",
      "quoted_text"]
PR_TYPES = {"source_id": "varchar(64)", "source_snapshot_sha256": "char(64)", "event_code": "varchar(128)",
            "provision_ref": "varchar(64)", "measure_type": "varchar(128)", "product_terms": "nvarchar(512)",
            "cn_codes": "nvarchar(1024)", "dated_phrases": "nvarchar(4000)", "application_date_phrase": "nvarchar(512)",
            "transition_end_date_phrase": "nvarchar(512)", "quoted_text": "nvarchar(max)"}
RG = ["source_id", "source_snapshot_sha256", "event_code", "regime", "is_principal", "basis"]
RG_TYPES = {"source_id": "varchar(64)", "source_snapshot_sha256": "char(64)", "event_code": "varchar(128)",
            "regime": "varchar(16)", "is_principal": "bit", "basis": "varchar(32)"}
TEXT = ("n", "var", "char")


def lit(v):
    return "NULL" if v is None or v == "" else "N'" + v.replace("'", "''") + "'"


def same(cols, types, a="s", b="t"):
    # NULL-safe, binary comparison of every column (INTERSECT treats NULLs as equal). Text columns also compare
    # DATALENGTH: SQL Server string equality ignores trailing spaces (S07 negative check 1, 2026-12-04)
    def c(x, col):
        return (f"{x}.{col} COLLATE Latin1_General_BIN2, DATALENGTH({x}.{col})" if types.get(col, "date").startswith(TEXT)
                else f"{x}.{col}")
    return f"EXISTS (SELECT {', '.join(c(a, k) for k in cols)} INTERSECT SELECT {', '.join(c(b, k) for k in cols)})"


def block(table, cols, types, rows, key, chunk=500):
    decl = ", ".join(f"{k} {types.get(k, 'date')}" for k in cols)
    out = [f"DECLARE @{table} TABLE ({decl});"]
    for i in range(0, len(rows), chunk):
        out.append(f"INSERT @{table} ({', '.join(cols)}) VALUES\n" + ",\n".join(
            "(" + ", ".join(lit(r.get(k)) for k in cols) + ")" for r in rows[i:i + chunk]) + ";")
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
    csv.field_size_limit(10 ** 9)
    read = lambda n: list(csv.DictReader((PROC / n).open(encoding="utf-8", newline="")))
    events, provs, regimes = read("policy_events.csv"), read("sanction_energy_provisions.csv"), read("sanction_act_regimes.csv")
    assert (len(events), len(provs), len(regimes)) == (307, 466, 310), (len(events), len(provs), len(regimes))
    for e in events:
        assert e["source_id"] == SRC and not (NOT_EXPORTED & set(e))
        e.update({k: None for k in NOT_EXPORTED})
    assert all(r["source_id"] == SRC for r in provs + regimes)
    shas = sorted({e[k] for e in events for k in ("source_snapshot_sha256", "date_evidence_sha256", "effective_evidence_sha256") if e[k]}
                  | {r["source_snapshot_sha256"] for r in provs + regimes})
    where = {}
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):  # sorted by UTC stamp: the latest copy wins, as in the profile
        for r in csv.DictReader(m.open(encoding="utf-8", newline="")):
            if r["status"] == "ok":
                where[r["sha256"]] = (REPO_DIR + r["snapshot_file"], r["retrieved_at_utc"].replace("Z", ""))
    missing = [s for s in shas if s not in where]
    assert not missing, f"snapshot not in any manifest: {missing[:3]}"
    for s in shas:  # the registered bytes are the stored bytes
        assert hashlib.sha256((HERE.parent.parent.parent / where[s][0]).read_bytes()).hexdigest() == s, where[s][0]
    snaps = [dict(source_id=SRC, snapshot_sha256=s, raw_file_path=where[s][0], retrieved_at=where[s][1]) for s in shas]
    sql = ["-- Generated by build_loader_eu_sanctions.py from processed/ and raw manifests. Do not edit.",
           "SET XACT_ABORT ON;", "SET NOCOUNT ON;", "SET QUOTED_IDENTIFIER ON;", "BEGIN TRANSACTION;",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SRC}')",
           f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{SRC}','events-and-news','eu-sanctions',N'{URL}');",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SRC}' AND category='events-and-news' AND dataset_slug='eu-sanctions' AND official_url=N'{URL}')",
           "  THROW 51000, 'Stored row differs: wds.data_sources', 1;"]
    sql += block("source_snapshots", ["source_id", "snapshot_sha256", "raw_file_path", "retrieved_at"],
                 {"source_id": "varchar(64)", "snapshot_sha256": "char(64)", "raw_file_path": "nvarchar(500)", "retrieved_at": "datetime2(0)"},
                 snaps, ["source_id", "snapshot_sha256"])
    sql += block("policy_events", EV, EV_TYPES, events, ["source_id", "source_snapshot_sha256", "event_code"])
    sql += block("sanction_energy_provisions", PR, PR_TYPES, provs, ["source_id", "source_snapshot_sha256", "event_code", "provision_ref"], chunk=20)
    sql += block("sanction_act_regimes", RG, RG_TYPES, regimes, ["source_id", "source_snapshot_sha256", "event_code", "regime"])
    sql += ["COMMIT;", f"PRINT 'LOADED snapshots={len(snaps)} events={len(events)} provisions={len(provs)} regimes={len(regimes)}';", ""]
    out = HERE / "load_eu_sanctions_sqlserver.sql"
    out.write_bytes("\n".join(sql).encode("utf-8"))
    print(out.name, f"snapshots={len(snaps)} events={len(events)} provisions={len(provs)} regimes={len(regimes)}",
          "sha256=" + hashlib.sha256(out.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
