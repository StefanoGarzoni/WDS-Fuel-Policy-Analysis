# Category 3 preservation and replay archive

[Category](README.md) · [Governance audit](GOVERNANCE_AUDIT.md) · [Machine-readable inventory](archive_inventory.json)

**Status:** inventory and preservation tool prepared; owner vault population and availability verification pending. Existing S09 scopes unchanged. Inventory pins [92000bd](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/92000bd86a450a01d6c7b0e02723cbb4b6419905); subsequent changes require a new inventory checkpoint.

## Storage contract

| Location | Material |
| --- | --- |
| Dataset directory in Git | Versioned acquisition, recovery, profiling, normalization, QA, loaders, documentation and permitted raw/processed artifacts |
| Central database/schema | Canonical SQL migrations and ER/source registry; never duplicate active DDL |
| External vault / dataset / raw | Immutable originals not distributed in Git; exact archive/member references and SHA-256 |
| External vault / dataset / processed | Frozen derived exports and replay materials |
| External vault / dataset / handoff | Exact historical delivery packages, including superseded attempts |
| Dataset replay/history in Git | Recovered historic orchestration code; archival only, never run automatically |

The external vault must be outside the repository and temporary Downloads. A local copy is not an independent backup: retain a second access-controlled copy on a separate approved storage device or service, with matching hashes. Preserve licensing, attribution and access restrictions. Do not publish external original data merely because an archive is locally available.

## Inventory checkpoint

| Dataset | Original files outside Git | Derived/replay | Pinned handoffs | Git files |
| --- | ---: | ---: | ---: | ---: |
| [aci-fleet](aci-fleet/README.md) | 3 | 5 | 0 | 33 |
| [charging-infrastructure](charging-infrastructure/README.md) | 2 | 2 | 0 | 9 |
| [electricity-prices](electricity-prices/README.md) | 0 | 0 | 1 | 9 |
| [eurostat-charging](eurostat-charging/README.md) | 1 | 0 | 1 | 17 |
| [ev-registrations](ev-registrations/README.md) | 0 | 0 | 1 | 14 |
| [global-ev-trends](global-ev-trends/README.md) | 4 | 5 | 1 | 11 |
| [italy-registrations](italy-registrations/README.md) | 4 | 2 | 0 | 20 |
| [motus-e-charging](motus-e-charging/README.md) | 2 | 12 | 1 | 19 |
| [public-charging-costs](public-charging-costs/README.md) | 2 | 5 | 2 | 10 |
| [vehicle-affordability](vehicle-affordability/README.md) | 1 | 1 | 0 | 3 |
| Total | 19 | 32 | 7 | 145 |

Counts are pinned artifact entries, not distinct observations or proof of a complete archive. Some derived files may already be present in Git or reproducible from another immutable artifact. Shared input references are recorded rather than duplicated (IEA source archives; EAFO/Ember reference inputs used by Motus-E). Member-level shared-input and full replay validation remain part of final review. Unknown earlier delivery-package names and ACI multipart exports must be reconciled against the owner's inventory; do not guess their identity.

## Preservation procedure

1. Fetch main and run [archive_category3.py](archive_category3.py) using the local repository, a stable vault, and explicit search directories containing prior downloads/exports. It reads Git objects at the pinned commit, verifies Git blob identity, length and any recorded SHA-256; matches external artifacts by name and exact SHA-256; copies without overwriting or moving originals; verifies copied bytes.
2. Keep the generated JSON audit report in the vault. Resolve `NOT_FOUND`, `HASH_MISMATCH`, `DESTINATION_MISMATCH`, `COPY_FAILED` and `GIT_FAILED` explicitly. Missing originals require retrieval of the exact frozen bytes; missing derived files require verified replay or extraction from pinned packages. Do not silently substitute newer data.
3. Classify unlisted relevant ZIP names and auxiliary/historical code, reconcile multipart and embedded artifacts, then verify the second backup. Record aggregate evidence and paths relative to the vault in Git; no private absolute paths or restricted data uploads.
4. After preservation, complete affordability, perform category gap recovery and audit all code, manifests, database migrations, views, dependencies and documentation. New inputs and exports require updated inventories. Do not equate preservation with analytical certification.

Example (PowerShell, adjust locations):
```powershell
git fetch origin main
python archive_category3.py --repo "<repository>" --vault "$HOME\WDS-Research-Archive\electric-mobility" --search "$HOME\Downloads"
```

Use the exact script from the repository or its SHA-256-verified copy: `61bcc0d899fe898d2978a1ddfcdbb83b926efe8d4c103f646ef4b3929de65f41`. Python 3.11 standard library and Git; no Docker, network retrieval, checkout or database mutation performed by the script.

## Historical orchestration recovered

The following wrappers were recovered byte-exact from verified handoffs and stored for audit, not as current replay commands. Their branch/base guards and staging logic are historical.

| Dataset | Wrapper | SHA-256 |
| --- | --- | --- |
| Eurostat charging | [run_handoff.ps1](eurostat-charging/replay/history/run_handoff.ps1) | `d3076fd8b2f3ea03a05fda04c0f70d03704100f34b987cae6c71eb15b6f637a1` |
| IEA global trends | [run_handoff.ps1](global-ev-trends/replay/history/run_handoff.ps1) | `3878f5b14fb600d236c6203d4fe1dcda652f356aad6fbdeb14de360bc9e375e0` |
| MIMIT charging R0/R1 (identical wrapper) | [run_handoff.ps1](public-charging-costs/replay/history/run_handoff.ps1) | `47ac9e67dbb73f2a778bbcec538a8ac495c3192f1e27c60f44650ae09ab1aecf` |

Use each dataset's current documented replay instructions instead. R0 and R1 packages remain separate to preserve the actual SQL runner difference.

## Verified so far

- Inventory derived from existing frozen manifests/reviews and full Git tree; 145 dataset-specific non-Markdown Git files pinned by blob and length. Central DDL and cross-category dependencies remain versioned and will undergo the final integrated audit.
- Eight external originals and four handoffs available to reviewer matched their exact SHA-256. Remaining owner files not independently accessible in this session.
- Preservation script: Python compilation and synthetic local Git fixture pass (copy, rerun, pinned binary data, matching historical package, missing input, wrong hash, non-overwrite of a conflicting destination and unchanged Git). This is not a real owner-vault run.
