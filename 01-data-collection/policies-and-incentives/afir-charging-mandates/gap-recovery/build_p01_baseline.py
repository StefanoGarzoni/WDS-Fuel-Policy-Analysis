"""Post-S09 P01 baseline for afir-charging-mandates (read-only over raw/ and processed/).

Run from anywhere:  python -B gap-recovery/build_p01_baseline.py
Writes gap-recovery/P01_BASELINE_<YYYYMMDD>.json, or _r2, _r3 ... if that file exists: a frozen baseline is
never overwritten. No download, no SQL, no change to raw/ or processed/.

Hash method: primary hash = SHA-256 of the git blob at HEAD (committed bytes, independent of core.autocrlf);
the working-tree SHA-256 is recorded alongside. Documentation files may differ from HEAD in content.
"""
import csv, hashlib, io, json, re, subprocess, sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

DS = Path(__file__).resolve().parent.parent
REPO_PREFIX = "01-data-collection/policies-and-incentives/afir-charging-mandates/"
SOURCE_ID = "POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES"
DOCS = {"CERTIFICATION.md", "DISCREPANCIES.md", "README.md", "S02_EU_SOURCE_ASSESSMENT.md", "S02_IT_SOURCE_ASSESSMENT.md"}
KEY = ("act_code", "provision", "obligation_type", "scope_code", "metric_code", "period_code", "event_code")
ID_COLS = {"source_snapshot_sha256", "obligation_id", "event_code", "event_snapshot_sha256", "act_code", "provision",
           "quote_original", "condition_note", "public_known_date", "wording_valid_from", "wording_valid_to"}


def git(*args, binary=False):
    out = subprocess.run(["git", *args], cwd=DS, capture_output=True, check=True).stdout
    return out if binary else out.decode().strip()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def blob(rel):
    return git("cat-file", "blob", f"HEAD:{REPO_PREFIX}{rel}", binary=True)


def file_entry(rel):
    w = (DS / rel).read_bytes()
    attr = git("check-attr", "text", "--", rel).rsplit(": ", 1)[-1]
    try:
        b = blob(rel)
    except subprocess.CalledProcessError:  # not in git (e.g. *.log is ignored): working-tree hash only
        return {"path": rel, "tracked_in_git": False, "sha256_working_tree": sha(w), "bytes_working_tree": len(w),
                "git_text_attribute": attr}
    return {"path": rel, "tracked_in_git": True, "sha256_git_blob_head": sha(b), "sha256_working_tree": sha(w),
            "working_tree_differs": sha(b) != sha(w), "bytes_git_blob": len(b), "git_text_attribute": attr,
            "git_blob_has_crlf": b"\r\n" in b}


def table(rel):
    return list(csv.DictReader(io.StringIO(blob(rel).decode("utf-8-sig"))))


def cert_fingerprints():
    text = (DS / "CERTIFICATION.md").read_text(encoding="utf-8")
    found = re.findall(r"^\| \[([^\]]+)\]\([^)]*\) \| `([0-9a-f]{64})` \|", text, re.M)
    return {name.replace("\\", "/"): h for name, h in found}


def ledger():
    text = (DS / "DISCREPANCIES.md").read_text(encoding="utf-8")
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"^\| (AFIR-(?:IT-)?\d{3}) \|.*\| ([^|]+) \|\s*$", text, re.M)}


def is_open(status):
    s = status.lower()
    return s.startswith("open") or "blocked" in s or "unproven" in s


