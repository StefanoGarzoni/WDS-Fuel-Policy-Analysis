#!/usr/bin/env python3
"""Review owner S05 gate against pinned evidence and original new matrices/workbook members."""
import argparse, collections, csv, gzip, hashlib, io, json, re, zipfile
from decimal import Decimal
from pathlib import Path
PIN='87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda'
INPUTS={'macro':'55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1','economic':'66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47','tourism':'629ec35ed9748573925e71a06dc661d7ca8768d6c02b8637bcd8e2e3148b04b'}
# Correct immutable tourism digest (full 64 hex digits).
INPUTS['tourism']='629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b'
TOKEN=re.compile(r'(:|[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)(?:\s+(\S+(?:\s+\S+)*))?\Z')
def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def token(s):
    m=TOKEN.fullmatch(s.strip());require(m is not None,'cell token');return m[1],m[2] or ''
def audit_oil(z,macro):
    q=json.loads(z.read('oil/oil_revision_qa.json'));require(q['status']=='OIL_REVISION_AUDIT_PASS_REVIEW_PENDING','oil status');out={}
    with zipfile.ZipFile(macro) as mz:
        m=json.loads(mz.read('manifest.json'))
        for code,r in sorted(q['results'].items()):
            b=z.read('oil/'+code+'_changes.csv.gz');require(sha(b)==r['changes_sha256'],'delta hash');data={};counts=collections.Counter();geo=collections.defaultdict(collections.Counter);period=collections.defaultdict(collections.Counter);transitions=collections.Counter();oldrow=set()
            with gzip.GzipFile(fileobj=io.BytesIO(b)) as g,io.TextIOWrapper(g,encoding='utf-8',newline='') as f:
                for x in csv.DictReader(f):
                    k=(x['native_series'],x['period']);require(k not in data,'duplicate delta key');a,af=token(x['old_cell']);v,vf=token(x['new_cell']);kind=x['change_kind'];require(int(x['old_tsv_row'])>=2 and int(x['new_tsv_row'])>=2,'row locator');require((x['old_tsv_row'],x['period']) not in oldrow,'duplicate old coordinate');oldrow.add((x['old_tsv_row'],x['period']));require(v!=':' and af==vf,'unexpected state/flag');require((a==':' and kind=='missing_to_numeric') or (a!=':' and Decimal(a)!=Decimal(v) and kind=='numeric_value_change'),'transition mismatch');data[k]=x;counts[kind]+=1;geo[k[0].rsplit(',',1)[1]][kind]+=1;period[k[1]][kind]+=1;transitions[('zero' if Decimal(v)==0 else 'nonzero')+'|'+kind]+=1
            require(dict(counts)=={k:v for k,v in r['changes'].items() if k!='identical_raw_cell'},'reported transitions');require({k:dict(v) for k,v in geo.items()}==r['by_geo'],'geo counts');require(r['old_series']==r['new_series']==r['common_series'] and r['old_periods']==r['new_periods'],'unexpected axes');require(r['new_counts']['numeric']-r['old_counts']['numeric']==counts['missing_to_numeric'] and r['old_counts']['missing']-r['new_counts']['missing']==counts['missing_to_numeric'],'numeric census');require(sum(r['changes'].values())==r['new_series']*len(r['new_periods']),'position census')
            rec=m['receipts'][code+':data'];raw=mz.read(rec['path']);require(sha(raw)==rec['sha256']==r['new_sha256'],'new original pin');seen=0;series=0;new_counts=collections.Counter();cache={};by_series=collections.defaultdict(dict)
            for (s,t),x in data.items():by_series[s][t]=x
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as g:
                h=g.readline().rstrip(b'\r\n').decode().split('\t');periods=[t.strip() for t in h[1:]];require(periods==r['new_periods'],'period axis');axis={t:i for i,t in enumerate(periods)};require(len(axis)==len(periods),'axis duplicates')
                for row,line in enumerate(g,2):
                    k,sep,cells=line.rstrip(b'\r\n').partition(b'\t');vv=cells.split(b'\t');require(sep and len(vv)==len(periods),'row width');series+=1
                    for v,n in collections.Counter(vv).items():
                        if v not in cache:cache[v]='missing' if token(v.decode())[0]==':' else 'numeric'
                        new_counts[cache[v]]+=n
                    for t,x in by_series.get(k.decode(),{}).items():
                        require(int(x['new_tsv_row'])==row and vv[axis[t]].decode()==x['new_cell'],'new exact cell readback');seen+=1
            require(seen==len(data) and series==r['new_series'] and dict(new_counts)==r['new_counts'],'new complete census');out[code]={'changes':dict(counts),'checked_new_original_cells':seen,'new_counts':dict(new_counts),'unchanged_reported':r['changes']['identical_raw_cell'],'changed_periods':{k:dict(v) for k,v in sorted(period.items())},'study_geos':{k:dict(geo[k]) for k in ('IT','DE','FR','ES')},'new_zero_nonzero':dict(transitions),'old_original_readback':'OWNER_ONLY'}
    return out

