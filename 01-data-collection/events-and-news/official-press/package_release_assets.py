"""Pack each official-press raw snapshot folder into one deterministic .tar.gz for GitHub Releases (owner decision D14).

usage: python -I package_release_assets.py pack | verify
The per-file SHA-256 of every stored page stays in the committed raw/SNAPSHOT_MANIFEST_*.csv files;
manifest/github_release_assets.json records each archive's SHA-256, size and (after upload) asset ID.
"""
import gzip, hashlib, io, json, sys, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, OUT, MAN = HERE / "raw", HERE / "release_assets", HERE / "manifest" / "github_release_assets.json"
TAG = "official-press-raw-20261204"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pack_folder(folder):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for p in sorted(folder.iterdir()):
            data = p.read_bytes()
            info = tarfile.TarInfo(f"{folder.name}/{p.name}")
            info.size, info.mtime, info.mode = len(data), 0, 0o644  # fixed metadata: same bytes on every run
            tar.addfile(info, io.BytesIO(data))
    return gzip.compress(buf.getvalue(), compresslevel=9, mtime=0)


def pack():
    OUT.mkdir(exist_ok=True)
    assets = []
    for folder in sorted(p for p in RAW.iterdir() if p.is_dir()):
        blob = pack_folder(folder)
        name = f"official-press_raw_{folder.name}.tar.gz"
        (OUT / name).write_bytes(blob)
        assets.append({"asset_name": name, "release_tag": TAG, "source_folder": f"raw/{folder.name}",
                       "files": sum(1 for _ in folder.iterdir()), "bytes": len(blob), "sha256": sha(blob),
                       "asset_id": None, "status": "pending_upload"})
        print(name, len(blob), sha(blob))
    MAN.parent.mkdir(exist_ok=True)
    MAN.write_text(json.dumps({"release_tag": TAG, "decision": "D14", "assets": assets}, indent=2) + "\n", encoding="utf-8")


def verify():
    """Every archive matches its manifest entry and its members equal the files on disk byte for byte."""
    bad = 0
    for a in json.loads(MAN.read_text(encoding="utf-8"))["assets"]:
        blob = (OUT / a["asset_name"]).read_bytes()
        if sha(blob) != a["sha256"] or len(blob) != a["bytes"]:
            print("ARCHIVE MISMATCH", a["asset_name"]); bad += 1; continue
        with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
            members = {m.name: tar.extractfile(m).read() for m in tar.getmembers()}
        disk = {f"{a['source_folder'][4:]}/{p.name}": p.read_bytes() for p in (HERE / a["source_folder"]).iterdir()}
        if members != disk:
            print("CONTENT MISMATCH", a["asset_name"]); bad += 1
        else:
            print("ok", a["asset_name"], len(members), "files")
    assert pack_folder(HERE / json.loads(MAN.read_text(encoding="utf-8"))["assets"][0]["source_folder"]) == \
        (OUT / json.loads(MAN.read_text(encoding="utf-8"))["assets"][0]["asset_name"]).read_bytes(), "packing is not deterministic"
    print("VERIFY", "PASS" if not bad else f"FAIL ({bad})")
    return bad


if __name__ == "__main__":
    sys.exit({"pack": lambda: pack() or 0, "verify": verify}[sys.argv[1]]())