def main():
    head = git("rev-parse", "HEAD")
    cert = cert_fingerprints()
    code = ["corrections.json", "acquire_afir_charging_mandates.py", "normalize_afir_charging_mandates.py",
            "test_afir_charging_mandates.py", "load_afir_charging_mandates_sqlserver.sql",
            "validate_afir_charging_mandates_s08.sql", "run_sql_validation.sh"]
    proc = ["processed/afir_events.csv", "processed/afir_obligations.csv", "processed/act_inventory.csv",
            "processed/afir_certified_rows.csv", "processed/S05_QA_REPORT.json", "processed/S07_S08_SQL_RUN.log"]
    files = [file_entry(p) for p in sorted(DOCS) + code + proc]
    by_name = {Path(k).name: v for k, v in cert.items()}
    for f in files:
        c = cert.get(f["path"]) or by_name.get(Path(f["path"]).name)
        if c:
            f["certified_sha256"] = c
            f["working_tree_matches_certificate"] = f["sha256_working_tree"] == c
            if f["tracked_in_git"]:
                f["git_blob_matches_certificate"] = f["sha256_git_blob_head"] == c

    # Raw inventory: every manifest row against its git blob and the working copy.
    raw, manifests, failed = [], [], []
    for m in sorted((DS / "raw").glob("SNAPSHOT_MANIFEST_*.csv")):
        mrel = f"raw/{m.name}"
        manifests.append(file_entry(mrel))
        for r in csv.DictReader(io.StringIO(blob(mrel).decode("utf-8"))):
            if r["status"] != "ok":
                failed.append({"manifest": m.name, "source_url": r["source_url"], "status": r["status"],
                               "retrieved_at_utc": r["retrieved_at_utc"]})
                continue
            b = blob(f"raw/{r['snapshot_file']}")
            raw.append({"file": r["snapshot_file"], "kind": r["kind"], "manifest_sha256": r["sha256"],
                        "git_blob_matches_manifest": sha(b) == r["sha256"] and len(b) == int(r["bytes"]),
                        "working_tree_matches_manifest": sha((DS / "raw" / r["snapshot_file"]).read_bytes()) == r["sha256"]})
    on_disk = {p.relative_to(DS / "raw").as_posix() for p in (DS / "raw").glob("*/*")}

    ev, ob, inv = (table(f"processed/{n}.csv") for n in ("afir_events", "afir_obligations", "act_inventory"))
    certified = table("processed/afir_certified_rows.csv")

    def profile(rs, numeric=()):
        cols = list(rs[0])
        return {"rows": len(rs),
                "empty_cells_by_column": {c: sum(1 for r in rs if not r[c]) for c in cols if any(not r[c] for r in rs)},
                "full_row_duplicates": sum(v - 1 for v in Counter(tuple(r.values()) for r in rs).values() if v > 1),
                "zero_values": {c: sum(1 for r in rs if r[c] not in ("", None) and float(r[c]) == 0) for c in numeric}}

    tables = {"afir_events": profile(ev), "afir_obligations": profile(ob, ["target_value"]),
              "act_inventory": profile(inv), "afir_certified_rows": profile(certified)}
    tables["afir_obligations"]["natural_key_duplicates"] = sum(
        v - 1 for v in Counter(tuple(r[k] for k in KEY) for r in ob).values() if v > 1)
    tables["afir_events"]["event_code_duplicates"] = len(ev) - len({e["event_code"] for e in ev})
    # Semantic repeat: the same content (type, scope, metric, value, unit, dates) stated under other identifiers.
    content = [c for c in ob[0] if c not in ID_COLS]
    groups = {}
    for r in ob:
        groups.setdefault(tuple(r[c] for c in content), []).append(f"{r['act_code']} {r['provision']}")
    tables["afir_obligations"]["semantic_repeats"] = [g for g in groups.values() if len(g) > 1]

    # Conflicting vintages: one provision stated by several setting events with different values or units.
    by = {}
    for r in ob:
        by.setdefault((r["act_code"], r["provision"], r["obligation_type"], r["scope_code"], r["metric_code"]), []).append(r)
    vintages = [{"key": list(k), "versions": [{c: r[c] for c in ("event_code", "target_value", "target_unit", "deadline_date",
                                                                  "application_date", "wording_valid_from", "wording_valid_to")}
                                               for r in g]}
                for k, g in by.items() if len({r["event_code"] for r in g}) > 1]

    # Independent arithmetic (re-derived here; the S05/S08 checks are not imported).
    def val(r):
        return float(r["target_value"])
    arith = []
    for (act, prov), g in Counter((r["act_code"], r["provision"]) for r in ob).items():
        rs = {r["metric_code"]: r for r in ob if (r["act_code"], r["provision"]) == (act, prov)}
        if {"POOL_POWER_OUTPUT", "INDIVIDUAL_POINT_POWER", "POINT_COUNT_AT_INDIVIDUAL_POWER"} <= set(rs):
            p, i, n = (val(rs[m]) for m in ("POOL_POWER_OUTPUT", "INDIVIDUAL_POINT_POWER", "POINT_COUNT_AT_INDIVIDUAL_POWER"))
            arith.append({"check": f"{act} {prov}: pool power >= individual power x points", "pool": p, "product": i * n,
                          "passed": p >= i * n})
    mono = []
    series = {}
    for r in ob:
        if r["comparator"] == "MIN" and r["deadline_date"] and r["metric_code"] != "NONE":
            series.setdefault((r["act_code"], r["scope_code"], r["metric_code"], r["target_unit"]), []).append(r)
    for k, g in series.items():
        g = sorted(g, key=lambda r: r["deadline_date"])
        for a, b in zip(g, g[1:]):
            mono.append({"series": list(k), "from": [a["deadline_date"], val(a)], "to": [b["deadline_date"], val(b)],
                         "passed": val(b) >= val(a)})

    # Dates: order and coverage.
    order_bad = [e["event_code"] for e in ev
                 if not (e["enacted_date"] <= e["gazette_publication_date"] <= (e["effective_date"] or "9999"))]
    docs = sorted(e["document_date"] for e in ev)
    deadlines = sorted(r["deadline_date"] for r in ob if r["deadline_date"])
    known = sorted(r["public_known_date"] for r in ob)
    led = ledger()
    open_ids = sorted(i for i, s in led.items() if is_open(s))
    log_ignored = subprocess.run(["git", "check-ignore", "-q", "processed/S07_S08_SQL_RUN.log"], cwd=DS).returncode == 0
    inv_acts = [r for r in inv if r["kind"] == "act"]

    gaps = {
        "AFIR-003": {"issue": "two Cellar consolidated versions answer HTTP 404",
                     "missing_documents": ["02023R1804-20230922", "02014L0094-20141117"],
                     "failed_manifest_rows": sum("0202" in f["source_url"] or "02014" in f["source_url"] for f in failed),
                     "effect": "none on values (both dates equal the original act's entry into force); retry as a new snapshot"},
        "AFIR-005": {"issue": "application before entry into force / OJ date, loaded as printed",
                     "acts": ["CELEX_32025R0645", "CELEX_32025R0655", "CELEX_32025R0671"],
                     "rows": sum(r["act_code"] in ("CELEX_32025R0645", "CELEX_32025R0655", "CELEX_32025R0671") for r in ob),
                     "gap": "none: by design (recitals state it); usage restriction only"},
        "AFIR-006": {"issue": "repeal of Reg. 2018/674 has no stated date",
                     "rows_no_date_stated": sum("NO_DATE_STATED" in r["quality_flag"] for r in ob),
                     "gap": "1 date that the text does not state; filling it would be an inference"},
        "AFIR-IT-001": {"issue": "Italian rows are non-authentic Normattiva text",
                        "rows": sum("NON_AUTHENTIC" in r["quality_flag"] for r in ob),
                        "events": sum(e["event_code"].startswith("IT_") for e in ev),
                        "gap": "authentic Gazzetta text not compared (source blocked, AFIR-IT-002)"},
        "AFIR-IT-002": {"issue": "PNIRE DPCM 2014-09-26 and 2016-04-18 not acquired",
                        "missing_documents": 2, "plan_target_rows": 0,
                        "gap": "Italian national plan targets absent from the data"},
        "AFIR-IT-003": {"issue": "no Italian measure for Regulation (EU) 2023/1804 represented",
                        "candidate_acts_from_s02_followup": ["D.Lgs. 5/2026", "D.Lgs. 199/2021 (current text)",
                                                             "D.Lgs. 187/2025", "D.Lgs. 10/2026", "D.Lgs. 81/2025"],
                        "candidate_acts_acquired": 0,
                        "it_rows_after_2021_12_31_wording": sum(r["jurisdiction"] == "IT" and r["wording_valid_from"] > "2021-12-31" for r in ob)},
        "AFIR-IT-004": {"issue": "D.Lgs. 257/2016 currency: Normattiva last update 2021-12-11",
                        "gap": "post-2021 amendments unconfirmed by an update query or the Gazzetta"},
        "AFIR-IT-006": {"issue": "relative Italian deadlines not converted",
                        "rows": sum("RELATIVE_DEADLINE_NOT_COMPUTED" in r["quality_flag"] for r in ob),
                        "gap": "none: by design (a computed date would be an inference)"},
        "P01-EU-COVERAGE": {"issue": "EU acts surfaced by the 2026-12-03 S02 follow-up are not in raw/",
                            "corrigendum_not_acquired": "32023R1804R(01) (2023-11-29): may correct an extracted AFIR value",
                            "citing_legal_acts_not_screened": 11,
                            "eu_acts_with_event": sum(e["event_code"].startswith("CELEX_") for e in ev)},
        "P01-LOG": {"issue": "S07/S08 SQL run log is ignored by git (root .gitignore '*.log')",
                    "ignored_by_git_now": log_ignored,
                    "tracked_in_git": next(f["tracked_in_git"] for f in files if f["path"].endswith(".log")),
                    "effect": "certificate fingerprints an unpublished file"},
        # r1 of this baseline misread git's "unset" (= -text, pinned) as missing; the check is now explicit.
        "P01-BYTES": {"issue": "are the hashed processed/, code and SQL files pinned against autocrlf conversion?",
                      "files_not_pinned_minus_text": [f["path"] for f in files
                                                      if f["git_text_attribute"] != "unset" and f["path"] not in DOCS],
                      "result": "every certified non-documentation file has text=unset (-text) from the dataset "
                                ".gitattributes, so its working copy keeps the committed LF bytes: no issue"},
    }

    baseline = {
        "dataset": "afir-charging-mandates", "source_id": SOURCE_ID,
        "gate": "post-S09 P01 (01-data-collection/POST_S09_RECOVERY.md)",
        "built_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "git_head": head,
        "certified_version": "afir-charging-mandates-S09-v1 (CERTIFICATION.md, 2026-12-01)",
        "hash_method": "primary: SHA-256 of git blob at HEAD; working-tree SHA-256 alongside",
        "preconditions": {"category_all_scoped_s09": "unverified",
                          "limit": "fuel-taxes/ is outside this curator's scope and was not read; the category catalog "
                                   "lists 8 dataset rows, all S09."},
        "files": files,
        "raw_inventory": {"manifests": manifests, "ok_rows": len(raw), "files_on_disk": len(on_disk),
                          "unlisted_files": sorted(on_disk - {r["file"] for r in raw}),
                          "git_blob_matches_manifest": sum(r["git_blob_matches_manifest"] for r in raw),
                          "working_tree_matches_manifest": sum(r["working_tree_matches_manifest"] for r in raw),
                          "kinds": dict(Counter(r["kind"] for r in raw)), "failed_rows": failed},
        "table_profile": tables,
        "grain_and_geography": {
            "events_by_type": dict(Counter(e["event_type"] for e in ev)),
            "obligations_by_jurisdiction": dict(Counter(r["jurisdiction"] for r in ob)),
            "obligations_by_metric": dict(Counter(r["metric_code"] for r in ob)),
            "obligations_by_unit": dict(Counter(r["target_unit"] or "(none)" for r in ob)),
            "obligations_by_act": dict(Counter(r["act_code"] for r in ob)),
            "inventory": {"acts": len(inv_acts), "acts_with_event": sum(r["event_row"] == "yes" for r in inv_acts),
                          "excluded_provision_groups": len(inv) - len(inv_acts)},
            "certified_rows_equal_obligation_ids": sorted(r["obligation_id"] for r in certified) == sorted(r["obligation_id"] for r in ob)},
        "temporal_coverage": {
            "requested_start": "1970-01-01", "earliest_document_date": docs[0], "latest_document_date": docs[-1],
            "public_known_range": [known[0], known[-1]], "deadline_range": [deadlines[0], deadlines[-1]],
            "events_with_date_order_violation": order_bad,
            "announced_date_filled": sum(bool(e["announced_date"]) for e in ev),
            "uncovered_1970_to_first_act": {"rows_fabricated": 0, "bounded_search_logged": True,
                                            "where": "S02_IT_SOURCE_ASSESSMENT.md / S02_EU_SOURCE_ASSESSMENT.md, coverage follow-up 2026-12-03",
                                            "status": "no earlier EU or national act surfaced; unverified negative"},
            "grain": "event-driven: no periodic series, so no missing periods in the time-series sense"},
        "inspections": {"conflicting_vintages": vintages, "arithmetic_pool_vs_points": arith,
                        "monotonic_min_targets": mono},
        "ledger_status": led, "open_discrepancies": open_ids, "gaps": gaps,
    }

    # Self-checks against the certificate and the S05 report.
    qa = json.loads(blob("processed/S05_QA_REPORT.json"))
    assert (len(ev), len(ob), len(raw)) == (qa["events"], qa["obligations"], qa["raw_files"]), "counts differ from QA"
    assert len(failed) == qa["failed_manifest_rows"]
    assert all(r["git_blob_matches_manifest"] and r["working_tree_matches_manifest"] for r in raw), "raw differs from manifest"
    assert not baseline["raw_inventory"]["unlisted_files"]
    assert all(f.get("working_tree_matches_certificate", True) for f in files if f["path"] not in DOCS), "certificate mismatch"
    assert all(f.get("git_blob_matches_certificate", True) for f in files), "committed bytes differ from certificate"
    assert all(t["full_row_duplicates"] == 0 for t in tables.values())
    assert tables["afir_obligations"]["natural_key_duplicates"] == 0 and tables["afir_events"]["event_code_duplicates"] == 0
    assert all(a["passed"] for a in arith) and all(m["passed"] for m in mono), "arithmetic"
    assert not order_bad, order_bad
    assert not gaps["P01-BYTES"]["files_not_pinned_minus_text"], gaps["P01-BYTES"]
    assert not [i for i in open_ids if i not in gaps], f"open ledger issue without a quantified gap: {open_ids}"

    stem = f"P01_BASELINE_{datetime.now(timezone.utc):%Y%m%d}"
    out, n = DS / "gap-recovery" / f"{stem}.json", 1
    while out.exists():  # never overwrite a frozen baseline
        n += 1
        out = DS / "gap-recovery" / f"{stem}_r{n}.json"
    out.write_text(json.dumps(baseline, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(out.relative_to(DS), "events", len(ev), "obligations", len(ob), "raw", len(raw), "open", open_ids,
          "arith", len(arith), "mono", len(mono), "vintages", len(vintages))


if __name__ == "__main__":
    sys.exit(main())
