#!/usr/bin/env python3
"""S08 helpers for opec-decisions (no network, no database connection).

  selftest                     repeat rule v1 and month alignment on synthetic rows
  eia-loader                   writes eia_production_s08_loader.sql (not committed) from the committed, certified EIA
                               processed files of fuel-market/opec-production, read through that dataset's own loader
                               module (read only); its source replay re-derives the files from the raw EIA ZIP first
  expected <monthly> <target> [<target_v2>]
                               compares the dumps of wds.v_opec_decisions_monthly, wds.v_opec_target_vs_eia_country_month (074)
                               and wds.v_opec_target_vs_eia_country_month_v2 (075, D23: tb/d or kbd) with values computed here
                               from the S06 CSVs and the EIA CSV (independent recount)
"""
from __future__ import annotations
import csv, gzip, hashlib, sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
EIA_DIR = HERE.parents[1] / "fuel-market" / "opec-production"
TYPES = ["increase", "decrease", "level", "maintain", "extension", "compensation", "reaffirmation", "adjustment"]


def read(name):
    return list(csv.DictReader(open(HERE / "processed" / name, encoding="utf-8", newline="")))


def month(d: date) -> date:
    return d.replace(day=1)


def repeat_of(decisions):
    """repeat_rule_v1 (074): {(release_key, index): (release_key, index) of the first earlier match or None}.
    Rows need release_key, decision_index (int), decision_type, statement_text, quantity_value, unit_text,
    effective_from (strings, '' = NULL) and available (date)."""
    order = sorted(decisions, key=lambda r: (r["available"], r["release_key"], r["decision_index"]))
    out = {}
    for i, b in enumerate(order):
        hit = None
        for a in order[:i]:
            if a["decision_type"] != b["decision_type"] or not 0 <= (b["available"] - a["available"]).days <= 1:
                continue
            same_q = b["quantity_value"] != "" and Decimal(a["quantity_value"] or "NaN") == Decimal(b["quantity_value"]) \
                and a["unit_text"] == b["unit_text"] and a["effective_from"] == b["effective_from"]
            if a["statement_text"] == b["statement_text"] or same_q:
                hit = (a["release_key"], a["decision_index"])
                break
        out[(b["release_key"], b["decision_index"])] = hit
    return out


def selftest():
    d0 = date(2020, 6, 6)
    base = dict(decision_type="extension", statement_text="Agreed X", quantity_value="", unit_text="", effective_from="")
    rows = [dict(base, release_key="307-a", decision_index=1, available=d0 + timedelta(1)),
            dict(base, release_key="306-a", decision_index=1, available=d0 + timedelta(1)),
            dict(base, release_key="400-b", decision_index=1, available=d0 + timedelta(3)),          # 2 days later: new decision
            dict(base, release_key="306-a", decision_index=2, decision_type="decrease", statement_text="cut 2",
                 quantity_value="2", unit_text="mb/d", available=d0 + timedelta(1)),
            dict(base, release_key="306-a", decision_index=3, decision_type="decrease", statement_text="reduce by 2",
                 quantity_value="2.0", unit_text="mb/d", available=d0 + timedelta(1)),                # same quantity: repeat
            dict(base, release_key="306-a", decision_index=4, decision_type="decrease", statement_text="reduce by 2 more",
                 quantity_value="2", unit_text="tb/d", available=d0 + timedelta(1))]                  # other unit: not a repeat
    got = repeat_of(rows)
    assert got == {("306-a", 1): None, ("306-a", 2): None, ("306-a", 3): ("306-a", 2), ("306-a", 4): None,
                   ("307-a", 1): ("306-a", 1), ("400-b", 1): None}, got
    # a release published on the last day of a month is available, and counted, in the next month
    assert month(date(2022, 3, 31) + timedelta(1)) == date(2022, 4, 1)
    assert month(date(2024, 2, 29) + timedelta(1)) == date(2024, 3, 1)
    print("SELFTEST PASS")


