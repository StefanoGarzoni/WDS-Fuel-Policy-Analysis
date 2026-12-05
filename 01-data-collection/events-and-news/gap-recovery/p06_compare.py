"""P06 exact readback: every stored post-S09 row against its CSV, every column (offline helper for run_p06_sql.sh).

usage: python -I p06_compare.py query <spec>            print the SELECT for sqlcmd (-h -1 -s "|" -W)
       python -I p06_compare.py check-pt-mase <sql_out> | check-eus-g6 <sql_out>   cross-source join outputs
       python -I p06_compare.py check <spec> <sql_out>  compare the sqlcmd output with the CSV, exit 1 on any difference
       python -I p06_compare.py selftest
Columns are read back as: 'raw' (ASCII codes, hashes, numbers as text), 'date' (yyyy-mm-dd) or 'text' (nvarchar,
compared by SHA-256 of its UTF-16LE bytes, so long or '|'-containing values are exact). NULL prints as '-', which
matches an empty CSV cell (the loaders write '' as NULL). Rows are matched by the table key; counts must be equal.
"""
import csv, hashlib, sys
from pathlib import Path

csv.field_size_limit(2**31 - 1)
HERE = Path(__file__).resolve().parent
EVT = [("source_id", "raw"), ("source_snapshot_sha256", "raw"), ("event_code", "raw"), ("event_type", "raw"),
       ("event_title", "text"), ("event_url", "text"), ("document_date", "date"), ("announced_date", "date"),
       ("enacted_date", "date"), ("effective_date", "date"), ("gazette_publication_date", "date"),
       ("public_known_date", "date"), ("public_date_basis", "raw"), ("date_evidence_sha256", "raw"),
       ("effective_evidence_sha256", "raw")]
SPECS = {
    "pt_events": ("wds.policy_events", "EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY",
                  "../policy-timeline/gap-recovery/gr_policy_events.csv", EVT, 3),
    "pt_rates": ("wds.fuel_excise_rates", "EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY",
                 "../policy-timeline/gap-recovery/gr_fuel_excise_rates.csv",
                 [("source_id", "raw"), ("source_snapshot_sha256", "raw"), ("event_code", "raw"), ("rate_index", "raw"),
                  ("rate_value_as_printed", "text"), ("rate_unit_as_printed", "text"), ("context_as_printed", "text")], 4),
    "eus_by_reference": ("wds.sanction_energy_provisions_by_reference", "EVENTS_AND_NEWS__EU_SANCTIONS",
                         "../eu-sanctions/gap-recovery/gr_sanction_energy_provisions.csv",
                         [("source_id", "raw"), ("source_snapshot_sha256", "raw"), ("event_code", "raw"), ("provision_ref", "raw"),
                          ("measure_type", "raw"), ("product_terms", "text"), ("cn_codes", "text"), ("dated_phrases", "text"),
                          ("application_date", "date"), ("application_date_phrase", "text"), ("transition_end_date", "date"),
                          ("transition_end_date_phrase", "text"), ("quoted_text", "text"), ("product_terms_basis", "text")], 4),
}


def expr(col, kind):
    if kind == "date":
        return f"ISNULL(CONVERT(varchar(10),{col},23),'-')"
    if kind == "text":
        return f"ISNULL(LOWER(CONVERT(char(64),HASHBYTES('SHA2_256',{col}),2)),'-')"
    return f"ISNULL(CONVERT(varchar(256),{col}),'-')"


def query(spec):
    table, src, _, cols, nkey = SPECS[spec]
    return (f"SET NOCOUNT ON; SELECT {', '.join(expr(c, k) for c, k in cols)} FROM {table} WHERE source_id='{src}' "
            f"ORDER BY {', '.join(c for c, _ in cols[:nkey])}")


def expected(row, cols):
    out = []
    for c, k in cols:
        v = row[c]
        out.append("-" if v == "" else hashlib.sha256(v.encode("utf-16-le")).hexdigest() if k == "text" else v)
    return tuple(out)


def compare(spec, sql_lines, csv_rows):
    _, _, _, cols, nkey = SPECS[spec]
    want = {}
    for r in csv_rows:
        e = expected(r, cols)
        assert e[:nkey] not in want, f"duplicate key in CSV {e[:nkey]}"
        want[e[:nkey]] = e
    got = {}
    for line in sql_lines:
        if not line.strip():
            continue
        g = tuple(line.rstrip("\r\n").split("|"))
        assert len(g) == len(cols), f"column count {len(g)} != {len(cols)}: {line[:120]}"
        assert g[:nkey] not in got, f"duplicate key in SQL {g[:nkey]}"
        got[g[:nkey]] = g
    diff = [k for k in want.keys() | got.keys() if want.get(k) != got.get(k)]
    return len(want), len(got), sorted(diff)[:5]


def check(spec, path):
    rows = list(csv.DictReader((HERE / SPECS[spec][2]).open(encoding="utf-8", newline="")))
    n_csv, n_sql, diff = compare(spec, open(path, encoding="utf-8").readlines(), rows)
    ok = n_csv == n_sql and not diff
    print(f"{'PASS' if ok else 'FAIL'}: readback {spec}: {n_sql} stored rows vs {n_csv} CSV rows, every column"
          + ("" if ok else f"; differing keys {diff}"))
    return 0 if ok else 1


def lines(path):
    return [tuple(l.rstrip("\r\n").split("|")) for l in open(path, encoding="utf-8") if l.strip()]


