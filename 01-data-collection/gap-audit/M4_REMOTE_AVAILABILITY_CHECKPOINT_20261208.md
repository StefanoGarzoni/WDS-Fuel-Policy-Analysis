# M4 — remote availability metadata and mobility baseline audit (2026-12-08)

**Metadata and path checkpoint PASS; complete raw/structured and loader audit pending.**

- All 38 repository releases, 151 assets, 11,539,375,648 bytes (including backup/evidence assets); all assets report SHA-256 digests.
- 126/126 explicit manifest entries checked across 15 manifests, all matching tag/name/size/digest and asset ID when pinned; includes all 94 MIMIT original archives (47 registry/price pairs).
- All 58 historical mobility archive inventory entries matched current per-dataset manifests (none missing from manifest inventory). 47 Git path/blob/size matches, 5 release metadata matches, 6 exact remote Git byte SHA matches using resolved alternate paths. 0 unresolved in this checkpoint.

[Release metadata inventory](M4_RELEASE_METADATA_20261208.json) · [Mobility baseline bindings](M4_MOBILITY_BASE_BINDINGS_20261208.json) · [Git tree census](M4_TREE_ASSET_CENSUS_20261208.json).

The 58 mobility entries are a historic archive baseline, not all mobility additive inputs. Historical NOT_FOUND statuses from the 2026-11-29 checkpoint are not current proof of missing data. Release metadata matching is not a fresh binary download. Source-specific actual member checks remain based on owner evidence where available, not implied by this review. A file's presence is not proof of correct load role; distinguish raw, structured, evidence, backup and superseded artifacts. Need remaining Category 1/2/5 raw and normalized artifact manifests, C3 additive bindings, C4 complete replay adapters, and explicit local-only OPEC exception. MIMIT raw archives present; normalized historical availability/reproduction still to reconcile. No integrated DB or main update.
