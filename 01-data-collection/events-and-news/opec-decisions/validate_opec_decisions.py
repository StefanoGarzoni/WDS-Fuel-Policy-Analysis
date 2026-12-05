"""S05 quality checks for opec-decisions (D18, D19, D20). No network access, no database write.

usage: python -P validate_opec_decisions.py run | selftest      (imports parse_opec_decisions.py, which needs PyMuPDF)
Inputs: the local snapshot (hash-checked through the manifests) and processed/s04_*. Outputs processed/s05_*:
  s05_table_rows.csv        each production table row as read at S04 (row label, numbers in column order, reading)
  s05_table_checks.csv      per table: reading method, unit, stated totals and row identities checked / rounding / failed,
                            cross-table agreement, usability (D20: a transcribed table failing its sums is not used)
  s05_sequence_gap_review.csv  each missing meeting number (OD-008): where (if anywhere) the number appears in saved texts
  s05_date_checks.csv       event_date_rule_v1 per release: lag to publication, window, phrase present in the intro
  s05_quality_report.json   counts and HARD CHECKS
Fidelity test (OD-010): the S04 cells are checked against what the documents state about themselves (stated totals,
row identities a + b = c, declared checks of transcribed tables), not against a second reading by the same reader.
Tolerance (D20 item 3): 3 tb/d, or 3,000 in tables printed in b/d; within it a difference is source rounding (OD-014).
HARD CHECKS (exit 1 if any fails): snapshot hashes, unique release keys, three publication dates agree, every table
classified and every production table with cells, event dates inside the rule window. Sum failures are findings.
"""
import csv, hashlib, importlib.util, json, re, sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, PROC = HERE / "raw", HERE / "processed"
_spec = importlib.util.spec_from_file_location("p04", HERE / "parse_opec_decisions.py")
p04 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(p04)
num = p04.num
TOTAL = re.compile(r"^(total|opec|non-?opec|non‐opec|opec\+)", re.I)
TEXT_READ = ("html_cells", "pdf_words")


def arithmetic(rows):
    """Stated totals vs sums of the rows above them; row identity a + b = c (or a - b = c) for 3-number rows.
    rows: [(label, [value or None by column])]. A block of total rows follows its country rows (OPEC first, then
    non-OPEC, then the grand total), so each total is matched against the whole block, every prefix, every suffix and
    the sum of all earlier totals of the table."""
    res, block, group, earlier = [], [], [], []
    for label, vals in rows:
        if TOTAL.match(label.strip()):
            for j, v in enumerate(vals):
                col = [x[j] if len(x) > j else None for x in block]
                cands = {}
                if col and None not in col:
                    for k in range(1, len(col) + 1):
                        cands.setdefault(sum(col[:k]), f"first {k} rows")
                        cands.setdefault(sum(col[-k:]), f"last {k} rows")
                prev = [g[j] for g in earlier if len(g) > j and g[j] is not None]
                if len(prev) >= 2:
                    cands.setdefault(sum(prev), "earlier totals")
                if v is not None and cands:
                    hit = next((d for c, d in cands.items() if abs(c - v) < 0.5), "")
                    near = min(cands, key=lambda c: abs(c - v))
                    res.append({"check": "total", "row_label": label, "col": j, "stated": v, "computed": v if hit else near})
            group.append(vals); earlier.append(vals)
        else:
            if group:
                block, group = [], []
            block.append(vals)
        if len(vals) == 3 and None not in vals:
            a, b, c = vals
            res.append({"check": "identity", "row_label": label, "col": "", "stated": c,
                        "computed": a + b if abs(a + b - c) <= abs(a - b - c) else a - b})
    return res


