"""Post-S09 P01 baseline for charging-grants (read-only over raw/ and processed/).

Run from the dataset folder:  python gap-recovery/build_p01_baseline.py
Writes gap-recovery/P01_BASELINE_<YYYYMMDD>.json, or _r2, _r3 ... if that file exists: a frozen baseline is
never overwritten. No download, no SQL, no change to raw/ or processed/.

Documentation files (README, DISCREPANCIES, CERTIFICATION) are edited by the post-S09 steps themselves, so
their working copy may differ from HEAD in content; every other tracked file may differ in line endings only.

Hash method: the primary hash of every tracked file is SHA-256 over the bytes of its git blob at HEAD
(`git cat-file blob HEAD:<path>`), i.e. the committed bytes, independent of core.autocrlf checkout
conversion. The working-tree SHA-256 is recorded alongside, with a flag when the two differ.
"""
import csv, hashlib, io, json, re, subprocess, sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

DS = Path(__file__).resolve().parent.parent
REPO_PREFIX = "01-data-collection/policies-and-incentives/charging-grants/"
CSVS = ["programs", "events", "terms", "funding", "windows", "snapshots"]
DOCS = {"CERTIFICATION.md", "DISCREPANCIES.md", "README.md"}
# Columns that identify a row or its act; a semantic repeat is the same content under other identifiers.
ID_COLS = {"source_snapshot_sha256", "term_id", "funding_id", "window_id", "event_code", "measure_code",
           "article_ref", "date_evidence_sha256", "effective_evidence_sha256"}
NUMERIC = {"terms": ["amount_eur", "percent_value", "cap_eur", "price_cap_eur"],
           "funding": ["amount_eur", "share_percent", "base_amount_eur"]}
LEGAL_DATES = ["announced_date", "enacted_date", "effective_date"]


def git(*args, binary=False):
    out = subprocess.run(["git", *args], cwd=DS, capture_output=True, check=True).stdout
    return out if binary else out.decode().strip()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def blob(rel):
    return git("cat-file", "blob", f"HEAD:{REPO_PREFIX}{rel}", binary=True)


def file_entry(rel):
    w = (DS / rel).read_bytes()
    try:
        b = blob(rel)
    except subprocess.CalledProcessError:  # not in git (e.g. *.log is ignored): working-tree hash only
        return {"path": rel, "tracked_in_git": False, "sha256_working_tree": sha(w), "bytes_working_tree": len(w)}
    return {"path": rel, "tracked_in_git": True, "sha256_git_blob_head": sha(b), "sha256_working_tree": sha(w),
            "working_tree_differs": sha(b) != sha(w), "bytes_git_blob": len(b)}


def rows(name):
    return list(csv.DictReader(io.StringIO(blob(f"processed/charging_grants_{name}.csv").decode("utf-8-sig"))))


def cert_fingerprints():
    text = (DS / "CERTIFICATION.md").read_text(encoding="utf-8")
    return dict(re.findall(r"^\| ([\w/.]+\.(?:csv|sql)) \| `([0-9a-f]{64})` \|", text, re.M))


def ledger():
    """Issue ID -> status cell (last column) of the DISCREPANCIES.md table, as currently written."""
    text = (DS / "DISCREPANCIES.md").read_text(encoding="utf-8")
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"^\| (CG-\d{3}) \|.*\| ([^|]+) \|\s*$", text, re.M)}


def is_open(status):
    s = status.lower().replace("*", "")
    if s.startswith("resolved in"):  # e.g. CG-003: resolved, its remaining part is tracked as CG-014/CG-016
        return False
    return "open" in s or "partly" in s or "awaiting" in s


def num(v):
    return float(v) if v not in ("", None) else None


