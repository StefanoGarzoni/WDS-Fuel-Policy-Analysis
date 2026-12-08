#!/usr/bin/env python3
"""Bounded review of exact frozen structured blobs; no source refresh or imputation."""
import collections,csv,datetime as dt,gzip,hashlib,io,json,re,subprocess,zipfile
from pathlib import Path
from prepare_mileage import req,sha,write
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'; PIN='8fc3007fb97977b18734ac53dda4ab62065ab750'; ROOT='01-data-collection/'
PINS={
'fuel-market/eu-oil-bulletin/processed/eu_oil_bulletin_prices_all.csv':'6556a8a1e0023874016286e9e333da9ffe08d690',
'electric-mobility/ev-registrations/processed/ev_registrations_all.csv.gz':'ac2e035a515a39b347fbe2239bdd159f96ae92af',
'electric-mobility/electricity-prices/processed/electricity_prices_all.csv.gz':'de86eb464be12efc66aff46ea80f4bcf187a1166',
'fuel-market/opec-production/processed/eia_crude_production_observations_all.csv.gz':'a4d3f1e1e2885255376de8c98e1f054c2919eb08',
'fuel-market/oil-imports-stocks/processed/nrg_stk_oilm_nonzero_all.csv.gz':'148f856a341a32298b10af522b58506e7eb1188c',
'fuel-market/oil-imports-stocks/processed/nrg_stk_oilm_zero_runs_all.csv.gz':'c7d60eb088f67e185c5e87a678d86ccbb06a0387',
'fuel-market/oil-imports-stocks/processed/nrg_ti_oilm_nonzero_all.csv.gz':'63bdc4d0b3bceef0d9ba5e6d76e4489c527bfe8a',
'fuel-market/oil-imports-stocks/processed/nrg_ti_oilm_zero_runs_all.csv.gz':'93ba22d750590cf93ff4ab3bd2b63b41ad59ee0b'}
COUNTRIES={'IT','DE','FR','ES'};ISO3={'ITA','DEU','FRA','ESP'}
MONTHS=[f'{y}-{m:02}' for y in range(2019,2026) for m in range(1,13)]; SEM=[f'{y}-S{s}' for y in range(2019,2026) for s in (1,2)];YEARS=[str(y) for y in range(2019,2026)]
MONDAYS=[(dt.date(2019,1,7)+dt.timedelta(days=7*i)).isoformat() for i in range(365)]
def gitblob(repo,path):
 b=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',PIN+':'+ROOT+path]);req(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==PINS[path],'blob pin '+path);return b
def rows(b,gz=False):
 with io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(b)) if gz else io.BytesIO(b),encoding='utf-8-sig',newline='') as f:
  yield from csv.DictReader(f)
def inrange(p):return '2019-01'<=p[:7]<='2025-12'
def report(groups,expected):
 return [{'key':list(k),'numeric_periods':len(v&set(expected)),'absent_or_nonnumeric':[p for p in expected if p not in v]} for k,v in sorted(groups.items())]
def put(g,key,p,numeric):
 s=g.setdefault(tuple(key),set())
 if numeric:s.add(p)
def electricity(b,complement=False):
 g={};n=0
 for r in rows(b,True):
  n+=1
  if r['geo'] not in COUNTRIES:continue
  k=[r[x] for x in (('freq','siec','nrg_cons','unit','tax','currency','geo') if complement else ('frequency','siec','consumption','unit','tax','currency','geo'))]
  if r['currency']!='EUR':continue
  put(g,k,r['period'],r['value']!='')
 return {'physical_rows':n,'scope':'All represented EUR series in four countries, including all-missing legacy bands; absent_or_nonnumeric is not automatic material gap. Retain source flags/units.','series':report(g,SEM)}
