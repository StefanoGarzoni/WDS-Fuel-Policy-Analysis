# Acquisition R3 — actual index semantics, verified R2 reuse

R2 terminal result and archive SHA-256 `337f048368d1a630deda9a5242c21641ac8a99cf8600d7b289c0fd10e9bc4b73`: ZIP CRC passed, 133/133 receipt bytes/hash/size verified (131 R1 + two real direct HTTP XLS successes), 459 distinct URLs (434 bulletin + 25 annual), 326 pending. The fixed 33-link floor was wrong. The saved primary HTML publishes 25 annual filenames for every year 2002–2026 and explicitly redirects preliminary monthly data to bulletin Tav. 9. No evidence that the file named 2026 covers the full year. The frozen bulletin navigation advertises 2003–2026; 2016–2026 already indexed; 2003–2015 remain. Pre-2003 underlying data availability is not the same as a published downloadable index.

R3 [runner](collect_mase_consumption_r3.py) takes the exact R2 evidence archive (no need for the R1 ZIP). Reconstructs all archived indexes and exact link occurrences; verifies 133 originals and reuses their original retrieval metadata. Gate checks annual year coverage, official host and explicit monthly reference, not a stale total of 33. Discovers remaining 13 advertised years, BEN and methodology references, records unsupported/failed indexes and preserves rendered index HTML (plus original R1 response HTML retained from R2). Downloads the known 326 missing URLs first, with four bounded workers and per-completion receipts; only one annual-file sample before batch. Content-addressed object writes now serialized to avoid collisions between distinct URLs serving identical bytes. Reuses valid R3 cache on restart. No browser download events. Partial results are expected if historical links or index parsing fail; no S03 or full-history claim.

Reviewer offline checks on the actual R2 archive: hash, CRC, all 133 receipt hashes/sizes, exact ordered replay of all 459 occurrences and object format/path identities, 25 distinct annual years, 24 advertised bulletin years; primary gate accepts the real index and rejects missing year, empty inventory, external host and missing monthly reference. Full R3 runner and new live requests are pending owner self-test/execution. No numbered migration, source registry or main changes. Earlier recovery and original rights review remain open; the owner archive is not yet a GitHub-published source package.

## Reproduction

Use Python 3.11 x64, [pinned requirements](requirements-acquisition.txt), installed Playwright Chromium, and the exact R2 owner archive (SHA above). From the source directory:

```powershell
python -m pip install -r requirements-acquisition.txt
python -m playwright install chromium
python collect_mase_consumption_r3.py --recovery <R2-evidence.zip> --out <persistent-R3-directory> --self-test
python collect_mase_consumption_r3.py --recovery <R2-evidence.zip> --out <persistent-R3-directory>
```

Keep the R3 directory for resume and preserve the returned evidence ZIP. Acquisition is separate from semantic profiling, gap recovery, rights review and eventual GitHub Release publication. The 25 annual filenames and 24 bulletin index years describe the frozen source inventory, not certified monthly data coverage.
