"""Post-S09 P01 baseline for eu-co2-standards (read-only over raw/ and processed/).

Run from anywhere:  python -I gap-recovery/build_p01_baseline.py
Writes gap-recovery/P01_BASELINE_<YYYYMMDD>.json, or _r2, _r3 ... if that file exists: a frozen baseline is never
overwritten. No download, no SQL, no change to raw/ or processed/.

Hashes: SHA-256 of the git blob at HEAD (committed bytes) and of the working-tree file, flagged when they differ
(core.autocrlf checkouts). Certified rows are read from the HEAD blobs, i.e. the certified bytes.
"""
import csv, hashlib, io, json, re, subprocess, sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

DS = Path(__file__).resolve().parent.parent
PREFIX = "01-data-collection/policies-and-incentives/eu-co2-standards/"
ID_COLS = {"source_snapshot_sha256", "target_id", "event_code", "event_snapshot_sha256", "date_evidence_sha256",
           "effective_evidence_sha256", "public_known_date", "wording_valid_from", "wording_valid_to",
           "wording_ended_known_date", "quote_original", "condition_note"}
FILES = ["CERTIFICATION.md", "DISCREPANCIES.md", "README.md", "corrections.json", "acquire_eu_co2_standards.py",
         "normalize_eu_co2_standards.py", "test_eu_co2_standards.py", "load_eu_co2_standards_sqlserver.sql",
         "validate_eu_co2_standards_s08.sql", "run_sql_validation.sh", "processed/eu_co2_events.csv",
         "processed/eu_co2_fleet_targets.csv", "processed/act_inventory.csv", "processed/S04_PROFILE.md",
         "processed/S05_QA_REPORT.md", "processed/S07_S08_SQL_RUN.log", "processed/S07_S08_SQL_RUN_v2.log"]


def git(*a, binary=False):
    out = subprocess.run(["git", *a], cwd=DS, capture_output=True, check=True).stdout
    return out if binary else out.decode().strip()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def blob(rel):
    return git("cat-file", "blob", f"HEAD:{PREFIX}{rel}", binary=True)


def file_entry(rel, cert):
    w = (DS / rel).read_bytes()
    e = {"path": rel, "sha256_working_tree": sha(w), "bytes_working_tree": len(w)}
    try:
        b = blob(rel)
        e.update(tracked_in_git=True, sha256_git_blob_head=sha(b), working_tree_differs=sha(b) != sha(w),
                 differs_only_in_line_endings=w.replace(b"\r\n", b"\n") == b.replace(b"\r\n", b"\n"))
    except subprocess.CalledProcessError:
        e["tracked_in_git"] = False
        e["git_check_ignore"] = subprocess.run(["git", "check-ignore", "-v", rel], cwd=DS, capture_output=True,
                                               text=True).stdout.strip()
    if rel in cert:
        e["certified_sha256"] = cert[rel]
        e["working_tree_matches_certificate"] = e["sha256_working_tree"] == cert[rel]
        if e["tracked_in_git"]:
            e["git_blob_matches_certificate"] = e["sha256_git_blob_head"] == cert[rel]
    return e


def rows(name):
    return list(csv.DictReader(io.StringIO(blob(f"processed/{name}.csv").decode("utf-8"))))


def ledger():
    text = (DS / "DISCREPANCIES.md").read_text(encoding="utf-8")
    return {m[1]: m[2].strip() for m in re.finditer(r"^\| (EUC-\d{3}) \|.*\| ([^|]+) \|\s*$", text, re.M)}