def declared(spec, rows, prev):
    """Checks declared for a transcribed table (IMAGE_TRANSCRIPTIONS checks column), on [(label, [value or None])]:
    totals | colsum (row 'Total' = column sums) | rowsum(t;f-l) (column t = sum of columns f..l) |
    ident(a;b;c) (a + b = c) | inc(release_key) (column 1 = that table's last value for the label + column 0).
    Empty or non-numeric cells ('-', 'na.') count as 0 in sums."""
    res = []
    body = [(l, v) for l, v in rows if not TOTAL.match(l)]
    z = lambda v, j: (v[j] if len(v) > j and v[j] is not None else 0)
    for part in filter(None, spec.split("+")):
        if part == "none":
            continue
        if part == "totals":
            res += [r for r in arithmetic(rows) if r["check"] == "total"]
        elif part == "colsum":
            for l, v in rows:
                if l == "Total":
                    res += [{"check": "total", "row_label": l, "col": j, "stated": s, "computed": sum(z(b, j) for _, b in body)}
                            for j, s in enumerate(v) if s is not None]
        elif m := re.fullmatch(r"rowsum\((\d+);(\d+)-(\d+)\)", part):
            t, f, la = map(int, m.groups())
            res += [{"check": "total", "row_label": l, "col": t, "stated": v[t], "computed": sum(z(v, j) for j in range(f, la + 1))}
                    for l, v in rows if len(v) > t and v[t] is not None]
        elif m := re.fullmatch(r"ident\((\d+);(\d+);(\d+)\)", part):
            a, b, c = map(int, m.groups())
            res += [{"check": "identity", "row_label": l, "col": c, "stated": v[c], "computed": v[a] + v[b]}
                    for l, v in body if None not in (v[a], v[b], v[c])]
        elif m := re.fullmatch(r"inc\(([^)]+)\)", part):
            base = {l: [x for x in v if x is not None][-1] for l, v in prev[m.group(1)] if any(x is not None for x in v)}
            res += [{"check": "identity", "row_label": l, "col": 1, "stated": v[1], "computed": base[l] + v[0]}
                    for l, v in body if l in base and None not in v[:2]]
        else:
            raise ValueError(f"unknown check {part}")
    return res


def classify(res, tol, flagged):
    """Split check results into ok / rounding (|difference| <= tol) / failed; failures on flagged rows are kept apart."""
    out = defaultdict(list)
    for r in res:
        d = abs(r["stated"] - r["computed"])
        kind = "ok" if d < 0.5 else ("rounding" if d <= tol else ("failed_flagged" if r["row_label"] in flagged else "failed"))
        out[(r["check"], kind)].append(f"{r['row_label']} col{r['col']}: stated {r['stated']:g} vs {r['computed']:g}")
    return out


