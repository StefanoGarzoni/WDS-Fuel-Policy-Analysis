#!/usr/bin/env python3
"""Route certified recovery rows into source-specific 26-column SQL-shaped exports.
The three recovery-workspace inputs remain the immutable evidence of the real SQL run.
Do not load both these routed exports and their input files.
"""
import argparse, csv, gzip, hashlib, json
from pathlib import Path
from run_gap_sql_local import preflight_recovery, NEWCOLS, REC, FUEL


def route(root, archive, out=None):
    rows, _, _ = preflight_recovery(archive, root / REC)
    result = {}
    for kind, slug in [('wholesale', 'refined-wholesale'), ('margin', 'retail-margins')]:
        rr = sorted((r for r in rows if r['dataset'] == kind), key=lambda r: r['observation_id'])
        dest = out / slug if out else root / FUEL / slug / 'processed'
        dest.mkdir(parents=True, exist_ok=True)
        path = dest / f'{kind}_recovery_observations.csv.gz'
        # UTF-8, canonical LF, deterministic gzip header; no new IDs or values.
        import io
        buf = io.StringIO(newline='')
        w = csv.DictWriter(buf, fieldnames=NEWCOLS, extrasaction='ignore', lineterminator='\n')
        w.writeheader(); w.writerows(rr)
        raw = buf.getvalue().encode('utf-8')
        bio = io.BytesIO()
        with gzip.GzipFile(filename='', mode='wb', fileobj=bio, mtime=0, compresslevel=9) as gz:
            gz.write(raw)
        data = bio.getvalue()
        if path.exists() and path.read_bytes() != data:
            raise ValueError(f'Refusing to overwrite differing export: {path}')
        path.write_bytes(data)
        got = list(csv.DictReader(io.StringIO(gzip.decompress(data).decode('utf-8'))))
        assert got == [{k:str(r[k]) for k in NEWCOLS} for r in rr]
        result[kind] = dict(rows=len(rr), csv_sha256=hashlib.sha256(raw).hexdigest(), gzip_sha256=hashlib.sha256(data).hexdigest())
    return result

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive', type=Path, default=Path.home()/'WDS_CIF_MED_GAP_RECOVERY.zip')
    p.add_argument('--repo-root',type=Path,default=Path(__file__).resolve().parents[3])
    p.add_argument('--out',type=Path)
    a=p.parse_args();print(json.dumps(route(a.repo_root,a.archive,a.out),indent=2))
