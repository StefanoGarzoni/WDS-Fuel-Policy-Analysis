#!/usr/bin/env python3
"""Replay frozen IEA inputs; preserve original tokens, editions and physical identities."""
import argparse,collections,csv,datetime as dt,hashlib,io,json,struct,tempfile,zipfile,xml.etree.ElementTree as ET
from decimal import Decimal as D, localcontext
from pathlib import Path
from extract_legacy import extract
SID='ELECTRIC_MOBILITY__GLOBAL_EV_TRENDS'
PRODUCT='https://www.iea.org/data-and-statistics/data-product/global-ev-outlook-2026'
FILES={'WDS_IEA_EV_20261129_185436_013878.zip':'48a31069766b6e5290064f4b7d1c85640bc8381924cf4521d0afca528ae8f9e7','WDS_IEA_EV_RECOVERY_20261129_190909_075341.zip':'2c4b1378a7427cc6dc9f60393f1dc1db288594f5d9742bca26806e4d24ab787c','EV data by country 2026.xlsx':'cb6c056fd2c495ee0d52369e547119b5519f3a8df98cab6579a1d4c88bd3561a','GEVO2026 Policy Explorer.pdf':'9c84eba7c434ca3138a7a0289d75b4014bd23825d9f55a08a0aa738a7f8fb510'}
KEYS=['region','category','parameter','mode','powertrain','year','unit']
TREND={'EV stock','EV sales','EV sales share','EV stock share','EV charging points','Average capacity per EVSE','Electric LDVs per charging point','Average capacity per EV','Oil displacement Mlge','Oil displacement, Mbd','Electricity demand','Battery deployment'}
FIELDS=['source_id','source_snapshot_sha256','locator','format','edition','section','source_page','source_row','source_column','region','category','parameter','mode','powertrain','year','unit','aggregate_group','original_value','value','bbox_json']
PROV=['source_id','snapshot_sha256','raw_file_path','retrieved_at','published_at']
def req(x,m):
 if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
def js(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf8',newline='\n')
def write(p,fields,rows):
 with p.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def csv_rows(b):
 r=csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline=''));req(r.fieldnames==KEYS+['value'],'CSV columns');a=list(r);req(all(None not in x and None not in x.values() for x in a),'CSV row shape');return a
