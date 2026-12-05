#!/usr/bin/env python3
"""Targeted delta recovery; never changes the pinned R1 archive or cache."""
import argparse, collections, datetime as dt, gzip, hashlib, io, json, re, tempfile, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
PIN='629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b'
DSD='be95cbcebf71faa6b417077dbdb7617c4a2f33483bb94e88374a61f1bbfb22ee'
FLOW='tour_occ_nin2m'
DIM=['freq','c_resid','nace_r2','month','unit','geo']
TOKEN=re.compile(r'(?P<v>[:]|[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)(?:\s+(?P<f>[^\s]+(?:\s+[^\s]+)*))?\Z')
DIRECT={
 'https://dati.mit.gov.it/catalog/dataset/a9b851f0-cb05-4e7e-ae43-040926a368db/resource/09935ff0-da89-4b11-afe9-9902fad9ea57/download/tgm_nov2015.zip':('anas_tgm_2015_11','zip'),
 'https://dati.mit.gov.it/catalog/dataset/a9b851f0-cb05-4e7e-ae43-040926a368db/resource/be437e01-6e6a-40f0-bbad-669881b2a726/download/metadata.json':('anas_tgm_metadata','json'),
 'https://dati.mit.gov.it/catalog/api/3/action/package_show?id=a9b851f0-cb05-4e7e-ae43-040926a368db':('anas_ckan_catalog','json'),
 'https://seriestoriche.istat.it/fileadmin/documenti/18_Storia%20delle%20fonti_Turismo.pdf':('istat_history_method','pdf'),
 'https://seriestoriche.istat.it/fileadmin/documenti/18_History_Tourism.pdf':('istat_history_method_alternative','pdf'),
 'https://seriestoriche.istat.it/fileadmin/documenti/18_Glossary_Tourism.pdf':('istat_history_glossary','pdf'),
 'https://www.stradeanas.it/sites/default/files/OsservatorioTraffico/SMI4-Osservatorio-del-Traffico-Dicembre-2024.pdf':('anas_2024_12','pdf'),
 'https://www.stradeanas.it/sites/default/files/OsservatorioTraffico/SMI4-Osservatorio-del-Traffico-Aprile-2025.pdf':('anas_2025_04','pdf'),
 'https://www.stradeanas.it/sites/default/files/OsservatorioTraffico/SMI4%20-%20Osservatorio%20del%20Traffico%20Giugno%202025.pdf':('anas_2025_06','pdf'),
 'https://www.stradeanas.it/sites/default/files/OsservatorioTraffico/SMI4%20-%20Osservatorio%20del%20Traffico%20Luglio%202025.pdf':('anas_2025_07','pdf'),
 'https://www.stradeanas.it/sites/default/files/OsservatorioTraffico/SMI4%20-%20Osservatorio%20del%20Traffico%20Agosto%202025.pdf':('anas_2025_08','pdf'),
 'https://www.stradeanas.it/sites/default/files/OsservatorioTraffico/SMI4%20-%20Osservatorio%20del%20Traffico%20Settembre%202025.pdf':('anas_2025_09','pdf'),
 'https://www.stradeanas.it/sites/default/files/OsservatorioTraffico/SMI4%20-%20Osservatorio%20del%20Traffico%20Novembre%202025.pdf':('anas_2025_11','pdf')}
