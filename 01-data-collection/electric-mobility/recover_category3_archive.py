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
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

REPO = 'StefanoGarzoni/WDS-Fuel-Policy-Analysis'
PREFIX = '01-data-collection/electric-mobility/'
INVENTORY = PREFIX + 'archive_inventory.json'
BASE = 'bd9c2214c185aa890ff337e23e458c63d86a6026'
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



# R3: cross-platform reconstruction of the frozen Linux inventory.
MOTUS_PROFILE_SHA = '07597bcf998d86c4d5f0765f074d33c839e99439a05cba67803e32b1f72b6868'


def inventory_variants(by):
    """Reproduce the original JSON fields; vary only known platform serialization."""
    for label, path_type in [('posix', PurePosixPath), ('windows', PureWindowsPath)]:
        inventory=[]
        for h,rs in sorted(by.items()):
            inventory.append(dict(sha256=h,kind=rs[0]['kind'],extension=path_type(rs[0]['url']).suffix.lower(),bytes=rs[0]['bytes'],occurrences=len(rs),urls=sorted({r['url'] for r in rs})))
        data=json.dumps(inventory,ensure_ascii=False,indent=2)+'\n'
        for newline, text in [('LF',data),('CRLF',data.replace('\n','\r\n'))]:
            yield label+'_'+newline,text.encode('utf-8'),dict(unique_objects=len(inventory),unique_xlsx=sum(r['extension']=='.xlsx' for r in inventory),unique_images=sum(r['extension'] in ('.png','.jpg') for r in inventory),unique_pdf=sum(r['extension']=='.pdf' for r in inventory))


def motus_inventory(vault, out, diagnostics):
    slug='motus-e-charging'
    inputs=[('WDS_MOTUS_20261129_151412.zip','a047561053e94895a1ae8ac75fe2e363351103a03bfe46676c8befbf19229e76'),('WDS_MOTUS_RECOVERY_20261129_160229.zip','f68b7a85943ee67a1dd23ba0ff035d1521b75323b3c909ded0d8fe486ea10bea')]
    by={}; count=0
    for name,want in inputs:
        path=vault/slug/'raw'/name
        require(sha(path)==want,'Motus original hash mismatch')
        with zipfile.ZipFile(path) as z:
            require(z.testzip() is None,'Motus CRC')
            m=json.loads(z.read('manifest.json'))
            for r in m['references']:
                b=z.read(r['path']); require(sha_bytes(b)==r['sha256'] and len(b)==r['bytes'],'Motus member mismatch')
                by.setdefault(r['sha256'],[]).append(r);count+=1
    require(count==359 and len(by)==326,'Motus reference census')
    diagnostics.update(references=count,unique_objects=len(by),original_archive_hashes_pass=True,expected_sha256=MOTUS_PROFILE_SHA,variants=[])
    for label, data, counts in inventory_variants(by):
        h=sha_bytes(data)
        row=dict(variant=label,sha256=h,bytes=len(data),**counts)
        diagnostics['variants'].append(row)
        print('MOTUS_PROFILE_VARIANT',json.dumps(row,sort_keys=True),flush=True)
        if h==MOTUS_PROFILE_SHA:
            out.write_bytes(data)
            require(sha(out)==MOTUS_PROFILE_SHA,'Output write mismatch')
            diagnostics['matched_variant']=label
            return out
    raise RuntimeError('No platform serialization reproduces the frozen profile; keep original hash unchanged')

