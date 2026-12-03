# Integrated database — B01 metadata inventory (2026-12-03)

**Metadata inventory complete; B01 byte retrieval and full replay, B02 actual SQL and B03–B06 remain open.** Frozen commit `6af98d24e3026a4698dde1df9d6cf500c663b886`. [Scope, exact Git tree and source/loader inventory](build_scope_20261203.json) · [129 Release asset pins](build_assets_20261203.json) · [Build/restore contract](BUILD_RESTORE.md).

31 primary dataset certificates identified: 13 fuel, ten mobility, eight policy. 40 in-scope source IDs (nine companions), 53 total in catalog, 13 other primary datasets excluded. Category 2 inclusion is limited to the documented S09 subsets; flags, excluded rows and as-of/known-at semantics must be preserved and independently checked before integrated analytical use. No new certification of the colleague's raw data asserted.

28 private Releases / 129 assets / 9,651,195,400 compressed bytes: exact names, byte lengths and SHA-256 digests matched to existing manifests or certificates (94 MIMIT archive assets, 35 other assets). Separate CIF recovery archive on pinned unrelated Git commit `9cdd2804edeac8c4aa2e7a49238c847a6254ae41`: seven ordered parts, 228,289,667 bytes, whole SHA-256 in archive retention evidence. The inventory includes four pinned Git subtrees, every canonical migration (001–067), source-specific certificate and candidate loader paths, and shared workspaces. Candidate loader filenames are discovery, not execution instructions.

## Next implementation

- B01 actual retrieval: fresh bare Git object cache, binary SHA checks, all 129 Release assets and ordered CIF assembly; resume only from verified receipts. Preserve private scope; no public redistribution. No existing Downloads dependency. Record capacity, actual bytes, failures and exact Git object identities.
- B02: same frozen 67 migrations, real SQL Server 2022 isolated temporary container, trusted CHECK/FK and catalog target existence, actual schema inventory, no data load/backup.
- B03: source-scoped loading adapters, streamed MIMIT quarters (385,935,154 certified price facts and 94,609,790 unique station-day facts), nonzero/zero-run encoding, source-native matrices, immutable snapshot IDs, no whole-table memory sets. Verify actual storage/log footprint before large load. B04 integrated exact validation/joins and policy subset filters; B05/B06 native backup and independently restored instance.
