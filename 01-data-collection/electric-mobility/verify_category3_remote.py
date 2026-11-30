#!/usr/bin/env python3
"""Preserve seven historical ACI parts and independently retrieve frozen Category 3 artifacts.
No data mutation, deletion of originals, schema change, or main push. Requires git and gh.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

REPO = 'StefanoGarzoni/WDS-Fuel-Policy-Analysis'
PREFIX = '01-data-collection/electric-mobility/'
BASE = '9523de12a44a8fa835dad56416958acdcbaecf3b'
TAG = 'electric-mobility-aci-fleet-archive-20261129'
BLOCK = 1024**2


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(*args, capture=True):
    p = subprocess.run([str(a) for a in args], stdout=subprocess.PIPE if capture else None, check=True)
    return p.stdout if capture else b''


def git(repo, *args):
    return run('git', '-C', repo, *args)


def gh(*args):
    return run('gh', *args)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read_json(repo, ref, path):
    return json.loads(git(repo, 'show', ref+':'+path))


def tree(repo, ref):
    result = {}
    for line in git(repo, 'ls-tree', '-r', '-l', '-z', ref, '--', PREFIX).split(b'\0'):
        if not line:
            continue
        meta, name = line.split(b'\t', 1)
        mode, kind, blob, size = meta.decode().split()
        require(kind == 'blob', 'Unexpected tree object')
        result[name.decode('utf-8')] = (blob, int(size))
    return result


def blob_hash(repo, blob, size):
    h = hashlib.sha256(); g = hashlib.sha1(('blob %d\0' % size).encode()); n = 0
    with subprocess.Popen(['git', '-C', str(repo), 'cat-file', 'blob', blob], stdout=subprocess.PIPE) as p:
        for b in iter(lambda: p.stdout.read(BLOCK), b''):
            h.update(b); g.update(b); n += len(b)
        require(p.wait() == 0, 'git cat-file failed')
    require(n == size and g.hexdigest() == blob, 'Git object size/hash mismatch')
    return h.hexdigest()


def release(tag):
    return json.loads(gh('api', f'repos/{REPO}/releases/tags/{tag}'))


def verify_asset(a, scratch):
    matches = [x for x in release(a['tag'])['assets'] if x['id'] == a['asset_id']]
    require(len(matches) == 1, 'Release asset missing or ambiguous')
    x = matches[0]
    require(x['name'] == a['name'] and x['size'] == a['bytes'] and x['state'] == 'uploaded', 'Release asset metadata mismatch')
    require(not x.get('digest') or x['digest'] == 'sha256:'+a['sha256'], 'Release digest mismatch')
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        gh('release', 'download', a['tag'], '--repo', REPO, '--pattern', a['name'], '--dir', tmp)
        f = Path(tmp)/a['name']
        require(f.is_file() and f.stat().st_size == a['bytes'] and digest(f) == a['sha256'], 'Downloaded asset mismatch: '+a['name'])
    print('RELEASE_DOWNLOAD_PASS', a['name'], flush=True)


def group_parts(rows):
    groups = {}
    for e in rows:
        m = re.fullmatch(r'WDS_ACI_SQL_PART_(\d{2})(?: \(\d+\))?\.zip', e['name'])
        require(m is not None, 'Invalid ACI filename')
        part = int(m[1]); key = (part, e['sha256'])
        require(re.fullmatch('[0-9a-f]{64}', e['sha256']) is not None, 'Invalid SHA')
        v = groups.setdefault(key, dict(part=part, sha256=e['sha256'], bytes=e['bytes'], zip_members=e['zip_members'], aliases=[]))
        require(v['bytes'] == e['bytes'] and v['zip_members'] == e['zip_members'], 'ACI alias mismatch')
        v['aliases'].append(e['name'])
    result = sorted(groups.values(), key=lambda e:e['part'])
    require([x['part'] for x in result] == list(range(1,8)), 'Expected exactly seven numbered parts')
    for e in result:
        e['aliases'] = sorted(set(e['aliases']))
        e['name'] = f"WDS_ACI_SQL_PART_{e['part']:02d}.zip"
    return result


def find_part(e, roots):
    for root in roots:
        if not root.is_dir():
            continue
        for alias in e['aliases']:
            f = root/alias
            if f.is_file() and f.stat().st_size == e['bytes'] and digest(f) == e['sha256']:
                return f
    raise FileNotFoundError(e['name'])


def publish_part(e, source, scratch):
    with zipfile.ZipFile(source) as z:
        require(len(z.infolist()) == e['zip_members'] and z.testzip() is None, 'ACI ZIP CRC/member count failure')
        members = [{'path': x.filename, 'bytes': x.file_size, 'crc32': f'{x.CRC:08x}'} for x in z.infolist()]
    name = e['sha256'][:20]+'-'+e['name']
    def lookup():
        return [a for a in release(TAG)['assets'] if a['name'] == name]
    found = lookup()
    if not found:
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            f = Path(tmp)/name
            shutil.copyfile(source, f)
            require(digest(f) == e['sha256'], 'Staged ACI hash mismatch')
            run('gh', 'release', 'upload', TAG, f, '--repo', REPO, capture=False)
        found = lookup()
    require(len(found) == 1, 'ACI remote asset ambiguity')
    a = found[0]
    require(a['size'] == e['bytes'] and a.get('digest') == 'sha256:'+e['sha256'], 'ACI remote digest mismatch; refusing overwrite')
    asset = dict(tag=TAG, asset_id=a['id'], name=name, bytes=e['bytes'], sha256=e['sha256'], url=a['browser_download_url'])
    verify_asset(asset, scratch)
    return dict(e, asset=asset, members=members, verification='download_sha256_and_zip_crc')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, required=True)
    p.add_argument('--search', type=Path, nargs='+', required=True)
    a = p.parse_args(); repo = a.repo.resolve()
    remote = git(repo, 'remote', 'get-url', 'origin').decode().strip().rstrip('/')
    require(remote in ('https://github.com/'+REPO+'.git','https://github.com/'+REPO,'git@github.com:'+REPO+'.git','ssh://git@github.com/'+REPO+'.git'), 'Unexpected origin')
    meta = json.loads(gh('api', 'repos/'+REPO))
    require(meta['private'] and meta.get('permissions',{}).get('push'), 'Repository must remain private and writable')
    run('git','-C',repo,'fetch','origin','main',capture=False)
    base = git(repo,'rev-parse','origin/main').decode().strip()
    require(base == BASE, 'Main changed; return output')
    inv = read_json(repo, base, PREFIX+'archive_inventory.json')
    cp = read_json(repo, base, PREFIX+'archive_recovery_checkpoint.json')
    parts = group_parts(cp['aci_part_inventory']); roots = [x.resolve() for x in a.search]
    sources = [find_part(e, roots) for e in parts]
    pinned = tree(repo, inv['inventory_base_commit']); current = tree(repo, base); cache = {}; rows = []; prior = 0
    def verify_git(path, expected_blob, expected_bytes, expected_sha=None, index=current):
        require(index.get(path) == (expected_blob, expected_bytes), 'Pinned Git path mismatch: '+path)
        if expected_blob not in cache:
            cache[expected_blob] = blob_hash(fresh, expected_blob, expected_bytes)
        if expected_sha is not None:
            require(cache[expected_blob] == expected_sha, 'Git SHA-256 mismatch: '+path)
        return dict(path=path, blob=expected_blob, bytes=expected_bytes, sha256=cache[expected_blob])
    with tempfile.TemporaryDirectory(prefix='wds_category3_verify_') as tmp:
        scratch = Path(tmp)
        fresh = scratch/'fresh-git'
        run('git','clone','--no-checkout','--single-branch','--branch','main','--no-tags',remote,fresh,capture=False)
        require(git(fresh,'rev-parse','HEAD').decode().strip() == base, 'Remote main changed during retrieval')
        require(tree(fresh,base) == current and tree(fresh,inv['inventory_base_commit']) == pinned, 'Fresh Git tree mismatch')
        for slug,d in inv['datasets'].items():
            for g in d['git']:
                verify_git(PREFIX+slug+'/'+g['path'],g['blob'],g['bytes'],g.get('sha256'),pinned); prior += 1
            m = read_json(repo,base,PREFIX+slug+'/processed/github_archive_manifest.json')
            pins = {x['name']:(x['sha256'],x['kind']) for x in d['external']}
            require(len(m['artifacts']) == len(pins), 'Manifest census mismatch')
            seen=set()
            for e in m['artifacts']:
                require(e['name'] not in seen and pins.get(e['name']) == (e['sha256'],e['kind']), 'Manifest pin mismatch'); seen.add(e['name'])
                status=e['status']; evidence={}
                if status=='GIT_STAGED':
                    evidence=verify_git(e['git_path'],e['git_blob'],e['bytes'],e['sha256'])
                elif status=='GIT_VERIFIED':
                    paths=e['git_paths']; require(bool(paths),'No existing paths')
                    evidence={'paths':[verify_git(x,*current[x],e['sha256']) for x in paths]}
                elif status=='RELEASE_VERIFIED':
                    require(len(e['assets'])==1 and e['assets'][0]['sha256']==e['sha256'], 'Unexpected multipart release')
                    verify_asset(e['assets'][0],scratch); evidence={'asset':e['assets'][0]}
                else:
                    raise RuntimeError('Unresolved artifact: '+e['name'])
                rows.append(dict(dataset=slug,name=e['name'],sha256=e['sha256'],status='VERIFIED',evidence=evidence))
            print('DATASET_DOWNLOAD_PASS',slug,len(m['artifacts']),flush=True)
        require(prior==145 and len(rows)==58,'Unexpected frozen inventory counts')
        historical = [publish_part(e, f, scratch) for e,f in zip(parts,sources)]
        report=dict(base=base,pinned_historical_git_files_verified=prior,inventory_entries_verified=len(rows),artifact_checks=rows,aci_historical_packages=historical,aci_alias_names=sum(len(e['aliases']) for e in historical),scope='Fresh Git clone byte readback and fresh Release download; not full normalization replay or SQL certification')
        stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d-%H%M%S-%f'); branch='work/category3-archive-final-'+stamp
        workroot=Path(tempfile.mkdtemp(prefix='wds_category3_candidate_'))
        work=workroot/'worktree'
        run('git','-C',repo,'worktree','add','-b',branch,work,base,capture=False)
        try:
            paths={PREFIX+'aci-fleet/processed/historical_delivery_manifest.json':{'parts':historical,'scope':'One exact ZIP per distinct SHA-256; duplicate names recorded; ordered delivery parts, not additional analytical facts'},PREFIX+'archive_retrieval_evidence.json':report}
            for name,obj in paths.items():
                f=work/name; require(not f.exists(),'Refusing overwrite '+name);f.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode('utf-8'))
            code=PREFIX+'verify_category3_remote.py'; require(not (work/code).exists(),'Script already present');shutil.copyfile(Path(__file__),work/code)
            run('git','-C',work,'add','--',*paths,code,capture=False)
            require(set(git(work,'diff','--cached','--name-only').decode().splitlines())==set(paths)|{code},'Unexpected staged files')
            run('git','-C',work,'commit','-m','test(archive): verify remote retrieval and preserve historical ACI delivery',capture=False)
            run('git','-C',work,'push','-u','origin',branch,capture=False)
            print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+git(work,'rev-parse','HEAD').decode().strip())
        finally:
            # Only remove this tool's own clean worktree. On failure leave it for diagnosis.
            if not git(work,'status','--porcelain').strip():
                run('git','-C',repo,'worktree','remove',work,capture=False)
                workroot.rmdir()
            else:
                print('CANDIDATE_WORKTREE_RETAINED='+str(work),flush=True)
        print('ARCHIVE_RETRIEVAL_PASS',json.dumps({'pinned_git_files':prior,'inventory_entries':len(rows),'aci_parts':len(historical),'aci_aliases':sum(len(e['aliases']) for e in historical)}))


if __name__=='__main__':
    main()
