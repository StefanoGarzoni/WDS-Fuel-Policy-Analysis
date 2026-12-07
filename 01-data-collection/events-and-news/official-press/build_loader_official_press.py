"""S07: generate load_official_press_sqlserver.sql from the S06 exports in processed/ (offline, deterministic).

usage: python -I build_loader_official_press.py
Same pattern as ../eu-sanctions/build_loader_eu_sanctions.py (read, never changed). The inputs must be the S06 exports
whose SHA-256 are recorded in processed/s06_quality_report.json; every snapshot row must be an ok row of a committed
raw manifest with the same file, SHA-256, bytes and retrieval time. The loader runs in one transaction: it registers
the source, inserts missing rows into wds.source_snapshots (001), wds.news_snapshot_lineage, wds.news_events,
wds.news_event_act_links and wds.news_event_relevance (071) for this source only, then compares every stored row with
the exports (binary collation + DATALENGTH, NULL-safe; an empty CSV field is NULL) and THROWs on any difference or
unexpected count. A second run inserts nothing. Rows of other sources and wds.policy_events are never written. The
generated file is not committed; its SHA-256 is printed and recorded in processed/S07_SQL_RUN.log.
"""
import csv, hashlib, io, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROC, RAW = HERE / "processed", HERE / "raw"
SRC = "EVENTS_AND_NEWS__OFFICIAL_PRESS"
URL = "https://www.mimit.gov.it/it/notizie-stampa"  # as in database/source_catalog.csv
REPO_DIR = "01-data-collection/events-and-news/official-press/raw/"
COUNTS = {"news_events.csv": 1799, "news_event_act_links.csv": 7, "news_event_relevance.csv": 3598, "source_snapshots.csv": 1889}

SNAP = {"source_id": "varchar(64)", "snapshot_sha256": "char(64)", "raw_file_path": "nvarchar(500)", "retrieved_at": "datetime2(0)"}
LIN = {"source_id": "varchar(64)", "snapshot_sha256": "char(64)", "url": "nvarchar(1024)", "kind": "varchar(16)", "bytes": "bigint",
       "snapshot_manifest": "nvarchar(256)", "release_tag": "nvarchar(128)", "release_asset_name": "nvarchar(256)",
       "release_asset_id": "bigint", "release_asset_sha256": "char(64)"}
EV = {"source_id": "varchar(64)", "source_snapshot_sha256": "char(64)", "publisher": "nvarchar(128)", "publisher_country": "char(2)",
      "item_url": "nvarchar(400)", "source_item_id": "int", "title": "nvarchar(1024)", "body_text": "nvarchar(max)",
      "body_utf8_valid": "bit", "section": "nvarchar(128)", "tags": "nvarchar(512)", "attachment_urls": "nvarchar(max)",
      "published_text": "nvarchar(64)", "published_date": "date", "published_at_source": "varchar(32)",
      "published_at_precision": "varchar(8)", "available_from_date": "date", "modified_text": "nvarchar(64)",
      "modified_at_source": "varchar(32)", "listing_date": "date", "listing_snapshot_sha256": "char(64)", "event_date": "date",
      "event_date_status": "varchar(32)", "event_date_quoted": "nvarchar(256)", "event_date_rule_version": "varchar(32)",
      "snapshot_file": "nvarchar(500)"}
LK = {"source_id": "varchar(64)", "source_snapshot_sha256": "char(64)", "item_url": "nvarchar(400)", "citation_where": "varchar(16)",
      "citation_kind": "varchar(16)", "quoted_text": "nvarchar(512)", "act_key": "varchar(64)", "match_basis": "varchar(64)",
      "linked_source_id": "varchar(64)", "linked_source_snapshot_sha256": "char(64)", "linked_event_code": "varchar(128)",
      "linked_event_title": "nvarchar(1024)", "link_status": "varchar(16)", "evidence_basis": "varchar(64)", "evidence": "nvarchar(max)"}
RL = {"source_id": "varchar(64)", "source_snapshot_sha256": "char(64)", "item_url": "nvarchar(400)", "rule_version": "varchar(32)",
      "rule_file_sha256": "char(64)", "is_adopted_rule": "bit", "relevance_class": "varchar(16)", "fuel_terms": "nvarchar(512)",
      "ignored_fuel_terms": "nvarchar(512)", "energy_terms": "nvarchar(512)", "energy_terms_body_only": "nvarchar(512)",
      "matched_in": "varchar(32)", "exclusion_reason": "nvarchar(256)", "owner_review": "varchar(32)"}
TEXT = ("n", "var", "char")


