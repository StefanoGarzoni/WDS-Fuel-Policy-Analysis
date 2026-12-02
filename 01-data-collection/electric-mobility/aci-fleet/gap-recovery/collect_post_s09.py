#!/usr/bin/env python3
"""Bounded ACI stock audit and acquisition of distinct turnover sources."""
import argparse, csv, datetime as dt, hashlib, io, json, re, subprocess, time, urllib.error, urllib.parse, urllib.request, zipfile
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
BASE='WDS_ACI_20261126_205553.zip'
PIN='89ece425a56aa7e5d3bdc4b641189b099aefea51169502be7f0bd9e92753e26e'
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
TAG='electric-mobility-aci-fleet-archive-20261129'
ASSET=PIN[:20]+'-'+BASE
INDEX='https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/auto-trend/'
FIXED={
 'autotrend_history':'https://aci.gov.it/app/uploads/2025/02/Auto-Trend-serie-storica-2000-2019.pdf',
 'autotrend_2022_dec':'https://aci.gov.it/app/uploads/2024/05/Auto-trend1222.pdf',
 'autotrend_2025_dec':'https://aci.gov.it/app/uploads/2025/12/autotrend-12-25.pdf',
}
LATEST='https://aci.gov.it/app/uploads/2026/11/autotrend-11-26.pdf'
LIMIT=32*1024*1024