def main():
    cert_text = (DS / "CERTIFICATION.md").read_text(encoding="utf-8")
    cert = {p.replace("database/schema/", "../../database/schema/"): h
            for p, h in re.findall(r"^\| `([\w/.]+)` \| `([0-9a-f]{64})` \|", cert_text, re.M)}
    files = [file_entry(p, cert) for p in FILES]
    m061 = (DS / "../../database/schema/061_fleet_co2_targets.sql").resolve().read_bytes()
    files.append({"path": "../../database/schema/061_fleet_co2_targets.sql", "sha256_working_tree": sha(m061),
                  "certified_sha256": cert.get("../../database/schema/061_fleet_co2_targets.sql"),
                  "working_tree_matches_certificate": sha(m061) == cert.get("../../database/schema/061_fleet_co2_targets.sql")})

    raw = []
    for m in sorted((DS / "raw").glob("SNAPSHOT_MANIFEST_*.csv")):
        rs = list(csv.DictReader(m.open(encoding="utf-8", newline="")))
        ok = [r for r in rs if r["status"] == "ok"]
        bad = [r["snapshot_file"] for r in ok if sha((DS / "raw" / r["snapshot_file"]).read_bytes()) != r["sha256"]]
        raw.append({"manifest": m.name, "manifest_sha256": sha(m.read_bytes()), "rows": len(rs), "ok": len(ok),
                    "hash_mismatches": bad, "retrieved_min": min(r["retrieved_at_utc"] for r in ok),
                    "retrieved_max": max(r["retrieved_at_utc"] for r in ok), "bytes": sum(int(r["bytes"]) for r in ok)})

    ev, tg, inv = rows("eu_co2_events"), rows("eu_co2_fleet_targets"), rows("act_inventory")

    def nulls(rs):
        return {c: sum(r[c] == "" for r in rs) for c in rs[0]}

    def dupes(rs, key):
        c = Counter(tuple(r[k] for k in key) for r in rs)
        return [list(k) for k, n in c.items() if n > 1]

    content = [c for c in tg[0] if c not in ID_COLS]
    groups = {}
    for r in tg:
        groups.setdefault(tuple(r[c] for c in content), []).append(r["target_id"])
    repeats = [g for g in groups.values() if len(g) > 1]
    # same provision/category/metric/period restated by a later act: value equal (rewording) or changed (new vintage)
    vint = {}
    for r in tg:
        vint.setdefault((r["act_code"], r["provision"], r["vehicle_category"], r["metric_code"], r["period_code"]), []).append(r)
    vintages = [{"key": list(k), "versions": [{"event_code": r["event_code"], "target_text": r["target_text"],
                                                 "wording_valid_from": r["wording_valid_from"],
                                                 "wording_valid_to": r["wording_valid_to"]} for r in g],
                 "value_changed": len({r["target_value"] for r in g}) > 1} for k, g in vint.items() if len(g) > 1]
    # restatement of the same figure in another regulation (443->2019/631 95 g; 510->2019/631 147 g)
    cross = Counter((r["vehicle_category"], r["target_value"], r["target_unit"], r["period_code"]) for r in tg)
    cross_acts = [{"key": list(k), "acts": sorted({r["act_code"] for r in tg if (r["vehicle_category"], r["target_value"],
                   r["target_unit"], r["period_code"]) == k})} for k, n in cross.items() if n > 1]

    arith = []
    for r in tg:
        tok = "3" if r["target_text"] == "three-year period" else (r["target_text"].split()[1] if r["target_text"].startswith("EUR ")
                                                                    else r["target_text"].split()[0])
        arith.append(float(tok.replace(",", ".")) == float(r["target_value"]))
    for e in ev:
        arith.append(e["enacted_date"] <= e["gazette_publication_date"] <= e["effective_date"])

    years = sorted({int(r["applies_from_year"]) for r in tg if r["applies_from_year"]})
    open_issues = ledger()
    by_type = Counter(e["event_type"] for e in ev)
    gaps = {
        "EUC-001": {"announced_date_null": sum(e["announced_date"] == "" for e in ev), "events": len(ev),
                    "by_event_type": dict(by_type),
                    "note": "Proposal dates exist only for acts adopted by Parliament and Council (ordinary legislative procedure); "
                            "Commission delegated/own regulations are adopted directly (signature date already stored)."},
        "EUC-003": {"provisions_not_normalized": ["443/2009 Art. 4 phase-in", "443/2009 Art. 5 super-credits",
                                                  "443/2009 Art. 9 tiered premium 2012-2018", "510/2011 Art. 4 phase-in",
                                                  "510/2011 Art. 5 super-credits", "510/2011 Art. 9 tiered premium 2014-2018",
                                                  "333/2014 Art. 5a super-credits 2020-2022", "2019/631 Art. 5 super-credits",
                                                  "Annex I formulas", "eco-innovation caps", "derogations"],
                    "raw_already_holds_texts": True},
        "EUC-004": {"rows_in_percent_of_2021_target": sum(r["metric_code"] == "REDUCTION_VS_2021_TARGET" for r in tg),
                    "absolute_g_co2_km_2025_2030_2035": 0},
        "EUC-006": {"first_event": min(e["enacted_date"] for e in ev), "years_1970_to_2008_without_rows": 2008 - 1970 + 1},
        "EUC-007": {"latest_act_signed": max(e["enacted_date"] for e in ev),
                    "latest_publication": max(e["gazette_publication_date"] for e in ev),
                    "amender_query_retrieved": [r["retrieved_max"] for r in raw if r["manifest"].endswith("150718Z.csv")][0],
                    "days_since_query_on_baseline_date": (date.today() - date(2026, 12, 2)).days},
        "EUC-008": {"legal_notice_snapshot_is_bot_check": True},
        "logs_not_in_git": [f["path"] for f in files if f.get("tracked_in_git") is False and f["path"].endswith(".log")],
        "working_tree_byte_form": [f["path"] for f in files if f.get("working_tree_differs")],
    }

    out = {
        "dataset": "eu-co2-standards", "built_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_head": git("rev-parse", "HEAD"), "certificate_version": "eu-co2-standards-S09-v1",
        "files": files, "raw_manifests": raw,
        "counts": {"events": len(ev), "targets": len(tg), "inventory": len(inv),
                   "acts_with_targets": sum(int(r["target_rows"]) > 0 for r in inv),
                   "targets_by_event": dict(Counter(r["event_code"] for r in tg)),
                   "targets_by_metric": dict(Counter(f'{r["vehicle_category"]} {r["metric_code"]}' for r in tg))},
        "coverage": {"enacted_min": min(e["enacted_date"] for e in ev), "enacted_max": max(e["enacted_date"] for e in ev),
                     "target_years_written": years, "vehicle_categories": sorted({r["vehicle_category"] for r in tg}),
                     "units": dict(Counter(r["target_unit"] for r in tg))},
        "nulls": {"events": nulls(ev), "targets": nulls(tg)},
        "zeros": sum(float(r["target_value"]) == 0 for r in tg),
        "physical_duplicates": {"events": dupes(ev, list(ev[0])), "targets": dupes(tg, list(tg[0]))},
        "natural_key_duplicates": {"events": dupes(ev, ["source_id", "event_code"]),
                                   "targets": dupes(tg, ["source_id", "act_code", "provision", "vehicle_category",
                                                         "metric_code", "period_code", "event_code"])},
        "semantic_repeats_same_content_other_ids": repeats,
        "wording_vintages_same_key": vintages,
        "same_figure_in_several_acts": cross_acts,
        "arithmetic_and_date_checks": {"checked": len(arith), "passed": sum(arith)},
        "corrections_json": (DS / "corrections.json").read_text(encoding="utf-8").strip(),
        "ledger_status": open_issues, "gaps": gaps,
    }
    for n in range(1, 100):
        p = DS / "gap-recovery" / f"P01_BASELINE_{date.today():%Y%m%d}{'' if n == 1 else f'_r{n}'}.json"
        if not p.exists():
            break
    with p.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(p.name, sha(p.read_bytes()))


if __name__ == "__main__":
    sys.exit(main())
