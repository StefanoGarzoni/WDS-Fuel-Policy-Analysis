"""Post-S09 P01 baseline for local-emission-zones (read-only over raw/ and processed/).

Run from the dataset folder:  python -B gap-recovery/build_p01_baseline.py
Writes gap-recovery/P01_BASELINE_<YYYYMMDD>.json, or _r2, _r3 ... if that file exists: a frozen baseline is
never overwritten. No download, no SQL, no change to raw/ or processed/.

Hash method: SHA-256 of the git blob at HEAD (committed bytes) and of the working copy; this dataset's
.gitattributes keeps raw/, processed CSVs, *.py and *.sql as -text, so both must agree for certified files.
"""
import csv, hashlib, io, json, re, subprocess, sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

DS = Path(__file__).resolve().parent.parent
PREFIX = "01-data-collection/policies-and-incentives/local-emission-zones/"
TABLES = ["access_restrictions", "access_restriction_conditions", "access_restriction_zone_municipalities"]
# Columns of one rule's regime; the same regime in two acts is a semantic repeat (a restatement, not a new rule).
REGIME = ["vehicle_category", "fuel", "euro_class", "area_code", "days_code", "all_day", "time_from", "time_to",
          "season_from_mmdd", "season_to_mmdd"]
ACT_ORDER = ["DGR_3606_2020", "DGR_1008_2023", "DGR_2634_2024", "DGR_4843_2025", "DGR_6846_2026"]


def git(*args):
    return subprocess.run(["git", *args], cwd=DS, capture_output=True, check=True).stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


def entry(rel):
    w = (DS / rel).read_bytes()
    try:
        b = git("cat-file", "blob", f"HEAD:{PREFIX}{rel}")
    except subprocess.CalledProcessError:  # not committed (e.g. ignored *.log): working copy only
        return {"path": rel, "tracked_in_git": False, "sha256_working_tree": sha(w), "bytes": len(w)}
    return {"path": rel, "tracked_in_git": True, "sha256_git_blob_head": sha(b), "sha256_working_tree": sha(w),
            "working_tree_differs": sha(b) != sha(w), "bytes": len(w)}


def read_csv(rel):
    return list(csv.DictReader(io.StringIO((DS / rel).read_text(encoding="utf-8"))))


