"""Post-S09 P01 baseline for ev-tax-benefits (read-only over raw/, processed/ and the certified scripts).

Run from anywhere:  python -I gap-recovery/build_p01_baseline.py
Writes gap-recovery/P01_BASELINE_<YYYYMMDD>.json, or _r2, _r3 ... if that file exists: a frozen baseline is
never overwritten. No download, no SQL, no change to raw/ or processed/.

Hash method: the primary hash of every tracked file is SHA-256 over its git blob at HEAD (committed bytes,
independent of core.autocrlf). The working-tree SHA-256 is recorded alongside, with a flag when they differ.
"""
import csv, hashlib, io, json, re, subprocess, sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

DS = Path(__file__).resolve().parent.parent
PREFIX = "01-data-collection/policies-and-incentives/ev-tax-benefits/"
DOCS = {"CERTIFICATION.md", "DISCREPANCIES.md", "README.md", "S02_SOURCE_ASSESSMENT.md"}
# Identifier columns; a semantic repeat is the same content under other identifiers.
ID_COLS = {"source_snapshot_sha256", "benefit_code", "text_version_label", "valid_from", "valid_to",
           "retrieved_at_utc", "text_original", "quality_flag", "validity_basis"}
# Italian bodies that levy the regional ownership tax: 19 regions + 2 autonomous provinces (ISO 3166-2:IT).
IT_TAXING = ["IT-65", "IT-77", "IT-78", "IT-72", "IT-45", "IT-36", "IT-62", "IT-42", "IT-25", "IT-57", "IT-67",
             "IT-21", "IT-75", "IT-88", "IT-82", "IT-52", "IT-BZ", "IT-TN", "IT-55", "IT-23", "IT-34"]


def git(*a, binary=False):
    out = subprocess.run(["git", *a], cwd=DS, capture_output=True, check=True).stdout
    return out if binary else out.decode().strip()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def entry(rel):
    w = (DS / rel).read_bytes()
    try:
        b = git("cat-file", "blob", f"HEAD:{PREFIX}{rel}", binary=True)
    except subprocess.CalledProcessError:  # untracked (e.g. *.log is ignored)
        return {"path": rel, "tracked_in_git": False, "sha256_working_tree": sha(w), "bytes": len(w),
                "ignored_by_git": subprocess.run(["git", "check-ignore", "-q", rel], cwd=DS).returncode == 0}
    return {"path": rel, "tracked_in_git": True, "sha256_git_blob_head": sha(b), "sha256_working_tree": sha(w),
            "working_tree_differs": sha(b) != sha(w),
            "differs_only_by_crlf": sha(b) != sha(w) and sha(w.replace(b"\r\n", b"\n")) == sha(b),
            "bytes_git_blob": len(b)}


def rows(name):
    return list(csv.DictReader(io.StringIO(git("cat-file", "blob", f"HEAD:{PREFIX}processed/{name}", binary=True)
                                           .decode("utf-8"))))


def chain(rs):
    """Gaps and overlaps between consecutive dated rows ordered by valid_from."""
    dated = sorted((r for r in rs if r["valid_from"]), key=lambda r: r["valid_from"])
    issues = []
    for a, b in zip(dated, dated[1:]):
        if not a["valid_to"]:
            issues.append({"open_row_followed_by": [a["benefit_code"], b["benefit_code"]]})
        elif date.fromisoformat(a["valid_to"]) + timedelta(days=1) != date.fromisoformat(b["valid_from"]):
            issues.append({"break": [a["benefit_code"], a["valid_to"], b["benefit_code"], b["valid_from"]]})
    return {"rows_dated": len(dated), "rows_undated": len(rs) - len(dated),
            "first_valid_from": dated[0]["valid_from"] if dated else None,
            "open_ended": any(not r["valid_to"] for r in dated), "gaps_or_overlaps": issues}


def ledger():
    text = (DS / "DISCREPANCIES.md").read_text(encoding="utf-8")
    return {m[1]: m[2].strip() for m in re.finditer(r"^\| (DISC-EVT-\d{3}) \|.*\| ([^|]+) \|\s*$", text, re.M)}


