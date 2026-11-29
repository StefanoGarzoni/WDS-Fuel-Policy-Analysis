#!/usr/bin/env python3
"""Lossless JSON-stat census; frozen 2026-11-29 acquisition, standard library only."""
import argparse,collections,csv,decimal,hashlib,itertools,json,math,zipfile
from pathlib import Path
D=decimal.Decimal
SID='ELECTRIC_MOBILITY__EUROSTAT_CHARGING'
CODES=('road_if_rchev','road_if_rchevpow')
ARCHIVE='cea438963b66bf98f033bcccdf66098f83b36b0f6dd73e18196a3c662cb4b6b1'
RAW={CODES[0]:'61135b3a8d88e933603fcb83d6c99a6a691f5b0e16076599ab859f6e53fe241b',CODES[1]:'839db49392fabe2ae3cd4d84b7c54ad6f3d3cb5ae8bfa80482bf34e74da377dc'}
FIELDS=['source_id','source_snapshot_sha256','dataset_code','flat_index','frequency','dimension_code','member_code','geo','observation_year','unit','original_value','source_flag','cell_state','value']
def require(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
def write_json(p,x):p.write_bytes((json.dumps(x,indent=2,ensure_ascii=False,sort_keys=True)+'\n').encode('utf8'))
def read_original(archive,out):
 require(digest(archive)==ARCHIVE,'archive hash mismatch')
 with zipfile.ZipFile(archive) as z:
  require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'ZIP integrity')
  m=json.loads(z.read('manifest.json'));require(m['unfiltered'] and tuple(m['scope'])==CODES,'scope')
  require(len(m['records'])==4 and len(m['failures'])==2,'manifest census')
  for r in m['records']:
   b=z.read(r['path']);require(sha(b)==r['sha256'] and len(b)==r['bytes'] and r['http_status']==200,'source bytes '+r['path'])
  require({x['path'] for x in m['records']}=={f'raw/{n}.json' for n in CODES}|{'metadata/road_if_esms.html','metadata/copyright.html'},'source census')
  for n in CODES:
   b=z.read(f'raw/{n}.json');require(sha(b)==RAW[n],'raw pin');(out/'raw'/f'{n}.json').write_bytes(b)
  (out/'raw'/'acquisition_manifest.json').write_bytes(z.read('manifest.json'))
  (out/'acquire_eurostat_charging.py').write_bytes(z.read('acquire_eurostat_charging.py'))
 return m

