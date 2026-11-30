#!/usr/bin/env python3
"""Disposable SQL 2022 joint trend + affordability test; source-scoped exact readback."""
import argparse,collections,csv,datetime as dt,hashlib,json,os,secrets,subprocess,sys,time
from decimal import Decimal as D
from pathlib import Path
from normalize_affordability import SID,TREND_SID,PRICE,SALE,CHART_FIELDS,CELL_FIELDS,req,digest,sha,js

PROV=['source_id','snapshot_sha256','raw_file_path','retrieved_at','published_at']
FIELDS=['source_id','source_snapshot_sha256','locator','format','edition','section','source_page','source_row','source_column','region','category','parameter','mode','powertrain','year','unit','aggregate_group','original_value','value','bbox_json']
PROVT=dict(zip(PROV,['varchar(64)','char(64)','nvarchar(500)','datetime2(0)','datetime2(0)']))
FACTT=dict(zip(FIELDS,['varchar(64)','char(64)','varchar(128)','varchar(8)','int','nvarchar(128)','int','int','int','nvarchar(128)','nvarchar(64)','nvarchar(96)','nvarchar(64)','nvarchar(96)','int','nvarchar(96)','nvarchar(64)','nvarchar(128)','decimal(38,23)','nvarchar(256)']))
CHARTT=dict(zip(CHART_FIELDS,['varchar(64)','char(64)','nvarchar(256)','nvarchar(512)','nvarchar(1000)','nvarchar(256)','nvarchar(1000)','nvarchar(1000)','nvarchar(max)','nvarchar(max)','nvarchar(max)']))
CELLT=dict(zip(CELL_FIELDS,['varchar(64)','char(64)','varchar(8)','int','int','varchar(16)','nvarchar(512)','nvarchar(512)','int','nvarchar(512)','nvarchar(512)','nvarchar(64)','varchar(16)','varchar(20)','nvarchar(512)','decimal(38,23)','nvarchar(max)']))
TREND_PINS={'iea_observations.csv':'7ba1f7959e57db876a4fda8c34d7b7f6fa56f71b7b2d551da1a2605c4c02b3e9','iea_snapshots.csv':'f7c5465d4f96928fc67a47ef1ed6076f368b2b5a7f457e0c94d5c888a080605c'}
EMBER_PIN='3b118fc2f7c5c9016057d7a7d8b80378c2fc43cbf4ef13a87a4e1b77bf0dcad2'
VIEWS=['wds.v_iea_ev_2026_canonical','wds.v_iea_ev_historical','wds.v_iea_ev_projections','wds.v_iea_ev_legacy']
PKS=['source_id','snapshot_sha256'];PKF=['source_id','source_snapshot_sha256','locator'];PKD=['source_id','source_snapshot_sha256'];PKC=PKD+['representation','source_row','source_column','component']
def cmd(*a,env=None):
 r=subprocess.run(a,capture_output=True,text=True,encoding='utf8',errors='replace',env=env);req(r.returncode==0,' '.join(a[:3])+': '+r.stderr);return r.stdout.strip()