def lit(v):
    return "NULL" if v is None or v == "" else "N'" + v.replace("'", "''") + "'"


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
            "(" + ", ".join(lit(r[k]) for k in cols) + ")" for r in rows[i:i + chunk]) + ";")
    on = " AND ".join(f"t.{k}=s.{k}" for k in key)
    out.append(f"INSERT wds.{table} ({', '.join(cols)}) SELECT {', '.join('s.' + k for k in cols)} FROM @{table} s\n"
               f" WHERE NOT EXISTS (SELECT 1 FROM wds.{table} t WHERE {on});")
    out.append(f"PRINT CONCAT('inserted {table}=', @@ROWCOUNT);")
    out.append(f"IF EXISTS (SELECT 1 FROM @{table} s LEFT JOIN wds.{table} t ON {on} WHERE t.source_id IS NULL OR NOT {same(types)})\n"
               f"  THROW 51000, 'Stored row differs from normalized file: wds.{table}', 1;")
    out.append(f"IF (SELECT COUNT(*) FROM wds.{table} WHERE source_id='{SRC}')<>{len(rows)}\n"
               f"  THROW 51001, 'Unexpected row count in wds.{table}', 1;")
    return out


def main():
    csv.field_size_limit(10 ** 9)
    s06 = json.loads((PROC / "s06_quality_report.json").read_text(encoding="utf-8"))
    assert s06["result"] == "CHECKS: PASS" and not s06["failed"], s06["result"]
    data = {}
    for name, n in COUNTS.items():
        raw = (PROC / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == s06["outputs"][name]["sha256"], f"{name} is not the S06 export"
        data[name] = list(csv.DictReader(io.StringIO(raw.decode("utf-8"), newline="")))
        assert len(data[name]) == n == s06["outputs"][name]["rows"], (name, len(data[name]))
    events, links, rel, snaps = (data[k] for k in COUNTS)
    for rows, types in ((events, EV), (links, LK), (rel, RL)):
        assert all(r["source_id"] == SRC and set(r) == set(types) for r in rows)
    assert all(r["source_id"] == SRC and set(r) == set(SNAP) | set(LIN) | {"published_at"} and r["published_at"] == "" for r in snaps)
    for rows in data.values():  # sqlcmd would read these as scripting variables, commands or batch ends inside a literal
        for r in rows:
            for v in r.values():
                assert "$(" not in v and not any(re.fullmatch(r"(?i)\s*(go\b.*|:.*|!!.*)", ln) for ln in v.split("\n")), v[:80]
    ok = {}
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        for r in csv.DictReader(m.open(encoding="utf-8", newline="")):
            if r["status"] == "ok":
                ok[r["sha256"]] = (REPO_DIR + r["snapshot_file"], r["retrieved_at_utc"].replace("Z", ""), r["bytes"], m.name, r["url"], r["kind"])
    for r in snaps:  # every registered snapshot is a committed manifest row with the same file, time, size, manifest, URL and kind
        assert ok.get(r["snapshot_sha256"]) == (r["raw_file_path"], r["retrieved_at"], r["bytes"], r["snapshot_manifest"], r["url"], r["kind"]), r["snapshot_sha256"]
    sql = ["-- Generated by build_loader_official_press.py from the S06 exports in processed/. Do not edit.",
           "SET XACT_ABORT ON;", "SET NOCOUNT ON;", "SET QUOTED_IDENTIFIER ON;", "BEGIN TRANSACTION;",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SRC}')",
           f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{SRC}','events-and-news','official-press',N'{URL}');",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SRC}' AND category='events-and-news' AND dataset_slug='official-press' AND official_url=N'{URL}')",
           "  THROW 51000, 'Stored row differs: wds.data_sources', 1;"]
    sql += block("source_snapshots", SNAP, snaps, ["source_id", "snapshot_sha256"])
    sql += block("news_snapshot_lineage", LIN, snaps, ["source_id", "snapshot_sha256"])
    sql += block("news_events", EV, events, ["source_id", "source_snapshot_sha256", "item_url"], chunk=20)
    sql += block("news_event_act_links", LK, links, ["source_id", "source_snapshot_sha256", "item_url", "act_key", "linked_source_id", "linked_event_code"])
    sql += block("news_event_relevance", RL, rel, ["source_id", "source_snapshot_sha256", "item_url", "rule_version"])
    sql += ["IF EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id='" + SRC + "')",
            "  THROW 51002, 'official-press must not write wds.policy_events', 1;",
            "COMMIT;", f"PRINT 'LOADED snapshots={len(snaps)} events={len(events)} links={len(links)} relevance={len(rel)}';", ""]
    out = HERE / "load_official_press_sqlserver.sql"
    out.write_bytes("\n".join(sql).encode("utf-8"))
    print(out.name, f"snapshots={len(snaps)} events={len(events)} links={len(links)} relevance={len(rel)}",
          "sha256=" + hashlib.sha256(out.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