def workbook(b):
 n={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  req(z.testzip() is None,'XLSX CRC');root=ET.fromstring(z.read('xl/workbook.xml'));req(root.find('m:sheets/m:sheet',n).get('name')=='GEVO_EV_2026','sheet name');s=[''.join(t.text or '' for t in i.findall('.//m:t',n)) for i in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',n)]
  def sheet(i):
   for row in ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')).findall('.//m:row',n):
    a={};rn=int(row.get('r'))
    for c in row.findall('m:c',n):
     v=c.findtext('m:v',None,n)
     if v is not None:
      col=c.get('r').rstrip('0123456789');f=c.find('m:f',n)
      if i==1 and f is not None:req(col=='I' and f.text=="IFERROR(VLOOKUP(GEVO_EV_2026[[#This Row],[region_country]],'Regions and countries'!$A$2:$B$31,2,FALSE),\"Other\")",'unexpected formula')
      a[col]=s[int(v)] if c.get('t')=='s' else v
    yield rn,a
  rows=list(sheet(1));req(list(rows[0][1].values())==['region_country']+KEYS[1:]+['value','Aggregate group'],'workbook header');out=[]
  for rn,a in rows[1:]:
   req(rn==len(out)+2 and set(a)<=set('ABCDEFGHI'),'workbook coordinates');v=[a.get(k,'') for k in 'ABCDEFGHI'];out.append(dict(zip(KEYS+['value','aggregate_group'],v)))
  notes=[v for _,a in sheet(2) for v in a.values()];req(any('26/05/2026' in v for v in notes),'edition metadata');definitions=[a for _,a in sheet(3) if a];regions=[a for _,a in sheet(9) if a];lookup={a['A'].casefold():a['B'] for a in regions[1:31]};req(all(r['aggregate_group']==lookup.get(r['region'].casefold(),'Other') for r in out),'aggregate group cached formula mismatch')
 return out,definitions,regions
# Original definitions and units, not modern semantic mappings.
LEG16={6:('EV stock','Cars','BEV and PHEV','thousands of vehicles'),7:('EV stock','Cars','BEV','thousands of vehicles'),8:('EV stock','Cars','PHEV','thousands of vehicles'),9:('EV sales','Cars','BEV','thousands of vehicles'),10:('EV sales','Cars','PHEV','thousands of vehicles'),11:('EV sales share','Cars','BEV and PHEV','percent'),12:('EV charging points','EVSE','Publicly accessible slow','number of units'),13:('EV charging points','EVSE','Publicly accessible fast','number of units')}
LEG20={1:LEG16[6],2:LEG16[7],3:LEG16[8],4:('EV sales','Cars','BEV and PHEV','thousands of vehicles'),5:LEG16[9],6:LEG16[10],7:LEG16[11],8:('EV sales share','Cars','BEV','percent'),9:('EV sales share','Cars','PHEV','percent'),10:('EV stock','LCV','BEV and PHEV','thousands of vehicles'),11:('EV sales','LCV','BEV and PHEV','thousands of vehicles'),12:('EV sales share','LCV','BEV and PHEV','percent'),13:('EV charging points','EVSE','Publicly accessible slow and fast','number of chargers'),14:('EV charging points','EVSE','Publicly accessible slow','number of chargers'),15:('EV charging points','EVSE','Publicly accessible fast','number of chargers')}
def normalized(v):
 if not v:return ''
 x=D(v);req(x.is_finite() and x>=0,'numeric invalid');req(x.adjusted()<15 and x.as_tuple().exponent>=-23,'decimal capacity');return format(x,'f')
def record(s,fmt,edition,section,loc,row,col,page,a,token,bbox=''):
 return dict(source_id=SID,source_snapshot_sha256=s,locator=loc,format=fmt,edition=edition,section=section,source_page=page,source_row=row,source_column=col,**{k:a[k] for k in KEYS},aggregate_group=a.get('aggregate_group',''),original_value=token,value=normalized(a['value']),bbox_json=bbox)
def main(inp,out):
 out.mkdir(parents=True,exist_ok=True);req(all(digest(inp/n)==h for n,h in FILES.items()),'input hash');archives=[inp/n for n in list(FILES)[:2]];data={};metadata={};probes=[]
 for path in archives:
  with zipfile.ZipFile(path) as z:
   req(z.testzip() is None,'ZIP CRC');m=json.loads(z.read('manifest.json'))
   for r in m['results']:
    if 'sha256' in r:
     b=z.read(r['path']);req(len(b)==r['bytes'] and sha(b)==r['sha256'],'member hash '+r['path']);data[r['path']]=b;metadata[r['path']]=r
    probes.append({k:r[k] for k in ('path','status','sha256','bytes','http_status','url') if k in r})
 names=['raw/historical_2010_2025.csv','raw/Projection-STEPS_2035.csv','raw/Projection-CPS_2035.csv'];api=[(n,csv_rows(data[n])) for n in names];req([len(r) for _,r in api]==[51539,640,621],'API counts');all_api=[r for _,rows in api for r in rows];key=lambda r:tuple(r[k] for k in KEYS)
 wb=(inp/'EV data by country 2026.xlsx').read_bytes();wr,defs,regions=workbook(wb);req(len(wr)==49375,'workbook count');
 def indexed(rows):
  m={};dups=[]
  for r in rows:
   k=key(r)
   if k in m: req(D(m[k]['value'])==D(r['value']) and m[k].get('aggregate_group')==r.get('aggregate_group'),'conflicting duplicate');dups.append(k)
   m[k]=r
  return m,dups
 am,ad=indexed(all_api);wm,wd=indexed(wr);req(len(ad)==len(wd)==15 and collections.Counter(ad)==collections.Counter(wd),'duplicate keys');req(set(wm)<=set(am) and len(set(am)-set(wm))==3425 and all(k[2]=='sales-historical-price-data' for k in set(am)-set(wm)),'format key coverage');neq=sum(D(am[k]['value'])!=D(wm[k]['value']) for k in wm);req(neq==6354 and all(struct.pack('!f',float(am[k]['value']))==struct.pack('!f',float(wm[k]['value'])) for k in wm),'format float32 equivalence');req(collections.Counter(tuple(r.values()) for r in all_api if r['year']=='2020')==collections.Counter(tuple(r.values()) for r in csv_rows(data['raw/historical_2020.csv'])),'2020 replay');
 snaps=[];facts=[];orig={}
 def snap(name,b,fmt,retrieved='',published=''):
  h=sha(b);req(h not in orig,'snapshot duplicate');orig[h]={'path':name,'format':fmt,'bytes':len(b),'sha256':h,'retrieved_at':retrieved,'published_at':published};snaps.append(dict(source_id=SID,snapshot_sha256=h,raw_file_path=name,retrieved_at=retrieved,published_at=published));return h
 def retr(n):return dt.datetime.fromisoformat(metadata[n]['retrieved_utc']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat()
 for n,rows in api:
  h=snap(n,data[n],'CSV',retr(n))
  for i,r in enumerate(rows,2):
   if r['parameter'] in TREND:facts.append(record(h,'CSV',2026,n,f'row:{i}',i,8,'',r,r['value']))
 h=snap('EV data by country 2026.xlsx',wb,'XLSX')
 for i,r in enumerate(wr,2):
  if r['parameter'] in TREND:facts.append(record(h,'XLSX',2026,'GEVO_EV_2026',f'row:{i}',i,8,'',r,r['value']))
 legacy=[]
 with tempfile.TemporaryDirectory() as t:
  for ed,mapping in [(2016,LEG16),(2020,LEG20)]:
   n=f'raw/legacy/GEVO_{ed}.pdf';b=data[n];p=Path(t)/f'{ed}.pdf';p.write_bytes(b);h=snap(n,b,'PDF',retr(n));rows=extract(p,ed);legacy.extend(rows)
   for r in rows:
    idx=int(r['table'].split('.')[-1]);parameter,mode,pt,unit=mapping[idx];a=dict(region=r['region'],category='Historical',parameter=parameter,mode=mode,powertrain=pt,year=str(r['year']),unit=unit,value=r['value']);facts.append(record(h,'PDF',ed,r['table'],f"page:{r['page']}/table:{r['table']}/row:{r['row']}/col:{r['column']}",r['row'],r['column'],r['page'],a,r['token'],json.dumps(r['bbox'],separators=(',',':'))))
 req(len(snaps)==6 and len(facts)==60285,'fact/snapshot census');req(len({(r['source_snapshot_sha256'],r['locator']) for r in facts})==len(facts),'physical key');req(len(legacy)==6699 and sum(bool(x['token']) for x in legacy)==3615,'legacy counts');req(sum(x['year']<2010 and bool(x['token']) for x in legacy)==335,'historic count')
 # Historical and scenario facts kept separate; never sum both source formats or vintages.
 canonical=[r for r in wm.values() if r['parameter'] in TREND];req(len(canonical)==26778,'canonical census');
 qa={'workbook_version_date':'2026-05-26','api_rows':len(all_api),'workbook_rows':len(wr),'api_distinct_keys':len(am),'workbook_distinct_keys':len(wm),'shared_keys':len(wm),'exact_numeric_keys':len(wm)-neq,'float32_equivalent_nonidentical':neq,'float32_mismatches':0,'identical_duplicate_keys':len(ad),'duplicate_keys':[list(k) for k in ad],'2020_exact_multiset_rows':1960,'price_rows_api_excluded':sum(r['parameter'] not in TREND for r in all_api),'price_rows_xlsx_excluded':sum(r['parameter'] not in TREND for r in wr),'trend_positions_by_format':dict(collections.Counter(r['format'] for r in facts)),'canonical_categories':dict(collections.Counter(r['category'] for r in canonical)),'canonical_regions':len({r['region'] for r in canonical}),'canonical_parameters':sorted(TREND),'legacy_by_table':{f'{e}:{t}':{'positions':len(v),'numeric':sum(bool(r['token']) for r in v),'numeric_pre2010':sum(r['year']<2010 and bool(r['token']) for r in v)} for (e,t),v in __import__('itertools').groupby(legacy,key=lambda r:(r['edition'],r['table'])) for v in [list(v)]},'legacy_positions':6699,'legacy_numeric':3615,'legacy_numeric_pre2010':335,'originals':orig,'probes':probes,'policy_pdf_retained_not_ingested':FILES['GEVO2026 Policy Explorer.pdf'],'price_scope':'Preserve both complete originals locally; process price parameters in vehicle-affordability dataset. No assumed unit for empty unit labels.'}
 write(out/'iea_snapshots.csv',PROV,snaps);write(out/'iea_observations.csv',FIELDS,facts);js(out/'source_quality.json',qa);js(out/'manifest.json',{'input_sha256':FILES,'exports':{n:digest(out/n) for n in ['iea_snapshots.csv','iea_observations.csv','source_quality.json']},'snapshots':len(snaps),'facts':len(facts),'stage':'S06 candidate; SQL pending'});print('IEA_NORMALIZE_PASS',len(facts),len(canonical),len(legacy),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();main(a.inputs,a.output)
