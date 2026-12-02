# IEA Vehicle Affordability — supplementary S09 / post-S09 closure (2026-12-02)

**S09 — Analysis Ready for selected supplementary native scope; P01–P07 closed.** [Original certification](../CERTIFICATION.md) unchanged. [Cumulative review](CUMULATIVE_CANDIDATE_20261202.md) · [SQL evidence](supplement_20261202/sql_evidence.json) · [Review](supplement_20261202/s09_review.json) · [Release manifest](supplement_20261202/release_manifest.json) · [Fresh retrieval](supplement_20261202/fresh_release_retrieval.json).

| Scope | Count |
| --- | ---: |
| Baseline annual positions | 48,589 |
| Baseline native chart positions | 1,551 |
| New native positions | 985 |
| Total physically stored affordability positions | 51,125 |
| Additional references to existing 065 (not copies) | 624 |
| New snapshots / documents | 20 / 20 |
| New numeric positions | 822 |
| CSV / options / printed claims / revision evidence | 832 / 102 / 27 / 24 |

## Certification

- Frozen baseline `a7c51df615a7ce0188e41a3b8de338c2f0520ae5`; reviewed owner commit `e307a890d62b46a1b65e9bf126386839d35cb18a`. Only 14 added files. Both private [Release assets](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/iea-affordability-supplement-20261202) verified against server size/digest and owner fresh retrieval. Nine text SHA-256 pins independently recomputed, all match.
- [066 additive DDL](../../database/schema/066_iea_affordability_supplement.sql) leaves 043/045/065 unchanged. SQL Server 2022 Developer 16.0.4325.4 disposable gate. 217 baseline + 20 new snapshots; 108,874 annual positions, 1,551 original chart positions, 35,051 trend supplementary positions, 985 new positions. All ten logical load groups exact twice; zero second inserts. All 12 previous views and definitions unchanged. 137,684 exact numeric wire values; six SQL decimal probes, seven actual CHECK predicates with zero violations, trusted FK/CHECK, six negative rollbacks and exact post-rollback readback.
- New views: 934 chart native positions, 27 printed claims, 24 corrigendum values, 27 TCO source rows, 624 shared 065 references. Owner coordinate verification covers all 985 positions, including 934 reverse chart coordinates, 27 text anchors and 24 visually checked corrigendum labels.
- TCO (EUR 2025 MER, five-year modelled BEV-minus-ICE difference / payback years): IT 5545/12.3, DE 3736/9.5, FR 1745/6.6, ES 4889/10.4. Duplicate Slovakia labels flagged; Estonia absent. No reassignment. Corrigendum: 12 original/corrected pairs, eight changed; archived report incorporates corrected p109 and p209. No blanket annual replacement. Preserve native chart signs/axes, approximate claims and scenario distinctions.

## Reproduce

Retrieve both assets via authenticated GitHub CLI using the release manifest, verify hashes; also retrieve the two original Trend supplement archives pinned in the same manifest. From the dataset folder, Python 3.11 and PyMuPDF 1.26.7:

```powershell
python gap-recovery/supplement_20261202/run_affordability_supplement_sql.py --archive $archive --out $newOutput --expected gap-recovery/supplement_20261202/candidate_manifest.json
```

For real SQL regression add `--sql --repo $baselineCheckout --first $first --residual $residual --ddl ../../database/schema/066_iea_affordability_supplement.sql`; baselineCheckout must be clean at the pinned baseline, Docker Linux, ODBC18 and pyodbc. Verify LF-pinned files, use a fresh output directory. Runner certifies a disposable database, not persistent integration.

## Limitations

Annual MSRP gaps (2020, IT/FR after 2022, ES) remain. TCO and modelled operating cost are not equivalent to MSRP. Selected PDF extraction only; replacement figures retained as original evidence, no complete transcription or pixel estimates. No blanket public redistribution permission. Seven cross-category charts referenced rather than copied; tariff chart excluded (policy scope). Reviewer verified remote text/digests, not a second binary download or SQL execution. Owner fresh retrieval and real SQL provide those gates. Attached handoff archive matched original input pin; outer owner evidence ZIP not separately received, canonical evidence in Git and normalized Release. Persistent integrated B01–B06 pending. Next: Ember.
