#!/usr/bin/env python3
"""One final local-only Category 4 transfer; no SQL, downloads, publication or repository writes."""
import argparse, csv, datetime as dt, gzip, hashlib, io, json, shutil, tempfile, zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
import prepare_road_supplement as road
BASE=('WDS_CAT4_LOCAL_TRANSFER_20261206-210954-341144.zip','b4e7aaf55bfd70513c87ab7ac98bbf2adb7d38afaf34b67c2921f8371c2da4b7')
HIST=('WDS_CAT4_HISTORICAL_ADDENDUM_20261206-220417-684041.zip','7cc0c25baa94fcd835441af42108f1620c7c6e43a1e34d5ec85920a1b8f0f8bb')
ROAD=('WDS_CAT4_ROAD_REVIEW_20261206-220417-684041_EVIDENCE.zip',road.PIN)
TRAFFIC=('WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip','629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b')
HIST_CONTENT='cb45b0d98d59ec656853e9304d6b7f997ea3920f9bc7f9930d45c1d407b2a607'
ROAD_CONTENT='ce9140b1dc5f139d81589847593d1a946244cf99ecc223d47f150138c2c35872'
PREFIX='SOCIOECONOMIC_DEMAND__';OIL='FUEL_MARKET__OIL_IMPORTS_STOCKS'
SOURCES={'nama_10r_2hhinc':'REGIONAL_INCOME',**{k:'INFLATION_HICP' for k in ('prc_hicp_midx','prc_hicp_manr','prc_hicp_mmor','prc_hicp_mv12r','prc_hicp_minr')},**{k:'TRAFFIC_ACTIVITY' for k in ('road_go_ta_tott','road_go_tq_tott')},**{k:'TOURISM_SEASONALITY' for k in ('tour_occ_arm','tour_occ_nim','tour_occ_nin2m')}}

