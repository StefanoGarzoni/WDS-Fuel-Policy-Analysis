# MIMIT historical station registry — S09 certification

**S09 · Analysis Ready for the source-frozen historical registry, 2015-Q1–2026-Q3** (47 verified original quarters, 47 original registry archives). Version: **MIMIT-HISTORICAL-STATION-REGISTRY-2026-11-23**.

## Original source and certification scope

- First-party source: [MIMIT historical archive](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi). Complete 47-quarter dual-feed originals are preserved externally as [94 immutable, SHA-256-verified GitHub Release assets](../mimit-station-prices/manifest/github_release_assets.json).
- Requested 1970 floor is constrained by the actual archive availability, beginning 2015. Source-vintage upper limit is **2026 Q3**; no future or unobserved dates have been invented.
- 94,610,645 original source station-day rows → **94,609,790** canonical unique station/day rows, **855** exactly identical original duplicates (retained in TARs, not duplicated in SQL). All **30,008** malformed source field widths were handled by auditable original-byte-linked rules; **0** unrecoverable rows remain.
- S05 classified source abnormalities; S06 normalization preserves full original text and SHA identifiers. Original missing dates and anomalous/missing geocoordinates are not forward-filled, interpolated or substituted.
- Real SQL Server 2022 S07 proved each of the 47 entire original quarters with every normalized field compared to SQL; subsequent full import inserted **0** records in each quarter; deliberate source-data mutation was detected and rolled back. Tests ran in isolated CI databases, **not** a claimed permanently populated WDS database.

## Verified cross-source and cross-quarter checks

- Real MIMIT price-to-registry same-day SQL LEFT JOIN: **137,247** original Benzina/Gasolio daily price facts tested on two first-party source days; **137,114** had same-day anagrafica and **133** retained NULL geography, without importing attributes from another date. This is a **targeted real-SQL source join test**, not full original historical price-series SQL certification.
- Complete adjacent original registry quarters coexisted in one isolated SQL Server DB for **2015 Q4 → 2016 Q1** and **2026 Q2 → 2026 Q3**. Original station IDs, quarterly SHA relationships, all facts, repeated imports and a deliberate corruption/rollback were checked.
- SQL entities: [registry schema 008](../../database/schema/008_station_registry_snapshots.sql), [lossless historical manager widening 024](../../database/schema/024_mimit_registry_original_manager_unbounded.sql); actual-source normalizer and SQL loader remain in this dataset directory.

## Reproducibility and limitations

[Machine-readable full S09 evidence](processed/2015_2026_historical_registry_s09_evidence.json) includes all 47 source SHA256s, original source/SQL row counts, normalized checksums and SQL proof references. Original CSV TARs remain unchanged in their Release assets; heavy source-derived normalized files are deterministic and reproducible from immutable originals, not misrepresented as committed Git blobs.

**Not covered by this S09:** the separate **2015–2026 historical station-price dataset**, which remains at its independently evidenced lifecycle stage; the MIMIT single-current-day 2026-11-22 dataset has its own distinct S09 certificate. Source-coordinate uncertainty, genuine missing source days and unmatched historical price observations remain caveats.

## Evidence runs

- [S04 full original source audit](processed/2015_2026_full_source_s04_qa.json)
- [S05 full original source recovery](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45156535194)
- [S06 complete original-source normalized history](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45156535165)
- [S07 47-quarter real SQL original-source proof](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45157622732)
- [S08 original same-day price/registry join](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45158443326)
- [S08 adjacent-original-quarter shared-database proof](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45160221870)