def eia_loader():
    sys.path.insert(0, str(EIA_DIR))
    import json, tempfile
    import load_eia_production_sqlserver as L  # certified Category 1 module, read only
    # Source replay as L.official_source_replay(), but on decompressed content: the gzip bytes written by this machine's
    # zlib differ from the committed ones while their content is identical (finding OD-023), so the byte check cannot pass here.
    if L.digest(L.RAW / L.ORIGINAL_NAME) != L.ORIGINAL_SHA:
        raise ValueError("EIA raw ZIP SHA-256 mismatch")
    with tempfile.TemporaryDirectory(prefix="eia_s08_replay_") as d:
        L.process(L.RAW, Path(d))
        for f in ("source_quality.json", "eia_crude_production_series_all.csv.gz", "eia_crude_production_observations_all.csv.gz"):
            a, b = (L.OUT / f).read_bytes(), (Path(d) / f).read_bytes()
            if f.endswith(".gz"):
                a, b = gzip.decompress(a), gzip.decompress(b)
            if a != b:
                raise ValueError(f"EIA processed content differs from its raw replay: {f}")
    qa = json.loads((L.OUT / "source_quality.json").read_text())
    series, facts = L.source_series(), L.source_facts()
    assert len(series) == 522 and len(facts) == 117527, (len(series), len(facts))
    lit = lambda v: "NULL" if v is None else format(v, "f") if isinstance(v, Decimal) else str(v) if isinstance(v, int) else "N'" + str(v).replace("'", "''") + "'"
    src, sha = L.SOURCE_ID, L.ORIGINAL_SHA
    raw = (L.RAW / L.ORIGINAL_NAME).relative_to(L.REPO).as_posix()
    sql = ["-- Generated by s08_opec_decisions.py eia-loader from the certified EIA files of fuel-market/opec-production "
           f"(raw {sha}). S08 join tests only.", "SET XACT_ABORT ON;", "SET NOCOUNT ON;", "BEGIN TRANSACTION;",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{src}')",
           f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{src}','fuel-market','opec-production',N'{L.SOURCE_URL}');",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{src}' AND category='fuel-market' AND dataset_slug='opec-production')",
           "  THROW 51000, 'EIA source_id collides with another dataset', 1;",
           f"IF NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id='{src}' AND snapshot_sha256='{sha}')",
           f"  INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at) VALUES('{src}','{sha}',N'{raw}',NULL,NULL);",
           f"DECLARE @had int = (SELECT COUNT(*) FROM wds.oil_production_series WHERE source_id='{src}');",
           "IF @had = 0 BEGIN"]
    for table, cols, rows in (("oil_production_series", L.S_COLUMNS, series), ("oil_production", L.F_COLUMNS, facts)):
        for i in range(0, len(rows), 1000):
            sql.append(f"INSERT wds.{table}({','.join(cols)}) VALUES")
            sql.append(",\n".join("(" + ",".join(lit(v.isoformat() if isinstance(v, date) else v) for v in r) + ")" for r in rows[i:i + 1000]) + ";")
    sql.append("END;")
    sql.append(f"PRINT CONCAT('inserted eia series=', IIF(@had=0,{len(series)},0), ' facts=', IIF(@had=0,{len(facts)},0));")
    # readback: per series row count, numeric count and sum of the derived value must equal the certified CSV
    agg = {}
    for r in facts:
        a = agg.setdefault(r[2], [0, 0, Decimal(0)])
        a[0] += 1; a[1] += r[8]; a[2] += r[9] or 0
    sql.append("DECLARE @x TABLE (s varchar(90) PRIMARY KEY, n int, k int, q decimal(38,18));")
    keys = sorted(agg)
    for i in range(0, len(keys), 500):
        sql.append("INSERT @x VALUES " + ",".join(f"('{s}',{agg[s][0]},{agg[s][1]},{format(agg[s][2], 'f')})" for s in keys[i:i + 500]) + ";")
    sql += [f"IF (SELECT COUNT(*) FROM wds.oil_production_series WHERE source_id='{src}')<>{len(series)}"
            f" OR (SELECT COUNT(*) FROM wds.oil_production WHERE source_id='{src}')<>{len(facts)}"
            " THROW 51001, 'Unexpected EIA row count', 1;",
            "DECLARE @y TABLE (s varchar(90), n int, k int, q decimal(38,18));",
            "INSERT @y SELECT s, n, k, q FROM @x EXCEPT SELECT original_series_id, COUNT(*), SUM(CAST(source_is_numeric AS int)),"
            f" ISNULL(SUM(quantity_thousand_bpd_derived),0) FROM wds.oil_production WHERE source_id='{src}' GROUP BY original_series_id;",
            "IF EXISTS (SELECT 1 FROM @y) BEGIN SELECT TOP (5) y.*, z.n, z.k, z.q FROM @y y OUTER APPLY (SELECT COUNT(*) n, SUM(CAST(source_is_numeric AS int)) k,"
            f" SUM(quantity_thousand_bpd_derived) q FROM wds.oil_production WHERE source_id='{src}' AND original_series_id=y.s) z;",
            "  THROW 51002, 'Stored EIA rows differ from the certified CSV', 1; END;",
            "IF (SELECT COUNT(*) FROM wds.v_eia_opec_world_production WHERE world_thousand_bpd IS NOT NULL)<>696"
            " THROW 51003, 'EIA OPEC/World view differs from its certification (696)', 1;",
            "COMMIT;", f"PRINT 'LOADED eia series={len(series)} facts={len(facts)}';", ""]
    out = HERE / "eia_production_s08_loader.sql"
    out.write_bytes("\n".join(sql).encode("utf-8"))
    print(out.name, f"series={len(series)} facts={len(facts)} eia_raw_sha256={sha} source_cells={qa['count']['all_source_observation_cells']}",
          "sha256=" + hashlib.sha256(out.read_bytes()).hexdigest())


