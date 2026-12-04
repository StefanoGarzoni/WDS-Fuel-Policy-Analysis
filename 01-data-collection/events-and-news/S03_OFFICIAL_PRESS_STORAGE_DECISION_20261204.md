# Category 5: `official-press` raw storage decision (2026-12-04)

[Category](README.md) · [official-press](official-press/README.md)

**D14: settled 2026-12-04 by the project owner, option (b).** The stored MIMIT pages are kept as GitHub Release assets of this repository, not as Git commits.

The four `raw/` snapshot folders hold about 304 MB of item pages, plus 93 MB in the superseded orphan folder (OP-002). They are packed into one deterministic `.tar.gz` per folder by [`package_release_assets.py`](official-press/package_release_assets.py). The archives total 66 MB, and none is over 100 MB.

- **Committed to Git:**
  - every `raw/SNAPSHOT_MANIFEST_*.csv`, which keeps the per-page SHA-256, URL and retrieval time;
  - [`manifest/github_release_assets.json`](official-press/manifest/github_release_assets.json), which records each archive's SHA-256, size, source folder and file count, and its asset ID after upload;
  - the scripts.
- **Not committed** (excluded by `official-press/.gitignore`): the `raw/<snapshot>/` folders and `release_assets/`. The local copies are working caches only, not the authoritative store.
- **Check:** `package_release_assets.py verify` confirms three things: each archive matches its manifest entry, its members are byte-identical to the files on disk, and packing the same folder again gives the same archive bytes. Passed on 2026-12-04.
- **Upload:** done 2026-12-04 at the owner's request ([release `official-press-raw-20261204`](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/official-press-raw-20261204)). For all four assets the SHA-256 digest and size reported by GitHub equal the local values, and the asset IDs are recorded in the manifest. The Phase 01 archive rule is met for this dataset.