def rows(p):
 with p.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def typed(r,fields):
 req(list(r)==list(fields),'field order');out={}
 for k,t in fields.items():
  v=r[k]
  if t=='int':v=int(v) if v!='' else None
  elif t.startswith('decimal'):v=D(v) if v!='' else None
  elif t.startswith('datetime'):v=dt.datetime.fromisoformat(v) if v else None
  elif 'char' in t and not t.endswith('(max)'):
   width=int(t.split('(')[1].split(')')[0]);req((len(v.encode('utf-16le'))//2 if t.startswith('n') else len(v.encode('ascii')))<=width,'width '+k)
  out[k]=v
 return out
def enc(v):
 if isinstance(v,D):return format(v,'f')
 if isinstance(v,dt.datetime):return v.isoformat()
 raise TypeError(type(v).__name__)
def key(r,ks):return tuple(r[k] for k in ks)
def load(c,conn,table,fields,keys,rr,sid):
 columns=','.join('['+k+']' for k in fields);rr=[typed(r,fields) for r in rr];req(all(r['source_id']==sid for r in rr),'scope');expected={key(r,keys):tuple(r.values()) for r in rr};req(len(expected)==len(rr),'duplicate key');ix=[list(fields).index(k) for k in keys];schema=','.join(f'[{k}] {t} \'$.{k}\'' for k,t in fields.items());join=' AND '.join(f't.[{k}]'+(' COLLATE Latin1_General_100_BIN2' if 'char' in fields[k] else '')+f'=s.[{k}]'+(' COLLATE Latin1_General_100_BIN2' if 'char' in fields[k] else '') for k in keys);counts=[]
 for i in (1,2):
  before=c.execute('SELECT COUNT_BIG(*) FROM '+table+' WHERE source_id=?',sid).fetchone()[0]
  q=f'INSERT INTO {table} ({columns}) SELECT '+','.join('s.['+k+']' for k in fields)+f' FROM OPENJSON(CAST(? AS nvarchar(max))) WITH ({schema}) s WHERE NOT EXISTS(SELECT 1 FROM {table} t WHERE {join})'
  for j in range(0,len(rr),300):c.execute(q,json.dumps(rr[j:j+300],ensure_ascii=False,default=enc))
  readback=[tuple(r) for r in c.execute('SELECT '+columns+' FROM '+table+' WHERE source_id=?',sid)];got={tuple(r[k] for k in ix):r for r in readback};req(len(readback)==len(got) and got==expected,'exact field readback '+table+' '+sid);added=len(got)-before;req(added==(len(rr) if i==1 else 0),'idempotency');counts.append(added);conn.commit()
 print('SQL_LOAD_PASS',table,sid,counts,flush=True);return {'first_load':counts[0],'second_load':counts[1],'exact_all_fields_verified_twice':True}
def preflight(a):
 contract=json.loads(a.contract.read_text(encoding='utf8'));req(all(digest(a.data/n)==h for n,h in contract['exports'].items()),'export pins');req(all(digest(a.trend/n)==h for n,h in TREND_PINS.items()),'trend pins')
 ts=rows(a.trend/'iea_snapshots.csv');tf=rows(a.trend/'iea_observations.csv');s=rows(a.data/'affordability_snapshots.csv');f=rows(a.data/'affordability_annual.csv');d=rows(a.data/'affordability_charts.csv');o=rows(a.data/'affordability_chart_cells.csv');req([len(x) for x in (ts,tf,s,f,d,o)]==[6,60285,35,48589,33,1551],'census')
 for rr,fields,pk,sid in [(ts,PROVT,PKS,TREND_SID),(tf,FACTT,PKF,TREND_SID),(s,PROVT,PKS,SID),(f,FACTT,PKF,SID),(d,CHARTT,PKD,SID),(o,CELLT,PKC,SID)]:
  req(len({key(r,pk) for r in rr})==len(rr) and all(r['source_id']==sid for r in rr),'keys');[typed(r,fields) for r in rr]
 req(not ({key(r,PKF[1:]) for r in f}&{key(r,PKF[1:]) for r in tf}),'overlap trend vs affordability physical cells');req({r['source_snapshot_sha256'] for r in f+d}=={r['snapshot_sha256'] for r in s},'snapshot links');req({r['source_snapshot_sha256'] for r in o}=={r['source_snapshot_sha256'] for r in d},'chart links');
 canon={}
 for r in tf:
  if r['format']=='XLSX':canon.setdefault(key(r,['region','category','parameter','mode','powertrain','year','unit']),r)
 v=list(canon.values());tv=[v,[r for r in v if r['category']=='Historical' and not(r['unit']=='percent' and D(r['value'])>100)],[r for r in v if r['category'].startswith('Projection-')],[r for r in tf if r['format']=='PDF' and r['value']]];req([len(x) for x in tv]==[26778,25512,1261,3615],'trend views')
 annual=[r for r in f if r['format']=='XLSX' or r['parameter']==SALE];means=[r for r in annual if r['parameter']==PRICE[-1] and r['region']];nums=[r for r in o if r['state']=='numeric'];req([len(annual),len(means),len(nums)]==[26007,3072,1346],'new views');req(sum(not r['region'] for r in annual)==1238,'blank geography');req(collections.Counter(r['state'] for r in o)=={'numeric':1346,'explicit_null':159,'blank':28,'ragged_absent':18},'chart states');print('AFFORDABILITY_PREFLIGHT_PASS',[len(x) for x in (ts,tf,s,f,d,o)],flush=True);return contract,ts,tf,s,f,d,o,tv,annual,means,nums

def ember_reference(path,annual):
 req(digest(path)==EMBER_PIN,'Ember source pin');groups=collections.defaultdict(dict)
 with path.open(encoding='utf-8-sig',newline='') as f:source_rows=list(csv.DictReader(f))
 for r in source_rows:
  if r['Area'] in ('Italy','France','Germany') and r['Drivetrain']=='Battery electric' and r['Data frequency']=='Monthly' and r['Registrations']!='':
   date=dt.date.fromisoformat(r['Date'][:10]);k=(r['Area'],date.year);req(date.month not in groups[k],'duplicate Ember month');groups[k][date.month]=int(D(r['Registrations']))
 samples={(r['region'],int(r['year'])):D(r['value']) for r in annual if r['parameter']==SALE and r['mode']=='All cars' and r['powertrain']=='BEV' and r['region'] in ('Italy','France','Germany') and int(r['year'])>=2019}
 pairs=[(g,y,samples[(g,y)],sum(groups[(g,y)].values())) for g,y in sorted(samples) if set(groups[(g,y)])==set(range(1,13))];req(pairs,'no complete Ember comparator years');return pairs

def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--trend',type=Path,required=True);p.add_argument('--contract',type=Path,required=True);p.add_argument('--repo',type=Path);p.add_argument('--ddl',type=Path);p.add_argument('--evidence',type=Path);p.add_argument('--preflight-only',action='store_true');a=p.parse_args();contract,ts,tf,s,f,d,o,tv,annual,means,nums=preflight(a)
 if a.preflight_only:return
 req(a.repo and a.ddl and a.evidence,'SQL arguments');schema=a.repo/'01-data-collection/database/schema';ddls=[schema/'001_provenance.sql',schema/'043_iea_ev_observations.sql',a.ddl];norm=lambda x:sha(x.read_bytes().replace(b'\r\n',b'\n'));req({x.name:norm(x) for x in ddls}==contract['ddl_sha256'],'DDL pins');ep=a.repo/'01-data-collection/electric-mobility/ev-registrations/raw/monthly_ev_sales.csv';pairs=ember_reference(ep,annual)
 import pyodbc
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC18 required');req(cmd('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');name='wds-aff-'+secrets.token_hex(5);pwd='Wds!Aff9'+secrets.token_urlsafe(22);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';admin=conn=None;started=False
 try:
  cmd('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True;port=cmd('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for _ in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  req(admin is not None,'SQL startup');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(128),SERVERPROPERTY('Edition'))").fetchone();req(major==16 and 'Developer' in edition,'SQL version');admin.cursor().execute('CREATE DATABASE WDS_AFF_TEST');admin.close();admin=None;conn=connect('WDS_AFF_TEST',False);c=conn.cursor();c.execute('SET XACT_ABORT ON; SET NOCOUNT ON;')
  def ddl(p):
   for batch in p.read_text(encoding='utf8').split('\nGO\n'):
    if batch.strip():c.execute(batch)
  for p in ddls[:2]:ddl(p)
  for sid,slug,url in [(TREND_SID,'global-ev-trends','https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer'),(SID,'vehicle-affordability','https://www.iea.org/reports/global-ev-outlook-2026')]:c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',sid,'electric-mobility',slug,url)
  conn.commit();proof={}
  for label,table,types,pk,rr,sid in [('trend_snapshots','wds.source_snapshots',PROVT,PKS,ts,TREND_SID),('trend_facts','wds.iea_ev_observations',FACTT,PKF,tf,TREND_SID)]:proof[label]=load(c,conn,table,types,pk,rr,sid)
  baseline={}
  for name_,rr in zip(VIEWS,tv):
   actual={tuple(r) for r in c.execute('SELECT source_snapshot_sha256,locator,value FROM '+name_)};expected={(r['source_snapshot_sha256'],r['locator'],D(r['value'])) for r in rr};req(actual==expected,'baseline trend view '+name_);baseline[name_]={tuple(r) for r in c.execute('SELECT * FROM '+name_)}
  conn.commit();ddl(ddls[2]);conn.commit()
  for label,table,types,pk,rr in [('affordability_snapshots','wds.source_snapshots',PROVT,PKS,s),('affordability_annual','wds.iea_ev_observations',FACTT,PKF,f),('chart_documents','wds.iea_chart_documents',CHARTT,PKD,d),('chart_positions','wds.iea_chart_observations',CELLT,PKC,o)]:proof[label]=load(c,conn,table,types,pk,rr,SID)
  for name_,before in baseline.items():req({tuple(r) for r in c.execute('SELECT * FROM '+name_)}==before,'trend regression '+name_)
  req(c.execute('SELECT COUNT_BIG(*) FROM wds.iea_ev_observations').fetchone()[0]==108874,'combined fact count');views={k:len(v) for k,v in baseline.items()}
  for name_,rr in [('wds.v_iea_affordability_annual',annual),('wds.v_iea_affordability_price_means',means)]:
   exp={(r['source_snapshot_sha256'],r['locator'],D(r['value']),'source unit unspecified' if r['parameter']==SALE else 'USD (2025)','unknown_geography' if not r['region'] else '') for r in rr};got={tuple(r) for r in c.execute('SELECT source_snapshot_sha256,locator,value,interpreted_unit,quality_flag FROM '+name_)};req(got==exp,'affordability view '+name_);views[name_]=len(got)
  exp={key(typed(r,CELLT),PKC)+(D(r['value']),) for r in nums};cols=','.join('['+k+']' for k in PKC);got={tuple(r) for r in c.execute('SELECT '+cols+',value FROM wds.v_iea_chart_numeric_positions')};req(got==exp,'numeric chart view');views['wds.v_iea_chart_numeric_positions']=len(got)
  states=dict(c.execute('SELECT state,COUNT_BIG(*) FROM wds.iea_chart_observations GROUP BY state').fetchall());req(states==dict(collections.Counter(r['state'] for r in o)),'SQL chart states');neg=c.execute('SELECT COUNT_BIG(*) FROM wds.iea_chart_observations WHERE value<0').fetchone()[0];req(neg==88,'signed values');req(c.execute("SELECT COUNT_BIG(*) FROM wds.v_iea_affordability_annual WHERE quality_flag='unknown_geography'").fetchone()[0]==1238,'geo flags')
  # Same-country/year comparator, not a claim that price-sample sales equal registrations.
  c.execute('CREATE TABLE #ember_compare(region nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,[year] int NOT NULL,registrations bigint NOT NULL,PRIMARY KEY(region,[year]))');c.executemany('INSERT INTO #ember_compare VALUES (?,?,?)',[(g,y,n) for g,y,_,n in pairs]);g=[tuple(r) for r in c.execute("SELECT a.region,a.[year],a.value,e.registrations FROM wds.v_iea_affordability_annual a JOIN #ember_compare e ON a.region=e.region AND a.[year]=e.[year] WHERE a.parameter='sales-historical-price-data' AND a.mode='All cars' AND a.powertrain='BEV' ORDER BY a.region,a.[year]")];req(g==pairs,'Ember comparator readback');conn.commit()
  target=c.execute("SELECT TOP(1) source_snapshot_sha256,locator,value FROM wds.iea_ev_observations WHERE source_id=? ORDER BY source_snapshot_sha256,locator",SID).fetchone();rejected=False
  try:c.execute('UPDATE wds.iea_ev_observations SET value=-1 WHERE source_id=? AND source_snapshot_sha256=? AND locator=?',SID,target[0],target[1])
  except pyodbc.Error as e:rejected='CK_iea_ev_value' in str(e)
  finally:conn.rollback()
  req(rejected and c.execute('SELECT value FROM wds.iea_ev_observations WHERE source_id=? AND source_snapshot_sha256=? AND locator=?',SID,target[0],target[1]).fetchone()[0]==target[2],'annual negative rollback')
  chart=c.execute("SELECT TOP(1) source_snapshot_sha256,representation,source_row,source_column,component,value FROM wds.iea_chart_observations WHERE state='numeric' ORDER BY source_snapshot_sha256,representation,source_row,source_column,component").fetchone();rejected=False;where='source_id=? AND source_snapshot_sha256=? AND representation=? AND source_row=? AND source_column=? AND component=?';args=[SID,*chart[:5]]
  try:c.execute('UPDATE wds.iea_chart_observations SET value=NULL WHERE '+where,*args)
  except pyodbc.Error as e:rejected='CK_iea_chart_state' in str(e)
  finally:conn.rollback()
  req(rejected and c.execute('SELECT value FROM wds.iea_chart_observations WHERE '+where,*args).fetchone()[0]==chart[5],'chart state rollback')
  result=dict(stage='real SQL evidence; independent S09 review pending',server_version=version,server_edition=edition,docker_image_id=cmd('docker','image','inspect',image,'--format','{{.Id}}'),tables=proof,views=views,checks=dict(trend_views_full_regression=True,combined_annual_fact_count=108874,chart_states=states,negative_chart_positions=neg,unknown_geography=1238,annual_negative_mutation_rollback=True,chart_state_mutation_rollback=True,ember_pairs=len(pairs)),comparison=[dict(region=g,year=y,iea_price_sample_sales=str(v),ember_registrations=n,scope='retrospective comparator; not equivalent') for g,y,v,n in pairs],exports=contract['exports'],contract_sha256=digest(a.contract),ddl_sha256=contract['ddl_sha256'],runner_sha256=digest(Path(__file__)),ember_sha256=EMBER_PIN,persistent_database=False);js(a.evidence,result);print('AFFORDABILITY_SQL_PASS',json.dumps(result),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)
if __name__=='__main__':main()
