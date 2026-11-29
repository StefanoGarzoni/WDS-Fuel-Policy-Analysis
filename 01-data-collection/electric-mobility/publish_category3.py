#!/usr/bin/env python3
"""Publish frozen project artifacts to private GitHub, without rewriting history.
Run from owner PC with authenticated gh and git. Never delete originals or overwrite assets.
Creates a candidate branch for review; no main checkout or main push.
"""
import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

REPO = 'StefanoGarzoni/WDS-Fuel-Policy-Analysis'
PREFIX = '01-data-collection/electric-mobility/'
INVENTORY = PREFIX + 'archive_inventory.json'
BASE = 'cf10f48d85c70b7eac8269b44f3d8c6351aa39f7'
GIT_LIMIT = 40 * 1024**2
PART_LIMIT = 1024**3
BLOCK = 1024**2


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(*args, cwd=None, capture=True):
    p = subprocess.run([str(x) for x in args], cwd=cwd, stdout=subprocess.PIPE if capture else None,
                       stderr=subprocess.PIPE if capture else None, check=False)
    if p.returncode:
        raise RuntimeError(f'{args[0]} {args[1]} failed ({p.returncode}): ' + (p.stderr or b'').decode('utf-8', 'replace')[-1000:])
    return p.stdout if capture else b''


def git(repo, *args):
    return run('git', '-C', repo, *args)


def gh(*args):
    return run('gh', *args)


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for b in iter(lambda: f.read(BLOCK), b''):
            h.update(b)
        return h.hexdigest()


def safe(root, rel):
    root = root.resolve()
    dest = (root / rel).resolve()
    require(root in dest.parents, 'Unsafe path: ' + str(rel))
    return dest


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8')


def tree(repo, ref):
    out = {}
    for line in git(repo, 'ls-tree', '-r', '-z', ref, '--', PREFIX).split(b'\0'):
        if line:
            info, path = line.split(b'\t', 1)
            out[path.decode('utf-8')] = info.decode().split()[2]
    return out


