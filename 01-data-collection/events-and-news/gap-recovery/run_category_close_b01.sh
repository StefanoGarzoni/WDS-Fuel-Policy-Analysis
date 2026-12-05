#!/usr/bin/env bash
# Category 5 close, gate B01 (database/BUILD_RESTORE.md): GitHub-first retrieval and offline replay on a FRESH CLONE.
# Usage (Git Bash; gh authenticated on the private repository; network only for gh):
#   ./run_category_close_b01.sh <clone dir> <expected commit> > CATEGORY_CLOSE_B01_RUN.log
# The clone must be a fresh `git clone` of the pushed branch (nothing copied from a working tree). This script
# 1. checks HEAD = <expected commit> and a clean tree; 2. downloads the official-press v1 Release assets listed in
# manifest/github_release_assets.json into official-press/release_assets/ (git-ignored; the v1 packer location), checks SHA-256 and the GitHub digest, refuses unsafe
# member paths and unpacks them into the clone's official-press/raw/; 3. runs every Category 5 verify/certify/replay
# command documented in the S09 and post-S09 certificates, inside the clone; 4. checks the clone's tracked files are
# byte-identical afterwards (git status). opec-decisions originals are local only (D19, OD-001/OD-G8): commands that
# need them are expected to fail on a clone and are reported as BLOCKED (D19), never copied in.
set -uo pipefail
CLONE="$(cd "$1" && { pwd -W 2>/dev/null || pwd; })"; WANT="$2"  # pwd -W: Windows path for git/python under Git Bash
export MSYS_NO_PATHCONV=1 PYTHONDONTWRITEBYTECODE=1
CAT="$CLONE/01-data-collection/events-and-news"
REPO=StefanoGarzoni/WDS-Fuel-Policy-Analysis
fails=0; blocked=0; n=0
echo "B01 started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
got="$(git -C "$CLONE" rev-parse HEAD)"; echo "clone HEAD $got, origin $(git -C "$CLONE" remote get-url origin)"
[ "$got" = "$WANT" ] || { echo "FAIL: clone HEAD is not $WANT"; exit 1; }
[ -z "$(git -C "$CLONE" status --porcelain)" ] || { echo "FAIL: clone not clean"; exit 1; }
echo "tracked files $(git -C "$CLONE" ls-files | wc -l); core.autocrlf=$(git -C "$CLONE" config --get core.autocrlf || echo unset)"

echo "=== official-press v1 Release assets (D14)"
DL="$CAT/official-press/release_assets"; mkdir -p "$DL"  # normalize and package verify read the archives here
MAN="$CAT/official-press/manifest/github_release_assets.json"
LIST="$(python -I - "$MAN" <<'EOF'

import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
for a in m["assets"]: print(m["release_tag"], a["asset_name"], a["sha256"], a["bytes"], a["asset_id"], a["source_folder"])
EOF
)"
digests="$(gh release view official-press-raw-20261204 -R "$REPO" --json assets --jq '.assets[]|.name+" "+.digest+" "+(.size|tostring)')"
while read -r tag name sha bytes id folder; do
  gh release download "$tag" -R "$REPO" -p "$name" -D "$DL" || { echo "FAIL: download $name"; exit 1; }
  h="$(sha256sum "$DL/$name" | cut -c1-64)"; s="$(wc -c < "$DL/$name")"
  gd="$(echo "$digests" | awk -v n="$name" '$1==n{print $2}')"
  echo "asset $name id $id bytes $s sha256 $h github_digest $gd"
  [ "$h" = "$sha" ] && [ "$s" = "$bytes" ] && [ "$gd" = "sha256:$sha" ] || { echo "FAIL: $name does not match the manifest"; exit 1; }
  tar --force-local -tzf "$DL/$name" | grep -qE '^/|(^|/)\.\.(/|$)' && { echo "FAIL: unsafe member path in $name"; exit 1; }
  tar --force-local -xzf "$DL/$name" -C "$CAT/official-press/raw/"
  echo "  unpacked $(tar --force-local -tzf "$DL/$name" | grep -vc '/$') files into official-press/$folder"
done <<< "$LIST"

run() {  # run <dir relative to events-and-news> <expect: ok|d19|d24> <command...>
  local dir="$1" exp="$2"; shift 2; n=$((n+1))
  out="$(cd "$CAT/$dir" && "$@" 2>&1)"; rc=$?
  if [ $rc -eq 0 ]; then res=PASS; elif [ "$exp" = d19 ]; then res="BLOCKED (D19: OPEC originals local only)"; blocked=$((blocked+1))
  elif [ "$exp" = d24 ]; then res="BLOCKED (D24: post-S09 snapshot declined, local only, outside certified scope)"; blocked=$((blocked+1))
  else res=FAIL; fails=$((fails+1)); fi
  echo "[$res] ($dir) $* -> exit $rc: $(echo "$out" | grep -v '^\s*$' | tail -3 | tr '\n' ' ' | cut -c1-300)"; }

