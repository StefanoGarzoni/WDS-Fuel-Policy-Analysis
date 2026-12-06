#!/usr/bin/env python3
"""Bounded Italy tourism provider comparison; no source merge or implicit splice."""
import argparse, collections, csv, gzip, hashlib, json
from decimal import Decimal
from pathlib import Path
PINS={'tourism':'c5455e2827aea01ce42aa62b07e5ccf957eb2203da738b2d62db67185825035a','tour_occ_arm':'3156760b1d1f15f78c7f43d5b380e451bbbee6ab6675776fc0f9c4430cfb8b57','tour_occ_nim':'fe9274953ffa4bd3b5337e6d63f6e2e453334dc18ee07ac7072ef1d2e2647629'}
RES={'DOM':'IT','FOR':'WRL_X_ITA','TOTAL':'WORLD'}
ACT={'I551':'551','I551-I553':'551_553'}
MET={'tour_occ_arm':'AR','tour_occ_nim':'NI'}
FIXED={'REF_AREA':'IT','FREQ':'M','ADJUSTMENT':'N','COASTAL_AREA':'ALL','LOCALITY_TYPE':'ALL','SIZE_BY_NUMBER_ROOMS':'TOT','TYPE_ACCOMMODATION':'ALL','URBANIZ_DEGREE':'ALL'}
COLS=('metric','residence','activity','period','istat_value','istat_series_attributes','istat_observation_attributes','eurostat_raw_token','eurostat_tsv_row','eurostat_axis_ordinal','state','value_equal','study')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def state(v,raw):
    cells=raw.split();require(cells,'empty Eurostat token');w=cells[0]
    if v in (None,'') or w==':':return 'missing_either',''
    a,b=Decimal(v),Decimal(w);require(a.is_finite() and b.is_finite() and a==int(a) and b==int(b) and a>=0 and b>=0,'non-count value');return 'numeric',str(int(a==b))
def run(istat,matrices,out):
    out.mkdir(parents=True,exist_ok=True);require(digest(istat)==PINS['tourism'],'ISTAT export pin');native={};series=set()
    with gzip.open(istat,'rt',encoding='utf-8') as f:
        h=json.loads(next(f));require(h['scope']=='tourism','scope')
        for line in f:
            pairs,obs,bindings=json.loads(line);d=dict(pairs)
            if not all(d.get(k)==v for k,v in FIXED.items()) or d.get('DATA_TYPE') not in MET.values() or d.get('COUNTRY_RES_GUESTS') not in RES.values() or d.get('ECON_ACTIVITY_NACE_2007') not in ACT.values():continue
            k=(d['DATA_TYPE'],d['COUNTRY_RES_GUESTS'],d['ECON_ACTIVITY_NACE_2007']);require(k not in series,'duplicate ISTAT series');series.add(k)
            for t,p in obs:
                require(k+(t,) not in native,'duplicate ISTAT key');native[k+(t,)]=p
    require(len(series)==12,'ISTAT selected series');rows=[];seen=set();matched=set();by=collections.defaultdict(collections.Counter)
    for code,metric in sorted(MET.items()):
        p=matrices/(code+'.jsonl.gz');require(digest(p)==PINS[code],'Eurostat export pin '+code)
        with gzip.open(p,'rt',encoding='utf-8') as f:
            h=json.loads(next(f));require(h['code']==code and h['dimensions']==['freq','c_resid','unit','nace_r2','geo'],'Eurostat native shape');axis=[x.strip() for x in h['axis_native']]
            for line in f:
                row,key,runs=json.loads(line);freq,res,unit,act,geo=key.split(',')
                if (freq,unit,geo)!=('M','NR','IT') or res not in RES or act not in ACT:continue
                k=(metric,RES[res],ACT[act]);require(k not in seen,'duplicate Eurostat series');seen.add(k);cells=[v for n,v in runs for _ in range(n)];require(len(cells)==len(axis),'axis length')
                for i,(t,raw) in enumerate(zip(axis,cells),1):
                    if k+(t,) not in native:continue
                    v,a,b,present=native[k+(t,)];st,eq=state(v,raw);study='2019-01'<=t<='2025-12';matched.add(k+(t,));c=by[k+('study' if study else 'other',)];c['missing_either' if st!='numeric' else 'equal' if eq=='1' else 'different']+=1
                    rows.append(k+(t,'' if v is None else v,j(a),j(b),raw,str(row),str(i),st,eq,str(int(study))))
    require(seen==series and len(rows)==len(matched),'selected series/key census');rows.sort();p=out/'tourism_provider_pairs.csv'
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(COLS);w.writerows(rows)
    with p.open(encoding='utf-8',newline='') as f:
        r=csv.reader(f);require(tuple(next(r))==COLS and [tuple(x) for x in r]==rows,'exact serialized readback')
    total=collections.Counter();study=collections.Counter()
    for k,c in by.items():
        total.update(c)
        if k[-1]=='study':study.update(c)
    require(study=={'equal':1008},'study comparison census');q={'status':'BOUNDED_PROVIDER_COMPARISON_PASS_NO_AUTOMATIC_MERGE','pins':PINS,'series':len(series),'pairs':len(rows),'totals':dict(total),'study':dict(study),'by_scope':{'|'.join(k):dict(v) for k,v in sorted(by.items())},'unmatched_istat_keys':len(native)-len(matched),'pair_csv_sha256':digest(p),'sql_server':'NOT_RUN'}
    (out/'tourism_provider_qa.json').write_bytes((json.dumps(q,sort_keys=True,indent=2)+'\n').encode());print(j({k:v for k,v in q.items() if k!='by_scope'}))
def selftest():
    assert state('0','0 p')==('numeric','1') and state('12','13 ')==('numeric','0') and state('1',': @C')==('missing_either','') and state(None,'1')==('missing_either','')
    try:state('1.5','2')
    except ValueError:pass
    else:raise AssertionError('fractional count accepted')
    print('SELF_TEST_PASS')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--istat',type=Path);p.add_argument('--matrices',type=Path);p.add_argument('--out',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:selftest()
    else:run(a.istat,a.matrices,a.out)
