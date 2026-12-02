# IEA Global EV Trends — supplementary S09 / post-S09 closure (2026-12-02)

**S09 — Analysis Ready for the selected supplementary native scope; P01–P07 closed.** Original [certification](../CERTIFICATION.md) remains valid. [Cumulative review and R1/R2/R3 history](CUMULATIVE_CANDIDATE_20261202.md) · [SQL evidence](supplement_20261202/sql_evidence.json) · [Independent review](supplement_20261202/s09_review.json) · [Release manifest](supplement_20261202/release_manifest.json) · [Fresh retrieval](supplement_20261202/fresh_release_retrieval.json).

| Scope | Count |
| --- | ---: |
| Existing trend positions | 60,285 |
| Supplementary native positions | 35,051 |
| Total trend positions | 95,336 |
| New contributing snapshots / documents | 176 / 176 |
| Numeric supplementary positions | 29,726 |
| New workbook / annex / printed / assumption / periodic | 16,436 / 9,835 / 48 / 54 / 12 |
| Chart CSV / options positions | 8,492 / 174 |
| Blank / explicit missing / ragged absent / text | 5,263 / 30 / 25 / 7 |
| Native numeric zeros / negatives | 1,262 / 198 |

## Gates

- Frozen baseline `870721b2dc68f72d6f8380d6a82098b20004be41`; reviewed owner commit `285c984120d3238ce92c43473d458f9381a8efd1`. Candidate adds 15 files only. Three private [Release assets](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/iea-trends-supplement-20261202) verified against GitHub server size/digest and owner fresh download evidence. Nine remote text SHA-256 pins independently recomputed; all match. Original archives retained, no blanket public redistribution permission.
- [065 additive DDL](../../database/schema/065_iea_trend_supplement.sql) leaves 043/045 unchanged. SQL Server 2022 Developer 16.0.4325.4 disposable gate. Joint baseline 41 snapshots, 108,874 annual positions, 33 affordability chart documents, 1,551 chart positions; 176 new snapshots/documents and 35,051 new cells. Combined source snapshot count 217. All seven logical load groups exact twice; zero second inserts; all seven old views exactly unchanged, including definitions. 136,862 numeric wire values checked, six scientific tokens converted to exact fixed-point, six real SQL conversion probes. All seven new CHECK predicates zero violations over full staged data; trusted FK/CHECK; six negative rollbacks; exact post-rollback readback.
- New views: 2025 vintage 16,424, numeric legacy supplement 5,282, model assumptions 54, periodic statements 12, trend-native chart positions 7,968. Eight cross-category chart references excluded from trend-native view.
- Exact native historical cross-vintage comparisons 10,904, 2,152 differences; 1,338 focus comparisons, 276 differences. No overwrite or forced label harmonization. Native Projection-STEPS years 2020–2024 and 2030 retained as projections (1,474 + 346 positions); earlier shorthand stating all projection rows are 2030 superseded.
- [Coordinate audit](supplement_20261202/owner_coordinate_audit.json): 16,436 workbook + 9,835 annex + 114 selected other PDF + 8,666 chart positions (including explicit ragged positions); exact replay and retained native coordinates. PDF checks use geometry/text sequence and pinned extraction patterns, not a second manual transcription.

## Reproduce

Retrieve three assets via authenticated GitHub CLI using the release manifest; verify sizes and SHA-256. From the dataset folder, Python 3.11 and PyMuPDF 1.26.7:

```powershell
python gap-recovery/supplement_20261202/run_supplement_sql.py --first $first --residual $residual --out $newOutput --expected gap-recovery/supplement_20261202/candidate_manifest.json
```

For real SQL regression add `--sql --repo $baselineCheckout --ddl ../../database/schema/065_iea_trend_supplement.sql`; baselineCheckout is clean at the pinned baseline, Docker Linux, ODBC 18, pyodbc. Use LF-pinned files, a fresh output directory and disposable database. Runner is a certification gate, not persistent integrated loader. Original archive paths and transfer copies are retained for audit.

## Residual limitations

Annual refresh unchanged, annual 2026 API empty; H1 selected rounded statements and full-year expectation remain distinct. No complete monthly feed claimed. 168 charts native, 160 trend scope and eight cross-category reference charts; preserve mixed axes, signed plot geometry, repeated labels and alternative representations; do not aggregate blindly. 13 PDFs/1,692 pages screened, 617 candidate pages; selected annex and printed facts extracted, no exhaustive body transcription or invented estimates. Policy Explorer 2025 remains Category 2 reference only. Italy/Spain legacy Others not disaggregated.

Reviewer verified remote text and server asset digests, not a second binary retrieval or SQL execution; owner fresh retrieval and real SQL supply these gates. Outer evidence ZIP not separately received; canonical evidence is in Git and normalized Release. Integrated B01–B06 and persistent source-scoped loader remain pending. Next: Vehicle Affordability post-S09.
