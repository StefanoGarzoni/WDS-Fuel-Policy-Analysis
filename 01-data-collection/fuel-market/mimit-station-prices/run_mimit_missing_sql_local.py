#!/usr/bin/env python3
"""Offline-from-GitHub-Actions genuine SQL Server 2022 proof for missing MIMIT quarters.

Run on a Windows/Linux workstation with GitHub CLI, Docker (Linux containers),
Python 3.11+, pyodbc and Microsoft ODBC Driver 18. This tool never grants S09.
It downloads only SHA-pinned original GitHub Release assets; original files are
read-only and never mutated. No hosted GitHub Actions runner is needed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
import zipfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
MANIFEST = HERE / "manifest/github_release_assets.json"
S06_LEDGER = HERE / "processed/2015_2026_all_fuel_original_price_s06_qa.json"
DEFAULT_QUARTERS = ((2020, 4), (2025, 4), (2026, 1), (2026, 2), (2026, 3))
REPOSITORY = "StefanoGarzoni/WDS-Fuel-Policy-Analysis"
IMAGE = "mcr.microsoft.com/mssql/server:2022-latest"


def utcnow():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def hash_file(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(*args, env=None, capture=False):
    return subprocess.run(list(map(str, args)), check=True, env=env,
                          text=True, stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.PIPE if capture else None)


def eligible_quarters(raw, tokens):
    available = {(a["year"], a["quarter"]): a for a in raw["assets"] if a["kind"] == "prezzi"}
    if len(available) != 47:
        raise ValueError("Expected exactly 47 immutable original price archives")
    requested = []
    for code in tokens:
        match = re.fullmatch(r"(20\d{2})Q([1-4])", code, re.IGNORECASE)
        if match is None:
            raise ValueError("Invalid quarter (expected 2020Q4): " + code)
        key = (int(match[1]), int(match[2]))
        if key not in DEFAULT_QUARTERS:
            raise ValueError("Not one of the five known missing original SQL quarters: " + code)
        if key in requested:
            raise ValueError("Duplicate requested quarter: " + code)
        if key not in available:
            raise ValueError("Original source quarter absent from SHA-pinned inventory: " + code)
        requested.append(key)
    return [(key, available[key]) for key in requested]


def assert_source_reproducible(qa, expected, source):
    if qa["original_archive"] != source["name"]:
        raise ValueError("Wrong original source archive normalized")
    if qa["original_archive_sha256"] != source["sha256"]:
        raise ValueError("Original archive SHA mismatched after normalization")
    if qa["normalized_full_fuel_csv_sha256"] != expected["source_derived_full_csv_sha256"]:
        raise ValueError("Normalized S06 source hash differs from 47-quarter certified source ledger")
    if qa["source_exceptions_jsonl_gz_sha256"] != expected["original_exception_ledger_sha256"]:
        raise ValueError("Original-source quarantine ledger differs from pinned S06 proof")
    counts = qa["counts"]
    if qa.get("original_source_files_mutated") is not False:
        raise ValueError("Original source preservation flag missing")
    if qa["source_fuel_label_count"] != expected["observed_original_fuel_labels"]:
        raise ValueError("Original commercial labels not fully preserved")
    if counts["original_source_rows"] != expected["original_source_rows"]:
        raise ValueError("Original source count differs from first-party S06")
    if counts["normalized_source_rows"] != expected["S06_normalized_rows"]:
        raise ValueError("Canonical source count differs from first-party S06")
    if counts.get("source_rows_quarantined", 0) != expected["source_quarantined_rows"]:
        raise ValueError("Source anomaly counts differ from first-party S06")
    if counts.get("identical_duplicate_source_price_rows", 0) != expected["source_exact_duplicate_rows"]:
        raise ValueError("Original identical duplicates differ from first-party S06")


def preflight(folder):
    if sys.version_info < (3, 11):
        raise RuntimeError("Python >= 3.11 is required")
    for tool in ("gh", "docker"):
        if not shutil.which(tool):
            raise RuntimeError(f"Missing {tool} executable in PATH")
    try:
        import pyodbc
    except ImportError as e:
        raise RuntimeError("pyodbc missing. Run: python -m pip install pyodbc==5.2.0") from e
    if "ODBC Driver 18 for SQL Server" not in pyodbc.drivers():
        raise RuntimeError("Microsoft ODBC Driver 18 for SQL Server is not installed")
    run("gh", "auth", "status", capture=True)
    dtype = run("docker", "info", "--format", "{{.OSType}}", capture=True).stdout.strip()
    if dtype != "linux":
        raise RuntimeError("Docker Desktop must be set to Linux containers")
    folder.mkdir(parents=True, exist_ok=True)
    for location in (folder, Path(tempfile.gettempdir())):
        free = shutil.disk_usage(location).free
        if free < 8 * 1024**3:
            raise RuntimeError(f"At least 8 GiB free disk is required at {location}")
    print("PREFLIGHT OK: GitHub authentication, Docker Linux, ODBC 18, Python and free disk checked", flush=True)


def start_sql(container, port, password):
    # Never include the temporary SQL credential in command-line arguments,
    # traceback messages, shell history, or captured Docker diagnostics.
    command = ["docker", "run", "--rm", "-d", "--name", container,
               "-p", f"127.0.0.1:{port}:1433",
               "-e", "ACCEPT_EULA=Y", "-e", "MSSQL_PID=Developer",
               "-e", "MSSQL_SA_PASSWORD", IMAGE]
    docker_env = os.environ.copy()
    docker_env["MSSQL_SA_PASSWORD"] = password
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, env=docker_env)
    if result.returncode:
        detail = (result.stderr or result.stdout or "Docker supplied no details").strip()
        raise RuntimeError(f"Docker SQL container start failed (exit {result.returncode}): "
                           + detail.replace(password, "[REDACTED]"))
    import pyodbc
    connstr = ("DRIVER={ODBC Driver 18 for SQL Server};"
               f"SERVER=127.0.0.1,{port};DATABASE=master;UID=sa;PWD={password};"
               "Encrypt=yes;TrustServerCertificate=yes;Connection Timeout=5;")
    connection = None
    for _ in range(80):
        try:
            connection = pyodbc.connect(connstr, autocommit=True, timeout=5)
            break
        except pyodbc.Error:
            time.sleep(3)
    if connection is None:
        raise RuntimeError("Disposable Docker SQL Server did not become ready")
    try:
        cur = connection.cursor()
        row = cur.execute("SELECT CONVERT(INT, SERVERPROPERTY('ProductMajorVersion')), "
                          "CONVERT(NVARCHAR(100), SERVERPROPERTY('ProductVersion')), "
                          "CONVERT(NVARCHAR(200), SERVERPROPERTY('Edition'))").fetchone()
        major, version, edition = int(row[0]), str(row[1]), str(row[2])
        if major != 16:
            raise RuntimeError("Required SQL Server 2022 engine (major version 16), got " + version)
        cur.execute("CREATE DATABASE WDS_Integration_Test")
        cur.execute("ALTER DATABASE WDS_Integration_Test SET RECOVERY SIMPLE")
        return {"engine": "Microsoft SQL Server 2022", "product_version": version,
                "edition": edition, "major_version": major}
    finally:
        connection.close()


def save_bundle(out):
    files = sorted(p for p in out.glob("*/*") if p.is_file() and p.name in
                   {"source_qa.json", "sql_full_original_quarter.json", "local_sql_execution.json"}
                   and (p.parent / "source_qa.json").exists()
                   and (p.parent / "sql_full_original_quarter.json").exists()
                   and (p.parent / "local_sql_execution.json").exists())
    if not files:
        return
    manifest = out / "SHA256SUMS.txt"
    manifest.write_text("".join(f"{hash_file(p)}  {p.relative_to(out).as_posix()}\n" for p in files),
                        encoding="utf-8")
    zip_path = out / "WDS_MIMIT_LOCAL_SQL_PROOFS.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files + [manifest]:
            z.write(p, p.relative_to(out).as_posix())
    print(f"Verified proof package: {zip_path}", flush=True)


def execute(quarters, out, port, keep_inputs):
    preflight(out)
    sources = json.loads(MANIFEST.read_text(encoding="utf-8"))
    ledger = json.loads(S06_LEDGER.read_text(encoding="utf-8"))
    originals = {(x["year"], x["quarter"]): x for x in ledger["full_original_source_quarter_evidence"]}
    if ledger["original_source_quarters"] != 47 or len(originals) != 47:
        raise ValueError("S06 47 original-source quarter ledger incomplete")
    required = (HERE / "verify_original_price_sql_quarter_daily_bounded.py",
                HERE / "normalize_full_original_price_quarter.py")
    for p in required:
        if not p.is_file():
            raise FileNotFoundError("Need PR #45 full local SQL verification code: " + str(p))
    for key, asset in eligible_quarters(sources, quarters):
        y, q = key
        target = out / f"{y}_Q{q}"
        proof, qa_file = target / "sql_full_original_quarter.json", target / "source_qa.json"
        if proof.exists() or qa_file.exists():
            raise FileExistsError(f"Refusing to overwrite existing proof {target}; archive or move it first")
        target.mkdir(parents=True, exist_ok=True)
        work = out / "working" / f"{y}_Q{q}"
        work.mkdir(parents=True, exist_ok=True)
        source = work / asset["name"]
        print(f"SOURCE {y}Q{q}: acquire SHA-pinned original archive", flush=True)
        if not source.exists():
            run("gh", "release", "download", f"mimit-archivi-{y}",
                "--repo", REPOSITORY, "--pattern", asset["name"], "--dir", work)
        if source.stat().st_size != asset["size_bytes"] or hash_file(source) != asset["sha256"]:
            raise ValueError(f"Original GitHub Release SHA/size mismatch for {y}Q{q}")
        csv_file = work / "normalized_original.csv.gz"
        local_qa = work / "source_qa.json"
        exceptions = work / "original_exceptions.jsonl.gz"
        cached = all(p.is_file() for p in (csv_file, local_qa, exceptions))
        if cached:
            qa = json.loads(local_qa.read_text(encoding="utf-8"))
            if (hash_file(csv_file) != qa["normalized_full_fuel_csv_sha256"] or
                    hash_file(exceptions) != qa["source_exceptions_jsonl_gz_sha256"]):
                raise ValueError(f"Cached source S06 hash mismatch for {y}Q{q}; refusing silent reuse")
            assert_source_reproducible(qa, originals[key], asset)
            print(f"S06 REUSED {y}Q{q}: {qa['counts']['normalized_source_rows']:,} "
                  "SHA-verified original rows", flush=True)
        else:
            run(sys.executable, required[1], "--archive", source,
                "--expected-sha256", asset["sha256"], "--out-csv", csv_file,
                "--qa", local_qa, "--exceptions", exceptions)
            qa = json.loads(local_qa.read_text(encoding="utf-8"))
            assert_source_reproducible(qa, originals[key], asset)
            print(f"S06 REPRODUCED {y}Q{q}: {qa['counts']['normalized_source_rows']:,} rows", flush=True)
        container = f"wds-mimit-sql-{y}-q{q}-{secrets.token_hex(3)}"
        password = "A#9_" + secrets.token_urlsafe(24)
        env = os.environ.copy()
        env.update({"WDS_DB_SERVER": f"127.0.0.1,{port}",
                    "WDS_DB_NAME": "WDS_Integration_Test", "WDS_DB_USER": "sa",
                    "WDS_DB_PASSWORD": password, "WDS_DB_DRIVER": "ODBC Driver 18 for SQL Server",
                    "WDS_DB_ENCRYPT": "yes", "WDS_DB_TRUST_SERVER_CERTIFICATE": "yes"})
        started = utcnow()
        try:
            sql = start_sql(container, port, password)
            print(f"SQL2022 {y}Q{q}: complete original source day-by-day SQL checks", flush=True)
            run(sys.executable, required[0], "--normalized", csv_file, "--qa", local_qa,
                "--original-sha", asset["sha256"], "--original-url", asset["github_url"],
                "--evidence", proof, env=env)
            evidence = json.loads(proof.read_text(encoding="utf-8"))
            if evidence["SQL_first_load_rows_exactly_verified"] != qa["counts"]["normalized_source_rows"]:
                raise ValueError("SQL complete source count differs from normalized original")
            if evidence["SQL_second_load_rows_exactly_verified"] != qa["counts"]["normalized_source_rows"]:
                raise ValueError("SQL second source import did not verify every row")
            if evidence["SQL_second_load_inserts"] != 0 or not evidence["SQL_source_corruption_detected_and_rolled_back"]:
                raise ValueError("SQL repeat-import/rollback not proven")
            if not evidence["original_fuel_label_binary_SHA256_SQL_primary_key_verified"]:
                raise ValueError("Binary source-label identity not verified")
            shutil.copy2(local_qa, qa_file)
            execution = {"status": "S07/S08 original SQL source proof ONLY; S09 not claimed",
                         "original_quarter": f"{y}Q{q}", "method": "local Docker SQL Server 2022 verified per complete original day",
                         "timestamp_started_utc": started, "timestamp_completed_utc": utcnow(),
                         "SQL_server": sql, "docker_image": IMAGE,
                         "docker_image_id": run("docker", "inspect", "--format", "{{.Image}}", container, capture=True).stdout.strip(),
                         "original_source_tar_sha256": asset["sha256"],
                         "source_normalized_sha256": hash_file(csv_file),
                         "source_exceptions_sha256": hash_file(exceptions),
                         "SQL_verifier_sha256": hash_file(required[0]),
                         "S06_normalizer_sha256": hash_file(required[1]),
                         "source_qa_sha256": hash_file(qa_file), "SQL_proof_sha256": hash_file(proof),
                         "all_original_rows_SQL_verified": evidence["SQL_first_load_rows_exactly_verified"],
                         "dataset_S09_claimed": False}
            (target / "local_sql_execution.json").write_text(json.dumps(execution, indent=2) + "\n", encoding="utf-8")
            print(f"SQL PASS {y}Q{q}: {evidence['SQL_first_load_rows_exactly_verified']:,} real original rows", flush=True)
        finally:
            # SQL Docker test database is disposable and never a production WDS database.
            subprocess.run(["docker", "rm", "-f", container], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, check=False)
            env.pop("WDS_DB_PASSWORD", None)
            password = ""
            save_bundle(out)
        if not keep_inputs:
            shutil.rmtree(work)
    save_bundle(out)
    print("ALL REQUESTED ORIGINAL SQL PROOFS COMPLETE. S09 still requires 47-quarter consolidation.", flush=True)



# Immutable GitHub Actions run IDs/commit revisions for 42 genuinely successful
# original quarters. A failed workflow can contain successful individual jobs;
# only their uploaded artifacts and a successful corresponding job are eligible.
PAST_SQL_RUNS = {
    45190269813: "29e631b7fb63820a5ef831fa01636c431753fe4e",
    45203451590: "6b691eccf09754cc867f91ceb7b92ecca91e862c",
    45203594473: "c36a0ebcbd402c62a93961a7328862a1e317df62",
    45210145501: "760d9b033044e591cd89fbbd789e8db6ce8009e5",
}
S06_RUN = 45186437500
S06_COMMIT = "168eb171194635ec77e8707f2a0d1dcce084218b"


def gh_json(endpoint):
    return json.loads(run("gh", "api", endpoint, capture=True).stdout)


def successful_jobs(run_id, sha):
    record = gh_json(f"repos/{REPOSITORY}/actions/runs/{run_id}")
    if record.get("status") != "completed" or record.get("head_sha") != sha:
        raise ValueError(f"Original GitHub run {run_id} is not SHA-pinned/completed")
    data = gh_json(f"repos/{REPOSITORY}/actions/runs/{run_id}/jobs?per_page=100")
    if data.get("total_count", 0) > 100:
        raise ValueError("Original GitHub run has more than 100 jobs; pagination required")
    result = set()
    for job in data["jobs"]:
        m = re.search(r"\((20\d{2}),\s*([1-4])\)", job["name"])
        if m and job["conclusion"] == "success":
            result.add((int(m[1]), int(m[2])))
    return result


def consolidate(out):
    """Create a compact auditable handoff of 42 old GH + 5 genuine local SQL proofs.

    This generates S08 reconciliation ONLY, never promotes a dataset to S09.
    No GitHub Actions execution occurs, only reading old successful artifacts.
    """
    preflight(out)
    local = {}
    for key in DEFAULT_QUARTERS:
        y, q = key
        folder = out / f"{y}_Q{q}"
        need = [folder / n for n in ("source_qa.json", "sql_full_original_quarter.json", "local_sql_execution.json")]
        if not all(p.is_file() for p in need):
            raise RuntimeError(f"Missing complete real-local SQL proof for {y}Q{q}; run --quarter {y}Q{q}")
        qa, proof, att = (json.loads(p.read_text(encoding="utf-8")) for p in need)
        if (att.get("SQL_server", {}).get("major_version") != 16 or
                att.get("source_qa_sha256") != hash_file(need[0]) or
                att.get("SQL_proof_sha256") != hash_file(need[1]) or
                att.get("source_normalized_sha256") != qa.get("normalized_full_fuel_csv_sha256") or
                att.get("original_source_tar_sha256") != proof.get("original_archive_sha256") or
                proof.get("SQL_first_load_rows_exactly_verified") != qa["counts"]["normalized_source_rows"] or
                att.get("dataset_S09_claimed") is not False):
            raise ValueError(f"Local SQL execution chain invalid for {y}Q{q}")
        local[key] = {"source": need[0], "sql": need[1], "attestation": need[2],
                      "origin": "local real SQL Server 2022", "evidence": att}
    root = out / "47_quarter_handoff"
    if root.exists():
        raise FileExistsError("Refusing to overwrite completed audit package: " + str(root))
    root.mkdir(parents=True)
    try:
        successes = {i: successful_jobs(i, sha) for i, sha in PAST_SQL_RUNS.items()}
        s06_run = gh_json(f"repos/{REPOSITORY}/actions/runs/{S06_RUN}")
        if s06_run.get("conclusion") != "success" or s06_run.get("head_sha") != S06_COMMIT:
            raise ValueError("Source-S06 GitHub original run not independently successful")
        s06_dir = root / "s06"
        s06_dir.mkdir()
        run("gh", "run", "download", str(S06_RUN), "--repo", REPOSITORY,
            "--pattern", "original-mimit-price-s06-*", "--dir", s06_dir)
        sql_inputs = root / "github_sql_original_runs"
        for id in PAST_SQL_RUNS:
            target = sql_inputs / str(id)
            target.mkdir(parents=True)
            run("gh", "run", "download", str(id), "--repo", REPOSITORY,
                "--pattern", "mimit-original-price-sql-*", "--dir", target)
        from aggregate_mimit_price_s06 import reconcile
        from aggregate_mimit_price_sql_evidence import verify
        source_report = reconcile(s06_dir)
        if source_report["original_source_quarters"] != 47:
            raise ValueError("Missing genuine original 47-quarter S06 evidence")
        candidates = {}
        for run_id, passed in successes.items():
            for report in (sql_inputs / str(run_id)).rglob("sql_full_original_quarter.json"):
                proof = json.loads(report.read_text(encoding="utf-8"))
                m = re.fullmatch(r"mimit_prezzi_(20\d{2})_Q([1-4])\.tar\.gz", proof.get("original_archive", ""))
                if not m:
                    raise ValueError("Unknown original SQL archive in GitHub artifact")
                key = (int(m[1]), int(m[2]))
                if key not in passed:
                    raise ValueError(f"GitHub artifact {key} has no successful original SQL job in run {run_id}")
                qa_file = report.parent / "source_qa.json"
                if not qa_file.is_file():
                    raise ValueError("Original SQL GitHub artifact missing matching S06 input")
                qa = json.loads(qa_file.read_text(encoding="utf-8"))
                if (qa.get("original_archive_sha256") != proof.get("original_archive_sha256") or
                    qa.get("normalized_full_fuel_csv_sha256") != proof.get("normalized_original_csv_sha256") or
                    qa.get("source_exceptions_jsonl_gz_sha256") != proof.get("source_exception_ledger_sha256")):
                    raise ValueError("GitHub SQL source/proof hashes incompatible")
                row = {"source": qa_file, "sql": report, "origin": "GitHub successful actual SQL job",
                       "run_id": run_id, "tested_code_commit": PAST_SQL_RUNS[run_id]}
                if key in candidates:
                    older = json.loads(candidates[key]["sql"].read_text(encoding="utf-8"))
                    for field in ("original_archive_sha256", "normalized_original_csv_sha256",
                                  "source_exception_ledger_sha256", "normalized_canonical_all_label_rows",
                                  "SQL_first_load_rows_exactly_verified"):
                        if proof.get(field) != older.get(field):
                            raise ValueError(f"Conflicting real original SQL proofs for {key}: {field}")
                    new_binary = proof.get("original_fuel_label_binary_SHA256_SQL_primary_key_verified") is True
                    old_binary = older.get("original_fuel_label_binary_SHA256_SQL_primary_key_verified") is True
                    if new_binary and not old_binary:
                        candidates[key] = row
                else:
                    candidates[key] = row
        if set(candidates) & set(local):
            raise ValueError("Local and historical GitHub proofs overlap on unapproved quarter")
        if len(candidates) != 42 or len(local) != 5:
            raise ValueError(f"Expected 42 genuine GitHub + 5 local SQL quarters, got {len(candidates)}+{len(local)}")
        combined = {**candidates, **local}
        if len(combined) != 47:
            raise ValueError("Missing quarterly SQL proof(s) after 42+5 original evidence merge")
        proof_dir = root / "combined_sql"
        records = []
        for (y, q), entry in sorted(combined.items()):
            folder = proof_dir / f"{y}_Q{q}"
            folder.mkdir(parents=True)
            shutil.copy2(entry["source"], folder / "source_qa.json")
            shutil.copy2(entry["sql"], folder / "sql_full_original_quarter.json")
            r = {"year": y, "quarter": q, "origin": entry["origin"],
                 "source_qa_sha256": hash_file(folder / "source_qa.json"),
                 "sql_proof_sha256": hash_file(folder / "sql_full_original_quarter.json")}
            if "run_id" in entry:
                r.update({"github_action_run_id": entry["run_id"],
                          "github_tested_code_commit": entry["tested_code_commit"]})
            else:
                shutil.copy2(entry["attestation"], folder / "local_sql_execution.json")
                r["local_sql_execution_sha256"] = hash_file(folder / "local_sql_execution.json")
            records.append(r)
        evidence = verify(s06_dir, proof_dir)
        if evidence["actual_original_SQL_server_2022_quarters"] != 47:
            raise ValueError("Source-verified original full SQL quarter reconciliation failed")
        (root / "s06_reconciliation.json").write_text(json.dumps(source_report, indent=2) + "\n", encoding="utf-8")
        (root / "s08_real_sql_reconciliation.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        (root / "47_original_sql_provenance.json").write_text(json.dumps({
            "stage": "S08 genuine original SHA-verified 47-quarter SQL evidence; S09 remains a separate decision",
            "github_original_sql_success_quarters": 42, "real_local_sql_2022_success_quarters": 5,
            "source_immutable_S06_run": S06_RUN, "quarters": records}, indent=2) + "\n", encoding="utf-8")
        # Do not include duplicate GitHub download trees in the handoff zip.
        shutil.rmtree(sql_inputs)
        files = sorted(p for p in root.rglob("*") if p.is_file())
        (root / "SHA256SUMS.txt").write_text(
            "".join(f"{hash_file(p)}  {p.relative_to(root).as_posix()}\n" for p in files), encoding="utf-8")
        zip_path = out / "WDS_MIMIT_47_ORIGINAL_SQL_S08_HANDOFF.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for file in sorted(p for p in root.rglob("*") if p.is_file()):
                z.write(file, file.relative_to(root).as_posix())
        print(f"ALL 47 REAL-ORIGINAL SQL PROOFS INDEPENDENTLY RECONCILED: {zip_path}", flush=True)
        print("Do not mark S09 until provenance+certificate are independently reviewed and merged.", flush=True)
    except Exception:
        # Keep evidence for diagnosis; failed work never claims S08/S09.
        print("COLLECTION/RECONCILIATION FAILED; NO S09 ISSUED. See " + str(root), file=sys.stderr)
        raise

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--collect-only", action="store_true",
                   help="Only join 42 successful old GitHub proofs with 5 finished local SQL quarters")
    p.add_argument("--no-collect", action="store_true",
                   help="Only execute local SQL and create 5-quarter proof ZIP")
    p.add_argument("--quarter", action="append", dest="quarters", metavar="YYYYQn",
                   help="One of 2020Q4, 2025Q4, 2026Q1, 2026Q2, 2026Q3; repeat as needed")
    p.add_argument("--out", type=Path, default=Path.home() / "WDS_MIMIT_SQL_PROOFS",
                   help="Directory outside Git to keep source originals and proof artifacts")
    p.add_argument("--port", type=int, default=11433)
    p.add_argument("--keep-inputs", action="store_true",
                   help="Retain local downloaded TAR, normalized CSV and exception files after passing a quarter")
    args = p.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        p.error("port must be in 1024..65535")
    if args.collect_only:
        if args.quarters:
            p.error("--collect-only does not accept --quarter")
        consolidate(args.out.resolve())
        return
    source = json.loads(MANIFEST.read_text(encoding="utf-8"))
    tokens = args.quarters or [f"{y}Q{q}" for y, q in DEFAULT_QUARTERS]
    eligible_quarters(source, tokens)
    execute(tokens, args.out.resolve(), args.port, args.keep_inputs)
    if not args.no_collect and set(tokens) == {f"{y}Q{q}" for y, q in DEFAULT_QUARTERS}:
        consolidate(args.out.resolve())


if __name__ == "__main__":
    main()