def main():
    s06 = (DS / "processed/S06_NORMALIZATION_NOTES.md").read_text(encoding="utf-8")
    cert = {Path(p).name: h for p, h in re.findall(r"^\| `([\w./]+)` \| [^|]+ \| `([0-9a-f]{64})` \|", s06, re.M)}
    tracked = [p for p in git("ls-files", ".").splitlines() if not p.startswith(("raw/2026", "gap-recovery/"))]
    files = [entry(p) for p in tracked]
    for f in files:
        if Path(f["path"]).name in cert:
            f["s06_fingerprint"] = cert[Path(f["path"]).name]
            f["git_blob_matches_s06"] = f["sha256_git_blob_head"] == f["s06_fingerprint"]
            f["working_tree_matches_s06"] = f["sha256_working_tree"] == f["s06_fingerprint"]
    logs = [entry(f"processed/{p.name}") for p in sorted((DS / "processed").glob("*.log"))]

    raw, manifests = [], []
    for m in sorted((DS / "raw").glob("SNAPSHOT_MANIFEST_*.csv")):
        manifests.append(entry(f"raw/{m.name}"))
        mrows = list(csv.DictReader(io.StringIO(m.read_text(encoding="utf-8"))))
        for r in mrows:
            if r["status"] != "ok":
                continue
            e = entry(f"raw/{r['snapshot_file']}")
            e.update(manifest_sha256=r["sha256"], git_blob_matches_manifest=e["sha256_git_blob_head"] == r["sha256"],
                     working_tree_matches_manifest=e["sha256_working_tree"] == r["sha256"])
            raw.append(e)
        manifests[-1]["access_blocks"] = [{"url": r["source_url"], "status": r["status"]} for r in mrows
                                          if r["status"] != "ok"]

    ben, ev = rows("policy_benefits.csv"), rows("policy_events.csv")
    key = ("source_id", "jurisdiction_code", "act_code", "provision", "text_version_label", "powertrain")
    profile = {}
    for name, rs in (("policy_benefits", ben), ("policy_events", ev)):
        cols = list(rs[0])
        profile[name] = {"rows": len(rs),
                         "empty_cells_by_column": {c: sum(not r[c] for r in rs) for c in cols if any(not r[c] for r in rs)},
                         "full_row_duplicates": sum(v - 1 for v in Counter(tuple(r.values()) for r in rs).values())}
    profile["policy_benefits"]["natural_key_duplicates"] = sum(
        v - 1 for v in Counter(tuple(r[k] for k in key) for r in ben).values())
    profile["policy_events"]["event_code_duplicates"] = sum(v - 1 for v in Counter(r["event_code"] for r in ev).values())
    content = [c for c in ben[0] if c not in ID_COLS]
    groups = {}
    for r in ben:
        groups.setdefault(tuple(r[c] for c in content), []).append(r["benefit_code"])
    profile["policy_benefits"]["semantic_repeats"] = [g for g in groups.values() if len(g) > 1]
    profile["policy_benefits"]["zero_payable_share"] = sum(r["payable_share"] == "0" for r in ben)
    profile["policy_benefits"]["by_jurisdiction"] = dict(Counter(r["jurisdiction_code"] for r in ben))

    chains = {"IT DPR_39_1953": chain([r for r in ben if r["act_code"] == "DPR_39_1953"]),
              "IT L_449_1997": chain([r for r in ben if r["act_code"] == "L_449_1997"])}
    # Regional rows chain per region (the provision label changes between gazette and Arianna rows);
    # foreign rows chain per provision (ES 95.6 a and b run in parallel).
    for r in ben:
        if r["jurisdiction_code"] != "IT":
            k = r["jurisdiction_code"] if r["jurisdiction_level"] == "REGIONAL" else f"{r['jurisdiction_code']} {r['provision']}"
            chains.setdefault(k, [])
    for k in [k for k in chains if isinstance(chains[k], list)]:
        chains[k] = chain([r for r in ben if r["validity_basis"] != "CONSOLIDATED_CURRENT_AT_RETRIEVAL" and
                           (r["jurisdiction_code"] == k or f"{r['jurisdiction_code']} {r['provision']}" == k)])
    # Value changes along a chain are legal amendments, not conflicting vintages; recorded for review.
    value_cols = ["payable_share", "max_reduction_pct", "duration_years", "eligibility_from", "eligibility_to", "benefit_end_cap"]
    vintages = {}
    for k in {(r["jurisdiction_code"], r["act_code"], r["provision"], r["powertrain"]) for r in ben}:
        vals = {tuple(r[c] for c in value_cols) for r in ben if (r["jurisdiction_code"], r["act_code"], r["provision"], r["powertrain"]) == k}
        if len(vals) > 1:
            vintages["|".join(k)] = sorted(vals)
    # Date ordering as the arithmetic of legal events.
    order = [r["event_code"] for r in ev if (r["enacted_date"] and r["gazette_publication_date"] and r["enacted_date"] > r["gazette_publication_date"])
             or (r["gazette_publication_date"] and r["effective_date"] and r["gazette_publication_date"] > r["effective_date"])]

    covered = sorted({r["jurisdiction_code"] for r in ben if r["jurisdiction_level"] == "REGIONAL"})
    led = ledger()
    open_ids = sorted(i for i, s in led.items() if "open" in s.lower())
    flag = lambda f: [r["benefit_code"] for r in ben if f in r["quality_flag"]]
    gaps = {
        "DISC-EVT-001": {"issue": "Piemonte duration ambiguous ('cinque annualità')", "field": "duration_years",
                         "rows_null": flag("DURATION_AMBIGUOUS_DISC_EVT_001"),
                         "needed": "authentic interpretation or later amending act of l.r. 23/2003 art. 5 c. 2 lett. g"},
        "DISC-EVT-002": {"issue": "Germany current consolidation only; BGBl blocked", "rows_undated": flag("DISC_EVT_002"),
                         "event_fields_empty": {r["event_code"]: [c for c in ("effective_date", "gazette_publication_date") if not r[c]]
                                                for r in ev if r["event_code"].startswith("DE_")},
                         "missing": "earlier wordings of KraftStG § 3d (2011-2025) and their gazette dates"},
        "DISC-EVT-005": {"issue": "Lombardia act blocked (NormeLombardia WAF)", "rows": 0,
                         "missing": "l.r. 10/2003 art. 48 c. 7 lett. a, every wording"},
    }
    events_null = {c: [r["event_code"] for r in ev if not r[c]]
                   for c in ("announced_date", "enacted_date", "effective_date", "gazette_publication_date", "public_known_date")}
    gaps.update({
        "DISC-EVT-007": {"issue": "S07/S08 SQL run logs cited as evidence are ignored by git ('*.log')",
                         "logs": {l["path"]: {"ignored": l.get("ignored_by_git"), "tracked": l["tracked_in_git"]} for l in logs}},
        "DISC-EVT-008": {"issue": "S06 fingerprints are LF git-blob bytes; the Windows checkout (core.autocrlf) is CRLF",
                         "files": {f["path"]: {"blob_matches": f["git_blob_matches_s06"], "working_tree_matches": f["working_tree_matches_s06"],
                                               "differs_only_by_crlf": f["differs_only_by_crlf"]} for f in files if "s06_fingerprint" in f}},
        "DISC-EVT-009": {"issue": "README cites the v1/v2 SQL logs; the certificate cites v3",
                         "logs_present": [l["path"] for l in logs]},
        "DISC-EVT-010": {"issue": "events without gazette publication / public-known date",
                         "events": events_null["public_known_date"],
                         "missing": "BU Piemonte number and date of l.r. 9/2004, 18/2017, 33/2023; BGBl 2025 I Nr. 342 date"},
    })
    baseline = {
        "dataset": "ev-tax-benefits", "source_id": "POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS",
        "gate": "post-S09 P01 (POST_S09_RECOVERY.md)", "certified_version": "ev-tax-benefits-S09-v2 (2026-12-02)",
        "built_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "git_head": git("rev-parse", "HEAD"),
        "hash_method": "SHA-256 of git blob at HEAD; working-tree SHA-256 alongside",
        "tracked_files": files, "sql_run_logs": logs,
        "raw_inventory": {"manifests": manifests, "files_ok": len(raw),
                          "git_blob_matches_manifest": sum(e["git_blob_matches_manifest"] for e in raw),
                          "working_tree_matches_manifest": sum(e["working_tree_matches_manifest"] for e in raw), "files": raw},
        "profile": profile, "validity_chains": chains, "value_changes_along_chains": vintages,
        "event_date_order_violations": order, "event_null_dates": events_null,
        "temporal_coverage": {
            "requested_start": "1970-01-01",
            "national_IT_first_valid_from": chains["IT DPR_39_1953"]["first_valid_from"],
            "note": "pre-1970 national text retained; regional ownership-tax rules exist only after L. 449/1997 "
                    "regionalization, so regional coverage before 1998 is not a gap of this source"},
        "geographic_coverage": {
            "it_taxing_bodies": len(IT_TAXING), "covered": covered,
            "not_covered": [j for j in IT_TAXING if j not in covered],
            "blocked": {"IT-25": "NormeLombardia WAF (DISC-EVT-005)", "IT-BZ": "robots.txt Disallow /"},
            "comparators": {"DE": "current only", "ES": "2004-03-10 ->", "FR": "blocked (Légifrance 403)"},
            "municipal_parking_rows": 0},
        "ledger_status": led, "open_discrepancies": open_ids, "gaps": gaps,
    }

    # Self-checks against the certificate and the S05 report.
    assert profile["policy_benefits"]["rows"] == 22 and profile["policy_events"]["rows"] == 12
    assert all(f.get("git_blob_matches_s06", True) for f in files) and sum("s06_fingerprint" in f for f in files) == 3
    assert all(not f["working_tree_differs"] or f["differs_only_by_crlf"] or f["path"] in DOCS
               for f in files if f["tracked_in_git"]), "tracked file changed beyond line endings"
    assert len(raw) == 64 and baseline["raw_inventory"]["git_blob_matches_manifest"] == 64
    assert not profile["policy_benefits"]["natural_key_duplicates"] and not profile["policy_benefits"]["full_row_duplicates"]
    assert not order and all(not c["gaps_or_overlaps"] for c in chains.values()), (order, chains)
    assert set(open_ids) <= set(gaps), open_ids

    stem = f"P01_BASELINE_{datetime.now(timezone.utc):%Y%m%d}"
    out, n = DS / "gap-recovery" / f"{stem}.json", 1
    while out.exists():
        n += 1
        out = DS / "gap-recovery" / f"{stem}_r{n}.json"
    out.write_text(json.dumps(baseline, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(out.relative_to(DS), {k: v["rows"] for k, v in profile.items()}, "raw", len(raw), "open", open_ids)


if __name__ == "__main__":
    sys.exit(main())