echo "=== policy-timeline (S09 regression: verify, S04-S06 replay, certified rows, loaders; post-S09)"
run policy-timeline ok python -I acquire_policy_timeline.py verify
run policy-timeline ok python -I profile_policy_timeline.py
run policy-timeline ok python -I validate_policy_timeline.py
run policy-timeline ok python -I normalize_policy_timeline.py
run policy-timeline ok python -I review_mase_excise_gaps.py
run policy-timeline ok python -I certify_policy_timeline.py
run policy-timeline ok python -I build_loader_policy_timeline.py
run policy-timeline ok python -I build_mase_monthly_s08_loader.py
run policy-timeline ok python -I gap-recovery/acquire_post_s09.py verify
run policy-timeline ok python -I gap-recovery/build_post_s09.py selftest
run policy-timeline ok python -I gap-recovery/build_loader_post_s09.py selftest
run policy-timeline ok python -I gap-recovery/build_loader_post_s09.py
echo "=== eu-sanctions"
run eu-sanctions ok python -I acquire_eu_sanctions.py verify
run eu-sanctions ok python -I profile_eu_sanctions.py
run eu-sanctions ok python -I validate_eu_sanctions.py
run eu-sanctions ok python -I normalize_eu_sanctions.py
run eu-sanctions ok python -I review_s08_open_cases.py
run eu-sanctions ok python -I build_loader_eu_sanctions.py
run eu-sanctions ok python -I build_partner_s08_loader.py
run eu-sanctions ok python -I gap-recovery/acquire_post_s09.py verify
run eu-sanctions ok python -I gap-recovery/build_post_s09.py selftest
run eu-sanctions ok python -I gap-recovery/eus_g6_refined_join.py selftest
run eu-sanctions ok python -I gap-recovery/build_loader_post_s09.py selftest
run eu-sanctions ok python -I gap-recovery/build_loader_post_s09.py
echo "=== official-press (raw from the Release assets above)"
run official-press ok python -I package_release_assets.py verify
run official-press ok python -I acquire_official_press.py verify
run official-press ok python -I profile_official_press.py profile
run official-press ok python -I validate_official_press.py validate
run official-press ok python -I normalize_official_press.py normalize
run official-press ok python -I certify_official_press.py selftest
run official-press ok python -I certify_official_press.py
run official-press ok python -I build_loader_official_press.py
run official-press d24 python -I gap-recovery/acquire_post_s09.py verify
run official-press d24 python -I gap-recovery/build_post_s09.py selftest  # reads the declined local snapshot
run official-press d24 python -I gap-recovery/package_post_s09.py verify
echo "=== opec-decisions (no originals on a clone: D19)"
run opec-decisions d19 python -I register_opec_snapshot.py verify
run opec-decisions ok python -I certify_opec_decisions.py selftest
run opec-decisions d19 python -I certify_opec_decisions.py verify
run opec-decisions ok python -I gap-recovery/od_g4_title_screen.py selftest
run opec-decisions ok python -I build_loader_opec_decisions.py build
run opec-decisions ok python -I s08_opec_decisions.py eia-loader
echo "=== category post-S09 (certified rows, dispositions, every post-S09 fingerprint)"
run gap-recovery ok python -I certify_post_s09.py selftest
run gap-recovery ok python -I certify_post_s09.py certify
run gap-recovery ok python -I certify_post_s09.py dispositions
for d in policy-timeline eu-sanctions official-press opec-decisions; do run gap-recovery ok python -I certify_post_s09.py verify "$d"; done

echo "=== v1 S09 fingerprint tables re-hashed in the clone"
python -I - "$CAT" <<'EOF'
import hashlib, re, subprocess, sys
from pathlib import Path
cat = Path(sys.argv[1]); row = re.compile(r"^\| \[([^\]]+)\]\(([^)]+)\) \|.*`([0-9a-f]{64})` \|")
for ds in ("policy-timeline", "eu-sanctions", "official-press", "opec-decisions"):
    ok = bad = absent = 0
    for line in (cat / ds / "CERTIFICATION.md").read_text(encoding="utf-8").splitlines():
        m = row.match(line)
        if not m: continue
        p = (cat / ds / m.group(2)).resolve()
        if not p.is_file(): absent += 1; print(f"  {ds}: not in clone {m.group(2)}"); continue
        if hashlib.sha256(p.read_bytes()).hexdigest() == m.group(3): ok += 1
        else:  # a checkout EOL conversion changes working-tree bytes only: compare the Git blob itself
            rel = p.relative_to(cat.parents[1]).as_posix()
            blob = subprocess.run(["git", "-C", str(cat), "show", f"HEAD:{rel}"], capture_output=True, check=True).stdout
            same = hashlib.sha256(blob).hexdigest() == m.group(3)
            bad += not same; ok += same
            print(f"  {ds}: working-tree bytes differ (checkout EOL), Git blob {'EQUAL' if same else 'DIFFERS'}: {m.group(2)}")
    print(f"{ds} CERTIFICATION.md fingerprints: {ok} equal, {bad} differ, {absent} not in clone")
EOF

echo "=== clone tracked files unchanged after the replay"
st="$(git -C "$CLONE" status --porcelain --untracked-files=no)"
if [ -z "$st" ]; then echo "PASS: no tracked file changed"; else echo "FAIL: tracked files changed:"; echo "$st"; fails=$((fails+1)); fi
echo "untracked (generated or unpacked, git-ignored): $(git -C "$CLONE" status --porcelain --ignored | grep -c '^!!') paths"
echo "B01 ended $(date -u +%Y-%m-%dT%H:%M:%SZ): $n commands, $fails FAIL, $blocked BLOCKED by design"
[ $fails -eq 0 ]