def run(repo,work,out):
 q={'status':'PARTIAL','frozen_commit':PIN,'input_blobs':PINS,'results':{},'errors':{}}
 def gate(name,fn):
  try:q['results'][name]=fn();print('COVERAGE_PASS',name,flush=True)
  except Exception as e:q['errors'][name]=str(e);print('COVERAGE_ERROR',name,str(e),flush=True)
  write(out/'coverage_qa.json',q)
 def eu():
  g={};n=0
  for r in rows(gitblob(repo,next(p for p in PINS if 'bulletin_prices' in p))):
   n+=1
   if r['geography_code'] in COUNTRIES and r['product_code'] in ('euro95','diesel'):
    put(g,(r['geography_code'],r['product_code'],r['tax_status'],r['original_unit']),r['period_start'],r['original_price_text']!='')
  req(n==288711,'EU base physical rows');req(len(g)>=16,'EU selected series');return {'physical_rows':n,'series':report(g,MONDAYS),'scope':'All exact source units and tax statuses for petrol/diesel, not substituted with MASE.'}
 def ember():
  g={};n=0
  for r in rows(gitblob(repo,next(p for p in PINS if 'ev_registrations_all' in p)),True):
   n+=1
   if r['iso3'] in ISO3 and r['frequency']=='Monthly':put(g,(r['iso3'],r['area'],r['drivetrain'],r['is_aggregate']),r['period_start'][:7],r['registrations']!='')
  req(g and n>0,'Ember selected series');return {'physical_rows':n,'series':report(g,MONTHS),'scope':'Frozen baseline; additive 122 positions separate. Aggregate drivetrains not summed with components.'}
 def eia():
  g={};n=0
  for r in rows(gitblob(repo,next(p for p in PINS if 'eia_crude_production_observations' in p)),True):
   n+=1
   if r['geo_code'] in ISO3|{'OPEC','WORL'}:
    k=(r['geo_code'],r['frequency'],r['original_series_id']);put(g,k,r['period_start'][:7] if r['frequency']=='M' else r['period_start'][:4],bool(r['quantity_thousand_bpd_derived']))
  req(n==117527,'EIA position count');return {'physical_rows':n,'series':[x for k,v in sorted(g.items()) for x in report({k:v},MONTHS if k[1]=='M' else YEARS)],'scope':'Exact source series, crude including lease condensate; no OPEC quota equivalence.'}
 def oil():
  results={}
  for code in ('nrg_stk_oilm','nrg_ti_oilm'):
   g={};zero=collections.Counter();n=collections.Counter();periodset=set(MONTHS)
   for path in [p for p in PINS if code in p]:
    iszero='zero_runs' in path
    for r in rows(gitblob(repo,path),True):
     n['zero_runs' if iszero else 'nonzero']+=1
     if r['geo_code'] not in COUNTRIES:continue
     # Report all source-native series represented in frozen sparse facts. Never expand full corpus.
     key=(r['original_series_key'],r['geo_code'],r['product_code'],r['unit_code'],r['stock_flow_code'],r['partner_code']);s=g.setdefault(key,set())
     if iszero:
      a,b=r['first_period'][:7],r['last_period'][:7]
      if b<MONTHS[0] or a>MONTHS[-1]:continue
      vals={x for x in MONTHS if a<=x<=b};req(not s&vals,'overlap nonzero/zero/zero');s.update(vals);zero[key]+=len(vals)
     else:
      x=r['period_start'][:7]
      if x in periodset:req(x not in s,'duplicate nonzero');s.add(x)
   # Keep all represented source keys, including no numeric in study; all-missing entire source series not in sparse export.
   results[code]={'physical_sparse_rows':dict(n),'series':[dict(x,zero_periods=zero[tuple(x['key'])]) for x in report(g,MONTHS)],'scope':'Numeric presence reconstructed from nonzero and exact zero runs only; entirely absent series not represented. No all-missing series inference. Frozen base; prior overlay has zero study-period revisions.'}
  return results
 def nonhouse():
  name='WDS_ELECTRICITY_ADDITIVE_NORMALIZED_20261202.zip';tag='electric-mobility-electricity-post-s09-20261202';p=work/name
  subprocess.run(['gh','release','download',tag,'--repo',REPO,'--pattern',name,'--dir',str(work)],check=True,timeout=240)
  req(sha(p.read_bytes())=='479273fe0ed2a4152559ce95bcb8abf1fd913406ae960ace26b99704345609e8','electricity release pin')
  with zipfile.ZipFile(p) as z:
   req(z.testzip() is None,'electricity release CRC');b=z.read('nrg_pc_205.csv.gz');req(sha(gzip.decompress(b))=='2255f583090561d592726d2f11cbbe79ec19be010410f7e7a499928e08e28b68','nonhousehold decoded pin')
  return electricity(b,True)
 gate('eu_oil_bulletin',eu);gate('ember_baseline',ember);gate('household_electricity',lambda:electricity(gitblob(repo,next(p for p in PINS if 'electricity_prices_all' in p))));gate('nonhousehold_electricity',nonhouse);gate('eia_production',eia);gate('oil_sparse',oil)
 q['status']='FROZEN_COVERAGE_PASS' if not q['errors'] else 'FROZEN_COVERAGE_PARTIAL';write(out/'coverage_qa.json',q);return q
if __name__=='__main__':
 import tempfile
 with tempfile.TemporaryDirectory() as t:
  g={};put(g,('IT',),'2019-01',True);put(g,('IT',),'2019-02',False);req(report(g,MONTHS)[0]['numeric_periods']==1,'fixture');req(len(MONDAYS)==365 and MONDAYS[-1]=='2025-12-29','calendar');print('COVERAGE_FIXTURE_PASS')
