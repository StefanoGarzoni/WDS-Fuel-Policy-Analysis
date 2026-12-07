#!/usr/bin/env python3
"""Cat4 open-statistical publication. No SQL, download of new data or transfer to another PC."""
import argparse, csv, datetime as dt, gzip, hashlib, io, json, shutil, subprocess, tempfile, zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
TAG='cat4-open-statistical-inputs-20261207'
TARGET='a9ea4816843da23ff7d4b7af15ae998a36279e1d'
BASE=('WDS_CAT4_LOCAL_TRANSFER_20261206-210954-341144.zip','b4e7aaf55bfd70513c87ab7ac98bbf2adb7d38afaf34b67c2921f8371c2da4b7')
HIST=('WDS_CAT4_HISTORICAL_ADDENDUM_20261206-220417-684041.zip','7cc0c25baa94fcd835441af42108f1620c7c6e43a1e34d5ec85920a1b8f0f8bb')
HIST_CONTENT='cb45b0d98d59ec656853e9304d6b7f997ea3920f9bc7f9930d45c1d407b2a607'
SELECTED={
 'selected/historical_macro_cells.csv.gz':('373128d7774b8add0ce01b249a1c1ee51496baec70412fec6f60395c84f459d6',36074,'parent_sha256','ISTAT'),
 'selected/historical_tourism.csv.gz':('03e629be0635ccc5d9d675255c477d7784c01c00046260c0b9166ac823af7b93',1174,'parent_sha','ISTAT'),
 'selected/oil_delta.csv.gz':('4faf9c2965c984989fd1d8d6fdd382e0a1969c68df6d768662f54e4437dcbe24',151522,'','Eurostat'),
}
OIL_STRUCTURE=['d89e0ff782ed7d94181c3278b68cbc4609bf3ac4f49139e615a8ec25024aac5a','40d9d0e1f05288eed51f6011677802e926c86d589c8e99d318a61eb6a2f1017c']
ATTRIBUTION=(
 'Source: Eurostat / European Union. Reuse terms: https://ec.europa.eu/eurostat/help/copyright-notice\n'
 'Source: Istituto nazionale di statistica (Istat). CC BY 4.0: https://www.istat.it/dati/open-data/ and https://www.istat.it/note-legali/\n'
 'Exceptions and specific source notices take precedence. Original receipts and SHA-256 bindings accompany these selected statistical files.\n'
 'Structured files are project transformations, not official provider publications. No third-party or ANAS PDF is included.\n'
)