def req(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
def safe(n):
    p=PurePosixPath(n);return bool(n) and not p.is_absolute() and '..' not in p.parts and '\\' not in n and ':' not in n and str(p)==n and n!='manifest.json'
def verify(z):
    m=json.loads(z.read('manifest.json'))['members'];names=z.namelist();req(len(names)==len(set(names)) and set(names)==set(m)|{'manifest.json'},'manifest inventory')
    for n,r in m.items():
        req(safe(n) and z.getinfo(n).file_size==r['bytes'],'member path/size '+n)
        with z.open(n) as f:req(hashlib.file_digest(f,'sha256').hexdigest()==r['sha256'],'member SHA '+n)
    return m
class Pack:
    def __init__(self,z):self.z=z;self.m={}
    def add(self,n,stream,expected=None):
        req(safe(n) and n not in self.m,'unsafe or duplicate output '+n);h=hashlib.sha256();size=0
        with self.z.open(n,'w',force_zip64=True) as f:
            while b:=stream.read(1024*1024):h.update(b);size+=len(b);f.write(b)
        info={'bytes':size,'sha256':h.hexdigest()};req(expected is None or expected==info,'output pin '+n);self.m[n]=info
    def bytes(self,n,b):self.add(n,io.BytesIO(b))
    def finish(self):self.z.writestr('manifest.json',js({'purpose':'LOCAL_TRANSFER_ONLY_NO_PUBLICATION_OR_CERTIFICATION','members':self.m}))

def header(z,name):
    with z.open(name) as f,gzip.GzipFile(fileobj=f) as g:return json.loads(g.readline())
def csv_rows(z,name):
    with z.open(name) as f:
        stream=gzip.GzipFile(fileobj=f) if name.endswith('.gz') else f
        with io.TextIOWrapper(stream,encoding='utf-8',newline='') as t:yield from csv.DictReader(t)
def gz_content(z,name):
    with z.open(name) as f,gzip.GzipFile(fileobj=f) as g:return hashlib.file_digest(g,'sha256').hexdigest()
def bindings(base,bm,hist,roadpath,raw_pins):
    scopes=[];roots=set();docs=Counter();e=json.loads(base.read('qa/eurostat_native_matrix_qa.json'));i=json.loads(base.read('qa/istat_native_normalization_qa.json'))
    req(len(e['flows'])==11 and {q['code'] for q in e['flows']}==set(SOURCES) and e['positions']==69917722,'Eurostat scope census')
    req(len(i['scope_outputs'])==19,'ISTAT scope census')
    def bind(s,h,role):
        req(h in raw_pins,'unavailable original '+h);roots.add((s,h));return {'sha256':h,'role':role,'member':'raw/'+h}
    for q in sorted(e['flows'],key=lambda x:x['code']):
        code=q['code'];n='native/eurostat/'+code+'.jsonl.gz';h=header(base,n);s=PREFIX+SOURCES[code]
        req(bm[n]['sha256']==q['output_sha256'] and all(h[k]==q[k] for k in ('code','data_sha256','metadata_sha256')),'Eurostat header/export pin')
        scopes.append({'provider':'Eurostat','source_id':s,'scope':code,'export':n,'export_sha256':bm[n]['sha256'],'qa':q,'originals':[bind(s,h['data_sha256'],'data'),bind(s,h['metadata_sha256'],'structure')]})
    for q in sorted(i['scope_outputs'],key=lambda x:x['scope']):
        n='native/istat/'+q['scope']+'.jsonl.gz';h=header(base,n);s=h['source_id'];req(s==PREFIX+('TOURISM_SEASONALITY' if q['scope']=='tourism' else 'ECONOMIC_CONTROLS'),'ISTAT source binding')
        req(h['scope']==q['scope'] and bm[n]['sha256']==q['sha256'],'ISTAT header/export pin');originals=[]
        for r in h['responses']:
            originals.append({'flow':r['flow'],'data':bind(s,r['data_sha256'],'data'),'structure':bind(s,r['metadata_sha256'],'structure')})
        scopes.append({'provider':'ISTAT','source_id':s,'scope':q['scope'],'export':n,'export_sha256':bm[n]['sha256'],'qa':q,'originals':originals})
    # Each document row remains a source-native observation; bind its parent SHA, not a second copy of the workbook.
    for z,n,s,field,count in [(base,'selected/historical_macro_cells.csv.gz',PREFIX+'ECONOMIC_CONTROLS','parent_sha256',36074),(base,'selected/historical_tourism.csv.gz',PREFIX+'TOURISM_SEASONALITY','parent_sha',1174),(base,'selected/mit_road_summary.csv',PREFIX+'TRAFFIC_ACTIVITY','snapshot_sha256',260),(hist,'historical_supplement.csv.gz',None,'parent_sha256',42510)]:
        c=0
        for r in csv_rows(z,n):
            source=s or r['source_id'];req(source in (PREFIX+'ECONOMIC_CONTROLS',PREFIX+'TOURISM_SEASONALITY',PREFIX+'TRAFFIC_ACTIVITY'),'document source');bind(source,r[field],'document');docs[n]+=1;c+=1
        req(c==count,'document census '+n)
    with gzip.open(roadpath,'rt',encoding='utf-8',newline='') as f:
        for r in csv.DictReader(f):req(r['source_id']==PREFIX+'TRAFFIC_ACTIVITY','road source');bind(r['source_id'],r['source_sha256'],'document');docs['selected/road_supplement.csv.gz']+=1
    req(docs['selected/road_supplement.csv.gz']==1457,'road census')
    n=0
    for r in csv_rows(base,'selected/oil_delta.csv.gz'):
        req(r['source_id']==OIL,'oil source');bind(OIL,r['old_sha'],'frozen_data');bind(OIL,r['new_sha'],'refresh_data');n+=1
    req(n==151522,'oil census')
    for h in ('d89e0ff782ed7d94181c3278b68cbc4609bf3ac4f49139e615a8ec25024aac5a','40d9d0e1f05288eed51f6011677802e926c86d589c8e99d318a61eb6a2f1017c'):bind(OIL,h,'refresh_structure')
    return {'status':'BINDINGS_STAGED_NOT_SQL_INTEGRATED','native_scopes':scopes,'document_exports':dict(docs),'oil_revision_rows':n,'source_snapshot_keys':[{'source_id':s,'sha256':h,'raw_member':'raw/'+h} for s,h in sorted(roots)]}

def selftest():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'fixture.zip'
        with zipfile.ZipFile(p,'x') as z:
            b=Pack(z);b.bytes('raw/a',b'abc')
            for n in ('raw/a','../x','/x','manifest.json'):
                try:b.bytes(n,b'x')
                except ValueError:pass
                else:raise AssertionError('unsafe path accepted')
            b.finish()
        with zipfile.ZipFile(p) as z:req(verify(z)=={'raw/a':{'bytes':3,'sha256':sha(b'abc')}},'fixture replay')
        with zipfile.ZipFile(p,'a') as z:z.writestr('extra',b'x')
        with zipfile.ZipFile(p) as z:
            try:verify(z)
            except ValueError:pass
            else:raise AssertionError('unexpected member accepted')
    print('FIXED_PC_INPUT_FIXTURE_PASS',flush=True)

def main(downloads):
    stamp=dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f');target=downloads/('WDS_CAT4_FIXED_PC_INPUTS_'+stamp+'.zip');ev=downloads/('WDS_CAT4_FIXED_PC_INPUTS_'+stamp+'_EVIDENCE.zip');gates={};report={};error=None
    with tempfile.TemporaryDirectory(prefix='cat4-final-input-') as tmp:
        work=Path(tmp);q={};binding={}
        try:
            req(shutil.disk_usage(downloads).free>=8*1024**3,'8 GiB free required');selftest();gates['fixture']='PASS'
            for name,pin in (BASE,HIST,ROAD,TRAFFIC):req((downloads/name).is_file() and digest(downloads/name)==pin,'input SHA '+name)
            gates['input_pins']='PASS'
            road.run(downloads/ROAD[0],work);q=json.loads((work/'road_supplement_qa.json').read_text(encoding='utf-8'));req(q['rows']==1457 and q['csv_content_sha256']==ROAD_CONTENT and sha(gzip.decompress((work/'road_supplement.csv.gz').read_bytes()))==ROAD_CONTENT,'road output pin');gates['road']='PASS'
            with zipfile.ZipFile(downloads/BASE[0]) as base,zipfile.ZipFile(downloads/HIST[0]) as hist,zipfile.ZipFile(downloads/ROAD[0]) as review,zipfile.ZipFile(downloads/TRAFFIC[0]) as traffic:
                bm=verify(base);hm=verify(hist);req(len(bm)==122 and len(hm)==3,'original transfer member census');req(gz_content(hist,'historical_supplement.csv.gz')==HIST_CONTENT,'historical output pin')
                req(json.loads(hist.read('base_transfer.json'))['sha256']==BASE[1],'historical addendum binding');gates['transfer_manifests']='PASS'
                raw={n[4:] for n in bm if n.startswith('raw/')};req(all(bm['raw/'+h]['sha256']==h for h in raw),'content-addressed raw pin');quarantine=set(json.loads(base.read('provenance/quarantine.json')));req(len(raw)==80 and len(quarantine)==9 and not raw&quarantine,'base raw/quarantine census')
                tm=json.loads(traffic.read('manifest.json'))['receipts'];req(tm==json.loads(traffic.read('receipts.json')),'traffic manifest');ri=json.loads(review.read('road_index.json'));new={};receipts=[]
                for name,r in sorted(ri.items()):
                    h=r['sha256'];matches=[(k,v) for k,v in tm.items() if v['status']=='OK' and v.get('sha256')==h];req(matches and h not in quarantine,'road original receipt '+name);_,first=matches[0];b=traffic.read(first['path']);req(len(b)==first['size_bytes'] and sha(b)==h and b.startswith(b'%PDF'),'road original bytes '+name)
                    req(h not in raw and h not in new,'new road original collision')
                    # Confirm the owner page extraction directly against the immutable original PDF.
                    import fitz
                    with fitz.open(stream=b,filetype='pdf') as pdf:
                        for item in r['pages']:
                            page=item['page'];saved=json.loads(review.read(f'{name}/page_{page:04d}.json'));actual=pdf[page-1]
                            req(actual.get_text()==saved['text'] and [list(w) for w in actual.get_text('words')]==saved['words'],'road PDF text/word replay '+name)
                            req(sha(actual.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False).tobytes('png'))==item['png_sha256'],'road PDF raster replay '+name)
                    new[h]=b;receipts.extend({'archive':TRAFFIC[0],'receipt_id':k,'receipt':v,'bundle_member':'raw/'+h} for k,v in matches)
                req(len(new)==5,'new road original census');gates['road_originals']='PASS'
                binding=bindings(base,bm,hist,work/'road_supplement.csv.gz',raw|set(new));gates['registry_bindings']='PASS';print('REGISTRY_BINDINGS_PASS',len(binding['native_scopes']),len(binding['source_snapshot_keys']),flush=True)
                with zipfile.ZipFile(target,'x',zipfile.ZIP_STORED) as z:
                    p=Pack(z)
                    for n,v in sorted(bm.items()):
                        with base.open(n) as f:p.add(n,f,v)
                    for h,b in sorted(new.items()):p.bytes('raw/'+h,b)
                    for n,output in [('historical_supplement.csv.gz','selected/historical_supplement.csv.gz'),('historical_supplement_qa.json','qa/historical_supplement_qa.json'),('base_transfer.json','provenance/historical_addendum_base.json')]:
                        with hist.open(n) as f:p.add(output,f,hm[n])
                    for n,output in [('road_supplement.csv.gz','selected/road_supplement.csv.gz'),('road_supplement_qa.json','qa/road_supplement_qa.json')]:
                        with (work/n).open('rb') as f:p.add(output,f)
                    p.bytes('provenance/road_receipts.json',js(receipts));p.bytes('provenance/registry_bindings.json',js(binding));p.bytes('provenance/input_contract.json',js({'inputs':dict((BASE,HIST,ROAD,TRAFFIC)),'quarantine_count':9,'raw_count':85,'native_count':30,'selected_export_count':6,'publication':'NOT_AUTHORIZED_LOCAL_TRANSFER_ONLY'}))
                    with (downloads/ROAD[0]).open('rb') as f:p.add('evidence/'+ROAD[0],f,{'bytes':(downloads/ROAD[0]).stat().st_size,'sha256':ROAD[1]})
                    p.finish()
                with zipfile.ZipFile(target) as z:
                    final=verify(z);req(len([n for n in final if n.startswith('raw/')])==85 and not any('raw/'+h in final for h in quarantine),'final quarantine/census');req(len([n for n in final if n.startswith('native/')])==30 and len([n for n in final if n.startswith('selected/')])==6,'final scope census')
                gates['final_package']='PASS';report={'name':target.name,'bytes':target.stat().st_size,'sha256':digest(target),'members':len(final),'raw_objects':85,'native_exports':30,'selected_exports':6,'source_snapshot_keys':len(binding['source_snapshot_keys']),'publication':'NOT_AUTHORIZED_LOCAL_TRANSFER_ONLY'}
                print('FIXED_PC_TRANSFER_PASS',json.dumps(report),flush=True)
        except Exception as exc:error=str(exc);print('GATE_ERROR',error,flush=True)
        status='CAT4_FIXED_PC_INPUTS_PASS' if error is None and set(gates)=={'fixture','input_pins','road','transfer_manifests','road_originals','registry_bindings','final_package'} else 'CAT4_FIXED_PC_INPUTS_PARTIAL'
        with zipfile.ZipFile(ev,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            p=Pack(z);p.bytes('gate_report.json',js({'status':status,'error':error,'gates':gates,'transfer':report,'runner_sha256':digest(Path(__file__))}));p.bytes('registry_bindings.json',js(binding));p.bytes('road_supplement_qa.json',js(q));p.finish()
        with zipfile.ZipFile(ev) as z:verify(z)
        print(status,'\nTRANSFER:',target if report else 'NOT_VERIFIED','\nEVIDENCE:',ev,'\nSHA256:',digest(ev),flush=True);return 0 if status.endswith('_PASS') else 2
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--downloads',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:selftest()
    else:req(a.downloads is not None,'downloads required');raise SystemExit(main(a.downloads))
