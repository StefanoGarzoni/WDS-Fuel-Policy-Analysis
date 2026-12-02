# Eurostat charging — regional additive S09 and post-S09 closure (2026-12-02)

**S09 · Analysis Ready, selected complementary regional scope; P01–P07 closed.** [National certificate](../CERTIFICATION.md) unchanged. [P05 candidate](REGIONAL_CANDIDATE_20261202.md) · [SQL evidence](regional_20261202/sql_evidence.json) · [Review](regional_20261202/s09_review.json) · [Release manifest](regional_20261202/release_manifest.json) · [Fresh retrieval](regional_20261202/fresh_release_retrieval.json).

| Verified scope | Count |
| --- | ---: |
| National / new regional source snapshots | 2 / 5 |
| National / new regional native positions | 4,270 / 596,808 |
| Combined native positions | 601,078 |
| Regional numeric / absent / flagged missing | 322,790 / 273,522 / 496 |
| Regional genuine zeros | 50,067 |
| Regional charging / vehicle-stock view rows | 163,452 / 159,338 |
| National point view rows (unchanged) | 316 |
| Physical native duplicates | 0 |

## Gates and immutable replay

- Original baseline `6dce5a0464c1f8642404c4c6a7a18dec07f0f117`; owner SQL candidate `a6f5f347f4fec793b3a987e42b7aa705b634c839`. [Originals and normalized archive](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/eurostat-charging-regional-20261202): asset IDs 823352975 and 823352976, exact SHA-256 and sizes verified against server metadata, owner fresh retrieval of both PASS. Eurostat original content is kept separate from project transformations; see [reuse terms](https://ec.europa.eu/eurostat/help/copyright-notice).
- [Runner](regional_20261202/run_regional_sql.py), [candidate manifest](regional_20261202/candidate_manifest.json), [QA](regional_20261202/regional_qa.json), [snapshots](regional_20261202/regional_snapshots.csv), [acquisition manifest](regional_20261202/acquisition_manifest.json). Six remote text artifact SHA-256 pins independently recomputed and matched. Prior reviewer local two-pass normalization and reverse-index verification covered 596,808 positions; owner replay matched frozen manifest before SQL.
- [064](../../database/schema/064_eurostat_regional_transport.sql) adds regional fact and two numeric views; 001 and 042 unchanged. SQL Server 2022 Developer 16.0.4325.4; DDL applied twice; exact all-field readback twice for snapshots, national and regional facts; second-pass inserts zero. Trusted FKs, three negative rollbacks (sign, axis, FK) and full post-rollback readback PASS. National view regression exact, 316 rows.
- Independent SQL arithmetic: 5,601 access, 16,410 power, 3,038 share (0.005 pp tolerance), 5,752 count-bound pairs; zero violations. Comparisons are same-code/year within acquired cubes; no claim of geographic vintage harmonization or causal/independent-provider validation.

### Replay from repository plus verified Release assets

Retrieve the two assets via authenticated GitHub CLI using the release manifest, verify hashes before use. From the dataset folder, Python 3.11 standard library is sufficient for replay. Use a new output directory; do not overwrite certified exports:

```powershell
python gap-recovery/regional_20261202/run_regional_sql.py --archive $original --out $newOutput --expected gap-recovery/regional_20261202/candidate_manifest.json
```

For real SQL regression add `--sql --repo $baselineCheckout --ddl ../../database/schema/064_eurostat_regional_transport.sql`; baselineCheckout must be a detached clean checkout at the pinned baseline, with Docker Linux, ODBC 18 and pyodbc. Verify runner/DDL hashes (LF bytes); the runner is a disposable certification gate, not the integrated persistent loader.

## Residual limitations and review scope

Both national refreshes byte-identical; nine missing country-years retained. Seven 404 requests documented; EV stock alias fallback succeeded, travel time deferred (historical BE/NL/SK 2021 only), shared methodology acquired. EV stock 2011 missing from time axis; do not invent observations or zeros. Regional experimental data, overlapping NUTS levels, source vintages, access and units must remain distinct. No national backfill. Full geography harmonization and publication-time availability not proven.

Reviewer checked the remote text files and asset metadata, not a second binary download of the normalized Release or a second SQL server. Owner fresh download and verified SQL execution provide those gates. The outer owner evidence ZIP is not independently received; canonical evidence is retained in Git and the normalized Release. Integrated B01–B06, source-scoped production loader and independent DB restore remain pending. Next: IEA Global EV Trends.
