#!/usr/bin/env python3
"""Read-only final source handoff check: four private C5 archives + three offline SQL generators."""
import argparse
import csv
import hashlib
import io
import json
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

BASE = "01-data-collection"
AUDIT = BASE + "/gap-audit"
EVENTS = BASE + "/events-and-news"
REPO = "StefanoGarzoni/WDS-Fuel-Policy-Analysis"
ROUTE = AUDIT + "/M4_C5_EXACT_LOAD_ROUTES_20261208.json"
ROUTE_BLOB = "eefad69a450f8e0db4f48dacab84a7b6e1eb12dd"
SUPERSEDED = "20261204T144724Z"

def require(ok, detail):
    if not ok:
        raise RuntimeError(detail)

def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])

def read_git(repo, ref, path):
    return git(repo, "show", ref + ":" + path)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def file_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def manifest_expected(raw):
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    result = {}
    for row in rows:
        if row["status"] != "ok":
            continue
        name = row["snapshot_file"]
        require(name not in result, "duplicate manifest member: " + name)
        result[name] = (int(row["bytes"]), row["sha256"])
    return result

def verify_tar(path, asset, expected):
    require(path.stat().st_size == asset["bytes"], "archive size: " + path.name)
    require(file_sha(path) == asset["sha256"], "archive hash: " + path.name)
    prefix = asset["source_folder"].removeprefix("raw/") + "/"
    seen = {}
    with tarfile.open(path, "r:gz") as archive:
        for member in archive:
            posix = PurePosixPath(member.name)
            require(member.isfile() and member.name.startswith(prefix)
                    and not posix.is_absolute() and ".." not in posix.parts
                    and len(posix.parts) == 2 and "\\" not in member.name,
                    "unsafe or unexpected tar member: " + member.name)
            require(member.name not in seen, "duplicate tar member: " + member.name)
            f = archive.extractfile(member)
            require(f is not None, "missing member bytes")
            with f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            seen[member.name] = (member.size, digest)
    require(len(seen) == asset["files"], "archive file count: " + path.name)
    if expected is not None:
        require(seen == expected, "source manifest/member mismatch: " + path.name)
    return {"name": path.name, "asset_id": asset.get("asset_id"),
            "bytes": asset["bytes"], "sha256": asset["sha256"], "members": len(seen),
            "role": "SUPERSEDED_OP002_ARCHIVE_ONLY" if expected is None else "CERTIFIED_ORIGINALS",
            "member_manifest": "NOT_APPLICABLE_SUPERSEDED" if expected is None else "EXACT_MATCH"}

def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "fixture.tar.gz"
        payload = b"fixture"
        name = "test/one.txt"
        with tarfile.open(f, "w:gz") as tar:
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            tar.addfile(info, io.BytesIO(payload))
        asset = {"source_folder": "raw/test", "bytes": f.stat().st_size,
                 "sha256": file_sha(f), "files": 1}
        expected = manifest_expected(
            ("snapshot_file,bytes,sha256,status\n" + name + ",7," + sha(payload) + ",ok\n").encode())
        require(verify_tar(f, asset, expected)["members"] == 1, "fixture")
        try:
            verify_tar(f, asset, {name: (7, "0" * 64)})
        except RuntimeError:
            pass
        else:
            raise RuntimeError("negative fixture accepted")
    print("C5_FINAL_GATE_SELF_TEST_PASS")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path)
    parser.add_argument("--ref")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    require(args.repo and args.ref and args.out, "--repo, --ref and --out are required")
    repo, out = args.repo.resolve(), args.out.resolve()
    require(not out.exists(), "use a new output directory")
    require(repo not in out.parents and out != repo, "output must be outside source checkout")
    out.mkdir(parents=True)
    report = {"status": "FAIL", "archives": [], "generated_sql": [],
              "limits": "No SQL execution; no OPEC original retrieval; no Cat4 or B01 replay."}
    report_file = out / "final_c5_report.json"
    try:
        ref = git(repo, "rev-parse", args.ref + "^{commit}").decode().strip()
        report["commit"] = ref
        require(git(repo, "rev-parse", ref + ":" + ROUTE).decode().strip() == ROUTE_BLOB,
                "C5 route pin")
        routes = json.loads(read_git(repo, ref, ROUTE))
        asset_manifest = routes["official_press_original_release_manifest"]
        require(git(repo, "rev-parse", ref + ":" + asset_manifest["path"]).decode().strip()
                == asset_manifest["git_blob"], "press manifest blob")
        require(json.loads(read_git(repo, ref, asset_manifest["path"])) == asset_manifest["manifest"],
                "press manifest content")
        cache = out / "downloads"
        cache.mkdir()
        for asset in asset_manifest["manifest"]["assets"]:
            name = asset["asset_name"]
            folder = asset["source_folder"].removeprefix("raw/")
            require(name == "official-press_raw_" + folder + ".tar.gz", "asset name")
            subprocess.run(["gh", "release", "download", asset["release_tag"], "--repo", REPO,
                            "--pattern", name, "--dir", str(cache)], check=True)
            expected = None
            if folder != SUPERSEDED:
                expected = manifest_expected(read_git(repo, ref, EVENTS + "/official-press/raw/"
                                                       + "SNAPSHOT_MANIFEST_" + folder + ".csv"))
            result = verify_tar(cache / name, asset, expected)
            report["archives"].append(result)
            print("PRESS_ARCHIVE_PASS", name, result["members"], flush=True)
        require(len(report["archives"]) == 4, "archive census")
        selected = [d for d in routes["datasets"] if "generator" in d["baseline_loader"]]
        require(len(selected) == 3, "generator census")
        snapshot = out / "sources.zip"
        subprocess.run(["git", "-C", str(repo), "archive", "--format=zip",
                        "--output=" + str(snapshot), ref,
                        *[EVENTS + "/" + d["d"] for d in selected]], check=True)
        stage = out / "source_stage"
        stage.mkdir()
        with zipfile.ZipFile(snapshot) as z:
            for info in z.infolist():
                posix = PurePosixPath(info.filename)
                require(not posix.is_absolute() and ".." not in posix.parts
                        and "\\" not in info.filename and not (info.external_attr >> 16 & 0o170000) == 0o120000,
                        "unsafe Git archive entry")
            z.extractall(stage)
        for d in selected:
            item = d["baseline_loader"]
            generator = item["generator"]
            path = stage / generator["path"]
            require(git(repo, "rev-parse", ref + ":" + generator["path"]).decode().strip()
                    == generator["git_blob"], "generator blob")
            require(path.read_bytes() == read_git(repo, ref, generator["path"]), "generator stage bytes")
            cmd = [sys.executable, "-I", "-B", str(path)]
            if d["d"] == "opec-decisions":
                cmd.append("build")
            subprocess.run(cmd, cwd=path.parent, check=True)
            sql = stage / item["path"]
            digest = file_sha(sql)
            require(digest == item["expected_sha256"], "generated SQL SHA-256: " + d["d"])
            report["generated_sql"].append({"dataset": d["d"], "bytes": sql.stat().st_size,
                                             "sha256": digest, "status": "PASS"})
            print("C5_GENERATOR_PASS", d["d"], digest, flush=True)
        report["status"] = "FINAL_C5_RETRIEVAL_AND_GENERATORS_PASS"
    except Exception as exc:
        report["error"] = str(exc)
        raise
    finally:
        report_file.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("REPORT", report_file, flush=True)
    print(report["status"])

if __name__ == "__main__":
    main()
