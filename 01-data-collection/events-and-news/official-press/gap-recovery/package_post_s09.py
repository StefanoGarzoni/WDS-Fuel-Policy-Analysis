"""Pack the post-S09 official-press snapshot folders with the v1 packer (D14), unchanged except paths and tag.

usage: python -I package_post_s09.py pack | verify
Archives go to gap-recovery/release_assets/ (git-ignored); gap-recovery/github_release_assets.json is committed.
Nothing is uploaded: the owner declined the upload (D24, gap-recovery/POST_S09_DECISIONS_20261205.md), so `pack` writes
status `declined` (the v1 packer writes pending_upload) and the snapshot stays local and git-ignored, out of certified scope.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import package_release_assets as P  # noqa: E402

P.HERE, P.RAW, P.OUT, P.MAN = HERE, HERE / "raw", HERE / "release_assets", HERE / "github_release_assets.json"
P.TAG = "official-press-raw-post-s09-20261205"



def pack():
    P.pack()
    m = json.loads(P.MAN.read_text(encoding="utf-8"))
    for a in m["assets"]:
        a.update(status="declined", status_decision="D24")
    P.MAN.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit({"pack": lambda: pack() or 0, "verify": P.verify}[sys.argv[1]]())
