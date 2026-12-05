"""S09 for opec-decisions, version opec-decisions-S09-v1 (offline: no network, no database; raw/ is only read).

usage: python -I certify_opec_decisions.py selftest | run | verify
  selftest  the selftests of every pipeline script and of the certification rules below
  run       regression: register_opec_snapshot.py verify; parse -> validate -> normalize (S04-S06) re-run on the local
            snapshot; S07 loader and S08 EIA partner loader rebuilt. Every processed/ file must stay byte-identical
            (on any difference the committed bytes are written back and the run fails); the rebuilt loaders must have the
            SHA-256 recorded in processed/S07_SQL_RUN.log and processed/S08_SQL_RUN.log. Then writes
            processed/s09_certified_rows.csv and prints the fingerprint table of CERTIFICATION.md.
  verify    register_opec_snapshot.py verify, then the SHA-256 of every linked file in the fingerprint table of
            CERTIFICATION.md (exit 1 on any difference)
Certified rows (one row per loaded row of the three fact tables; snapshot and lineage rows are provenance only):
- market_events: all 240 releases.
- market_event_decisions: rows with certifiable = 1 (owner's sample review, OD-020); repeats by repeat_rule_v1 (074, OD-022,
  D23 item 1) stay certified rows and carry the restriction "OD-022 repeat_of <release_key>#<index>": counts use first
  publications only.
- market_event_quantities: rows with certifiable = 1; the flagged cells (OD-013, OD-018) are excluded with their flag as
  reason. Restrictions: OD-006 transcribed from an image, OD-015 unit inferred tb/d, OD-021 header without a period.
The sub-scripts run with the interpreter flags their usage lines state (parse and validate need PyMuPDF from the user site: -P).
"""
import csv
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROC = HERE / "processed"
VERSION = "opec-decisions-S09-v1"
FIELDS = ["table", "release_key", "row_key", "source_snapshot_sha256", "certified", "reason", "restrictions"]
SELFTESTS = [("-I", "register_opec_snapshot.py"), ("-I", "check_saved_files.py"), ("-P", "parse_opec_decisions.py"),
             ("-P", "validate_opec_decisions.py"), ("-I", "normalize_opec_decisions.py"), ("-I", "build_loader_opec_decisions.py"),
             ("-I", "s08_opec_decisions.py")]
PIPELINE = [("-P", "parse_opec_decisions.py", "run"), ("-P", "validate_opec_decisions.py", "run"),
            ("-I", "normalize_opec_decisions.py", "run")]
# generated, not committed: (file, command, log that records its SHA-256)
LOADERS = [("load_opec_decisions_sqlserver.sql", ("-I", "build_loader_opec_decisions.py", "build"), "S07_SQL_RUN.log"),
           ("eia_production_s08_loader.sql", ("-I", "s08_opec_decisions.py", "eia-loader"), "S08_SQL_RUN.log")]