def main():
    cert_text = (DS / "CERTIFICATION.md").read_text(encoding="utf-8")
    cert = {Path(p).name: h for p, h in re.findall(r"^\| \[[^\]]+\]\(([^)]+)\) \| `([0-9a-f]{64})` \|", cert_text, re.M)}
    files = []
    for p in sorted(DS.rglob("*")):
        rel = p.relative_to(DS).as_posix()
        if p.is_file() and not rel.startswith(("raw/2", "gap-recovery/", "__pycache__")):
            e = entry(rel)
            if p.name in cert:
                e["certified_sha256"] = cert[p.name]
                e["matches_certificate"] = e["sha256_working_tree"] == cert[p.name]
            files.append(e)

    raw = []
    for m in sorted((DS / "raw").glob("SNAPSHOT_MANIFEST_*.csv")):
        for r in read_csv(f"raw/{m.name}"):
            if r["status"] != "ok":
                raw.append({"manifest": m.name, "source_url": r["source_url"], "status": r["status"]})
                continue
            e = entry(f"raw/{r['snapshot_file']}")
            e.update(manifest=m.name, manifest_sha256=r["sha256"], matches_manifest=e["sha256_working_tree"] == r["sha256"]
                     and e["bytes"] == int(r["bytes"]), last_modified=r["last_modified"])
            raw.append(e)
    stored = [e for e in raw if "path" in e]
    on_disk = {p.relative_to(DS / "raw").as_posix() for p in (DS / "raw").glob("*/*")}
    unlisted = sorted(on_disk - {e["path"][4:] for e in stored})

    data = {t: read_csv(f"processed/{t}.csv") for t in TABLES}
    profile = {}
    for t, rs in data.items():
        cols = list(rs[0])
        profile[t] = {"rows": len(rs),
                      "empty_cells_by_column": {c: sum(1 for r in rs if not r[c]) for c in cols if any(not r[c] for r in rs)},
                      "full_row_duplicates": sum(v - 1 for v in Counter(tuple(r.values()) for r in rs).values() if v > 1)}
    rules, conds, zones = (data[t] for t in TABLES)
    profile["access_restrictions"]["rows_by_act_and_record_type"] = dict(
        Counter(f"{r['act_code']}|{r['record_type']}" for r in rules))
    profile["access_restrictions"]["natural_key_duplicates"] = len(rules) - len(
        {tuple(r[k] for k in ("source_snapshot_sha256", "jurisdiction_code", "act_code", "record_type", "vehicle_category",
                               "fuel", "euro_class", "area_code")) for r in rules})
    profile["access_restrictions"]["euro_class_zero_rows"] = sum(r["euro_class"] == "0" for r in rules)

    # Semantic repeats: one regime restated by several acts.
    by_regime = {}
    for r in rules:
        if r["record_type"] in ("ANNEX_RULE", "ANNEX_SCHEDULED_RULE"):
            by_regime.setdefault(tuple(r[c] for c in REGIME), []).append(r["act_code"])
    repeats = {"regimes": len(by_regime), "regimes_in_more_than_one_act": sum(len(v) > 1 for v in by_regime.values()),
               "regimes_by_act_count": dict(Counter(len(v) for v in by_regime.values())),
               "annex_rows_that_restate_an_earlier_act": sum(len(v) - 1 for v in by_regime.values())}
    cond_repeats = Counter(c["text_original"] for c in conds)
    repeats["condition_texts_identical_across_acts"] = sum(v - 1 for v in cond_repeats.values() if v > 1)

    # Conflicting vintages: same vehicle/fuel/class whose area, hours or season differ between acts.
    # Each act's own start date always differs; that is reported apart and is not a conflict.
    by_class = {}
    for r in rules:
        by_class.setdefault((r["vehicle_category"], r["fuel"], r["euro_class"]), {}).setdefault(r["act_code"], []).append(
            {c: r[c] for c in ("record_type", "area_code", "all_day", "time_from", "time_to", "season_from_mmdd",
                               "season_to_mmdd", "effective_date")})
    vintages = []
    for k, acts in sorted(by_class.items()):
        variants = {json.dumps({c: x for c, x in v.items() if c != "effective_date"}, sort_keys=True)
                    for vs in acts.values() for v in vs}
        if len(acts) > 1 and len(variants) > 1:
            vintages.append({"vehicle_category": k[0], "fuel": k[1], "euro_class": k[2],
                             "by_act": {a: acts[a] for a in ACT_ORDER if a in acts}})
    start_dates_by_act = {a: sorted({r["effective_date"] or "NULL" for r in rules if r["act_code"] == a}) for a in ACT_ORDER}

    pos = {z: sorted(int(r["list_position"]) for r in zones if r["zone_code"] == z) for z in ("FASCIA_1", "FASCIA_2")}
    e5 = lambda act: {r["vehicle_category"]: r["effective_date"] for r in rules if r["act_code"] == act and r["euro_class"] == "5"}
    arithmetic = [
        {"check": "Fascia 1 positions are 1..207", "passed": pos["FASCIA_1"] == list(range(1, 208))},
        {"check": "Fascia 2 positions are 1..354 without 280 (LEZ-012)", "passed": pos["FASCIA_2"] == [i for i in range(1, 355) if i != 280]},
        {"check": "zone rows 207 + 353 = 560", "passed": len(zones) == 560 and len(pos["FASCIA_1"]) + len(pos["FASCIA_2"]) == 560},
        {"check": "4843 Euro 5 dates = 2634 dates + 1 year", "passed": {k: f"{int(v[:4]) + 1}{v[4:]}" for k, v in e5("DGR_2634_2024").items()} == e5("DGR_4843_2025")},
        {"check": "certified subset = 48 rules, 17 conditions",
         "passed": sum(1 for r in rules if not (r["act_code"] == "DGR_6846_2026" and r["record_type"] != "POSTPONEMENT")
                       and r["record_type"] != "SCHEDULE_RESTATED_BY_LATER_ACT") == 48
                   and sum(c["act_code"] != "DGR_6846_2026" for c in conds) == 17},
    ]

    ledger_text = (DS / "DISCREPANCIES.md").read_text(encoding="utf-8")
    ledger = {m.group(1): m.group(2).strip() for m in re.finditer(r"^\| (LEZ-\d{3}) \|.*\| ([^|]+) \|\s*$", ledger_text, re.M)}
    ignored = subprocess.run(["git", "check-ignore", "-q", "processed/S07_S08_SQL_RUN.log"], cwd=DS).returncode == 0
    enacted = sorted({r["enacted_date"] for r in rules})
    starts = sorted({r["effective_date"] for r in rules if r["effective_date"]})
    gaps = {
        "LEZ-001": {"gap": "Comune di Milano Area B / Area C not acquired (robots.txt HTTP 403)",
                    "rows": 0, "scope": "outside the owner-accepted scope 'Lombardy regional acts only' (2026-12-03)"},
        "LEZ-002": {"gap": "Annex 1 of DGR 4843/2025 not acquired", "annex_rule_rows_missing": "unknown (annex unseen)",
                    "rows_affected": sum(r["act_code"] == "DGR_4843_2025" for r in rules),
                    "conditions_missing_for_act": "DGR_4843_2025 has 0 condition rows"},
        "LEZ-003": {"gap": "BURL publication dates of DGR 4843/2025 and DGR 6846/2026 not acquired",
                    "rows_with_null_effective_date": sum(not r["effective_date"] for r in rules),
                    "rows_excluded_from_certification": 16 + 6,
                    "replacement_effective_date_null_for_2634": sum(r["act_code"] == "DGR_2634_2024" and not r["replacement_effective_date"] for r in rules)},
        "LEZ-004": {"gap": "Euro 5 category calendar after the 2027-10-01 postponement not stated", "rows": 1},
        "LEZ-005": {"gap": "only the 'settembre 2026' zone lists; DGR 2578/14 and earlier list vintages not acquired",
                    "list_vintages": sorted({z["list_vintage_original"] for z in zones})},
        "LEZ-006": {"gap": "exclusion changes cannot be attributed to 4843 or 6846 (4843 annex missing)"},
        "LEZ-007": {"gap": "Allegato 2 of DGR 6846 (agreement with Comune di Milano) not in the file"},
        "LEZ-008": {"gap": "cited acts not acquired (2055/2019, 4173/2020, 6545/2022, 6661/2022, 2578/14, earlier regimes)",
                    "earliest_enacted_date": enacted[0], "earliest_stated_start": starts[0],
                    "requested_start": "1970-01-01", "rows_fabricated": 0,
                    "status": "no row before DGR 3606/2020; the page lists decrees from 2008; no documented search for earlier regional acts"},
        "LEZ-009": {"gap": "DGR 1008 recital vs operative date (source ambiguity)", "rows": sum(r["act_code"] == "DGR_1008_2023" and r["euro_class"] == "4" for r in rules)},
        "LEZ-010": {"gap": "area wording 'nei Comuni' vs urban road network (source ambiguity)"},
        "LEZ-011": {"gap": "excluded road sections and derogation maps not normalized", "raw_files": 25},
        "LEZ-012": {"gap": "Fascia 2 printed numbering skips 280", "rows": 353},
        "LEZ-013": {"gap": "reuse terms: all rights reserved unless licensed; owner review"},
        "P01-LOG": {"gap": "S07/S08 SQL run log cited by CERTIFICATION.md is ignored by git (*.log)",
                    "ignored_by_git_now": ignored,
                    "log_tracked": next(f["tracked_in_git"] for f in files if f["path"] == "processed/S07_S08_SQL_RUN.log")},
        "P01-PUBLIC-DATE": {"gap": "no public-known (publication) date for any row; known_at uses retrieval 2026-12-01 only (RQ4)",
                            "rows": len(rules)},
    }
    baseline = {
        "dataset": "local-emission-zones", "source_id": "POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES",
        "gate": "post-S09 P01 (POST_S09_RECOVERY.md)",
        "built_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_head": git("rev-parse", "HEAD").decode().strip(),
        "certified_version": "local-emission-zones-S09-v1 (CERTIFICATION.md, 2026-12-01)",
        "preconditions": {"category_all_scoped_s09": "category README lists 8 rows, all S09; fuel-taxes/ not read (out of curator scope)"},
        "files": files,
        "raw_inventory": {"manifest_rows": len(raw), "stored_files": len(stored),
                          "stored_matching_manifest": sum(e["matches_manifest"] for e in stored),
                          "failed_or_excluded_rows": len(raw) - len(stored), "unlisted_files_on_disk": unlisted,
                          "byte_identical_groups": [sorted(e2["path"] for e2 in stored if e2["manifest_sha256"] == h)
                                                    for h, k in Counter(e["manifest_sha256"] for e in stored).items() if k > 1],
                          "files": raw},
        "coverage": {"geography": "IT-25 (Lombardy), regional acts only", "acts": ACT_ORDER,
                     "enacted_dates": enacted, "stated_start_dates": starts,
                     "grain": "one row per act version x vehicle category x fuel x Euro class x area"},
        "table_profile": profile,
        "semantic_repeats": repeats,
        "conflicting_vintages": vintages,
        "start_dates_by_act": start_dates_by_act,
        "arithmetic": arithmetic,
        "ledger_status": ledger,
        "gaps": gaps,
    }

    # Self-checks against the certificate and the S05 QA report.
    qa = json.loads((DS / "processed/S05_QA_REPORT.json").read_text(encoding="utf-8"))
    assert {t: profile[t]["rows"] for t in TABLES} == qa["rows"], "row counts differ from S05 QA"
    assert all(f["matches_certificate"] for f in files if "certified_sha256" in f), "certified file changed"
    assert sum("certified_sha256" in f for f in files) == 13, "expected 13 certified files in the dataset folder"
    assert all(e["matches_manifest"] for e in stored) and not unlisted and len(stored) == 47
    assert all(f["tracked_in_git"] is False or not f["working_tree_differs"] for f in files
               if f["path"] not in ("README.md", "CERTIFICATION.md", "DISCREPANCIES.md")), "non-doc file differs from HEAD"
    assert all(a["passed"] for a in arithmetic), arithmetic
    assert all(p["full_row_duplicates"] == 0 for p in profile.values()) and profile["access_restrictions"]["natural_key_duplicates"] == 0
    assert not [i for i, s in ledger.items() if "open" in s.lower() and i not in gaps], "open issue without a gap entry"

    stem = f"P01_BASELINE_{datetime.now(timezone.utc):%Y%m%d}"
    out, n = DS / "gap-recovery" / f"{stem}.json", 1
    while out.exists():  # never overwrite a frozen baseline
        n += 1
        out = DS / "gap-recovery" / f"{stem}_r{n}.json"
    out.write_text(json.dumps(baseline, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(out.relative_to(DS).as_posix(), {t: profile[t]["rows"] for t in TABLES}, "raw", len(stored),
          "repeats", repeats["annex_rows_that_restate_an_earlier_act"], "vintages", len(vintages))


if __name__ == "__main__":
    sys.exit(main())
