# Final three datasets — post-S09 certification (2026-12-03)

**P01–P07 closed for the selected recovery scopes of Ember, EAFO and UNRAE.** Original certificates remain valid. [Candidate and failure history](FINAL_THREE_CANDIDATE_20261202.md) · [Real SQL proof](final_20261202/sql_evidence.json) · [Independent review](final_20261202/s09_review.json) · [Release manifest](final_20261202/release_manifest.json) · [Fresh retrieval](final_20261202/fresh_release_retrieval.json).

| Source | Previous | Additions | Current physical analytical rows/cells | Source snapshots |
| --- | ---: | ---: | ---: | ---: |
| Ember | 47,075 | 46,550 | 93,625 | 6 |
| EAFO | 17,560 | 177 | 17,737 | 451 |
| UNRAE | 64,424 | 1,296 | 65,720 | 241 |
| Total | 129,059 | 48,023 | 177,082 | 698 |

UNRAE also retains 10,879 separate native PDF tokens under 067; not harmonized observations. These totals count physical positions across vintages, not independent samples.

## Verified gate

- Baseline `7a5d4552c67e5bf2ea41e04b7364cb743d952e56`, reviewed candidate `e19f3beb1e7a49a63915921519f2f234f8b07ba1`, two commits ahead of then-current main, no divergence, 13 added files. All 13 Git blob identities match independently computed hashes of received evidence and R2 handoff bytes. Received evidence ZIP SHA-256 `450c152b162a3edb48e01dcda8bfdacda74693d62f63face5bb993fd20378f7a`. Both acquired and normalized assets match local bytes, manifest, remote size/digest and owner fresh retrieval. Nine export hashes/row censuses, overlapping evidence entries and frozen reviewer/owner coordinate audit exact.
- SQL Server 2022 Developer 16.0.4325.4 disposable gate: 11 migrations applied twice; 40 frozen baseline pins; 27 actual CHECK predicates, 707,557 evaluations with zero violations and exact staged readback; 17 logical load groups exact twice and zero second inserts; trusted constraints, six negative rollbacks and full post-rollback readback. Three existing view definitions and old-vintage rows unchanged. Ember share view 6,355 → 12,667; UNRAE monthly view 464 → 468; EAFO quarterly view 952 unchanged.
- 44 Jan–Nov 2026 Ember/UNRAE monthly pairs, including four November pairs exact (BEV 9,760; PHEV 16,708; ECV 26,468; total 132,474). Retrospective MASE joins 188 per Ember vintage; 61 new fleet date links. French AC vintage 21 exact native pairs, no value differences; distinct source bytes retained. Eleven other EAFO CSVs unchanged (217 referenced positions).
- 067 is additive; existing 032–036, 039–040, 046–047 unchanged. No permanent database or integrated restore claim.

## Reproduction

Retrieve both private [Release assets](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/electric-mobility-final-three-20261202) with authenticated GitHub CLI and check the manifest and SHA-256. Stage the exact certified runner files and adjacent 067 migration from raw Git objects (no CRLF conversion), then execute with Python 3.11, PyMuPDF 1.26.7, openpyxl 3.1.5, pyodbc 5.5.0, Docker Linux and ODBC 18:

```powershell
@'
import sys, subprocess, tempfile, hashlib
from pathlib import Path
repo, archive, out = sys.argv[1:]
ref = "e19f3beb1e7a49a63915921519f2f234f8b07ba1"
base = "01-data-collection/electric-mobility/gap-recovery/final_20261202/"
names = ["run_final_three_sql.py", "normalize_final_three.py", "verify_final_three.py", "check_local_types.py", "candidate_manifest.json", "reviewer_audit.json", "local_type_audit.json"]
paths = [base+n for n in names] + ["01-data-collection/database/schema/067_unrae_november_native_tokens.sql"]
with tempfile.TemporaryDirectory() as tmp:
    for p in paths:
        spec = ref+":"+p
        b = subprocess.check_output(["git","-C",repo,"cat-file","blob",spec])
        oid = subprocess.check_output(["git","-C",repo,"rev-parse",spec]).decode().strip()
        assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()==oid
        (Path(tmp)/Path(p).name).write_bytes(b)
    subprocess.run([sys.executable,"-B",str(Path(tmp)/names[0]),"--repo",repo,"--archive",archive,"--out",out,"--no-publish"],check=True)
'@ | python -B - $repo $archive $freshOutput
```

The runner reads pinned baseline Git objects directly and verifies the candidate; no duplicate release publication. The 067 DDL is in canonical schema. Full raw-to-baseline replay and persistent source-scoped integrated load remain B01–B06 work.

## Limits

Ember revised Brazil passenger-car scope; preserve both vintages, and never aggregate them together. EAFO has 11 renewed HTTP404, 38 cap-deferred routes and 87 map references; no exhaustive recovery claim or missing-to-zero conversion. UNRAE nine historical months and 21 publication hints remain unresolved, 25 previously unknown dates and one new unverified publication date; 72 remaining credit pages screened but not fully extracted. Ancillary native tokens lack fully harmonized semantics. No public redistribution permission asserted for EAFO/UNRAE originals. Local verification of uploaded bytes and remote digests is independent of the owner SQL run; reviewer did not repeat real SQL or binary download from GitHub.
