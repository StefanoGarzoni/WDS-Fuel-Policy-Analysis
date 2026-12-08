#!/usr/bin/env python3
"""Read-only GitHub-first staging for certified Cat4 inputs. Never connects to SQL."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

REPO = 'StefanoGarzoni/WDS-Fuel-Policy-Analysis'
BASE = '01-data-collection/'
CAT = BASE + 'socioeconomic-demand/'
PIN = '65b50dfd0b12db803dc77294da84fa7fb5e887c4'
MANIFEST = 'gap-audit/CAT4_REMOTE_STAGE_MANIFEST_20261208.json'
OLD_DOCS = '6c27fc4b8ed60a3b550ff9e1986b96977da167d6ee82bb9f14ca7c13113e9865'
MILEAGE_SHA = 'a7d2be1238fabf1cedd58c7f1cfbac269caad3426dfb9e86e7bee4d7b005e005'


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def js(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def fp(x):
    return sha(js(x).encode('utf-8'))


def write(path, x):
    path.write_bytes((json.dumps(x, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('utf-8'))


def run(*args, timeout=180):
    return subprocess.check_output([str(x) for x in args], timeout=timeout)


def git_blob(repo, ref, path, pin=None):
    b = run('git', '-C', repo, 'cat-file', 'blob', ref + ':' + path)
    actual = hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()
    require(pin is None or pin == actual, 'Git blob mismatch ' + path)
    return b


def safe(name):
    p = PurePosixPath(name)
    return bool(name) and not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name and str(p) == name and not name.endswith('/')


def member_manifest(z, external=None):
    names = z.namelist()
    require(len(names) == len(set(names)) and all(safe(n) for n in names), 'unsafe/duplicate ZIP members')
    m = json.loads(z.read('manifest.json'))['members']
    require(set(names) == set(m) | {'manifest.json'}, 'ZIP member inventory')
    if external is not None:
        require(m == external, 'external member manifest mismatch')
    for n, r in m.items():
        require(z.getinfo(n).file_size == r['bytes'], 'member length ' + n)
        with z.open(n) as f:
            require(hashlib.file_digest(f, 'sha256').hexdigest() == r['sha256'], 'member SHA ' + n)
    return m


def put_file(path, source, pin):
    if path.exists():
        require(path.is_file() and digest(path) == pin, 'existing file differs ' + str(path))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.partial')
    require(not temp.exists(), 'partial file exists ' + str(temp))
    try:
        with temp.open('xb') as f:
            shutil.copyfileobj(source, f, length=1024 * 1024)
        require(digest(temp) == pin, 'copy SHA ' + str(path))
        temp.replace(path)
    finally:
        if temp.exists():
            temp.unlink()


def verify_asset(p, spec):
    require(p.is_file() and p.stat().st_size == spec['bytes'] and digest(p) == spec['sha256'], 'asset pin ' + spec['name'])


def fetch_asset(spec, target, caches, releases):
    tag, name = spec['tag'], spec['name']
    if tag not in releases:
        releases[tag] = json.loads(run('gh', 'api', 'repos/' + REPO + '/releases/tags/' + tag))
    rel = releases[tag]
    require(rel['id'] == spec['release_id'] and not rel['draft'], 'release identity ' + tag)
    hits = [x for x in rel['assets'] if x['name'] == name]
    require(len(hits) == 1, 'release asset identity ' + name)
    a = hits[0]
    require(a['id'] == spec['asset_id'] and a['size'] == spec['bytes'] and a['digest'] == 'sha256:' + spec['sha256'] and a['state'] == 'uploaded', 'remote asset metadata ' + name)
    p = target / name
    if p.exists():
        verify_asset(p, spec)
        return p, 'STAGED_VERIFIED'
    for root in caches:
        candidate = root / name
        if candidate.is_file() and candidate.stat().st_size == spec['bytes'] and digest(candidate) == spec['sha256']:
            with candidate.open('rb') as f:
                put_file(p, f, spec['sha256'])
            return p, 'CACHE_EXACT'
    with tempfile.TemporaryDirectory(prefix='cat4-download-', dir=target) as td:
        subprocess.run(['gh', 'release', 'download', tag, '--repo', REPO, '--pattern', name, '--dir', td], check=True, timeout=2400)
        src = Path(td) / name
        verify_asset(src, spec)
        src.replace(p)
    return p, 'FRESH_DOWNLOAD'


def csv_rows(z, name):
    with z.open(name) as f:
        stream = gzip.GzipFile(fileobj=f) if name.endswith('.gz') else f
        with io.TextIOWrapper(stream, encoding='utf-8', newline='') as t:
            reader = csv.DictReader(t)
            require(reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames), 'CSV header ' + name)
            rows = list(reader)
    require(all(None not in x and all(isinstance(v, str) for v in x.values()) for x in rows), 'CSV shape ' + name)
    return rows


class PublishedOriginals:
    def __init__(self, sources):
        self.index = {}
        for spec, z, members in sources:
            for name, m in members.items():
                if name.startswith('raw/') and re.fullmatch('[a-f0-9]{64}', name[4:]):
                    h = name[4:]
                    require(m['sha256'] == h, 'content address ' + name)
                    path = 'https://github.com/' + REPO + '/releases/download/' + spec['tag'] + '/' + spec['name'] + '!/' + name
                    # Explicit source priority: selected road overrides open if a root occurs in both.
                    self.index[h] = (z, name, path)

    def raw(self, h, role):
        require(h in self.index, 'original absent ' + h + ' ' + role)
        z, member, path = self.index[h]
        b = z.read(member)
        require(sha(b) == h, 'original SHA ' + h)
        return b, path


def baseline(g, road, op, original, opened, road_zip):
    exports = {}
    for key in ('historical_macro', 'historical_tourism', 'mit'):
        name, pin, count = g.EXPORTS[key]
        z = road_zip if key == 'mit' else opened
        name = 'selected/' + name
        require(sha(z.read(name)) == pin, 'baseline export pin ' + key)
        exports[key] = csv_rows(z, name)
        require(len(exports[key]) == count, 'baseline export count ' + key)
    historical = 'selected/historical_supplement.csv.gz'
    require(sha(gzip.decompress(opened.read(historical))) == op.HIST_CONTENT, 'historical decompressed SHA')
    hist = csv_rows(opened, historical)
    rr = csv_rows(road_zip, 'selected/road_supplement.csv.gz')
    require(len(hist) == 42510 and len(rr) == 1131, 'baseline additive counts')
    snapshots = {}
    objects, docs, _ = g.document_rows(exports, original, snapshots)
    docs = [(*r, 'source_native_not_harmonized') for r in docs]
    seen = {r[0] for r in docs}
    require(len(seen) == 37508, 'baseline initial keys')
    objects = {r[0]: r for r in objects}

    def obj(s, root, child, member):
        k = g.fp([s, root, child, member])
        if k not in objects:
            raw, path = original.raw(root, 'canonical_document')
            snapshots[s, root] = (s, root, path, None, None)
            if child != root:
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    require(sha(z.read(member)) == child, 'nested workbook pin')
            objects[k] = (k, s, root, child, g.width(member, 500))
        return k

    def add(r, kind, object_key, loc, year, month, measure, state, raw, unit, analytic, role):
        k = g.fp([object_key, loc])
        require(k not in seen and role in road.ROLES and 1900 <= year <= 2100 and 0 <= month <= 12, 'document coordinate/role/period')
        seen.add(k)
        val = g.decimal_text(analytic) if analytic is not None else None
        payload = g.width(g.j(r), 4000)
        docs.append((k, object_key, kind, year, month, g.width(measure, 64), state, g.width(raw, 128), g.width(unit, 128), val, g.width(g.j(loc), 512), payload, sha(payload.encode()), role))

    for r in hist:
        s = r['source_id']
        require(s in (g.PREFIX + 'ECONOMIC_CONTROLS', g.PREFIX + 'TOURISM_SEASONALITY'), 'historical source')
        k = obj(s, r['parent_sha256'], r['workbook_sha256'], r['member'])
        state = r['state']
        require(state in ('numeric', 'published_nonnumeric'), 'historical state')
        add(r, 'historical_supplement', k, [r['sheet'], int(r['row']), int(r['column'])], int(r['year']), int(r['month']), r['measure'], state, r['original_value'], r['unit'], r['original_value'] if state == 'numeric' else None, 'source_native_not_harmonized')
    for r in rr:
        s = r['source_id']
        require(s == g.PREFIX + 'TRAFFIC_ACTIVITY' and r['source_sha256'] in road.PUBLISHED_PINS, 'road source')
        k = obj(s, r['source_sha256'], r['source_sha256'], r['report'])
        add(r, 'road_supplement', k, [int(r['page']), r['table'], r['locator']], int(r['year']), 0, r['measure'], 'numeric', r['raw_token'], r['unit_printed'], r['value_decimal'], r['analytical_role'])
    for key, row in list(snapshots.items()):
        s, h = row[:2]
        require(h in original.index, 'baseline original missing')
        tag, asset = (road.TAG, 'WDS_CAT4_ROAD_RAW.zip') if h in road.PUBLISHED_PINS else (road.OPEN_TAG, 'WDS_CAT4_OPEN_RAW.zip')
        path = 'https://github.com/' + REPO + '/releases/download/' + tag + '/' + asset + '!/raw/' + h
        require(original.index[h][2] == path, 'baseline published path mismatch')
        snapshots[key] = (s, h, g.width(path, 500), None, None)
    docs.sort()
    require(len(docs) == 81149 and g.fp(docs) == OLD_DOCS, 'baseline canonical payload')
    return sorted(snapshots.values()), sorted(objects.values()), docs


def mileage_rows(rows, objects, snapshots):
    source = 'SOCIOECONOMIC_DEMAND__TRAFFIC_ACTIVITY_ISTAT_MILEAGE'
    base = 'https://github.com/' + REPO + '/releases/download/m2-istat-mileage-20261208/WDS_M2_ISTAT_MILEAGE_RAW.zip!/raw/'
    ss = sorted((source, x['sha256'], base + x['filename'], None, None) for x in snapshots)
    oo = sorted((x['object_key'], source, x['parent_sha'], x['object_sha'], x['member']) for x in objects)
    dd = []
    for x in rows:
        payload = js(x)
        loc = js([x['sheet'], x['coordinate']])
        require(x['cell_key'] == fp([x['object_key'], [x['sheet'], x['coordinate']]]), 'mileage locator')
        dd.append((x['cell_key'], x['object_key'], 'istat_mileage_' + x['edition'], x['year'], 0, x['measure'], x['state'], x['raw_value'], x['unit'], x['projected'], loc, payload, sha(payload.encode()), x['analytical_role']))
    dd.sort()
    require(len({x[0] for x in dd}) == 4753 and len(oo) == 48 and len(ss) == 3 and fp(dd) == MILEAGE_SHA, 'mileage canonical fingerprint')
    return ss, oo, dd


def merge_unique(groups, key):
    out = {}
    for group in groups:
        for row in group:
            k = key(row)
            require(k not in out or out[k] == row, 'same-key different payload ' + str(k))
            out[k] = row
    return sorted(out.values())


def selftest():
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / 'fixture.zip'
        payload = b'fixture\n'
        h = sha(payload)
        m = {'raw/' + h: {'bytes': len(payload), 'sha256': h}}
        with zipfile.ZipFile(p, 'w') as z:
            z.writestr('raw/' + h, payload)
            z.writestr('manifest.json', js({'members': m}))
        with zipfile.ZipFile(p) as z:
            require(member_manifest(z, m) == m, 'fixture manifest')
            o = PublishedOriginals([({'tag': 'fixture', 'name': p.name}, z, m)])
            require(o.raw(h, 'fixture')[0] == payload, 'fixture original')
        require(not safe('../x') and not safe('x\\y') and not safe('/x'), 'path guard')
        q = Path(td) / 'copy'
        put_file(q, io.BytesIO(payload), h)
        put_file(q, io.BytesIO(payload), h)
        require(merge_unique([[(1, 2)], [(1, 2), (3, 4)]], lambda x: x[0]) == [(1, 2), (3, 4)], 'merge fixture')
        try:
            merge_unique([[(1, 2)], [(1, 3)]], lambda x: x[0])
        except ValueError:
            pass
        else:
            raise AssertionError('conflict fixture')
    print('CAT4_STAGE_FIXTURE_PASS', flush=True)


def stage(a):
    m = json.loads((Path(__file__).parent / 'CAT4_REMOTE_STAGE_MANIFEST_20261208.json').read_bytes())
    require(m['input_commit'] == PIN and m['repository'] == REPO, 'manifest identity')
    require(run('git', '-C', a.repo, 'rev-parse', PIN + '^{commit}').decode().strip() == PIN, 'missing pinned commit')
    a.out.mkdir(parents=True, exist_ok=True)
    for n in ('assets', 'proofs', 'native-euro', 'native-istat', 'helpers', 'canonical'):
        (a.out / n).mkdir(exist_ok=True)
    assets = a.out / 'assets'
    require(shutil.disk_usage(a.out).free >= 4 * 1024**3, '4 GiB staging guard')
    for name, pin in m['helpers'].items():
        b = git_blob(a.repo, PIN, CAT + name, pin)
        compile(b, name, 'exec')
        put_file(a.out / 'helpers' / name, io.BytesIO(b), sha(b))
    sys.path.insert(0, str(a.out / 'helpers'))
    import run_cat4_doc_oil_gate as g
    import run_cat4_road_canonical_gate_r2 as road
    import publish_cat4_open_inputs as op
    import run_cat4_final_incremental as final
    import run_cat4_canonical_native_gate as native
    records = []
    releases = {}
    specs = {x['name']: x for x in m['assets']}
    for x in m['assets']:
        p, mode = fetch_asset(x, assets, a.asset_cache, releases)
        records.append({'name': p.name, 'sha256': x['sha256'], 'mode': mode})
        print('CAT4_ASSET_PASS', p.name, mode, flush=True)
    for x in m['proofs']:
        b = git_blob(a.repo, PIN, CAT + 'evidence/' + x['name'], x['git_blob'])
        require(sha(b) == x['sha256'], 'proof SHA ' + x['name'])
        put_file(a.out / 'proofs' / x['name'], io.BytesIO(b), x['sha256'])
    from contextlib import ExitStack
    with ExitStack() as stack:
        zz, mm = {}, {}
        for name, spec in specs.items():
            if spec['verify_member_manifest']:
                z = stack.enter_context(zipfile.ZipFile(assets / name))
                zz[name] = z
                mm[name] = member_manifest(z, spec.get('members'))
        opn = 'WDS_CAT4_OPEN_STRUCTURED.zip'
        opened = zz[opn]
        native_count = 0
        for name, meta in mm[opn].items():
            if name.startswith('native/'):
                parts = PurePosixPath(name).parts
                require(len(parts) == 3 and parts[1] in ('eurostat', 'istat'), 'native path')
                sub = ('native-euro/eurostat-native-3ff2a8e779a3' if parts[1] == 'eurostat' else 'native-istat/istat-native-90b269b5695e')
                with opened.open(name) as f:
                    put_file(a.out / sub / parts[2], f, meta['sha256'])
                native_count += 1
        require(native_count == 30, 'native export count')
        inputs, sources = native.read_inputs(a.repo, a.out / 'proofs', a.out / 'native-euro', a.out / 'native-istat')
        require(len(inputs) == 30, 'native inputs')
        native_report = [{'provider': x['provider'], 'code': x['code'], 'source': x['source'], 'pin': x['pin'], 'path': str(x['path'].relative_to(a.out)), 'refs': x['refs']} for x in inputs]
        print('CAT4_NATIVE_REMOTE_STAGE_PASS', len(inputs), flush=True)
        names = ['WDS_CAT4_OPEN_RAW.zip', 'WDS_CAT4_ROAD_RAW.zip', 'WDS_CAT4_FINAL_MATERIAL_RAW.zip']
        original = PublishedOriginals([(specs[name], zz[name], mm[name]) for name in names])
        base = baseline(g, road, op, original, opened, zz['WDS_CAT4_ROAD_STRUCTURED.zip'])
        fz = zz['WDS_CAT4_FINAL_MATERIAL_STRUCTURED.zip']
        data = {k: json.loads(fz.read('selected/' + k + '.json')) for k in ('macro', 'road', 'tourism')}
        rec = json.loads(fz.read('provenance/receipts.json'))['source_records']
        for h, row in rec.items():
            raw, path = original.raw(h, 'final material')
            require(len(raw) == row['bytes'] and path == row['raw_path'], 'final original binding')
        delta = final.canonical_rows(data, rec, g, *base)
        qa = json.loads(fz.read('qa/canonical_payload.json'))
        require(len(delta[2]) == 2702 and g.fp(delta[2]) == qa['payload_sha256'], 'final canonical payload')
        mz = zz['WDS_M2_ISTAT_MILEAGE_STRUCTURED.zip']
        mi = mileage_rows([json.loads(l) for l in mz.read('selected/mileage_cells.jsonl').splitlines()], json.loads(mz.read('selected/mileage_objects.json')), json.loads(mz.read('selected/mileage_snapshots.json')))
        ss = merge_unique([base[0], delta[0], mi[0]], lambda r: (r[0], r[1]))
        oo = merge_unique([base[1], delta[1], mi[1]], lambda r: r[0])
        dd = merge_unique([base[2], delta[2], mi[2]], lambda r: r[0])
        require(len(dd) == 88604, 'combined document census; no overlaps allowed')
        write(a.out / 'canonical' / 'document_snapshots.json', ss)
        write(a.out / 'canonical' / 'document_objects.json', oo)
        # JSONL avoids one monolithic JSON array in downstream loading.
        with (a.out / 'canonical' / 'document_cells.jsonl').open('wb') as f:
            for row in dd:
                f.write((js(row) + '\n').encode('utf-8'))
        print('CAT4_DOCUMENT_REMOTE_REPLAY_PASS', len(dd), flush=True)
        oil_snapshots = {}
        oil_rows = csv_rows(opened, 'selected/oil_delta.csv.gz')
        pairs, revisions = g.oil_rows(a.repo, oil_rows, original, oil_snapshots)
        require(len(pairs) == 2 and len(revisions) == 151522, 'oil candidate counts')
        write(a.out / 'canonical' / 'oil_snapshots.json', sorted(oil_snapshots.values()))
        write(a.out / 'canonical' / 'oil_pairs.json', pairs)
        with (a.out / 'canonical' / 'oil_revisions.jsonl').open('wb') as f:
            for row in revisions:
                f.write((js(row) + '\n').encode('utf-8'))
        print('CAT4_OIL_CANDIDATE_REMOTE_REPLAY_PASS', len(revisions), flush=True)
    result = {'status': 'CAT4_REMOTE_STAGE_PASS_NO_SQL', 'input_commit': PIN, 'assets': records, 'native': native_report, 'documents': {'baseline': 81149, 'material_delta': 2702, 'mileage': 4753, 'total': len(dd), 'objects': len(oo), 'snapshots': len(ss), 'baseline_fingerprint': g.fp(base[2]), 'final_fingerprint': g.fp(delta[2]), 'mileage_fingerprint': fp(mi[2])}, 'oil': {'pairs': len(pairs), 'revisions': len(revisions), 'status': 'CANDIDATE_NOT_ACTIVATED'}, 'canonical_files': {p.name: {'sha256': digest(p), 'bytes': p.stat().st_size} for p in (a.out / 'canonical').iterdir() if p.is_file()}, 'limits': 'MASE four input assets pinned and staged, separate deterministic R5–R9 assembly not executed. No integrated SQL or full raw-native renormalization.'}
    write(a.out / 'stage_report.json', result)
    print(result['status'], 'EVIDENCE:', a.out / 'stage_report.json', 'SHA256:', digest(a.out / 'stage_report.json'), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path)
    p.add_argument('--out', type=Path)
    p.add_argument('--asset-cache', type=Path, action='append', default=[])
    p.add_argument('--self-test', action='store_true')
    a = p.parse_args()
    selftest()
    if a.self_test:
        return
    require(a.repo and a.out, '--repo and --out required')
    stage(a)


if __name__ == '__main__':
    main()