def normalize(root):
 rows=[];profiles={};maps={};details={};p=root/'processed';p.mkdir(exist_ok=True)
 for n in CODES:
  f=root/'raw'/f'{n}.json';require(digest(f)==RAW[n],'raw pin '+n)
  d=json.loads(f.read_bytes(),parse_float=D);dims=d['id'];member='tra_infr' if n==CODES[0] else 'power';require(dims==['freq',member,'time','geo','unit'],'axes '+n);require(d['class']=='dataset' and d['version']=='2.0','JSON-stat version');require(d['extension']['id'].lower()==n,'dataset ID')
  axes=[]
  for axis,size in zip(dims,d['size']):
   c=d['dimension'][axis]['category'];idx=c['index'];require(len(idx)==size and set(idx.values())==set(range(size)) and set(idx)==set(c['label']),'axis bijection '+axis);axes.append(sorted(idx,key=idx.get))
  positions=math.prod(d['size']);v=d['value'];s=d['status'];require(all(str(int(k))==k and 0<=int(k)<positions for k in set(v)|set(s)),'sparse index range');require(all(x in d['extension']['status']['label'] for x in s.values()),'unknown flags');require(len(v)==int(next(x['title'] for x in d['extension']['annotation'] if x['type']=='OBS_COUNT')),'provider OBS_COUNT')
  local=[];mp={}
  for i,coords in enumerate(itertools.product(*axes)):
   freq,code,year,geo,unit=coords; key=str(i);num=v.get(key);flag=s.get(key,'');require(freq=='A' and unit in ('NR','KW') and year.isdigit(),'dimension values');require(num is None or (type(num) in (int,D) and D(num)>=0 and D(num).is_finite()),'numeric domain');token='' if num is None else str(num);require(num is None or D(token).as_tuple().exponent>=-12,'SQL scale');require(num is None or D(token)<D(10)**26,'SQL precision');state='numeric' if num is not None else ('flagged_missing' if flag else 'absent');r=dict(zip(FIELDS,[SID,RAW[n],n,i,freq,member,code,geo,int(year),unit,token,flag,state,token]));local.append(r);mp[(code,year,geo,unit)]=(num,flag)
  require(len(local)==positions and len(mp)==positions,'key census');require({str(r['flat_index']):D(r['value']) for r in local if r['cell_state']=='numeric'}=={k:D(x) for k,x in v.items()},'numeric reverse reconstruction');require({str(r['flat_index']):r['source_flag'] for r in local if r['source_flag']}==s,'flag reverse reconstruction');rows+=local;maps[n]=mp
  numeric=[r for r in local if r['cell_state']=='numeric']; fractional=[{k:r[k] for k in ['dataset_code','flat_index','member_code','geo','observation_year','unit','original_value','source_flag']} for r in numeric if r['unit']=='NR' and D(r['value'])!=D(r['value']).to_integral_value()];details[n]={'fractional_counts':fractional,'flagged_missing':[r for r in local if r['cell_state']=='flagged_missing'],'numeric_by_geo_year':dict(sorted(collections.Counter(f"{r['geo']}:{r['observation_year']}" for r in numeric).items())),'numeric_by_metric_unit':dict(sorted(collections.Counter(r['member_code']+':'+r['unit'] for r in numeric).items()))};profiles[n]={'dimensions':dims,'sizes':d['size'],'years':axes[2],'geographies':axes[3],'updated':d['updated'],'positions':positions,'numeric':len(numeric),'missing':positions-len(numeric),'zeros':sum(D(r['value'])==0 for r in numeric),'flags':dict(collections.Counter(r['source_flag'] for r in local if r['source_flag'])),'fractional_nr':len(fractional)}
 a,b=maps.values();checks=[];mismatches=[]
 def record(rule,geo,year,reported,calculated):
  rec={'rule':rule,'geo':geo,'year':int(year),'reported':str(reported),'calculated':str(calculated),'difference':str(reported-calculated)};checks.append(rec)
  if reported!=calculated:mismatches.append(rec)
 for target,parts in [('TOTAL',['AC','DC']),('AC',['AC_KW_LT7P4','AC_KW_LE7P4-LE22','AC_KW_GT22']),('DC',['DC_KW_LT50','DC_KW_LE50-LT150','DC_KW_LE150-LT350','DC_KW_GE350'])]:
  for (code,year,geo,unit),(num,flag) in b.items():
   if code!=target or num is None:continue
   vals=[b[k,year,geo,unit][0] for k in parts]
   if all(x is not None for x in vals):record(target,geo,year,num,sum(vals))
 for (code,year,geo,unit),(num,flag) in b.items():
  if code=='TOTAL' and num is not None:
   x=a.get(('RCHRG_PNT',year,geo,unit),(None,''))[0]
   if x is not None:record('cross_table_total',geo,year,x,num)
 totals=collections.Counter(x['rule'] for x in checks);bad=collections.Counter(x['rule'] for x in mismatches)
 require(len(rows)==4270 and sum(r['cell_state']=='numeric' for r in rows)==1667 and sum(r['cell_state']=='flagged_missing' for r in rows)==2,'frozen census')
 require(totals=={'TOTAL':139,'AC':92,'DC':90,'cross_table_total':158} and bad=={'TOTAL':20,'AC':4,'DC':4},'frozen reconciliation census')
 with (p/'eurostat_charging_all.csv').open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=FIELDS,lineterminator='\n');w.writeheader();w.writerows(rows)
 write_json(p/'source_quality.json',{'stage':'S06 candidate; SQL pending','profiles':profiles,'details':details,'reconciliation_counts':dict(totals),'mismatch_counts':dict(bad),'mismatches':mismatches,'corrections':[],'original_values_and_flags_reconstructed':True,'italy_numeric':[r for r in rows if r['geo']=='IT' and r['cell_state']=='numeric']})
 write_json(p/'reconciliation.json',checks)
 print('EUROSTAT_NORMALIZE_PASS',len(rows),1667,len(checks),len(mismatches))
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent);a=p.parse_args();(a.root/'raw').mkdir(parents=True,exist_ok=True)
 if a.archive:read_original(a.archive,a.root)
 normalize(a.root)
