#!/usr/bin/env python3
"""Stage the exact tested SQL runner assets without modifying canonical repository files."""
import argparse, hashlib, json
from pathlib import Path
HERE = Path(__file__).resolve().parent

def digest(data):
    return hashlib.sha256(data).hexdigest()

def stage(dataset, out):
    dataset = dataset.resolve()
    phase = dataset.parents[1]
    manifest = json.loads((dataset / 'processed/sql_candidate_manifest.json').read_text(encoding='utf8'))
    assets = {n: dataset / n if n.endswith('.py') else phase / 'database/schema' / n for n in manifest['runner_files']}
    assets['monthly_ev_sales.csv'] = phase / 'electric-mobility/ev-registrations/raw/monthly_ev_sales.csv'
    expected = dict(manifest['runner_files'], monthly_ev_sales_csv=manifest['ember_sha256'])
    expected['monthly_ev_sales.csv'] = expected.pop('monthly_ev_sales_csv')
    prepared = {}
    for name, path in assets.items():
        data = path.read_bytes()
        if digest(data) != expected[name] and name.endswith(('.sql', '.py')):
            lf = data.replace(b'\r\n', b'\n')
            candidates = [v for v in (lf, lf.replace(b'\n', b'\r\n')) if digest(v) == expected[name]]
            if len(candidates) == 1:
                data = candidates[0]
        if digest(data) != expected[name]:
            raise ValueError('Frozen runner asset mismatch: ' + name)
        prepared[name] = data
    out.mkdir(parents=True, exist_ok=False)
    for name, data in prepared.items():
        (out / name).write_bytes(data)
    print('ACI_RUNNER_ASSETS_PASS', len(prepared), flush=True)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--dataset', type=Path, default=HERE)
    a = p.parse_args()
    stage(a.dataset, a.out)