def require(ok,msg):
 if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def js(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf-8')
def allowed(u):
 p=urllib.parse.urlsplit(u);return p.scheme=='https' and p.hostname in {'aci.gov.it','www.aci.gov.it','aci.it','www.aci.it'} and not p.username and not p.password and p.port in (None,443)
class Redirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  require(allowed(newurl),'unexpected redirect host');return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(u):
 require(allowed(u),'source host')
 req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (WDS academic research)','Accept-Encoding':'identity'})
 with urllib.request.build_opener(Redirect()).open(req,timeout=60) as r:
  b=r.read(LIMIT+1);info=dict(http_status=r.status,final_url=r.geturl(),content_type=r.headers.get('Content-Type'),retrieved_utc=utc())
 require(allowed(info['final_url']) and 0<len(b)<=LIMIT,'response length/host');return b,info
class Links(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.links=[]
 def handle_starttag(self,tag,attrs):
  if tag=='a':self.links.append(dict(attrs).get('href',''))
def recent_links(data,base=INDEX):
 p=Links();p.feed(data.decode('utf-8',errors='replace'));out={}
 for h in p.links:
  u=urllib.parse.urldefrag(urllib.parse.urljoin(base,h))[0]
  if not allowed(u):continue
  name=urllib.parse.unquote(urllib.parse.urlsplit(u).path.rsplit('/',1)[-1]).lower()
  m=re.fullmatch(r'auto[-_ ]?trend[-_ ]?(0[1-9]|1[0-2])[-_ ]?(?:20)?26\.pdf',name)
  if m:out.setdefault(int(m[1]),u)
 return out

def selected_kind(r):
 kinds=set()
 for ref in r.get('references',[]):
  if ref['family']=='autoritratto' and ref['kind']=='deregistrations':kinds.add('annual_deregistrations')
  if ref['family']=='annuario' and ref['kind']=='flow_support' and re.search(r'capitolo\s*4\b',ref.get('label',''),re.I):
   if Path(urllib.parse.urlsplit(r['url']).path).suffix.lower() in ('.xls','.xlsx','.ods'):kinds.add('annuario_chapter4')
 return sorted(kinds)
def readcsv(p):
 with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def audit_stock(ds):
 d=ds/'processed';m=json.loads((d/'sql_candidate_manifest.json').read_text(encoding='utf-8'))
 for name in ('aci_vehicle_fleet_final.csv','aci_sheets.csv','aci_snapshots_final.csv'):require(digest(d/name)==m['exports'][name],'frozen export hash '+name)
 rows=readcsv(d/'aci_vehicle_fleet_final.csv');sheets=readcsv(d/'aci_sheets.csv');snaps=readcsv(d/'aci_snapshots_final.csv');require((len(rows),len(sheets),len(snaps))==(30485,3969,63),'baseline census')
 sk={r['sheet_id']:r for r in sheets};pk={(r['source_id'],r['snapshot_sha256']) for r in snaps};require(len(sk)==3969 and len(pk)==63,'metadata keys')
 require(len({(r['source_id'],r['fact_id']) for r in rows})==len(rows),'duplicate fact IDs')
 sem=defaultdict(list);physical=defaultdict(list);states=Counter();owner=defaultdict(set);history=set()
 for r in rows:
  require((r['source_id'],r['source_snapshot_sha256']) in pk,'snapshot lineage')
  if r['source_sheet_id']:require(r['source_sheet_id'] in sk and sk[r['source_sheet_id']]['source_snapshot_sha256']==r['source_snapshot_sha256'],'sheet lineage')
  y=int(r['period_start_year']);end=int(r['period_end_year']);require(1800<=y<=end<=2200,'period domain');states[r['cell_state']]+=1
  v=r['value'];state=r['cell_state'];require((state=='numeric' and int(v)>=0) or (state=='negative_count' and int(v)<0 and r['quality_flag']) or (state in ('blank','dash','whitespace') and v==''),'state/value')
  physical[(r['source_id'],r['source_snapshot_sha256'],r['source_sheet_id'],r['source_locator'],r['source_row_no'],r['source_column_no'])].append(r['fact_id'])
  key=tuple(r[k] for k in ('source_id','period_start_year','period_end_year','geography_level','geography_code','geography_label','vehicle_category','fuel_label','stock_basis','metric','unit'))
  if state=='numeric':sem[key].append((r['source_snapshot_sha256'],int(v)))
  if state=='numeric' and r['geography_level']=='national' and r['vehicle_category'].strip().upper()=='AUTOVETTURE':
   if r['stock_basis']=='owner' and r['fuel_label'].strip().upper()=='TOTALE':owner[y].add(int(v))
   if r['stock_basis']=='historical_as_reported':history.add(y)
 require(set(owner)==set(range(2002,2026)) and all(len(v)==1 for v in owner.values()),'owner annual coverage/conflict');owner={y:next(iter(v)) for y,v in owner.items()}
 gaps=sorted(set(range(1970,2026))-set(owner)-history);require(gaps==[1970,1972,1973,1974,1976,1977],'historic gap profile')
 require(dict(states)=={'numeric':28978,'blank':1436,'dash':21,'whitespace':49,'negative_count':1},'state census')
 repeats=[v for v in sem.values() if len(v)>1];diff=[v for v in repeats if len({x[1] for x in v})>1]
 return dict(facts=len(rows),sheets=len(sheets),snapshots=len(snaps),states=dict(states),fact_key_duplicates=0,physical_comparison_keys=len(physical),physical_repeat_groups=sum(len(v)>1 for v in physical.values()),numeric_semantic_comparison_keys=len(sem),numeric_repeat_groups=len(repeats),numeric_differing_value_groups=len(diff),semantic_key_scope='source, period, original geo, category, fuel, stock basis, metric and unit; vintage excluded only for overlap diagnostics',owner_national_passenger_totals=owner,historical_national_years=sorted(history),pra_gaps=gaps,baseline_export_pins={k:m['exports'][k] for k in ('aci_vehicle_fleet_final.csv','aci_sheets.csv','aci_snapshots_final.csv')})
def find_base(cache):
 cache.mkdir(parents=True,exist_ok=True)
 for p in (cache/BASE,cache/ASSET):
  if p.is_file():require(digest(p)==PIN,'cached archive hash '+p.name);return p
 subprocess.run(['gh','release','download',TAG,'--repo',REPO,'--pattern',ASSET,'--dir',str(cache)],check=True)
 p=cache/ASSET;require(p.is_file() and digest(p)==PIN,'Release archive hash');return p

def collect(base,audit,out,fetcher=fetch,delay=2):
 records=[];objects={};selection=[];stopped=False
 with zipfile.ZipFile(base) as z:
  require(z.testzip() is None,'base archive CRC');m=json.loads(z.read('manifest.json'));require(len(m['attachments'])==232,'base attachment census')
  for r in m['attachments']:
   k=selected_kind(r)
   if not k:continue
   require('path' in r and 'sha256' in r,'selected original missing');b=z.read(r['path']);require(len(b)==r['bytes'] and sha(b)==r['sha256'],'selected original hash')
   ext=Path(r['path']).suffix.lower();name='objects/'+r['sha256']+ext;objects[name]=b;selection.append(dict(r,selected_kinds=k,review_path=name,original_archive=BASE,original_archive_sha256=PIN))
 require(any('annual_deregistrations' in x['selected_kinds'] for x in selection) and any('annuario_chapter4' in x['selected_kinds'] for x in selection),'empty flow source family')
 def get(label,url,fmt):
  nonlocal stopped
  rec=dict(label=label,url=url);records.append(rec)
  if stopped:rec['status']='not_attempted_after_429';return None
  try:
   b,info=fetcher(url);rec.update(info)
   if fmt=='.pdf':require(b'%PDF-' in b[:1024] and b'%%EOF' in b[-4096:],'PDF signature')
   else:require(b'<html' in b[:65536].lower() or b'<!doctype html' in b[:65536].lower(),'HTML signature')
   h=sha(b);name='objects/'+h+fmt;objects[name]=b;rec.update(status='retrieved',sha256=h,bytes=len(b),path=name);return b
  except (OSError,ValueError) as e:
   rec.update(status='failed',http_status=getattr(e,'code',rec.get('http_status')),error=str(e)[:500],retrieved_utc=utc());stopped=isinstance(e,urllib.error.HTTPError) and e.code==429;return None
  finally:time.sleep(delay)
 data=get('fresh_autotrend_index',INDEX,'.html');links=recent_links(data,records[-1].get('final_url',INDEX)) if data else {}
 for label,url in FIXED.items():get(label,url,'.pdf')
 links.setdefault(11,LATEST);months=sorted(links,reverse=True)
 for month in months[:2]:
  if get('autotrend_2026_report_'+str(month).zfill(2),links[month],'.pdf') is not None:break
 report=dict(scope='ACI turnover originals and baseline audit; no SQL or certification',baseline_archive_sha256=PIN,baseline_stock_audit=audit,selected_existing_originals=selection,selected_counts=dict(Counter(k for x in selection for k in x['selected_kinds'])),autotrend_requests=records,new_objects=len({r['sha256'] for r in records if r.get('path')}),unique_objects=len(objects),limits=['Use distinct flow and stock grains; deregistration includes reasons other than scrappage.','Do not count reports, overlapping vintages or source-coordinate layers as independent facts.','Source publication dates must be checked in PDF; filename is only a report hint.','No claim that early tax-paid stock observations are modern PRA stock.'])
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
  for name,b in sorted(objects.items()):z.writestr(name,b)
  z.writestr('manifest.json',js(report))
 with zipfile.ZipFile(out) as z:
  require(z.testzip() is None,'output CRC')
  for name,b in objects.items():require(sha(z.read(name))==sha(b),'output member hash')
 return report

def self_test():
 import tempfile
 require(ASSET=='89ece425a56aa7e5d3bd-WDS_ACI_20261126_205553.zip','asset name')
 with tempfile.TemporaryDirectory() as td:
  p=Path(td);base=p/'b.zip';a=b'fixture1';b=b'fixture2';attachments=[]
  for raw,f,k,label,ext in [(a,'autoritratto','deregistrations','Radiazioni veicoli','.zip'),(b,'annuario','flow_support','Capitolo 4 - Radiazioni veicoli','.xls')]:
   h=sha(raw);attachments.append(dict(url='https://aci.gov.it/a'+ext,sha256=h,bytes=len(raw),path='raw/'+h+ext,references=[dict(family=f,kind=k,label=label)]))
  attachments += [dict(references=[],url='https://aci.gov.it/unused') for _ in range(230)]
  with zipfile.ZipFile(base,'w') as z:
   z.writestr('manifest.json',js({'attachments':attachments}));z.writestr(attachments[0]['path'],a);z.writestr(attachments[1]['path'],b)
  def fake(u):
   if u==INDEX:return b'<html><a href="/app/uploads/2026/12/autotrend-12-26.pdf">December</a><a href="https://evil.test/autotrend-12-26.pdf">bad</a></html>',dict(final_url=u,http_status=200)
   if u==FIXED['autotrend_history']:return b'%PDF-fixture\n%%EOF',dict(final_url=u,http_status=200)
   raise urllib.error.HTTPError(u,429,'fixture',None,None)
  r=collect(base,{},p/'out.zip',fake,0);require(r['selected_counts']=={'annual_deregistrations':1,'annuario_chapter4':1} and r['new_objects']==2,'selection fixture');require(any(x['status']=='not_attempted_after_429' for x in r['autotrend_requests']),'429 fixture')
 print('ACI_POST_S09_SELF_TEST_PASS',flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--cache',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
 if a.self_test:self_test();return
 require(a.cache is not None and a.out is not None and not a.out.exists(),'fresh out and cache required');ds=Path(__file__).resolve().parents[1];audit=audit_stock(ds);print('ACI_STOCK_AUDIT_PASS',json.dumps({k:v for k,v in audit.items() if k not in ('owner_national_passenger_totals','historical_national_years','baseline_export_pins')},sort_keys=True),flush=True)
 base=find_base(a.cache);r=collect(base,audit,a.out);print('ACI_POST_S09_PACKAGE_PASS',json.dumps(dict(selected=r['selected_counts'],requests=Counter(x['status'] for x in r['autotrend_requests']),unique_objects=r['unique_objects'],bytes=a.out.stat().st_size,sha256=digest(a.out)),sort_keys=True),flush=True);print('ZIP:',a.out,flush=True)
if __name__=='__main__':main()