FINGERPRINTED = (["raw/SNAPSHOT_MANIFEST_20261204T230000Z.csv", "raw/SNAPSHOT_MANIFEST_20261205T090000Z.csv",
                  "raw/SNAPSHOT_MANIFEST_20261205T100043Z.csv", "DOWNLOAD_LIST_20261204.csv",
                  "DOWNLOAD_LIST_20261205_COMPLEMENT.csv", "IMAGE_TRANSCRIPTIONS_20261205.csv", "normalization_rules_v1.json",
                  "normalization_rules_v2.json", "corrections.json"]
                 + ["make_download_page.py", "check_saved_files.py", "register_opec_snapshot.py", "parse_opec_decisions.py",
                    "validate_opec_decisions.py", "normalize_opec_decisions.py", "build_loader_opec_decisions.py",
                    "s08_opec_decisions.py", "certify_opec_decisions.py", "run_sql_validation.sh",
                    "validate_opec_decisions_s07.sql", "validate_opec_decisions_s08.sql"]
                 + ["../../database/schema/073_market_events.sql", "../../database/schema/074_opec_decisions_analysis_views.sql",
                    "../../database/schema/075_opec_target_views_v2.sql"]
                 + ["../S01_OPEC_DECISIONS_D2_20261204.md", "../S01_OPEC_DECISIONS_O1_O7_20261204.md",
                    "../S02_OPEC_TERMS_DECISION_20261204.md", "../S05_OPEC_DECISIONS_20261205.md",
                    "../S06_OPEC_DECISIONS_20261205.md", "../S08_OPEC_DECISIONS_20261205.md"])


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rows(name):
    with (PROC / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def py(flag, script, *args):
    r = subprocess.run([sys.executable, flag, "-B", script, *args], cwd=HERE, capture_output=True, text=True, encoding="utf-8")
    out = (r.stdout + r.stderr).strip()
    print(f"$ python {flag} {script} {' '.join(args)}  -> exit {r.returncode}: {out.splitlines()[-1] if out else ''}")
    if r.returncode:
        sys.exit(out)
    return out


def s08_module():
    spec = importlib.util.spec_from_file_location("s08", HERE / "s08_opec_decisions.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def classify(events, decisions, cells, repeat):
    """repeat: {(release_key, decision_index:int): (release_key, index) or None} (repeat_rule_v1)."""
    out = [dict(table="market_events", release_key=e["release_key"], row_key="", source_snapshot_sha256=e["source_snapshot_sha256"],
                certified="yes", reason="", restrictions="") for e in events]
    for d in decisions:
        rep = repeat[(d["release_key"], int(d["decision_index"]))]
        ok = d["certifiable"] == "1"
        out.append(dict(table="market_event_decisions", release_key=d["release_key"], row_key=d["decision_index"],
                        source_snapshot_sha256=d["source_snapshot_sha256"], certified="yes" if ok else "no",
                        reason="" if ok else f"OD-020 owner_review {d['owner_review']}",
                        restrictions="; ".join(["OD-020"] + ([f"OD-022 repeat_of {rep[0]}#{rep[1]}"] if rep else []))))
    for c in cells:
        ok = c["certifiable"] == "1"
        assert ok == (c["flag"] == ""), c  # 073 CHECK: certifiable = 0 exactly when flagged
        res = [x for x, cond in (("OD-006", c["reading"] == "transcribed_from_image"), ("OD-015", c["unit_source"] == "inferred"),
                                 ("OD-021", not c["period_label"])) if cond]
        out.append(dict(table="market_event_quantities", release_key=c["release_key"], row_key=f"{c['table_ref']}|{c['row']}|{c['col']}",
                        source_snapshot_sha256=c["file_sha256"], certified="yes" if ok else "no",
                        reason="" if ok else c["flag"].split(" ")[0], restrictions="; ".join(res)))
    out.sort(key=lambda r: (r["table"], r["release_key"], r["row_key"]))
    return out


def certified_rows():
    s06 = json.loads((PROC / "s06_quality_report.json").read_text(encoding="utf-8"))
    assert s06["RESULT"] == "PASS"
    for name, o in s06["outputs"].items():
        assert sha(PROC / name) == o["sha256"], f"{name} is not the S06 export"
    events, decisions, cells = rows("s06_market_events.csv"), rows("s06_market_event_decisions.csv"), rows("s06_market_event_quantities.csv")
    avail = {e["release_key"]: date.fromisoformat(e["available_from_date"]) for e in events}
    dec = [dict(d, decision_index=int(d["decision_index"]), available=avail[d["release_key"]]) for d in decisions]
    repeat = s08_module().repeat_of(dec)
    out = classify(events, decisions, cells, repeat)
    assert len({(r["table"], r["release_key"], r["row_key"]) for r in out}) == len(out) == len(events) + len(decisions) + len(cells)
    tmp = PROC / "s09_certified_rows.csv.tmp"
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    tmp.replace(PROC / "s09_certified_rows.csv")
    for t in ("market_events", "market_event_decisions", "market_event_quantities"):
        sub = [r for r in out if r["table"] == t]
        by, res = {}, {}
        for r in sub:
            if r["certified"] == "no":
                by[r["reason"]] = by.get(r["reason"], 0) + 1
            for x in filter(None, r["restrictions"].split("; ")):
                k = x.split(" ")[0]
                res[k] = res.get(k, 0) + 1
        print(f"{t}: rows {len(sub)} certified {sum(r['certified'] == 'yes' for r in sub)} excluded {dict(sorted(by.items()))}"
              f" restrictions {dict(sorted(res.items()))}")
    print(f"s09_certified_rows.csv sha256 {sha(PROC / 's09_certified_rows.csv')}")
    return out


def run():
    py("-I", "register_opec_snapshot.py", "verify")
    before = {p.name: p.read_bytes() for p in sorted(PROC.iterdir()) if p.is_file()}
    try:
        for step in PIPELINE:
            py(*step)
    finally:
        changed = [n for n, b in before.items() if (PROC / n).read_bytes() != b]
        new = sorted({p.name for p in PROC.iterdir() if p.is_file()} - set(before))
        for n in before:  # committed bytes back
            if (PROC / n).read_bytes() != before[n]:
                (PROC / n).write_bytes(before[n])
    assert not changed and not new, f"re-run differs from the committed files (restored): changed {changed}, new {new}"
    print(f"PASS: parse -> validate -> normalize re-run, all {len(before)} processed/ files byte-identical"
          " (owner_check marks kept by the parser, OD-026)")
    for name, cmd, log in LOADERS:
        py(*cmd)
        m = re.search(re.escape(name) + r" .*? sha256=([0-9a-f]{64})", (PROC / log).read_text(encoding="utf-8"))
        assert m and sha(HERE / name) == m.group(1), f"{name} differs from the SHA-256 recorded in {log}"
        print(f"PASS: {name} rebuilt, SHA-256 {m.group(1)} as in processed/{log}")
    py("-I", "register_opec_snapshot.py", "verify")
    certified_rows()
    files = FINGERPRINTED + sorted(f"processed/{p.name}" for p in PROC.iterdir() if p.is_file())
    print("\n| Artifact | SHA-256 |\n| --- | --- |")
    for f in files:
        print(f"| [{f}]({f}) | `{sha(HERE / f)}` |")
    for name, _, _ in LOADERS:
        print(f"| `{name}` (generated, not in Git) | `{sha(HERE / name)}` |")


def verify():
    py("-I", "register_opec_snapshot.py", "verify")
    table = re.findall(r"^\| \[[^\]]+\]\(([^)]+)\) \| `([0-9a-f]{64})` \|", (HERE / "CERTIFICATION.md").read_text(encoding="utf-8"), re.M)
    bad = [(f, h) for f, h in table if not (HERE / f).is_file() or sha(HERE / f) != h]
    assert table and not bad, f"fingerprint mismatch: {bad}"
    print(f"VERIFY PASS: {len(table)} fingerprinted files of {VERSION} unchanged")


def selftest():
    for flag, script in SELFTESTS:
        py(flag, script, "selftest")
    ev = [dict(release_key="a", source_snapshot_sha256="s1"), dict(release_key="b", source_snapshot_sha256="s2")]
    de = lambda rk, i, ok="1": dict(release_key=rk, decision_index=str(i), source_snapshot_sha256="s", certifiable=ok, owner_review="x")
    ce = lambda rk, col, flag="", reading="html_cells", us="printed", ps="2024-01", ef="": dict(
        release_key=rk, table_ref="t1", row="1", col=str(col), file_sha256="f", certifiable="0" if flag else "1", flag=flag,
        reading=reading, unit_source=us, period_start=ps, effective_from=ef, period_label=ps or ef)
    out = classify(ev, [de("a", 1), de("b", 1), de("b", 2, "0")],
                   [ce("a", 0), ce("a", 1, "OD-013 excluded from certification"), ce("b", 0, "", "transcribed_from_image", "inferred", ""),
                    ce("b", 1, "", "pdf_words", "printed", "", "2024-01")],
                   {("a", 1): None, ("b", 1): ("a", 1), ("b", 2): None})
    got = {(r["table"], r["release_key"], r["row_key"]): (r["certified"], r["reason"], r["restrictions"]) for r in out}
    assert got[("market_events", "a", "")] == ("yes", "", "")
    assert got[("market_event_decisions", "a", "1")] == ("yes", "", "OD-020")
    assert got[("market_event_decisions", "b", "1")] == ("yes", "", "OD-020; OD-022 repeat_of a#1")
    assert got[("market_event_decisions", "b", "2")] == ("no", "OD-020 owner_review x", "OD-020")
    assert got[("market_event_quantities", "a", "t1|1|0")] == ("yes", "", "")
    assert got[("market_event_quantities", "a", "t1|1|1")] == ("no", "OD-013", "")
    assert got[("market_event_quantities", "b", "t1|1|0")] == ("yes", "", "OD-006; OD-015; OD-021")
    assert got[("market_event_quantities", "b", "t1|1|1")] == ("yes", "", "")  # effective-from header: a stated period
    try:
        classify(ev, [], [dict(ce("a", 0), certifiable="1", flag="OD-018 x")], {})
        raise SystemExit("flag/certifiable mismatch not detected")
    except AssertionError:
        pass
    print("SELFTEST PASS")


if __name__ == "__main__":
    {"selftest": selftest, "run": run, "verify": verify}[sys.argv[1] if len(sys.argv) > 1 else "run"]()