def stage_exact(repo, path, src):
    dest = safe(repo, path)
    require(not dest.exists(), 'Refusing to overwrite ' + path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    blob = git(repo, 'hash-object', '-w', '--no-filters', str(dest)).decode().strip()
    git(repo, 'update-index', '--add', '--cacheinfo', '100644', blob, path)
    require(sha_bytes(git(repo, 'cat-file', 'blob', blob)) == sha(src), 'Git blob mismatch ' + path)
    return blob


def logical(e):
    return ('raw/' if e['kind'] == 'original' else 'processed/' if e['kind'] == 'derived' else 'replay/history/handoffs/') + e['name']


def vault_location(e):
    return ('raw/' if e['kind'] == 'original' else 'processed/' if e['kind'] == 'derived' else 'handoff/') + e['name']


def find_files(roots, names, patterns):
    found = {}
    unclassified = set()
    tags = ('aci','eafo','ember','unrae','motus','eurostat','electricity','iea','mimit_charging')
    for root in roots:
        if not root.is_dir():
            continue
        for folder, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [n for n in dirs if n.casefold() not in ('.git','deps','.venv','venv','node_modules','__pycache__') and not (Path(folder)/n).is_symlink()]
            for n in files:
                k = n.casefold(); f = Path(folder)/n
                if f.is_symlink():
                    continue
                if k in names or any(fnmatch.fnmatchcase(k, p) for p in patterns):
                    found.setdefault(k, []).append(f)
                elif k.startswith('wds_') and k.endswith('.zip') and any(t in k for t in tags):
                    unclassified.add(n)
    return found, sorted(unclassified)


def locate(e, slug, vault, found, cache):
    name = Path(e['name']).name.casefold()
    candidates = [safe(vault, slug + '/' + vault_location(e))] + found.get(name, [])
    if e.get('pattern'):
        candidates += [f for k, paths in found.items() if fnmatch.fnmatchcase(k, e['pattern'].casefold()) for f in paths]
    for f in dict.fromkeys(candidates):
        if f.is_file():
            if f not in cache:
                cache[f] = sha(f)
            if cache[f] == e['sha256']:
                return f
    return None


def recover_member(e, archives, out):
    """Extract only an exact expected member from already verified project archives."""
    name = Path(e['name']).name.casefold()
    for archive in archives:
        try:
            with zipfile.ZipFile(archive) as z:
                for m in z.infolist():
                    if m.is_dir() or Path(m.filename).name.casefold() != name:
                        continue
                    dest = safe(out, e['sha256'] + '/' + Path(e['name']).name)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    if dest.exists():
                        require(sha(dest) == e['sha256'], 'Recovery path conflict')
                        return dest
                    with z.open(m) as inp, dest.open('xb') as f:
                        shutil.copyfileobj(inp, f, BLOCK)
                    if sha(dest) == e['sha256']:
                        return dest
                    dest.unlink()
        except zipfile.BadZipFile:
            continue
    return None


def release_info(tag):
    p = subprocess.run(['gh','api',f'repos/{REPO}/releases/tags/{tag}'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        if b'HTTP 404' in p.stderr:
            return None
        raise RuntimeError('Release lookup failed: ' + p.stderr.decode('utf-8','replace')[-500:])
    return json.loads(p.stdout)


def release_ready(tag, base, slug):
    info = release_info(tag)
    if info is None:
        gh('release','create',tag,'--repo',REPO,'--target',base,'--title',f'Frozen research artifacts: {slug}', '--notes','Private WDS research archive. Immutable assets; SHA-256 and logical paths in dataset manifest. No public redistribution authorization implied.','--latest=false')
        info = release_info(tag)
    require(info and info['tag_name'] == tag and not info['draft'], 'Release not accessible')
    return info


def asset_name(path, h, part=None):
    n = re.sub(r'[^A-Za-z0-9_.-]', '_', path.name).strip('.')[:120] or 'artifact'
    return h[:20] + '-' + n + (f'.part{part:04d}' if part is not None else '')


def upload_asset(tag, src, name, want, scratch):
    info = release_info(tag)
    assets = [a for a in info['assets'] if a['name'] == name]
    require(len(assets) <= 1, 'Ambiguous asset ' + name)
    if not assets:
        # gh accepts filename#label; stage under exact safe remote filename instead.
        stage = safe(scratch, name)
        if stage != src.resolve():
            if stage.exists():
                require(sha(stage) == want, 'Upload staging conflict')
            else:
                try:
                    os.link(src, stage)
                except OSError:
                    shutil.copyfile(src, stage)
        require(sha(stage) == want, 'Upload staging hash mismatch')
        run('gh','release','upload',tag,str(stage),'--repo',REPO,capture=False)
        assets = [a for a in release_info(tag)['assets'] if a['name'] == name]
    require(len(assets) == 1, 'Missing uploaded asset ' + name)
    a = assets[0]
    require(a['state'] == 'uploaded' and a['size'] == src.stat().st_size, 'Remote size/state mismatch')
    if a.get('digest'):
        require(a['digest'] == 'sha256:' + want, 'Remote digest mismatch; never overwrite ' + name)
        check = 'github_sha256_digest'
    else:
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            gh('release','download',tag,'--repo',REPO,'--pattern',name,'--dir',tmp)
            require(sha(Path(tmp)/name) == want, 'Remote downloaded hash mismatch')
        check = 'download_sha256'
    return {'tag':tag,'asset_id':a['id'],'name':name,'url':a['browser_download_url'],'sha256':want,'bytes':a['size'],'verification':check}


def publish_large(src, want, slug, base, scratch):
    tag = 'electric-mobility-' + slug + '-archive-20261129'
    release_ready(tag, base, slug)
    if src.stat().st_size < 2*1024**3:
        return [upload_asset(tag,src,asset_name(src,want),want,scratch)]
    results = []
    total = hashlib.sha256()
    with src.open('rb') as f:
        i = 0
        while True:
            i += 1
            name = asset_name(src,want,i)
            part = safe(scratch,name)
            require(not part.exists(),'Part staging collision')
            h = hashlib.sha256(); count = 0
            with part.open('xb') as o:
                while count < PART_LIMIT:
                    b = f.read(min(BLOCK,PART_LIMIT-count))
                    if not b: break
                    o.write(b); h.update(b); total.update(b); count += len(b)
            if not count:
                part.unlink(); break
            result = upload_asset(tag,part,name,h.hexdigest(),scratch)
            result['part'] = i; results.append(result); part.unlink()
    require(total.hexdigest() == want,'Multipart source hash mismatch')
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--vault',type=Path,required=True)
    p.add_argument('--search',type=Path,nargs='+',required=True)
    a = p.parse_args(); repo=a.repo.resolve(); vault=a.vault.resolve()
    remote=git(repo,'remote','get-url','origin').decode().strip().rstrip('/')
    require(remote in ('https://github.com/'+REPO+'.git','https://github.com/'+REPO,'git@github.com:'+REPO+'.git','ssh://git@github.com/'+REPO+'.git'),'Unexpected origin')
    meta=json.loads(gh('api','repos/'+REPO))
    require(meta['private'] and meta.get('permissions',{}).get('push'),'Repository not private/writable')
    run('git','-C',repo,'fetch','origin','main',capture=False)
    base=git(repo,'rev-parse','origin/main').decode().strip()
    require(base==BASE,'Main changed; return output before publishing')
    inv_bytes=git(repo,'show',base+':'+INVENTORY); inv=json.loads(inv_bytes)
    current=tree(repo,base); pinned=tree(repo,inv['inventory_base_commit'])
    all_entries=[e for d in inv['datasets'].values() for e in d['external']]
    found,unclassified=find_files([x.resolve() for x in a.search],{Path(e['name']).name.casefold() for e in all_entries},[e['pattern'].casefold() for e in all_entries if 'pattern' in e])
    cache={}; located={}; verified_git={}; archives=[]
    # Validate all historical Git paths before any remote mutation.
    for slug,d in inv['datasets'].items():
        hashes={}
        for g in d['git']:
            path=PREFIX+slug+'/'+g['path']; blob=g['blob']
            require(pinned.get(path)==blob and current.get(path)==blob,'Existing Git artifact changed '+path)
            data=git(repo,'cat-file','blob',blob); h=sha_bytes(data)
            require(len(data)==g['bytes'] and ('sha256' not in g or h==g['sha256']),'Existing Git data mismatch '+path)
            hashes.setdefault(h,[]).append(path)
        verified_git[slug]=hashes
        for e in d['external']:
            if e['sha256'] not in hashes:
                f=locate(e,slug,vault,found,cache)
                if f:
                    located[(slug,e['name'])]=f
                    if f.suffix.lower()=='.zip': archives.append(f)
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    work=Path(tempfile.gettempdir())/('WDS-category3-publish-'+stamp)
    branch='work/category3-archive-'+stamp
    git(repo,'worktree','add','-b',branch,str(work),base)
    results={}; summary={}
    with tempfile.TemporaryDirectory(prefix='WDS-publish-stage-') as temp:
        scratch=Path(temp); recovered=scratch/'recovered'; recovered.mkdir()
        # Rebuild the missing affordability inventory from the already frozen HTML archive, if needed.
        slug='vehicle-affordability'; e=next(e for e in inv['datasets'][slug]['external'] if e['name']=='chart_inventory.json')
        if (slug,e['name']) not in located:
            original=next((located[(slug,x['name'])] for x in inv['datasets'][slug]['external'] if x['kind']=='original' and (slug,x['name']) in located),None)
            if original:
                out=scratch/'affordability_profile'
                try:
                    run(sys.executable,work/(PREFIX+slug+'/profile_iea_affordability_charts.py'),'--archive',original,'--output',out,capture=False)
                    f=out/'chart_inventory.json'
                    if f.is_file() and sha(f)==e['sha256']:located[(slug,e['name'])]=f
                except Exception as exc: print('PROFILE_REPLAY_OPEN',str(exc),flush=True)
        for slug,d in inv['datasets'].items():
            records=[]; attrs=[]; root=PREFIX+slug+'/'
            for e in d['external']:
                row=dict(e); want=e['sha256']; rel=logical(e); path=root+rel
                row['logical_path']=rel
                if want in verified_git[slug]:
                    row.update(status='GIT_VERIFIED',git_paths=verified_git[slug][want])
                else:
                    f=located.get((slug,e['name'])) or recover_member(e,archives,recovered)
                    if not f:
                        row['status']='NOT_FOUND'
                    else:
                        require(sha(f)==want,'Source mutated '+e['name'])
                        row['bytes']=f.stat().st_size
                        if f.stat().st_size<=GIT_LIMIT:
                            if path in current or safe(work,path).exists():
                                # Preserve both versions if a non-identical path already exists.
                                bucket=rel.split('/',1)[0]
                                rel=bucket+'/frozen/'+want[:16]+'/'+rel.split('/',1)[1];path=root+rel
                            blob=stage_exact(work,path,f)
                            # Preserve bytes also on Windows checkout. Explicit per-file patterns.
                            attrs.append(json.dumps('/'+rel,ensure_ascii=True)+' -text -filter -working-tree-encoding')
                            row.update(status='GIT_STAGED',logical_path=rel,git_path=path,git_blob=blob)
                        else:
                            row.update(status='RELEASE_VERIFIED',assets=publish_large(f,want,slug,base,scratch))
                summary[row['status']]=summary.get(row['status'],0)+1
                print('ARTIFACT',slug,row['status'],e['name'],flush=True)
                records.append(row)
            if attrs:
                attr=work/(root+'.gitattributes')
                old=attr.read_bytes() if attr.exists() else b''
                attr.write_bytes(old.rstrip(b'\r\n')+b'\n# Immutable artifact bytes (archive publication)\n'+('\n'.join(attrs)+'\n').encode('utf-8'))
                git(work,'add','--force','--',root+'.gitattributes')
            manifest={'dataset':slug,'inventory_base_commit':inv['inventory_base_commit'],'publication_base':base,'inventory_sha256':sha_bytes(inv_bytes),'artifacts':records,'shared_inputs':d['shared_inputs'],'scope':'Frozen artifacts only. Unclassified historical packages and missing entries remain open; no new SQL certification.'}
            mp=work/(root+'processed/github_archive_manifest.json');mp.parent.mkdir(parents=True,exist_ok=True)
            require(not mp.exists(),'Existing archive manifest; review first')
            mp.write_bytes(json_bytes(manifest));git(work,'add','--force','--',str(mp.relative_to(work)).replace('\\','/'))
            results[slug]=manifest
        # Record script and report; do not store absolute local paths or private search listings.
        sp=work/(PREFIX+'publish_category3.py');require(not sp.exists(),'Publisher path collision');shutil.copyfile(Path(__file__).resolve(),sp);git(work,'add','--force','--',PREFIX+'publish_category3.py')
        rp=work/(PREFIX+'archive_publication_checkpoint.json');require(not rp.exists(),'Checkpoint collision')
        rp.write_bytes(json_bytes({'base':base,'summary':summary,'unclassified_project_zip_names':unclassified,'inventory_sha256':sha_bytes(inv_bytes),'status':'candidate_pending_remote_review'}));git(work,'add','--force','--',PREFIX+'archive_publication_checkpoint.json')
        git(work,'diff','--cached','--check','--',PREFIX+'publish_category3.py',PREFIX+'archive_publication_checkpoint.json',':(glob)'+PREFIX+'*/processed/github_archive_manifest.json',':(glob)'+PREFIX+'*/.gitattributes')
        staged=git(work,'diff','--cached','--name-only','-z').decode().split('\0')
        require(all(not x or x.startswith(PREFIX) for x in staged),'Unexpected staged paths')
        git(work,'commit','-m','archive(electric-mobility): publish verified frozen data and replay artifacts')
        run('git','-C',work,'push','-u','origin',branch,capture=False)
        commit=git(work,'rev-parse','HEAD').decode().strip()
        remote_head=git(work,'ls-remote','origin','refs/heads/'+branch).decode().split()[0]
        require(commit==remote_head,'Remote candidate mismatch')
        print('SUMMARY='+json.dumps(summary,sort_keys=True))
        print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+commit)
        print('UNCLASSIFIED_ZIPS='+json.dumps(unclassified,ensure_ascii=False))
        print('PUBLICATION_CANDIDATE_PASS' if not summary.get('NOT_FOUND') else 'PUBLICATION_CANDIDATE_PARTIAL')

if __name__=='__main__':
    main()