def main():
    p=argparse.ArgumentParser(description='Recover only missing pinned Category 3 artifacts; candidate branch only.')
    p.add_argument('--repo',type=Path,required=True);p.add_argument('--vault',type=Path,required=True);p.add_argument('--search',type=Path,nargs='+',required=True)
    a=p.parse_args();repo=a.repo.resolve();vault=a.vault.resolve()
    remote=git(repo,'remote','get-url','origin').decode().strip().rstrip('/')
    require(remote in ('https://github.com/'+REPO+'.git','https://github.com/'+REPO,'git@github.com:'+REPO+'.git','ssh://git@github.com/'+REPO+'.git'),'Unexpected origin')
    meta=json.loads(gh('api','repos/'+REPO));require(meta['private'] and meta.get('permissions',{}).get('push'),'Repository not private/writable')
    run('git','-C',repo,'fetch','origin','main',capture=False)
    base=git(repo,'rev-parse','origin/main').decode().strip();require(base==BASE,'Main changed; return output')
    inv=json.loads(git(repo,'show',base+':'+INVENTORY));current=tree(repo,base)
    manifests={d:json.loads(git(repo,'show',base+':'+PREFIX+d+'/processed/github_archive_manifest.json')) for d in inv['datasets']}
    pending=[(d,e) for d,m in manifests.items() for e in m['artifacts'] if e['status']=='NOT_FOUND']
    require(len(pending)==9,'Unexpected missing census')
    roots=[x.resolve() for x in a.search]
    names={Path(e['name']).name.casefold() for _,e in pending}
    patterns=['*unrae*.zip','*ember*.zip','*electric*.zip','*elettr*.zip','wds_aci_sql_part_*.zip']
    patterns += [e['pattern'].casefold() for _,e in pending if 'pattern' in e]
    found,unclassified=find_files(roots,names,patterns)
    cache={}; located={}; part_rows=[]
    for k,paths in sorted(found.items()):
        if k.startswith('wds_aci_sql_part_'):
            for path in dict.fromkeys(paths):
                try:
                    h=sha(path);cache[path]=h
                    with zipfile.ZipFile(path) as z:
                        members=len(z.infolist())
                    part_rows.append(dict(name=path.name,sha256=h,bytes=path.stat().st_size,zip_members=members))
                except Exception as exc:print('ACI_PART_OPEN',path.name,type(exc).__name__,flush=True)
    part_rows=sorted({(x['name'],x['sha256']):x for x in part_rows}.values(),key=lambda x:(x['name'],x['sha256']))
    print('ACI_PART_INVENTORY='+json.dumps(part_rows,ensure_ascii=False),flush=True)
    for d,e in pending:
        f=locate(e,d,vault,found,cache)
        if not f and e['name'].endswith('.zip'):
            # Renamed ZIP copies: exact hash only, never infer identity from filename.
            for k,paths in found.items():
                if not k.endswith('.zip') or k.startswith('wds_aci_sql_part_'):continue
                for path in paths:
                    try:
                        if path not in cache:cache[path]=sha(path)
                        if cache[path]==e['sha256']:f=path;break
                    except OSError:continue
                if f:break
        if f:located[(d,e['name'])]=f
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    branch='work/category3-archive-recovery-'+stamp
    work=Path(tempfile.gettempdir())/('WDS-category3-recovery-'+stamp)
    with tempfile.TemporaryDirectory(prefix='WDS-recovery-stage-') as tmp:
        scratch=Path(tmp)
        diagnostics={}
        if ('motus-e-charging','profiles/r2/object_inventory.json') not in located:
            try:located[('motus-e-charging','profiles/r2/object_inventory.json')]=motus_inventory(vault,scratch/'object_inventory.json',diagnostics)
            except Exception as exc:
                diagnostics['error']=str(exc);print('MOTUS_REPLAY_OPEN',str(exc),flush=True)
        if not located:
            print('NO_PINNED_RECOVERY; publishing diagnostic checkpoint only',flush=True)
        git(repo,'worktree','add','-b',branch,str(work),base)
        recovered=[];open_items=[];attrs={};changed=set()
        for d,e in pending:
            f=located.get((d,e['name']))
            if not f:
                open_items.append(dict(dataset=d,name=e['name'],sha256=e['sha256']));print('OPEN',d,e['name'],flush=True);continue
            require(sha(f)==e['sha256'],'Recovered source changed')
            rel=e['logical_path'];path=PREFIX+d+'/'+rel
            require(path not in current,'Target path exists; no overwrite')
            e['bytes']=f.stat().st_size
            if e['bytes']<=GIT_LIMIT:
                e.update(status='GIT_STAGED',git_path=path,git_blob=stage_exact(work,path,f))
                attrs.setdefault(d,[]).append(json.dumps('/'+rel,ensure_ascii=True)+' -text -filter -working-tree-encoding')
            else:e.update(status='RELEASE_VERIFIED',assets=publish_large(f,e['sha256'],d,base,scratch))
            changed.add(d);recovered.append(dict(dataset=d,name=e['name'],sha256=e['sha256'],status=e['status']));print('RECOVERED',d,e['name'],e['status'],flush=True)
        for d in changed:
            root=PREFIX+d+'/'
            if d in attrs:
                attr=work/(root+'.gitattributes');old=attr.read_bytes() if attr.exists() else b''
                attr.write_bytes(old.rstrip(b'\r\n')+b'\n# Recovered immutable artifact bytes\n'+('\n'.join(attrs[d])+'\n').encode());git(work,'add','--force','--',root+'.gitattributes')
            manifests[d]['recovery_base']=base
            mp=work/(root+'processed/github_archive_manifest.json');mp.write_bytes(json_bytes(manifests[d]));git(work,'add','--force','--',root+'processed/github_archive_manifest.json')
        report=dict(base=base,recovered=recovered,open=open_items,aci_part_inventory=part_rows,motus_diagnostics=diagnostics,scope='Exact pinned recovery only; ACI part names and hashes classified for later review, no new SQL certification.')
        reportpath=PREFIX+'archive_recovery_checkpoint.json';(work/reportpath).write_bytes(json_bytes(report));git(work,'add','--force','--',reportpath)
        scriptpath=PREFIX+'recover_category3_archive.py';stage_exact(work,scriptpath,Path(__file__).resolve())
        previous=Path(__file__).resolve().with_name('recover_category3_archive.py')
        if previous.is_file() and sha(previous)=='74a311fd1fec12799cc4bb1f69a71cd38a57717c0996a17c3722503bb37f27fc':
            stage_exact(work,PREFIX+'replay/history/recover_category3_archive_R2.py',previous)
        git(work,'commit','-m','archive(electric-mobility): recover missing pinned artifacts and inventory historical ACI parts')
        run('git','-C',work,'push','-u','origin',branch,capture=False)
        commit=git(work,'rev-parse','HEAD').decode().strip();require(git(work,'ls-remote','origin','refs/heads/'+branch).decode().split()[0]==commit,'Remote candidate mismatch')
        print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+commit);print('RECOVERY_SUMMARY='+json.dumps(dict(recovered=len(recovered),remaining=len(open_items),aci_part_names=len(part_rows),aci_distinct_hashes=len({x['sha256'] for x in part_rows}))))

if __name__=='__main__':main()