def expected(monthly_dump, target_dump, target_v2_dump=None):
    ev = {r["release_key"]: r for r in read("s06_market_events.csv")}
    avail = {k: date.fromisoformat(r["available_from_date"]) for k, r in ev.items()}
    dec = read("s06_market_event_decisions.csv")
    for r in dec:
        r["decision_index"] = int(r["decision_index"]); r["available"] = avail[r["release_key"]]
    rep = repeat_of(dec)
    cells = read("s06_market_event_quantities.csv")
    first, last = month(min(avail.values())), month(max(avail.values()))
    want, m = {}, first
    while m <= last:
        nxt = month(m + timedelta(32))
        inm = lambda d: m <= d < nxt
        ds = [r for r in dec if inm(r["available"])]
        fp = [r for r in ds if r["certifiable"] == "1" and rep[(r["release_key"], r["decision_index"])] is None]
        sign = lambda r: {"increase": 1, "decrease": -1}.get(r["decision_type"], 0)
        ssum = lambda u: sum((sign(r) * Decimal(r["quantity_value"]) for r in fp if r["quantity_value"] and r["unit_text"] == u), Decimal(0))
        cs = [c for c in cells if inm(avail[c["release_key"]])]
        want[m.isoformat()] = [sum(inm(a) for a in avail.values()), sum(r["certifiable"] == "1" for r in ds), len(fp),
                               sum(r["certifiable"] == "1" for r in ds) - len(fp), sum(r["certifiable"] == "0" for r in ds),
                               *[sum(r["decision_type"] == t for r in fp) for t in TYPES], ssum("mb/d"), ssum("thousand barrels per day"),
                               sum(1 for r in fp if sign(r) and (not r["quantity_value"] or r["unit_text"] not in ("mb/d", "thousand barrels per day"))),
                               sum(c["certifiable"] == "1" for c in cells if inm(avail[c["release_key"]])), sum(c["certifiable"] == "0" for c in cs)]
        m = nxt
    got = {}
    for line in open(monthly_dump, encoding="utf-8"):
        if line.strip():
            f = line.rstrip("\n").split("|")
            got[f[0]] = [int(x) for x in f[1:14]] + [Decimal(f[14]), Decimal(f[15])] + [int(x) for x in f[16:19]]
    bad = [k for k in want if got.get(k) != want[k]]
    assert len(got) == len(want) and not bad, (len(got), len(want), bad[:3], [(want[k], got.get(k)) for k in bad[:2]])
    print(f"PASS: v_opec_decisions_monthly equals the recount from the S06 CSVs for all {len(want)} months"
          f" ({first.isoformat()[:7]}..{last.isoformat()[:7]}; releases {sum(v[0] for v in want.values())},"
          f" decisions {sum(v[1] for v in want.values())}, first publications {sum(v[2] for v in want.values())})")

    eia = {}
    with gzip.open(EIA_DIR / "processed" / "eia_crude_production_observations_all.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["frequency"] == "M":
                eia[(r["geo_code"], r["period_start"])] = r
    target_check("v_opec_target_vs_eia_country_month", target_dump, cells, avail, eia, ("tb/d",))
    if target_v2_dump:
        target_check("v_opec_target_vs_eia_country_month_v2", target_v2_dump, cells, avail, eia, ("tb/d", "kbd"))


def target_check(view, dump, cells, avail, eia, units):
    """Target view: certifiable country cells, required_production / production_level, unit in `units` (074: tb/d; 075 by D23
    item 2: tb/d or kbd, the printed number unchanged), one stated month (ranges and undated headers out, D23 item 3)."""
    t = [c for c in cells if c["certifiable"] == "1" and c["entity_type"] == "country" and c["unit"] in units
         and c["measure"] in ("required_production", "production_level") and c["period_start"]
         and c["period_start"] == c["period_end"] and c["value_numeric"]]
    tkey = lambda c: (avail[c["release_key"]], c["release_key"], c["table_ref"], int(c["row"]), int(c["col"]))
    want = {}
    for c in t:
        tm = date.fromisoformat(c["period_start"] + "-01")
        known = avail[c["release_key"]] <= tm
        peers = [p for p in t if (p["country_code"], p["period_start"], p["measure"]) == (c["country_code"], c["period_start"], c["measure"])
                 and avail[p["release_key"]] <= tm]
        latest = known and max(peers, key=tkey) is c
        e = eia.get((c["country_code"], tm.isoformat()))
        val = Decimal(c["value_numeric"])
        ratio = (Decimal(e["quantity_thousand_bpd_derived"]).quantize(Decimal("0.000001")) / val).quantize(Decimal("0.000001")) \
            if e and e["source_is_numeric"] == "1" and val > 0 else None
        want[(c["release_key"], c["table_ref"], c["row"], c["col"])] = (c["country_code"], tm.isoformat(), c["measure"], val, c["unit"],
            "1" if known else "0", "1" if latest else "0",
            Decimal(e["quantity_thousand_bpd_derived"]) if e and e["source_is_numeric"] == "1" else None, ratio)
    got = {}
    for line in open(dump, encoding="utf-8"):
        if line.strip():
            rk, tr, row, col, cc, tm, meas, val, unit, kn, la, ev_, ra = line.rstrip("\n").split("|")
            got[(rk, tr, row, col)] = (cc, tm, meas, Decimal(val), unit, kn, la, None if ev_ == "-" else Decimal(ev_), None if ra == "-" else Decimal(ra))
    bad = [k for k in want if got.get(k) != want[k]]
    # the ratio is computed in SQL with decimal arithmetic; allow 1e-6 on it only
    bad = [k for k in bad if not (got.get(k) and got[k][:8] == want[k][:8] and got[k][8] is not None and want[k][8] is not None
                                 and abs(got[k][8] - want[k][8]) <= Decimal("0.000001"))]
    assert len(got) == len(want) and not bad, (view, len(got), len(want), bad[:3], [(want[k], got.get(k)) for k in bad[:2]])
    by_unit = {u: sum(v[4] == u for v in want.values()) for u in units}
    print(f"PASS: {view} equals the recount from the S06 and EIA CSVs for all {len(want)} target cells"
          f" (by printed unit: {', '.join(f'{u} {n}' for u, n in by_unit.items())}; with an EIA value: {sum(v[7] is not None for v in want.values())};"
          f" latest known at month start: {sum(v[6] == '1' for v in want.values())})")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "selftest":
        selftest()
    elif cmd == "eia-loader":
        eia_loader()
    elif cmd == "expected" and len(sys.argv) in (4, 5):
        selftest(); expected(*sys.argv[2:])
    else:
        sys.exit(__doc__)