def audit_history(z,econ,tour):
    q=json.loads(z.read('historical/historical_profile.json'));require(q['profiled']==q['workbook_count']==113,'workbook census');orig={};fam=collections.Counter();sheet_counts=collections.Counter();work={};expected={};n=0
    for p in (econ,tour):
        with zipfile.ZipFile(p) as a:
            m=json.loads(a.read('manifest.json'));rs={r['sha256']:r for r in m['receipts'].values() if r['status']=='OK'}
            for w in q['workbooks']:
                ph=w['parent_sha256'];key=(ph,w['member'],w['workbook_sha256'])
                if ph not in rs:continue
                if ph not in orig:
                    b=a.read(rs[ph]['path']);require(sha(b)==ph,'parent pin');orig[ph]=b
                b=orig[ph]
                with zipfile.ZipFile(io.BytesIO(b)) as inner:
                    wb=b if 'xl/workbook.xml' in inner.namelist() else inner.read(w['member'])
                require(sha(wb)==w['workbook_sha256'] and len(wb)==w['bytes'] and key not in work,'workbook pin');work[key]=w;fam[w['family']]+=1
                for s in w['sheets']:
                    sk=key+(s['sheet'],);require(sk not in expected,'sheet duplicate');expected[sk]=s;sheet_counts[w['family']]+=1
    require(len(work)==113,'all original workbooks matched');b=z.read('historical/historical_cells.jsonl.gz');require(sha(b)==q['cells_sha256'],'cell SHA');seen=set();counts=collections.defaultdict(collections.Counter);cells_by_family=collections.Counter();type_counts=collections.Counter()
    with gzip.GzipFile(fileobj=io.BytesIO(b)) as g:
        for line in g:
            x=json.loads(line);key=(x['parent_sha256'],x['member'],x['workbook_sha256']);sk=key+(x['sheet'],);s=expected[sk];coord=sk+(x['row'],x['col']);require(coord not in seen and 1<=x['row']<=s['rows'] and 1<=x['col']<=s['cols'],'cell coordinate');seen.add(coord);v=x['value'];k=x['type'];require(isinstance(x['number_format'],str),'format')
            if isinstance(v,dict) and 'binary64_hex' in v:require(float.fromhex(v['binary64_hex'])==float(v['repr']),'numeric representation')
            counts[sk][k]+=1;cells_by_family[work[key]['family']]+=1;type_counts[k]+=1;n+=1
    for k,s in expected.items():require(dict(counts[k])==s['counts'],'sheet cell counts')
    for k,w in work.items():require(sum(sum(counts[k+(s['sheet'],)].values()) for s in w['sheets'])==w['physical_nonempty_cells'],'workbook cell census')
    require(n==q['physical_nonempty_cells']==368779,'total cell census');return {'workbooks':len(work),'sheets':len(expected),'cells':n,'duplicate_coordinates':0,'workbooks_by_family':dict(fam),'sheets_by_family':dict(sheet_counts),'cells_by_family':dict(cells_by_family),'cell_types':dict(type_counts),'legacy_cell_value_reparse':'OWNER_ONLY; original member bytes independently verified'}
def run(evidence,macro,economic,tourism):
    require(digest(evidence)==PIN,'evidence pin');paths={'macro':macro,'economic':economic,'tourism':tourism}
    for k,p in paths.items():require(digest(p)==INPUTS[k],'input pin '+k)
    with zipfile.ZipFile(evidence) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==9,'ZIP CRC/inventory');r=json.loads(z.read('gate_report.json'));require(r['status']=='S05_OWNER_GATE_PASS_REVIEW_PENDING' and set(r['gates'])=={'oil_selftest','oil_revision','historical_profile'} and all(x['status']=='PASS' and x['exit_code']==0 for x in r['gates'].values()),'owner gate');require({x['path'] for x in r['outputs']}==set(z.namelist())-{'gate_report.json'},'manifest inventory')
        for x in r['outputs']:
            b=z.read(x['path']);require(len(b)==x['bytes'] and sha(b)==x['sha256'],'member pin '+x['path'])
        return {'status':'OWNER_S05_EVIDENCE_VERIFIED_REVIEW_PENDING','archive_sha256':PIN,'owner_commit':r['commit'],'members':9,'verified_output_members':8,'oil':audit_oil(z,macro),'historical':audit_history(z,economic,tourism)}
if __name__=='__main__':
    p=argparse.ArgumentParser();
    for k in ('evidence','macro','economic','tourism','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();q=run(a.evidence,a.macro,a.economic,a.tourism);a.out.write_bytes((json.dumps(q,sort_keys=True,indent=2)+'\n').encode());print(json.dumps(q,sort_keys=True));print('QA_SHA',digest(a.out))
