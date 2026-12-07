"""Post-S09 P01 baseline for environmental-regulations (read-only over raw/ and processed/).

Run from anywhere:  python -B gap-recovery/build_p01_baseline.py
Writes gap-recovery/P01_BASELINE_<YYYYMMDD>.json, or _r2, _r3 ... if that file exists: a frozen baseline is
never overwritten. No download, no SQL, no change to raw/ or processed/.

Hash method: SHA-256 of the git blob at HEAD (committed bytes) and of the working file, both recorded.
"""
import csv, hashlib, io, json, re, subprocess, sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

DS = Path(__file__).resolve().parent.parent
REPO_PREFIX = "01-data-collection/policies-and-incentives/environmental-regulations/"
SOURCE_ID = "POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS"
KEY = ("act_code", "provision", "obligation_type", "scope_code", "emission_class", "period_code")
# Content of an obligation without its identifiers: equal content under another act is a semantic repeat.
CONTENT = ("obligation_type", "scope_code", "emission_class", "period_code", "application_date",
           "application_end_date", "min_share_pct")


def git(*args, binary=False):
    out = subprocess.run(["git", *args], cwd=DS, capture_output=True, check=True).stdout
    return out if binary else out.decode().strip()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def file_entry(rel):
    w = (DS / rel).read_bytes()
    try:
        b = git("cat-file", "blob", f"HEAD:{REPO_PREFIX}{rel}", binary=True)
    except subprocess.CalledProcessError:  # untracked (e.g. *.log ignored by the root .gitignore)
        ignored = subprocess.run(["git", "check-ignore", "-v", rel], cwd=DS, capture_output=True).stdout.decode().strip()
        return {"path": rel, "tracked_in_git": False, "git_check_ignore": ignored,
                "sha256_working_tree": sha(w), "bytes_working_tree": len(w)}
    return {"path": rel, "tracked_in_git": True, "sha256_git_blob_head": sha(b), "sha256_working_tree": sha(w),
            "working_tree_differs": sha(b) != sha(w), "bytes_git_blob": len(b)}