def run():
    sys.stdout.reconfigure(encoding="utf-8")
    man = p04.manifest_files()
    bad_hash = sum(hashlib.sha256((RAW / rel).read_bytes()).hexdigest() != r["sha256"] for rel, r in man.items())
    releases = list(csv.DictReader((PROC / "s04_releases.csv").open(encoding="utf-8")))
    tables = list(csv.DictReader((PROC / "s04_tables.csv").open(encoding="utf-8")))
    cells = defaultdict(list)
    for c in csv.DictReader((PROC / "s04_table_cells.csv").open(encoding="utf-8")):
        cells[(c["release_key"], c["table_ref"])].append(c)
    specs = {}
    for r in csv.DictReader(p04.TRANSCRIPTIONS.open(encoding="utf-8")):
        specs[(r["release_key"], r["table_ref"])] = r["checks"]

    grids, readings = {}, {}
    for key, cs in cells.items():  # [(label, [value or None by column])] in printed row order
        width = max(int(c["col"]) for c in cs) + 1
        rows = {}
        for c in sorted(cs, key=lambda c: (int(c["row"]), int(c["col"]))):
            rows.setdefault((int(c["row"]), c["row_label"]), [None] * width)[int(c["col"])] = num(c["value_text"])
        grids[key] = [(l, v) for (_, l), v in sorted(rows.items())]
        readings[key] = sorted({c["reading"] for c in cs})
    by_release = {k[0]: g for k, g in grids.items()}

    row_out, check_out = [], []
    for t in tables:
        key = (t["release_key"], t["table_ref"])
        if key not in cells:
            continue
        cs = cells[key]
        seen = {}
        for c in sorted(cs, key=lambda c: (int(c["row"]), int(c["col"]))):
            seen.setdefault((int(c["row"]), c["row_label"]), []).append(c)
        for (ri, label), grp in seen.items():
            row_out.append({"release_key": t["release_key"], "table_ref": t["table_ref"], "row_label": label,
                            "numbers": " | ".join(f"col{c['col']}={c['value_text']}" for c in grp), "reading": grp[0]["reading"], "flag": grp[0]["flag"]})
        spec = specs.get(key, "")
        res = declared(spec, grids[key], by_release) if spec else arithmetic(grids[key])
        tol = 3000 if t["unit"] == "b/d" else 3
        flagged = {c["row_label"] for c in cs if c["flag"]}
        cl = classify(res, tol, flagged)
        n = lambda check, kind: len(cl[(check, kind)])
        failed = n("total", "failed") + n("identity", "failed")
        checked = len(res)
        check_out.append({"release_key": t["release_key"], "table_ref": t["table_ref"], "format": t["format"], "table_role": t["table_role"],
                          "reading": "+".join(readings[key]), "unit": t["unit"], "unit_source": t["unit_source"], "rows_read": len(grids[key]),
                          "cells": len(cs), "declared_checks": spec or "totals+identity (automatic)",
                          "totals_checked": n("total", "ok") + n("total", "rounding") + n("total", "failed") + n("total", "failed_flagged"),
                          "totals_rounding": "; ".join(cl[("total", "rounding")]), "totals_failed": "; ".join(cl[("total", "failed")]),
                          "identities_checked": n("identity", "ok") + n("identity", "rounding") + n("identity", "failed") + n("identity", "failed_flagged"),
                          "identities_rounding": "; ".join(cl[("identity", "rounding")]), "identities_failed": "; ".join(cl[("identity", "failed")]),
                          "failed_on_flagged_rows": "; ".join(cl[("total", "failed_flagged")] + cl[("identity", "failed_flagged")]),
                          "sum_status": "no arithmetic check available" if not checked else ("failed" if failed else
                                        ("passed with rounding (OD-014)" if any(v for k, v in cl.items() if k[1] == "rounding") else "passed")),
                          "usable": "not usable" if failed else ("usable" if checked else "usable, not arithmetic-checked")})

    # cross-table agreement for tables not read directly as text (paired by order, transcribed): the best matching
    # column of a table read as text, same row label, same value
    text_tables = {k: g for k, g in grids.items() if set(readings[k]) <= set(TEXT_READ)}
    for c in check_out:
        key = (c["release_key"], c["table_ref"])
        c["cross_table_check"] = ""
        if key in text_tables:
            continue
        mine = {l: v for l, v in grids[key] if not TOTAL.match(l)}
        best = None
        for other, g2 in sorted(text_tables.items()):
            theirs = {l: v for l, v in g2 if not TOTAL.match(l)}
            common = [l for l in mine if l in theirs]
            for j in range(max((len(v) for v in mine.values()), default=0)):
                for k in range(max((len(v) for v in theirs.values()), default=0)):
                    cm = [l for l in common if len(mine[l]) > j and len(theirs[l]) > k and mine[l][j] is not None and theirs[l][k] is not None]
                    eq = [l for l in cm if mine[l][j] == theirs[l][k]]
                    if cm and (best is None or (len(eq), len(cm)) > (best[0], best[1])):
                        best = (len(eq), len(cm), other[0], j, k, [l for l in cm if l not in eq])
        if best and best[0] >= 2:
            c["cross_table_check"] = f"col{best[3]} equals {best[2]} col{best[4]} for {best[0]}/{best[1]} labels" + (f"; differs: {', '.join(best[5][:6])}" if best[5] else "")
        else:
            c["cross_table_check"] = "no text-read table with 2 or more equal values"

    # meeting-number gaps (OD-008): search every saved release text and every listing summary
    texts = []
    for rel, r in man.items():
        if r["kind"] == "release_page":
            h, i, c, _ = p04.release_fields((RAW / rel).read_bytes().decode("utf-8", "replace"))
            texts.append((Path(rel).name, p04.text(h + " " + i + " " + c)))
        elif r["kind"] == "listing_year_page":
            t = (RAW / rel).read_bytes().decode("utf-8", "replace")
            for m in re.finditer(r'<h1 class="text-2xl font-semibold">(.*?)</h1>\s*<p[^>]*>.*?</p>\s*<p[^>]*>(.*?)</p>', t, re.S):
                texts.append((Path(rel).name + " (summary)", p04.text(m.group(1) + " " + m.group(2))))
    names = {"conference": r"(?:Meeting of the OPEC Conference|OPEC Conference|Conference)",
             "onomm": r"(?:OPEC and non-OPEC Ministerial Meeting|OPEC, non-OPEC Ministerial Meeting|ONOMM)",
             "jmmc": r"(?:Meeting of the Joint Ministerial Monitoring Committee|Joint Ministerial Monitoring Committee|JMMC)"}
    gap_out = []
    for g in csv.DictReader((PROC / "s04_sequence_gaps.csv").open(encoding="utf-8")):
        if not g["series"]:
            continue
        n = int(g["missing_number"])
        pat = re.compile(rf"\b{n}(?:st|nd|rd|th)\b" + r"[^.]{0,60}?" + names[g["series"]], re.I)
        hits = [f for f, s in texts if pat.search(s)]
        gap_out.append({"series": g["series"], "missing_number": n, "found_in": "; ".join(sorted(set(hits))[:5]),
                        "status": "number mentioned in a saved text" if hits else "not mentioned in any saved text or listing summary"})

    # event dates (event_date_rule_v1, D20 item 2): window and verbatim phrase in the intro
    intro_of = {}
    for rel, r in man.items():
        if r["kind"] == "release_page":
            h, i, c, _ = p04.release_fields((RAW / rel).read_bytes().decode("utf-8", "replace"))
            intro_of[r["url"]] = p04.text(i)
    date_out = []
    for r in releases:
        window = 45 if r["series"] == "conference_resolutions" else 3
        lag = (date.fromisoformat(r["published_date_listing"]) - date.fromisoformat(r["event_date"])).days if r["event_date"] else ""
        date_out.append({"release_key": r["release_key"], "series": r["series"], "published_date": r["published_date_listing"],
                         "event_date": r["event_date"], "event_date_phrase": r["event_date_phrase"], "lag_days": lag, "window_days": f"0-{window}",
                         "in_window": "" if lag == "" else ("yes" if 0 <= lag <= window else "no"),
                         "phrase_in_intro": "" if not r["event_date"] else ("yes" if r["event_date_phrase"] in intro_of.get(r["url"], "") else "no")})

    def write(name, rows):
        with (PROC / name).open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    write("s05_table_rows.csv", row_out); write("s05_table_checks.csv", check_out)
    write("s05_sequence_gap_review.csv", gap_out); write("s05_date_checks.csv", date_out)

    data_tables = [t for t in tables if not t["table_role"].startswith(("other", "not_a_table"))]
    hard = {"snapshot_hashes_ok": bad_hash == 0,
            "release_keys_unique": len({r["release_key"] for r in releases}) == len(releases),
            "publication_dates_agree": all(r["published_date_check"] == "agree" for r in releases),
            "every_table_classified": not any(t["table_role"].startswith("not transcribed") for t in tables),
            "every_production_table_has_cells": all((t["release_key"], t["table_ref"]) in cells for t in data_tables),
            "event_dates_in_window_and_intro": all(d["in_window"] != "no" and d["phrase_in_intro"] != "no" for d in date_out)}
    tx = [c for c in check_out if c["reading"] == "transcribed_from_image"]
    rep = {"hard_checks": hard, "HARD CHECKS": "PASS" if all(hard.values()) else "FAIL",
           "releases": len(releases), "tables_checked": len(check_out),
           "tables_by_reading": dict(Counter(c["reading"] for c in check_out)),
           "sum_status": dict(Counter(c["sum_status"] for c in check_out)),
           "tables_not_usable": [f"{c['release_key']} {c['table_ref']}" for c in check_out if c["usable"] == "not usable"],
           "tables_with_failures_on_flagged_rows": [f"{c['release_key']}: {c['failed_on_flagged_rows']}" for c in check_out if c["failed_on_flagged_rows"]],
           "transcribed": {"tables": len(tx), "usable": dict(Counter(c["usable"] for c in tx)),
                           "not_usable": sum(c["usable"] == "not usable" for c in tx),
                           "sum_status": dict(Counter(c["sum_status"] for c in tx)),
                           "totals_checked": sum(c["totals_checked"] for c in tx), "identities_checked": sum(c["identities_checked"] for c in tx),
                           "no_arithmetic_check_cross_table": {c["release_key"]: c["cross_table_check"] for c in tx if c["sum_status"].startswith("no ")}},
           "images_not_tables": [f"{t['release_key']} {t['table_ref']}" for t in tables if t["table_role"].startswith("not_a_table")],
           "totals_checked": sum(c["totals_checked"] for c in check_out), "identities_checked": sum(c["identities_checked"] for c in check_out),
           "units": dict(Counter(f"{c['unit']} ({c['unit_source']})" for c in check_out)),
           "gaps": dict(Counter(g["status"] for g in gap_out)),
           "gaps_not_mentioned": {s: [g["missing_number"] for g in gap_out if g["series"] == s and g["status"].startswith("not")] for s in ("conference", "onomm", "jmmc")},
           "event_dates_rule_v1": sum(1 for d in date_out if d["event_date"]),
           "event_dates_rule_v1_by_series": dict(Counter(d["series"] for d in date_out if d["event_date"])),
           "paired_and_transcribed_cross_check": {f"{c['release_key']}": c["cross_table_check"] for c in check_out if c["cross_table_check"]}}
    (PROC / "s05_quality_report.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1, ensure_ascii=False))
    return 0 if all(hard.values()) else 1


def selftest():
    rows = [("A", [10, -1, 9]), ("B", [20, -2, 18]), ("OPEC", [30, -3, 27]),
            ("C", [5, 0, 5]), ("Non-OPEC", [5, 0, 5]), ("OPEC+", [35, -3, 32])]
    ar = arithmetic(rows)
    assert all(abs(a["stated"] - a["computed"]) < 0.5 for a in ar) and sum(a["check"] == "total" for a in ar) == 9, ar
    opecplus = [("A", [10]), ("B", [20]), ("C", [5]), ("OPEC 10", [30]), ("Non-OPEC", [5]), ("OPEC+", [35])]
    assert all(a["stated"] == a["computed"] for a in arithmetic(opecplus))
    assert any(a["stated"] != a["computed"] for a in arithmetic([("A", [1]), ("B", [2]), ("Total", [4])]))
    # declared checks of transcribed tables
    comp = [("Iraq", [602, None, 50, 552]), ("Kaz", [389, -100, 18, 470]), ("Total", [991, -100, 68, 1022])]
    res = declared("rowsum(0;1-3)+colsum", comp, {})
    assert len(res) == 7 and [abs(r["stated"] - r["computed"]) for r in res].count(1) == 2, res  # Kaz and Total rowsum off by 1
    kaz = next(r for r in res if r["row_label"] == "Kaz" and r["check"] == "total" and r["col"] == 0)
    assert (kaz["stated"], kaz["computed"]) == (389, 388)
    inc = declared("inc(prev)", [("Algeria", [4, 963]), ("Total", [4, None])], {"prev": [("Algeria", [959])]})
    assert inc == [{"check": "identity", "row_label": "Algeria", "col": 1, "stated": 963, "computed": 963}], inc
    idn = declared("ident(0;1;2)", [("A", [1057, -181, 876]), ("OPEC 10", [1, 1, 5])], {})
    assert len(idn) == 1 and idn[0]["computed"] == 876
    cl = classify([{"check": "total", "row_label": "K", "col": 0, "stated": 389, "computed": 388},
                   {"check": "total", "row_label": "X", "col": 0, "stated": 100, "computed": 90},
                   {"check": "identity", "row_label": "IR Iran", "col": "", "stated": 3797, "computed": 4065}], 3, {"IR Iran"})
    assert len(cl[("total", "rounding")]) == 1 and len(cl[("total", "failed")]) == 1 and len(cl[("identity", "failed_flagged")]) == 1, cl
    try:
        declared("bogus", [], {}); raise AssertionError("unknown check accepted")
    except ValueError:
        pass
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit({"run": run, "selftest": selftest}[sys.argv[1]]())