def dec(v):
    from decimal import Decimal
    return Decimal(v) if v not in ("", "-") else ""


def act(code):  # same act key as 069's v_policy_timeline_monthly_excise: LEFT(event_code, CHARINDEX(':', event_code, 4) - 1)
    return ":".join(code.split(":")[:2])


def pt_mase_expected(events, months):
    """(period_start, fuel) -> (post-S09 acts published before the month, their last publication date or '-',
    v1 + post-S09 distinct acts published before the month); excise change/reduction events only, publication date only."""
    ex = [e for e in events if e["event_type"] in ("excise_rate_change", "excise_rate_reduction")]
    out = {}
    for m, fuel in months:
        before = [e for e in ex if e["public_known_date"] < m]
        gr = [e for e in before if e["source_id"].endswith("_GAP_RECOVERY")]
        out[(m, fuel)] = (str(len({act(e["event_code"]) for e in gr})), max((e["public_known_date"] for e in gr), default="-"),
                          str(len({act(e["event_code"]) for e in before})))
    return out


def check_pt_mase(path):
    rd = lambda p: list(csv.DictReader((HERE / p).open(encoding="utf-8", newline="")))
    events = rd("../policy-timeline/processed/policy_events.csv") + rd("../policy-timeline/gap-recovery/gr_policy_events.csv")
    months = [(r["date"], r["fuel_type"]) for r in rd("../../fuel-market/mase-monthly-prices/processed/fuel_prices_monthly_all.csv")]
    want = pt_mase_expected(events, months)
    got = {g[:2]: g[2:] for g in lines(path)}
    diff = sorted(k for k in want.keys() | got.keys() if want.get(k) != got.get(k))
    ok = not diff and len(got) == 740
    print(f"{'PASS' if ok else 'FAIL'}: MASE monthly x policy-timeline v1 + post-S09 acts, {len(got)} rows equal to the CSVs"
          f" (months with a post-S09 act published before: {sum(v[0] != '0' for v in got.values())})" + ("" if ok else f"; {diff[:5]}"))
    return 0 if ok else 1


def check_eus_g6(path):
    want = {}
    for r in csv.DictReader((HERE / "../eu-sanctions/gap-recovery/eus_g6_refined_join.csv").open(encoding="utf-8", newline="")):
        v = list(r.values())
        want[(r["event_code"], r["series"], r["product"])] = tuple(v[:7] + [dec(v[7]), v[8], v[9], dec(v[10]), v[11]])
    got = {}
    for g in lines(path):
        got[(g[0], g[3], g[4])] = tuple(list(g[:7]) + [dec(g[7]), g[8], g[9], dec(g[10]), g[11]])
    diff = sorted(k for k in want.keys() | got.keys() if want.get(k) != got.get(k))
    ok = not diff and len(got) == len(want) == 1228
    print(f"{'PASS' if ok else 'FAIL'}: EUS-G6 join computed in SQL from wds.policy_events x CIF Med quotes equals"
          f" eus_g6_refined_join.csv, {len(got)} rows (leakage-safe values: {sum(v[7] != '' for v in got.values())})"
          + ("" if ok else f"; {diff[:5]}"))
    return 0 if ok else 1


def selftest():
    ev = [dict(source_id="EVENTS_AND_NEWS__POLICY_TIMELINE", event_code="IT:A:1.1", event_type="excise_rate_change", public_known_date="2000-01-15"),
          dict(source_id="EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY", event_code="IT:A:1.1:v1", event_type="excise_rate_change", public_known_date="2000-01-15"),
          dict(source_id="EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY", event_code="IT:B:2.1:v1", event_type="excise_base_act_provision", public_known_date="1999-01-01")]
    e = pt_mase_expected(ev, [("2000-01-01", "petrol"), ("2000-02-01", "petrol")])
    assert e == {("2000-01-01", "petrol"): ("0", "-", "0"), ("2000-02-01", "petrol"): ("1", "2000-01-15", "1")}, e  # one act, not two
    assert dec("0.205000") == dec("0.205") and dec("") == ""
    cols = SPECS["pt_rates"][3]
    row = dict(source_id="S", source_snapshot_sha256="h", event_code="E", rate_index="1", rate_value_as_printed="lire 1|2",
               rate_unit_as_printed="litro", context_as_printed="")
    line = "|".join(expected(row, cols))
    assert line.count("|") == 6 and line.endswith("|-"), line  # '|' inside a text value is hashed, '' is NULL
    assert compare("pt_rates", [line + "\n"], [row]) == (1, 1, [])
    bad = line.replace(expected(row, cols)[5], hashlib.sha256("litro ".encode("utf-16-le")).hexdigest())
    assert compare("pt_rates", [bad], [row])[2] == [("S", "h", "E", "1")], "a trailing space must differ"
    assert compare("pt_rates", [], [row])[:2] == (1, 0)
    assert "HASHBYTES('SHA2_256',context_as_printed)" in query("pt_rates") and "ORDER BY source_id" in query("pt_rates")
    print("SELFTEST PASS")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["query"]:
        print(query(a[1]))
    elif a[:1] == ["check"]:
        sys.exit(check(a[1], a[2]))
    elif a[:1] == ["check-pt-mase"]:
        sys.exit(check_pt_mase(a[1]))
    elif a[:1] == ["check-eus-g6"]:
        sys.exit(check_eus_g6(a[1]))
    else:
        selftest()