def semantic_repeats(name, rs):
    """Groups of rows with identical content columns but different identifiers (e.g. the same value restated by a later act)."""
    if not rs:
        return []
    content = [c for c in rs[0] if c not in ID_COLS]
    groups = {}
    for r in rs:
        groups.setdefault(tuple(r[c] for c in content), []).append(r)
    rid = {"terms": "term_id", "funding": "funding_id", "windows": "window_id", "events": "event_code"}.get(name)
    return [[r[rid] for r in g] for g in groups.values() if len(g) > 1] if rid else []


def conflicting_vintages(rs, key, value_cols):
    """Same semantic key stated by different acts with different values."""
    by = {}
    for r in rs:
        by.setdefault(tuple(r[k] for k in key), []).append(r)
    out = []
    for k, g in by.items():
        acts = {r["measure_code"] for r in g}
        vals = {tuple(r[c] for c in value_cols) for r in g}
        if len(acts) > 1 and len(vals) > 1:
            out.append({"key": dict(zip(key, k)), "rows": {r["measure_code"]: dict((c, r[c]) for c in value_cols) for r in g}})
    return out


def main():
    head = git("rev-parse", "HEAD")
    cert = cert_fingerprints()
    tracked = ["CERTIFICATION.md", "DISCREPANCIES.md", "README.md", "corrections.json",
               "load_charging_grants_sqlserver.sql", "normalize_charging_grants.py", "test_charging_grants.py",
               "acquire_charging_grants.py", "run_sql_validation.sh", "validate_charging_grants_s08.sql",
               "processed/S04_PROFILE.md", "processed/S05_QA_REPORT.json", "processed/S07_S08_SQL_RUN.log",
               "processed/S07_S08_SQL_RUN_v2.log", "processed/S07_S08_SQL_RUN_v3.log"]
    tracked += [f"processed/charging_grants_{n}.csv" for n in CSVS]
    files = [file_entry(p) for p in tracked]
    for f in files:
        if f["path"] in cert:
            f["certified_sha256"] = cert[f["path"]]
            f["git_blob_matches_certificate"] = f["sha256_git_blob_head"] == cert[f["path"]]
            f["working_tree_matches_certificate"] = f["sha256_working_tree"] == cert[f["path"]]
            # CERTIFICATION.md hashed the CSVs as CRLF working-tree bytes and the loader as LF (git blob) bytes.
            f["certificate_byte_form"] = ("git_blob_lf" if f["git_blob_matches_certificate"] else
                                          "working_tree_crlf" if f["working_tree_matches_certificate"] else "none")

    # Raw inventory: every manifest row against its git blob and working copy.
    raw, manifests = [], []
    for m in sorted((DS / "raw").glob("SNAPSHOT_MANIFEST_*.csv")):
        mrel = f"raw/{m.name}"
        manifests.append(file_entry(mrel))
        for r in csv.DictReader(io.StringIO(blob(mrel).decode("utf-8-sig"))):
            if r.get("status", "ok") not in ("ok", "saved", "200") and not r.get("sha256"):
                continue
            rel = f"raw/{r['snapshot_file']}"
            e = file_entry(rel)
            e["manifest_sha256"] = r["sha256"]
            e["git_blob_matches_manifest"] = e["sha256_git_blob_head"] == r["sha256"]
            raw.append(e)

    tables = {}
    data = {n: rows(n) for n in CSVS}
    for n, rs in data.items():
        cols = list(rs[0].keys()) if rs else []
        tables[n] = {
            "rows": len(rs),
            "empty_cells_by_column": {c: sum(1 for r in rs if not r[c]) for c in cols if any(not r[c] for r in rs)},
            "full_row_duplicates": sum(v - 1 for v in Counter(tuple(r.values()) for r in rs).values() if v > 1),
        }
    ev, win, fund = data["events"], data["windows"], data["funding"]
    dates = sorted(r["document_date"] for r in ev if r["document_date"])

    # P01 inspections beyond nulls and physical duplicates.
    for n in CSVS:
        tables[n]["semantic_repeats"] = semantic_repeats(n, data[n])
        tables[n]["zero_values"] = {c: sum(1 for r in data[n] if num(r[c]) == 0) for c in NUMERIC.get(n, [])}
    vintages = {
        "funding": conflicting_vintages(fund, ["program_code", "measure_item", "fiscal_year", "funding_kind"],
                                        ["amount_eur", "share_percent"]),
        "terms": conflicting_vintages(data["terms"], ["program_code", "vehicle_category", "beneficiary", "valid_from"],
                                      ["percent_value", "cap_eur", "price_cap_eur"]),
    }

    def fsum(measure, kind):
        return sum(num(r["amount_eur"]) or 0 for r in fund if r["measure_code"] == measure and r["funding_kind"] == kind)

    # Independent arithmetic from the processed rows; stated totals are the figures printed in the acts
    # (also asserted by test_charging_grants.py, which this check does not import).
    arithmetic = [
        {"check": f"{m} annual allocations sum to the stated total", "computed": fsum(m, "annual_allocation"), "stated": t}
        for m, t in [("DM_20230112_10", 353159625), ("DM_20230112_11", 359943750),
                     ("DM_20240318_109", 359943750), ("DM_20240318_110", 353159625)]]
    arithmetic += [
        {"check": "DD_20260911_OPEN window total (10 M residual 2025 + 5 M 2026)",
         "computed": sum(num(r["amount_eur"]) for r in fund if r["measure_code"] == "DD_20260911_OPEN"), "stated": 15000000},
        {"check": "2023 business-bonus call allocations", "computed": fsum("DD_20231010_160797", "call_allocation")
         + fsum("DD_20231010_160809", "call_allocation"), "stated": 87500000},
        {"check": "DM 358 resource shares", "computed": sum(num(r["share_percent"]) or 0 for r in fund
                                                              if r["measure_code"] == "DM_20210825_358"), "stated": 100},
    ]
    for a in arithmetic:
        a["passed"] = a["computed"] == a["stated"]

    # Null legal dates by event type (RQ1 needs announced/enacted/effective kept separate).
    legal_nulls = {c: dict(Counter(r["event_type"] for r in ev if not r[c])) for c in LEGAL_DATES}
    enacted_by_type = {t: {"null": sum(1 for r in ev if r["event_type"] == t and not r["enacted_date"]),
                           "filled": sum(1 for r in ev if r["event_type"] == t and r["enacted_date"]),
                           "filled_equals_document_date": sum(1 for r in ev if r["event_type"] == t and r["enacted_date"]
                                                              and r["enacted_date"] == r["document_date"])}
                       for t in sorted({r["event_type"] for r in ev})}

    led = ledger()
    ignored = subprocess.run(["git", "check-ignore", "-q", "processed/S07_S08_SQL_RUN_v3.log"], cwd=DS).returncode == 0

    gaps = {
        "CG-004": {
            "issue": "MASE call windows: opening/closing timestamps relative to an unproven site publication date",
            "affected_windows": [r["window_id"] for r in win if r["quality_flag"] == "relative_to_unproven_site_publication_date"],
            "missing_timestamps": sum((not r["opens_at_local"]) + (not r["closes_at_local"]) for r in win
                                      if r["program_code"] == "MASE_PNRR_M2C2_I4_3"),
            "missing_evidence": "dated MASE site publication of calls 332/333 (2023), 105/106 and 142/143 (2024)"},
        "CG-005": {
            "issue": "MIMIT first 2024 window: opening day only (FAQ + press release); second 2024 window from page, opening act not acquired",
            "windows": {r["window_id"]: r["quality_flag"] for r in win
                        if r["quality_flag"].startswith(("open_day_only", "window_dates_from_mimit_page"))},
            "missing_fields": ["W016.opens_at_local (time)", "W016.closes_at_local", "W004 opening act"],
            "missing_evidence": "MIMIT/Invitalia opening notice(s) for the 2024 installation windows"},
        "CG-008": {
            "issue": "public_known_date not proven",
            "events_total": len(ev),
            "events_null_public_known_date": sum(1 for r in ev if not r["public_known_date"]),
            "public_date_basis_counts": dict(Counter(r["public_date_basis"] for r in ev)),
            "null_by_program": dict(Counter(r["program_code"] for r in ev if not r["public_known_date"]))},
        "CG-014": {
            "issue": "DM/DD prot. 503 del 22 dicembre 2015 (PNIRE resource assignment to regions) not acquired; act type contradictory",
            "events_missing": 1,
            "evidence": "raw/20261202T151359Z/011_492fee897afc.pdf cites it as 'Decreto Ministeriale prot. 503' and 'Decreto Direttoriale n. 503'"},
        "CG-015": {
            "issue": "DPCM 18 aprile 2016 text not acquired; event dated from its citation only",
            "events_dated_by_citation": [r["event_code"] for r in ev if "non acquisito" in r["event_title"]]},
        "CG-016": {
            "issue": "DPCM 1 febbraio 2018, Allegato A, Allegato 1 regional PdI table not normalized",
            "evidence_file": "raw/20261202T151359Z/011_492fee897afc.pdf (GU n. 141, 20-6-2018, 'ALLEGATO 1 - Elenco dei Programmi di Intervento')",
            "provisional_extent": {"regional_or_provincial_entities_listed": 19, "programme_titles_listed": 19,
                                   "amount_columns": ["Importo totale PdI", "Fondi MIT", "Altre fonti"],
                                   "max_cells": 57},
            "extent_basis": "manual count over pdftotext -layout output; column alignment is shifted in the extraction, "
                            "so values are not yet assigned to regions. Provisional until a dedicated parser verifies it (P02/P05)."},
        "CG-017": {
            "issue": "S07/S08 SQL run logs cited by CERTIFICATION.md and database/README.md are ignored by git",
            "untracked_evidence": [f["path"] for f in files if not f["tracked_in_git"]],
            "cause": ".gitignore rule '*.log'",
            "ignored_by_git_now": ignored,
            "local_fix": "charging-grants/.gitignore re-includes processed/S07_S08_SQL_RUN*.log; .gitattributes keeps "
                         "their CRLF bytes (-text)",
            "effect": "proof is publishable but not published until committed (owner gate)"},
        "CG-018": {
            "issue": "CERTIFICATION.md fingerprints mix byte forms",
            "byte_form_by_file": {f["path"]: f["certificate_byte_form"] for f in files if "certificate_byte_form" in f},
            "fix": "re-certification states one byte form (P07)"},
        "CG-019": {
            "issue": "1970-01-01 to 2012-08-06: no national charging grant identified, no search log",
            "rows_fabricated": 0,
            "fix": "bounded primary-source search with a search log (P02)"},
        "CG-020": {
            "issue": "legal dates empty: announced/enacted/effective",
            "events_total": len(ev),
            "null_by_field_and_event_type": legal_nulls,
            "enacted_by_event_type": enacted_by_type,
            "classification": "announced_date: no act states an announcement (63/63, not a gap of the data). "
                              "enacted_date: filled only for laws, decree-laws, DPCM and DM, always equal to the "
                              "document date; directorial/departmental decrees, calls and notices keep it empty although "
                              "document_date holds the date printed in the heading (convention, no value missing). "
                              "effective_date: stated only for DPCM 10 giugno 2026; no other acquired act states an "
                              "entry-into-force date that was transcribed (P02 checks the primary acts)."},
    }
    open_ids = sorted(i for i, s in led.items() if is_open(s))

    baseline = {
        "dataset": "charging-grants",
        "source_id": "POLICIES_AND_INCENTIVES__CHARGING_GRANTS",
        "gate": "post-S09 P01 (POST_S09_RECOVERY.md)",
        "built_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_head": head,
        "certified_version": "S09 v2 defined subset (CERTIFICATION.md, 2026-12-02)",
        "hash_method": "primary: SHA-256 of git blob at HEAD (committed bytes, unaffected by core.autocrlf); "
                       "working-tree SHA-256 recorded alongside",
        "preconditions": {
            "category_all_scoped_s09": "unverified",
            "limit": "fuel-taxes/ is out of this curator's scope and was not read; its S09 status is unverified. "
                     "The category catalog lists 8 dataset rows, all S09, and does not list fuel-taxes."},
        "certified_exports": [f for f in files if f["path"].startswith("processed/charging_grants_")],
        "other_tracked_files": [f for f in files if not f["path"].startswith("processed/charging_grants_")],
        "raw_inventory": {
            "manifests": manifests,
            "manifest_rows_with_file": len(raw),
            "git_blob_matches_manifest": sum(e["git_blob_matches_manifest"] for e in raw),
            "working_tree_differs_from_git_blob": [e["path"] for e in raw if e["working_tree_differs"]],
            "files": raw},
        "table_profile": tables,
        "temporal_coverage": {
            "requested_start": "1970-01-01",
            "earliest_document_date": dates[0], "latest_document_date": dates[-1],
            "uncovered_1970_2011": {
                "rows_fabricated": 0,
                "claim": "No national charging grant before DL 83/2012 identified (CERTIFICATION.md, Limits)",
                "search_log_in_repository": False,
                "p01_search_performed": False,
                "status": "unverified negative: no documented bounded search exists; P01 does no acquisition. "
                          "A bounded primary-source search (Normattiva/GU, 1970-2011) is a P02 item."}},
        "inspections": {"conflicting_vintages": vintages, "arithmetic": arithmetic,
                        "note": "semantic_repeats and zero_values are per table in table_profile"},
        "ledger_status": led,
        "open_discrepancies": open_ids,
        "gaps": gaps,
    }

    # Self-checks: the baseline must agree with the certificate and the QA report.
    qa = json.loads(blob("processed/S05_QA_REPORT.json"))
    assert {n: tables[n]["rows"] for n in CSVS} == qa["row_counts"], "row counts differ from QA report"
    assert all(f.get("certificate_byte_form") != "none" for f in files), "certified file matches neither byte form"
    for f in files:  # outside the documentation, differences must be line endings only
        if f["tracked_in_git"] and f["working_tree_differs"] and f["path"] not in DOCS:
            assert sha((DS / f["path"]).read_bytes().replace(b"\r\n", b"\n")) == f["sha256_git_blob_head"], f["path"]
    for f in files:
        f["documentation_edited_since_head"] = f["path"] in DOCS and f.get("working_tree_differs", False)
    assert baseline["raw_inventory"]["git_blob_matches_manifest"] == len(raw), "raw blob differs from manifest"
    assert gaps["CG-008"]["events_null_public_known_date"] == 55
    assert all(a["passed"] for a in arithmetic), [a for a in arithmetic if not a["passed"]]
    assert all(t["full_row_duplicates"] == 0 for t in tables.values()), "physical duplicates"
    assert not [i for i in open_ids if i not in gaps], f"open ledger issue without a quantified gap: {open_ids}"
    assert {"CG-017", "CG-018", "CG-019"} <= set(led), "ledger lacks P01 issues"

    stem = f"P01_BASELINE_{datetime.now(timezone.utc):%Y%m%d}"
    out, n = DS / "gap-recovery" / f"{stem}.json", 1
    while out.exists():  # never overwrite a frozen baseline
        n += 1
        out = DS / "gap-recovery" / f"{stem}_r{n}.json"
    out.write_text(json.dumps(baseline, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(out.relative_to(DS), "rows", {n: tables[n]["rows"] for n in CSVS}, "raw", len(raw))


if __name__ == "__main__":
    sys.exit(main())
