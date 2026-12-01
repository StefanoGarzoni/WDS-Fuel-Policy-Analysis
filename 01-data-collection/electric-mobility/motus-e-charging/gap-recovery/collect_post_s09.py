#!/usr/bin/env python3
"""One bounded Motus-E post-S09 source review package; no DB writes."""
import argparse, datetime as dt, hashlib, json, shutil, subprocess, tempfile, time, zipfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

HERE = Path(__file__).resolve().parent
ARCHIVES = [
    ('WDS_MOTUS_20261129_151412.zip', 'a047561053e94895a1ae8ac75fe2e363351103a03bfe46676c8befbf19229e76'),
    ('WDS_MOTUS_RECOVERY_20261129_160229.zip', 'f68b7a85943ee67a1dd23ba0ff035d1521b75323b3c909ded0d8fe486ea10bea'),
]
LIMIT = 40 * 1024 * 1024

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def allowed(url):
    p = urlsplit(url)
    return p.scheme == 'https' and p.hostname in ('www.motus-e.org', 'motus-e.org') and not p.username and not p.password and p.port in (None, 443)

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require(allowed(newurl), 'redirect outside official host')
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def download(url, fmt):
    require(allowed(url), 'non-official URL')
    with build_opener(SafeRedirect()).open(Request(url, headers={'User-Agent':'Mozilla/5.0'}), timeout=45) as response:
        final = response.geturl()
        require(allowed(final), 'unexpected final URL')
        data = response.read(LIMIT + 1)
    require(0 < len(data) <= LIMIT, 'response size')
    if fmt == 'pdf':
        require(data.startswith(b'%PDF-'), 'PDF signature')
    else:
        require(b'<html' in data[:65536].lower() and b'motus' in data.lower(), 'HTML signature')
    return data, final

def archived(zips, item):
    h = item['sha256']
    member = 'objects/' + h[:2] + '/' + h
    for archive_name, z in zips:
        if member in z.namelist():
            b = z.read(member)
            require(len(b) == item['bytes'] and sha(b) == h, 'archived object identity')
            return b, archive_name, member
    raise ValueError('object missing: ' + h)

def collect(plan, zips, output, fetch=download, delay=4):
    records, objects = [], {}
    stopped = False
    for t in plan['targets']:
        require(allowed(t['url']) and t['format'] in ('pdf','html'), 'invalid plan')
        for item in t['known_objects']:
            data, name, member = archived(zips, item)
            h = sha(data)
            objects[h] = data
            records.append(dict(target=t['url'], period_hint=t['period_hint'], format=t['format'], status='archived_original', sha256=h, bytes=len(data), original_archive=name, original_member=member))
        if t['known_objects']:
            continue
        rec = dict(target=t['url'], period_hint=t['period_hint'], format=t['format'])
        if stopped:
            rec['status'] = 'not_attempted_after_429'
        else:
            try:
                data, final = fetch(t['url'], t['format'])
                require(allowed(final), 'unexpected final host')
                h = sha(data)
                objects[h] = data
                rec.update(status='retrieved', final_url=final, sha256=h, bytes=len(data), retrieved_utc=dt.datetime.now(dt.timezone.utc).isoformat())
            except Exception as exc:
                rec.update(status='failed', error=str(exc)[:500])
                stopped = isinstance(exc, HTTPError) and exc.code == 429
            time.sleep(delay)
        records.append(rec)
    manifest = dict(scope='review package only; no normalized rows or SQL certification', targets=len(plan['targets']), records=records, unique_objects=len(objects))
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED) as z:
        for h,b in sorted(objects.items()):
            z.writestr('objects/'+h[:2]+'/'+h,b)
        z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    with zipfile.ZipFile(output) as z:
        require(z.testzip() is None, 'output CRC')
        for h in objects:
            require(sha(z.read('objects/'+h[:2]+'/'+h)) == h, 'output identity')
    return manifest

def self_test():
    with tempfile.TemporaryDirectory() as td:
        p = Path(td); data = b'<html>motus fixture</html>'; h = sha(data)
        with zipfile.ZipFile(p/'a.zip','w') as z:
            z.writestr('objects/'+h[:2]+'/'+h,data)
        url = 'https://www.motus-e.org/fixture/'
        plan = {'targets':[dict(url=url,period_hint='2023-09',format='html',known_objects=[dict(sha256=h,bytes=len(data))]),dict(url=url+'new',period_hint='2024-03',format='html',known_objects=[]),dict(url=url+'rate',period_hint='2024-06',format='html',known_objects=[]),dict(url=url+'skip',period_hint='2024-09',format='html',known_objects=[])]}
        def fake(u,f):
            if u.endswith('rate'):
                raise HTTPError(u,429,'rate limited',None,None)
            require(u.endswith('new'),'unexpected request')
            return b'<html>motus new</html>',u
        with zipfile.ZipFile(p/'a.zip') as z:
            m = collect(plan,[('a.zip',z)],p/'out.zip',fake,0)
            require([r['status'] for r in m['records']]==['archived_original','retrieved','failed','not_attempted_after_429'],'batch status')
            require(m['unique_objects']==2,'dedup')
            try: archived([('a.zip',z)],dict(sha256=h,bytes=999))
            except ValueError: pass
            else: raise AssertionError('bad identity accepted')
        require(not allowed('https://www.motus-e.org.evil.test/a') and not allowed('http://www.motus-e.org/a'),'URL guard')
    print('MOTUS_POST_S09_SELF_TEST_PASS')

def main():
    p = argparse.ArgumentParser(); p.add_argument('--self-test',action='store_true'); p.add_argument('--cache',type=Path,default=Path.home()/'Downloads'); p.add_argument('--out',type=Path); a=p.parse_args()
    if a.self_test:
        self_test(); return
    require(a.out is not None and not a.out.exists(),'new output ZIP required')
    plan=json.loads((HERE/'post_s09_targets.json').read_text(encoding='utf-8'))
    with tempfile.TemporaryDirectory() as td:
        temp=Path(td); paths=[]
        for i,(name,pin) in enumerate(ARCHIVES):
            candidates=[a.cache/name,*sorted(a.cache.glob(Path(name).stem+'*.zip')),HERE.parent/'raw'/name]
            source=next((x for x in candidates if x.is_file() and digest(x)==pin),None)
            if source is None and i==0:
                asset='a047561053e94895a1ae-'+name
                subprocess.run(['gh','release','download','electric-mobility-motus-e-charging-archive-20261129','--repo','StefanoGarzoni/WDS-Fuel-Policy-Analysis','--pattern',asset,'--dir',str(temp)],check=True)
                source=temp/asset
            require(source is not None and digest(source)==pin,'missing or invalid archive '+name)
            paths.append(source)
        with zipfile.ZipFile(paths[0]) as z1,zipfile.ZipFile(paths[1]) as z2:
            manifest=collect(plan,[(ARCHIVES[0][0],z1),(ARCHIVES[1][0],z2)],a.out)
    from collections import Counter
    print('MOTUS_POST_S09_PACKAGE_PASS',json.dumps(dict(statuses=Counter(r['status'] for r in manifest['records']),unique_objects=manifest['unique_objects'],bytes=a.out.stat().st_size,sha256=digest(a.out)),sort_keys=True))
    print('ZIP:',a.out)

if __name__=='__main__':main()