def read(rel):
    with (DS / rel).open(encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def cert_fingerprints():
    text = (DS / "CERTIFICATION.md").read_text(encoding="utf-8")
    return {Path(p).name: s for p, s in re.findall(r"^\| \[[^\]]+\]\(([^)]+)\) \| `([0-9a-f]{64})` \|", text, re.M)}


def ledger():
    text = (DS / "DISCREPANCIES.md").read_text(encoding="utf-8")
    return {m[1]: m[2].strip() for m in re.finditer(r"^\| (ENV-\d{3}) \|.*\| ([^|]+) \|\s*$", text, re.M)}


def main():
    cert = cert_fingerprints()
    fingerprinted = {"processed/environmental_regulation_events.csv", "processed/environmental_regulation_obligations.csv",
                     "processed/act_inventory.csv", "processed/environmental_regulation_certified_rows.csv",
                     "corrections.json", "acquire_environmental_regulations.py", "normalize_environmental_regulations.py",
                     "test_environmental_regulations.py", "load_environmental_regulations_sqlserver.sql",
                     "validate_environmental_regulations_s08.sql", "run_sql_validation.sh", "processed/S07_S08_SQL_RUN.log"}
    files = []
    for rel in sorted(fingerprinted):
        e = file_entry(rel)
        e["certified_sha256"] = cert.get(Path(rel).name)
        e["working_tree_matches_certificate"] = e["sha256_working_tree"] == e["certified_sha256"]
        if e["tracked_in_git"]:
            e["git_blob_matches_certificate"] = e["sha256_git_blob_head"] == e["certified_sha256"]
        files.append(e)
    for rel in ("../../database/schema/001_provenance.sql", "../../database/schema/049_policy_events.sql",
                "../../database/schema/053_vehicle_regulation_obligations.sql"):
        w = (DS / rel).read_bytes()
        files.append({"path": rel, "sha256_working_tree": sha(w),
                      "working_tree_matches_certificate": sha(w) == cert.get(Path(rel).name)})

    raw, manifests = [], []
    for m in sorted((DS / "raw").glob("SNAPSHOT_MANIFEST_*.csv")):
        mrel = f"raw/{m.name}"
        me = file_entry(mrel)
        me["working_tree_matches_certificate"] = me["sha256_working_tree"] == cert.get(m.name)
        manifests.append(me)
        for r in read(mrel):
            e = file_entry(f"raw/{r['snapshot_file']}")
            e.update(manifest_sha256=r["sha256"], manifest_bytes=int(r["bytes"]), status=r["status"],
                     git_blob_matches_manifest=e.get("sha256_git_blob_head") == r["sha256"],
                     working_tree_matches_manifest=e["sha256_working_tree"] == r["sha256"])
            raw.append(e)

    ev = read("processed/environmental_regulation_events.csv")
    ob = read("processed/environmental_regulation_obligations.csv")
    inv = read("processed/act_inventory.csv")
    certified = read("processed/environmental_regulation_certified_rows.csv")
    profile = {}
    for name, rs, key in (("events", ev, ("source_id", "event_code")), ("obligations", ob, ("source_id",) + KEY + ("event_code",)),
                          ("act_inventory", inv, ("act_code",)), ("certified_rows", certified, ("table", "row_id"))):
        profile[name] = {
            "rows": len(rs),
            "empty_cells_by_column": {c: sum(1 for r in rs if not r[c]) for c in rs[0] if any(not r[c] for r in rs)},
            "full_row_duplicates": sum(v - 1 for v in Counter(tuple(r.values()) for r in rs).values() if v > 1),
            "natural_key_duplicates": sum(v - 1 for v in Counter(tuple(r[k] for k in key) for r in rs).values() if v > 1),
        }
    profile["obligations"]["by_jurisdiction"] = dict(Counter(r["jurisdiction"] for r in ob))
    profile["obligations"]["by_type"] = dict(sorted(Counter(r["obligation_type"] for r in ob).items()))
    profile["obligations"]["min_share_pct_zero"] = sum(1 for r in ob if r["min_share_pct"] and float(r["min_share_pct"]) == 0)
    profile["act_inventory"]["by_status"] = dict(sorted(Counter(r["status"] for r in inv).items()))
    profile["events"]["by_type"] = dict(sorted(Counter(r["event_type"] for r in ev).items()))
    loaded_ids = {r["obligation_id"] for r in ob} | {r["event_code"] for r in ev}
    uncertified = sorted(r["obligation_id"] for r in ob if r["obligation_id"] not in {c["row_id"] for c in certified})
    profile["certified_rows"]["ids_not_in_exports"] = sorted({c["row_id"] for c in certified} - loaded_ids)
    profile["certified_rows"]["loaded_obligations_not_certified"] = [
        {k: r[k] for k in ("obligation_id", "act_code", "period_code")} for r in ob if r["obligation_id"] in uncertified]

    # Semantic repeats: same content under different acts (a restatement is not an independent policy shock).
    groups = {}
    for r in ob:
        groups.setdefault(tuple(r[c] for c in CONTENT), []).append(r)
    repeats = [{"content": dict(zip(CONTENT, k)), "rows": [f"{r['act_code']} {r['provision']} ({r['event_code']})" for r in g]}
               for k, g in groups.items() if len(g) > 1]
    # Conflicting vintages: the same obligation key with different application dates across setting events.
    chains = {}
    for r in ob:
        chains.setdefault(tuple(r[k] for k in KEY), []).append(r)
    vintages = [{"key": dict(zip(KEY, k)), "wordings": [{c: r[c] for c in ("event_code", "public_known_date", "wording_valid_from",
                                                                         "wording_valid_to", "application_date")}
                                                        for r in sorted(g, key=lambda r: r["public_known_date"])]}
                for k, g in chains.items() if len({r["application_date"] for r in g}) > 1]
    same_value_rewordings = [{"key": dict(zip(KEY, k)), "event_codes": [r["event_code"] for r in g]}
                             for k, g in chains.items() if len(g) > 1 and len({r["application_date"] for r in g}) == 1]

    # Independent arithmetic and ordering checks.
    by_ev = {e["event_code"]: e for e in ev}
    arith = Counter()
    failures = []
    for k, g in chains.items():
        g = sorted(g, key=lambda r: r["wording_valid_from"])
        for a, b in zip(g, g[1:]):
            if a["wording_valid_from"]:
                arith["wording_chain_pairs"] += 1
                ok = a["wording_valid_to"] == (date.fromisoformat(b["wording_valid_from"]) - timedelta(1)).isoformat()
                arith["wording_chain_pairs_ok"] += ok
                ok or failures.append(("wording_chain", a["obligation_id"]))
    for r in ob:
        arith["obligations"] += 1
        e = by_ev[r["event_code"]]
        checks = {
            "known_not_before_setting_publication": r["public_known_date"] >= e["gazette_publication_date"],
            "end_not_before_start": not (r["application_date"] and r["application_end_date"]) or r["application_end_date"] >= r["application_date"],
            "repeal_has_evidence": not r["act_repeal_date"] or bool(r["repeal_evidence_sha256"]),
            "share_in_0_100": not r["min_share_pct"] or 0 < float(r["min_share_pct"]) <= 100,
        }
        for name, ok in checks.items():
            arith[name + "_ok"] += ok
            ok or failures.append((name, r["obligation_id"]))
        if r["act_repeal_date"] and r["application_date"] and r["application_date"] >= r["act_repeal_date"]:
            failures.append(("applies_on_or_after_act_repeal", r["obligation_id"]))
    for e in ev:
        ok = e["gazette_publication_date"] >= e["enacted_date"] and e["public_known_date"] == e["gazette_publication_date"]
        arith["events_publication_after_enactment_ok"] += ok
        ok or failures.append(("event_dates", e["event_code"]))

    ev_years = sorted(int(e["enacted_date"][:4]) for e in ev)
    app_years = sorted(int(r["application_date"][:4]) for r in ob if r["application_date"])
    years = range(1970, 2027)
    temporal = {
        "requested_window": "1970-01-01..latest publication (2026-12-01 acquisition)",
        "events_enacted_range": [min(e["enacted_date"] for e in ev), max(e["enacted_date"] for e in ev)],
        "events_by_decade": dict(sorted(Counter(f"{y // 10 * 10}s" for y in ev_years).items())),
        "obligation_application_range": [min(r["application_date"] for r in ob if r["application_date"]),
                                         max(r["application_date"] for r in ob if r["application_date"])],
        "obligations_by_application_decade": dict(sorted(Counter(f"{y // 10 * 10}s" for y in app_years).items())),
        "obligations_null_application_date": sum(1 for r in ob if not r["application_date"]),
        "years_1970_2026_without_any_event": [y for y in years if y not in ev_years],
        "years_1970_1991_with_obligation_application": [y for y in app_years if y < 1992],
        "italian_events_before_2014": sorted(e["event_code"] for e in ev if e["event_code"].startswith("IT_") and e["enacted_date"] < "2014"),
    }

    status = ledger()
    open_ids = [k for k, v in status.items() if "open" in v.lower()]
    not_extracted = [r["act_code"] for r in inv if r["status"] == "NOT_EXTRACTED"]
    it_rows = [r for r in ob if r["jurisdiction"] == "IT"]
    gaps = {
        "ENV-001": {"italian_obligation_rows_non_authentic": len(it_rows),
                    "italian_events": sum(1 for e in ev if e["event_code"].startswith("IT_"))},
        "ENV-002": {"rows_with_null_share": sum(1 for r in ob if r["act_code"] == "IT_DLGS_187_2021" and not r["min_share_pct"]),
                    "annex_snapshots_graphic_only": 3, "first_period_null_application_date": 1},
        "ENV-004": {"eu_events_effective_from_cellar_only": sum(1 for e in ev if e["event_type"] == "eu_act_adopted" and e["enacted_date"] < "2005")},
        "ENV-007": {"cellar_related_not_extracted": len(not_extracted),
                    "celex_documents": [c for c in not_extracted if not c.startswith("CELEX_1")],
                    "treaty_or_accession_codes": [c for c in not_extracted if c.startswith("CELEX_1")],
                    "by_related_base_act": dict(sorted(Counter(b.split(":")[1] for r in inv if r["status"] == "NOT_EXTRACTED"
                                                               for b in r["related_base_acts"].split()).items()))},
        "ENV-008": {"law_190_2014_versions_acquired": [1, 44, 45, 92],
                    "law_190_2014_versions_not_acquired": len(range(2, 44)) + len(range(46, 92))},
        "ENV-009": {"eu_base_acts_event_only": [r["act_code"] for r in inv if r["status"] == "EVENT_ONLY" and r["act_code"].startswith("CELEX_3")],
                    "earliest_obligation_application": temporal["obligation_application_range"][0],
                    "italian_events_before_2014": len(temporal["italian_events_before_2014"])},
    }
    cert_text = (DS / "CERTIFICATION.md").read_text(encoding="utf-8")
    documentation = {
        "certificate_mentions_missing_reverification_note": "re-verification note" in cert_text
        and not re.search(r"^#+ .*re-verification", cert_text, re.M | re.I),
    }

    head = git("rev-parse", "HEAD")
    tests = subprocess.run([sys.executable, "-B", "test_environmental_regulations.py"], cwd=DS, capture_output=True, text=True)
    out = {
        "dataset": "environmental-regulations", "source_id": SOURCE_ID, "gate": "P01",
        "built_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "git_head": head,
        "certified_version": "environmental-regulations-S09-v1",
        "hash_method": "sha256 of git blob at HEAD and of working file",
        "preconditions": {"v1_tests_exit_code": tests.returncode,
                          "v1_tests_summary": [l for l in tests.stderr.splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]},
        "certified_files": files, "raw_manifests": manifests,
        "raw_inventory_summary": {"files": len(raw), "status_ok": sum(r["status"] == "ok" for r in raw),
                                  "tracked": sum(r["tracked_in_git"] for r in raw),
                                  "git_blob_matches_manifest": sum(r["git_blob_matches_manifest"] for r in raw),
                                  "working_tree_matches_manifest": sum(r["working_tree_matches_manifest"] for r in raw),
                                  "bytes": sum(r["manifest_bytes"] for r in raw)},
        "raw_inventory": raw, "table_profile": profile, "temporal_coverage": temporal,
        "inspections": {"semantic_repeats": repeats, "conflicting_vintages": vintages,
                        "same_value_rewordings": same_value_rewordings,
                        "arithmetic_counts": dict(arith), "arithmetic_failures": failures},
        "ledger_status": status, "open_discrepancies": open_ids, "gaps": gaps, "documentation": documentation,
    }
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    target, n = DS / "gap-recovery" / f"P01_BASELINE_{stamp}.json", 1
    while target.exists():
        n += 1
        target = DS / "gap-recovery" / f"P01_BASELINE_{stamp}_r{n}.json"
    target.write_bytes((json.dumps(out, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    print(target.name, "failures:", len(failures), "tests exit:", tests.returncode)


if __name__ == "__main__":
    main()
