# Category 5: `official-press` S06 decisions for S07 (2026-12-04)

[Category](README.md) · [official-press](official-press/README.md) · [S05 decisions (D15)](S05_OFFICIAL_PRESS_DECISIONS_20261204.md)

**D16: settled 2026-12-04 by the project owner ("avvia il prossimo passo con queste 3 scelte consigliate"). The recommended option for each of the three questions left open by the `official-press` S06 section before S07 Database Integration.** Recorded before any DDL was written.

- **Registry status (`database/source_catalog.csv`):** the `design_status` of `EVENTS_AND_NEWS__OFFICIAL_PRESS` stays `candidate` until DDL exists. At S07, once the migration file is written, it is set to the existing value `ddl_defined`. No new vocabulary value is introduced.
- **Snapshot lineage columns:** the extra provenance columns of `processed/source_snapshots.csv` (`url`, `kind`, `bytes`, `snapshot_manifest`, `release_tag`, `release_asset_name`, `release_asset_id`, `release_asset_sha256`) go into a companion table defined in the same migration, so that nothing stays only in CSV. The core rows (`source_id`, `snapshot_sha256`, `raw_file_path`, `retrieved_at`, `published_at`) still go to the shared `wds.source_snapshots` of migration 001, as for the other datasets.
- **SQL types:** the SQL types proposed in the S06 column mapping of the dataset README are the base for the DDL. They are to be proven on the disposable database; a type that the database proves unworkable is changed in the DDL and the change is documented with its reason.