HISTORY='https://seriestoriche.istat.it/index.php?cHash=5d697b239e6cb277322ecee780310ee7&id=1&no_cache=1&tx_usercento_centofe%5Baction%5D=show&tx_usercento_centofe%5Bcategoria%5D=18&tx_usercento_centofe%5Bcontroller%5D=Categoria'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def tag(e):return e.tag.rsplit('}',1)[-1]
def save(p,o):
    t=p.with_suffix('.tmp');t.write_bytes((json.dumps(o,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode());t.replace(p)
def verify_base(p):
    require(digest(p)==PIN,'R1 archive SHA')
    with zipfile.ZipFile(p) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==69,'R1 ZIP')
        m=json.loads(z.read('manifest.json'));rs=m['receipts'];require(rs==json.loads(z.read('receipts.json')),'R1 receipt identity')
        good=[r for r in rs.values() if r['status']=='OK'];by={r['path']:r for r in good}
        require(len(good)==78 and len(by)==66 and set(by)=={n for n in z.namelist() if n.startswith('raw/')},'R1 census')
        for path,r in by.items():
            b=z.read(path);require(len(b)==r['size_bytes'] and sha(b)==r['sha256'],'R1 raw SHA '+path)
        b=z.read('raw/'+DSD+'.xml');require(sha(b)==DSD,'regional DSD SHA')
        require(any(r['url'].endswith('/REPORT_II%20trimestre%202024.pdf') and r['status']=='OK' for r in good),'MIT Q2 alternative absent')
    return m,b

def dimension_codes(b):
    root=ET.fromstring(b);require(tag(root)=='Structure','DSD root')
    ds=[e for e in root.iter() if tag(e)=='DataStructure' and e.get('agencyID')=='ESTAT' and e.get('id')=='TOUR_OCC_NIN2M' and e.get('version')=='76.0'];require(len(ds)==1,'DSD version')
    dims=sorted([e for e in ds[0].iter() if tag(e) in ('Dimension','TimeDimension')],key=lambda x:int(x.get('position')));require([x.get('id') for x in dims]==DIM+['TIME_PERIOD'],'DSD dimensions')
    out={}
    for d in dims[:-1]:
        rs=[x for x in d.iter() if tag(x)=='Ref' and x.get('class')=='Codelist'];require(len(rs)==1,'codelist ref');r=rs[0];cl=[x for x in root.iter() if tag(x)=='Codelist' and all(x.get(k)==r.get(k) for k in ('agencyID','id','version'))];require(len(cl)==1,'codelist identity');out[d.get('id')]={x.get('id') for x in cl[0] if tag(x)=='Code'}
    return out

def regional_profile(p,codes):
    seen=set();counts=collections.Counter();flags=collections.Counter();values=collections.defaultdict(set);years=set();month_codes=set();actual=set();cache={}
    with gzip.open(p,'rt',encoding='utf-8-sig',newline='') as f:
        h=f.readline().rstrip('\r\n').split('\t');require(h[0]==','.join(DIM)+'\\TIME_PERIOD','regional header');ts=[t.strip() for t in h[1:]];require(ts and len(ts)==len(set(ts)) and all(re.fullmatch(r'\d{4}',t) and int(t)>=1970 for t in ts),'annual time axis')
        for row in f:
            v=row.rstrip('\r\n').split('\t');k=tuple(v[0].split(','));require(len(v)==len(h) and len(k)==6 and k not in seen and k[0]=='A','regional key/frequency');seen.add(k)
            for name,val in zip(DIM,k):
                require(val in codes[name],'unknown code '+name+':'+val);values[name].add(val)
            for year,cell in zip(ts,v[1:]):
                if cell not in cache:
                    q=TOKEN.fullmatch(cell.strip());require(q is not None,'bad cell');cache[cell]=(q['v']!=':',q['f'] or '')
                ok,flag=cache[cell];state='numeric' if ok else 'missing';counts[state]+=1;flags[state+'|'+flag]+=1
                if ok:
                    years.add(year);month_codes.add(k[3])
                    if re.fullmatch(r'M(0[1-9]|1[0-2])',k[3]):actual.add(year+'-'+k[3][1:])
            require(sum(counts.values())<=100_000_000,'cell cap')
    require(seen and years and actual,'no regional monthly observations')
    return dict(series=len(seen),counts=dict(counts),flags=dict(flags),dimensions=DIM,dimension_codes={k:sorted(v) for k,v in values.items()},native_years=sorted(years),observed_month_codes=sorted(month_codes),calendar_months=sorted(actual))

def selftest(codes):
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'fixture.gz';h=','.join(DIM)+'\\TIME_PERIOD\t2020\t2021\n';row='A,DOM,I551-I553,M01,NR,IT\t0 p\t: @C\n';p.write_bytes(gzip.compress((h+row).encode()));q=regional_profile(p,codes);require(q['counts']=={'numeric':1,'missing':1} and q['calendar_months']==['2020-01'],'fixture')
        for bad in (h+row+row,h+row.replace('M01','INVALID'),h+row.replace('A,DOM','M,DOM'),h.replace('2021','2020')+row,h.replace('2020','2020-01')+row,h+row.replace('0 p','bad'),h+row.replace('\t: @C','')):
            p.write_bytes(gzip.compress(bad.encode()))
            try:regional_profile(p,codes)
            except ValueError:pass
            else:raise AssertionError('bad fixture accepted')
            p.unlink()
    print('REGIONAL_SELF_TEST_PASS',flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args();m,b=verify_base(a.base);codes=dimension_codes(b);selftest(codes);print('BASE_66_OBJECTS_VERIFIED',flush=True)
    if a.self_test:return 0
    if not a.out:p.error('--out required')
    import collect_traffic_tourism as old
    original=old.profile
    def patched(path,kind,identity=None):
        return regional_profile(path,codes) if kind=='tsv' and identity==FLOW else original(path,kind,identity)
    old.profile=patched;c=old.Collector(a.out);issues=[];r=c.get(old.EST+'data/TOUR_OCC_NIN2M?format=TSV&compressed=true','eurostat_tour_occ_nin2m','tsv',FLOW)
    regional=regional_profile(r,codes) if r else None
    if not r:issues.append('regional TSV unavailable')
    for u,(family,kind) in DIRECT.items():
        if not c.get(u,family,kind):issues.append('unavailable: '+u)
    hist=c.get(HISTORY,'istat_history_retry','html')
    if hist:
        found=0
        for u,label in old.links(hist,HISTORY):
            if not re.search(r'movimento|ricettiv|turismo|presenz|arriv|tavol|storia.*fonti',label+' '+old.unquote(u),re.I):continue
            ext=Path(old.unquote(old.urlsplit(u).path)).suffix.lower();kind=old.EXT.get(ext)
            if not kind or found>=30:continue
            u=u.replace(' ','%20');found+=1
            if not c.get(u,'istat_history_linked',kind):issues.append('historical linked file unavailable: '+u)
        if not found:issues.append('historical index no selected file links')
    else:issues.append('historical index unavailable')
    good=[v for v in c.rs.values() if v['status']=='OK'];raw={v['path'] for v in good};require(raw=={p.relative_to(a.out).as_posix() for p in c.raw.iterdir()},'delta raw inventory')
    base_hashes={v['sha256'] for v in m['receipts'].values() if v['status']=='OK'}
    result=dict(status='REGIONAL_PASS_REVIEW_PENDING' if regional else 'REGIONAL_PENDING',baseline_sha256=PIN,baseline_objects=66,regional_dsd_sha256=DSD,regional_profile=regional,receipts=c.rs,unique_delta_objects=len(raw),novel_delta_objects=len({v['sha256'] for v in good}-base_hashes),issues=issues,dispositions={'MIT_Q2_2024':'alternate original already in R1','MIT_unrelated_index':'excluded as unrelated','ANAS_old_indexes':'404; direct indexed PDF recovery only','ANAS_documents':'rights review before redistribution','historical_2026':'R1 contains original workbook and PDF; historical alternate index pending'})
    save(a.out/'manifest.json',result);archive=a.out.parent/(a.out.name+'_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'_EVIDENCE.zip')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p in sorted(a.out.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(a.out).as_posix())
    with zipfile.ZipFile(archive) as z:require(z.testzip() is None,'delta CRC')
    print(result['status'],'objects',len(raw),'issues',len(issues),'EVIDENCE:',archive,'SHA256:',digest(archive),flush=True);return 0 if regional and not issues else 2
if __name__=='__main__':raise SystemExit(main())