def req(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
def safe(n):
    p=PurePosixPath(n)
    return bool(n) and not p.is_absolute() and '..' not in p.parts and '\\' not in n and ':' not in n and str(p)==n and n!='manifest.json'
def verify(z):
    m=json.loads(z.read('manifest.json'))['members'];names=z.namelist()
    req(len(names)==len(set(names)) and set(names)==set(m)|{'manifest.json'},'manifest inventory')
    for n,r in m.items():
        req(safe(n) and z.getinfo(n).file_size==r['bytes'],'member path/size '+n)
        with z.open(n) as f:req(hashlib.file_digest(f,'sha256').hexdigest()==r['sha256'],'member SHA '+n)
    return m
def package(path,items):
    manifest={}
    with zipfile.ZipFile(path,'x',zipfile.ZIP_STORED) as z:
        for name,(source,member,pin) in sorted(items.items()):
            req(safe(name),'unsafe output name')
            h=hashlib.sha256();size=0
            with (source.open(member) if source is not None else io.BytesIO(member)) as f,z.open(zipfile.ZipInfo(name),'w',force_zip64=True) as o:
                while b:=f.read(1024*1024):h.update(b);size+=len(b);o.write(b)
            req(h.hexdigest()==pin,'output pin '+name)
            manifest[name]={'bytes':size,'sha256':pin}
        z.writestr(zipfile.ZipInfo('manifest.json'),js({'purpose':'CAT4_OPEN_STATISTICAL_PUBLICATION','members':manifest}))
    with zipfile.ZipFile(path) as z:req(verify(z)==manifest,'package readback')
    return manifest
def allowed(url,provider):
    u=urlparse(url);host=(u.hostname or '').lower()
    domain='istat.it' if provider=='ISTAT' else 'europa.eu'
    return u.scheme in ('http','https') and not u.username and not u.password and (host==domain or host.endswith('.'+domain))
def header(z,n):
    with z.open(n) as f,gzip.GzipFile(fileobj=f) as g:return json.loads(g.readline())
def rows(z,n):
    with z.open(n) as f,gzip.GzipFile(fileobj=f) as g,io.TextIOWrapper(g,encoding='utf-8',newline='') as t:
        reader=csv.DictReader(t);req(reader.fieldnames and len(set(reader.fieldnames))==len(reader.fieldnames),'CSV header')
        yield from reader
def source_item(z,n,m):return (z,n,m[n]['sha256'])
def bytes_item(b):return (None,b,sha(b))
def build(downloads,work):
    for name,pin in (BASE,HIST):req(digest(downloads/name)==pin,'input ZIP pin '+name)
    with zipfile.ZipFile(downloads/BASE[0]) as b,zipfile.ZipFile(downloads/HIST[0]) as h:
        bm,hm=verify(b),verify(h)
        req(json.loads(h.read('base_transfer.json'))['sha256']==BASE[1],'historical addendum binding')
        qn='qa/eurostat_native_matrix_qa.json';iqn='qa/istat_native_normalization_qa.json'
        e=json.loads(b.read(qn));i=json.loads(b.read(iqn))
        req(len(e['flows'])==11 and e['positions']==69917722 and len(i['scope_outputs'])==19,'native census')
        raw={n[4:] for n in bm if n.startswith('raw/')};quarantine=set(json.loads(b.read('provenance/quarantine.json')))
        req(len(raw)==80 and len(quarantine)==9 and not raw&quarantine,'quarantine inventory')
        receipts=json.loads(b.read('provenance/receipts.json'));by={}
        for entry in receipts:by.setdefault(entry['receipt']['sha256'],[]).append(entry)
        bindings={};roles={}
        def bind(name,provider,pins):
            pins=sorted(set(pins));req(pins and name not in bindings,'export binding '+name)
            for pin in pins:
                req(pin in raw and pin not in quarantine and bm['raw/'+pin]['sha256']==pin,'raw pin '+pin)
                valid=[r for r in by.get(pin,[]) if allowed(r['receipt'].get('url',''),provider) or (provider=='Eurostat' and r['archive']=='frozen Git' and r['receipt']['path'].startswith('01-data-collection/fuel-market/oil-imports-stocks/raw/'))]
                req(valid,'no matching official provider receipt '+pin)
                req(all(r['receipt'].get('kind')!='pdf' for r in valid),'PDF excluded '+pin)
                roles.setdefault(pin,{'provider':provider,'receipts':valid})
                req(roles[pin]['provider']==provider,'provider conflict')
            bindings[name]={'provider':provider,'original_sha256':pins}
        structured={}
        for q in e['flows']:
            n='native/eurostat/'+q['code']+'.jsonl.gz';head=header(b,n)
            req(bm[n]['sha256']==q['output_sha256'] and all(head[k]==q[k] for k in ('code','data_sha256','metadata_sha256')),'Eurostat export pin')
            bind(n,'Eurostat',[head['data_sha256'],head['metadata_sha256']]);structured[n]=source_item(b,n,bm)
        for q in i['scope_outputs']:
            n='native/istat/'+q['scope']+'.jsonl.gz';head=header(b,n)
            req(bm[n]['sha256']==q['sha256'] and head['scope']==q['scope'],'ISTAT export pin')
            bind(n,'ISTAT',[r[k] for r in head['responses'] for k in ('data_sha256','metadata_sha256')]);structured[n]=source_item(b,n,bm)
        for n,(pin,count,field,provider) in SELECTED.items():
            req(bm[n]['sha256']==pin,'selected export pin '+n);refs=set();c=0
            for r in rows(b,n):
                c+=1;refs.update([r[field]] if field else [r['old_sha'],r['new_sha']])
            req(c==count,'selected census '+n)
            if not field:refs.update(OIL_STRUCTURE)
            bind(n,provider,refs);structured[n]=source_item(b,n,bm)
        hn='historical_supplement.csv.gz';n='selected/'+hn
        with h.open(hn) as f,gzip.GzipFile(fileobj=f) as g:req(hashlib.file_digest(g,'sha256').hexdigest()==HIST_CONTENT,'historical content pin')
        refs=set();c=0
        for r in rows(h,hn):refs.add(r['parent_sha256']);c+=1
        req(c==42510,'historical supplement census')
        bind(n,'ISTAT',refs);structured[n]=source_item(h,hn,hm)
        req(len(structured)==34,'structured census')
        inventory={'bindings':bindings,'raw_objects':roles,'excluded_quarantine_sha256':sorted(quarantine),'unselected_base_raw_sha256':sorted(raw-set(roles)), 'pending_structured':['selected/mit_road_summary.csv','selected/road_supplement.csv.gz'],'scope':'selected statistical inputs only; all-acquisition inventory and document-specific rights remain pending'}
        provenance=bytes_item(js(inventory));attribution=bytes_item(ATTRIBUTION.encode())
        raw_items={'raw/'+pin:source_item(b,'raw/'+pin,bm) for pin in roles}
        for target in (raw_items,structured):target['provenance/receipts.json']=provenance;target['ATTRIBUTION.txt']=attribution
        for n in (qn,iqn):structured[n]=source_item(b,n,bm)
        structured['qa/historical_supplement_qa.json']=source_item(h,'historical_supplement_qa.json',hm)
        assets={}
        for name,items in [('WDS_CAT4_OPEN_RAW.zip',raw_items),('WDS_CAT4_OPEN_STRUCTURED.zip',structured)]:
            path=work/name;m=package(path,items);assets[name]={'sha256':digest(path),'bytes':path.stat().st_size,'members':m}
        return inventory,assets

def run(*a):
    p=subprocess.run([str(x) for x in a],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if p.returncode:raise RuntimeError(str(a[0])+' '+str(a[1])+' failed: '+p.stderr.decode('utf-8','replace')[-600:])
    return p.stdout
def release():
    p=subprocess.run(['gh','api','repos/'+REPO+'/releases/tags/'+TAG],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if p.returncode:
        if b'HTTP 404' in p.stderr:return None
        raise RuntimeError('release lookup failed: '+p.stderr.decode('utf-8','replace')[-400:])
    return json.loads(p.stdout)
def publish(repo,work,assets,report):
    origin=run('git','-C',repo,'remote','get-url','origin').decode().strip()
    req(origin in ('https://github.com/'+REPO,'https://github.com/'+REPO+'.git','git@github.com:'+REPO+'.git','ssh://git@github.com/'+REPO+'.git'),'unexpected origin')
    meta=json.loads(run('gh','api','repos/'+REPO))
    req(meta['private'] and meta.get('permissions',{}).get('push'),'private writable repository required')
    info=release()
    if info is None:
        run('gh','release','create',TAG,'--repo',REPO,'--target',TARGET,'--title','Cat4 selected statistical inputs (raw + structured)','--notes','Private research archive. Frozen selected official statistical originals and derived data, attribution and SHA-256 manifests. Document-specific rights review and S09 remain pending.','--latest=false')
        info=release()
    req(info and not info['draft'] and info['target_commitish']==TARGET,'release target mismatch')
    report['release_id']=info['id'];report['tag']=TAG;report['published']={}
    for name,x in sorted(assets.items()):
        found=[a for a in release()['assets'] if a['name']==name];req(len(found)<=1,'duplicate remote asset')
        if not found:run('gh','release','upload',TAG,str(work/name),'--repo',REPO);found=[a for a in release()['assets'] if a['name']==name]
        req(len(found)==1,'remote asset missing');a=found[0]
        req(a['state']=='uploaded' and a['size']==x['bytes'],'remote state/size mismatch')
        if a.get('digest'):req(a['digest']=='sha256:'+x['sha256'],'remote SHA mismatch; never overwrite')
        with tempfile.TemporaryDirectory(dir=work) as t:
            run('gh','release','download',TAG,'--repo',REPO,'--pattern',name,'--dir',t)
            downloaded=Path(t)/name;req(digest(downloaded)==x['sha256'],'fresh remote readback SHA')
            with zipfile.ZipFile(downloaded) as z:req(verify(z)==x['members'],'fresh remote member readback')
        report['published'][name]={'id':a['id'],'bytes':a['size'],'sha256':x['sha256'],'url':a['browser_download_url'],'fresh_readback':'PASS'}
        print('ASSET_PUBLICATION_PASS',name,a['size'],x['sha256'],flush=True)
def selftest():
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'fixture.zip';m=package(p,{'raw/a':bytes_item(b'abc')})
        req(m['raw/a']['sha256']==sha(b'abc'),'fixture pin')
        with zipfile.ZipFile(p) as z:req(verify(z)==m,'fixture readback')
        for n in ('../x','/x','manifest.json','raw\\x'):req(not safe(n),'unsafe path fixture')
        req(allowed('https://seriestoriche.istat.it/data','ISTAT') and not allowed('https://istat.it.example.org/data','ISTAT'),'provider fixture')
    print('PUBLICATION_FIXTURE_PASS',flush=True)
def main(repo,downloads,do_publish):
    stamp=dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    out=downloads/('WDS_CAT4_OPEN_PUBLICATION_'+stamp+'_EVIDENCE.zip')
    report={'status':'PARTIAL','error':None,'published':{}}
    with tempfile.TemporaryDirectory(prefix='cat4-open-',dir=downloads) as t:
        work=Path(t)
        try:
            selftest();req(shutil.disk_usage(downloads).free>=4*1024**3,'4 GiB disk guard')
            inventory,assets=build(downloads,work);report['inventory']=inventory;report['assets']=assets
            print('OPEN_PACKAGE_PASS',len(inventory['raw_objects']),len(inventory['bindings']),flush=True)
            if do_publish:
                publish(repo,work,assets,report);report['status']='CAT4_OPEN_PUBLICATION_PASS'
            else:report['status']='CAT4_OPEN_PREVIEW_PASS'
        except Exception as e:report['error']=str(e);print('GATE_ERROR',e,flush=True)
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:z.writestr('publication_report.json',js(report))
        with zipfile.ZipFile(out) as z:req(z.testzip() is None,'evidence CRC')
    print(report['status'],'\nEVIDENCE:',out,'\nSHA256:',digest(out),flush=True)
    return 0 if report['status'].endswith('_PASS') else 2
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path);p.add_argument('--downloads',type=Path);p.add_argument('--publish',action='store_true');p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:selftest()
    else:req(a.repo and a.downloads,'required paths');raise SystemExit(main(a.repo,a.downloads,a.publish))
