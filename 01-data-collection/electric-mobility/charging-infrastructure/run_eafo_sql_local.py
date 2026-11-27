#!/usr/bin/env python3
"""Frozen EAFO load test; uses a disposable SQL Server 2022 Developer container."""
import argparse, collections, csv, datetime as dt, decimal, hashlib, json, os, secrets, subprocess, time
from pathlib import Path
from normalize_eafo import run, SID, require, sha
D=decimal.Decimal
HERE=Path(__file__).resolve().parent
DOC={'source_id':'varchar(64)','document_id':'char(64)','snapshot_sha256':'char(64)','archive_sha256':'char(64)','archive_name':'nvarchar(128)','object_path':'nvarchar(500)','source_url':'nvarchar(2000)','page_key':'nvarchar(128)','page_sha256':'varchar(64)','page_url':'nvarchar(2000)','retrieved_utc':'varchar(40)','family':'nvarchar(128)','file_geography':'nvarchar(128)','header_present':'bit','data_rows':'int','columns':'int'}
FACT={'source_id':'varchar(64)','document_id':'char(64)','source_snapshot_sha256':'char(64)','row_no':'int','column_no':'int','geography':'nvarchar(128)','original_row_label':'nvarchar(256)','period_label':'nvarchar(128)','frequency':'varchar(64)','metric':'varchar(96)','unit':'varchar(64)','regime':'nvarchar(128)','original_header':'nvarchar(256)','series_label':'nvarchar(256)','original_value':'nvarchar(256)','cell_state':'varchar(32)','value':'decimal(20,4)','quality_flag':'varchar(256)'}
PROV={'source_id':'varchar(64)','snapshot_sha256':'char(64)','raw_file_path':'nvarchar(500)','retrieved_at':'datetime2(0)','published_at':'datetime2(0)'}
EXPECTED={'eafo_documents.csv':'0acb31d419ba0d9aade8e4797a465f70cbfc7ac36541289eb8de574abeb5ac52','eafo_observations.csv':'425558dc2d932242e416c92d68d7f81b4f1a0cc0155635dd6e4a4db2c0af630d'}
DDL_SHA256={'001_provenance.sql': 'd8f7917a8c18a14b456273b6415e251076daae023ea291641eed1089be7f64e7', '039_charging_infrastructure.sql': 'ee13c56c9d9b21921186e6d31f07611bef4675a95933894fb9f7239dbc6bff3f', '040_charging_infrastructure_views.sql': 'cc72433bdb4c50bc7d648b9f8a972092231c9156b11259dddd460c6a2368478e'}
EMBER='3b118fc2f7c5c9016057d7a7d8b80378c2fc43cbf4ef13a87a4e1b77bf0dcad2'
def read(path):
 with path.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def cmd(*args,env=None):
 r=subprocess.run(args,capture_output=True,text=True,encoding='utf8',errors='replace',env=env);require(r.returncode==0,str(args[:2])+': '+r.stderr);return r.stdout.strip()
def typed(r,fields):
 result={}
 for k,t in fields.items():
  v=r[k]
  if t in ('int','bit'):v=int(v)
  elif t.startswith('decimal'):v=None if v=='' else D(v)
  elif t.startswith('datetime'):v=None if v is None else dt.datetime.fromisoformat(v)
  elif 'char' in t:
   width=int(t.split('(')[1].split(')')[0]);require(v is not None and (len(v.encode('utf-16le'))//2 if t.startswith('n') else len(v.encode('ascii')))<=width,'width '+k)
  result[k]=v
 return result
def jsonval(x):
 if isinstance(x,D):return str(x)
 if isinstance(x,dt.datetime):return x.isoformat()
 raise TypeError(type(x).__name__)
def load(c,conn,table,fields,keys,rows):
 rows=[typed(r,fields) for r in rows];columns=','.join('['+k+']' for k in fields);key=lambda r:tuple(r[k] for k in keys);expected={key(r):tuple(r.values()) for r in rows};require(len(expected)==len(rows),'duplicate '+table)
 schema=','.join(f'[{k}] {t} \'$.{k}\'' for k,t in fields.items());join=' AND '.join(f't.[{k}]=s.[{k}]' for k in keys);counts=[]
 for passno in (1,2):
  before=c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0]
  for j in range(0,len(rows),500):
   sql=f'INSERT INTO {table} ({columns}) SELECT {",".join("s.["+k+"]" for k in fields)} FROM OPENJSON(CAST(? AS nvarchar(max))) WITH ({schema}) s WHERE NOT EXISTS(SELECT 1 FROM {table} t WHERE {join})'
   c.execute(sql,json.dumps(rows[j:j+500],ensure_ascii=False,default=jsonval))
  got={tuple(r[list(fields).index(k)] for k in keys):tuple(r) for r in c.execute('SELECT '+columns+' FROM '+table)}
  require(got==expected,'exact full field mismatch '+table);added=len(got)-before;require(added==(len(rows) if passno==1 else 0),'idempotency');counts.append(added);conn.commit()
 print('SQL_LOAD_PASS',table,counts,flush=True);return {'first_load':counts[0],'second_load':counts[1],'exact_all_fields_verified_twice':True}
def main():
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=2,type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);p.add_argument('--schema',type=Path,required=True);p.add_argument('--ember',type=Path,required=True);p.add_argument('--preflight-only',action='store_true');a=p.parse_args();run(a.archives,a.out)
 require(all(sha((a.out/n).read_bytes())==h for n,h in EXPECTED.items()),'frozen export mismatch');require(sha(a.ember.read_bytes())==EMBER,'Ember hash mismatch');docs=read(a.out/'eafo_documents.csv');facts=read(a.out/'eafo_observations.csv');core=[r for r in facts if not r['metric'].startswith('companion_')];comp=[r for r in facts if r['metric'].startswith('companion_')];prov={}
 for r in docs:
  t=dt.datetime.fromisoformat(r['retrieved_utc']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat() if r['retrieved_utc'] else None
  prov.setdefault(r['snapshot_sha256'],dict(source_id=SID,snapshot_sha256=r['snapshot_sha256'],raw_file_path=r['archive_name']+'!'+r['object_path'],retrieved_at=t,published_at=None))
 for rows,fields in [(docs,DOC),(facts,FACT),(list(prov.values()),PROV)]:
  for r in rows:typed(r,fields)
 require((len(prov),len(docs),len(core),len(comp))==(436,470,10527,1056),'scope census')
 quarters=collections.defaultdict(dict)
 for r in core:
  if r['metric']=='recharging_points' and r['frequency']=='quarter':quarters[r['geography'],r['period_label']][r['series_label']]=D(r['value']) if r['value'] else None
 expected={(g,p,v['AC'],v['DC'],v['AC']+v['DC'] if v['AC'] is not None and v['DC'] is not None else None) for (g,p),v in quarters.items()};require(len(expected)==952,'quarter census')
 flows=collections.defaultdict(int);months=collections.defaultdict(set)
 for r in read(a.ember):
  if r['Area']=='Italy' and r['Drivetrain']=='Battery electric' and r['Date'][:4] in [str(y) for y in range(2020,2026)]:
   y=int(r['Date'][:4]);require(r['Date'] not in months[y],'duplicate Ember month');months[y].add(r['Date']);flows[y]+=int(r['Registrations'])
 require(len(flows)==6 and all(len(x)==12 for x in months.values()),'Ember monthly completeness');ddl=[a.schema/n for n in ('001_provenance.sql','039_charging_infrastructure.sql','040_charging_infrastructure_views.sql')];require(all(x.is_file() and sha(x.read_bytes().replace(b'\r\n',b'\n'))==DDL_SHA256[x.name] for x in ddl),'canonical DDL mismatch')
 print('EAFO_PREFLIGHT_PASS',len(prov),len(docs),len(core),len(comp),len(expected),flush=True)
 if a.preflight_only:return
 import pyodbc
 require('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18 missing');require(cmd('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');name='wds-eafo-'+secrets.token_hex(5);pwd='Wds!Eafo9'+secrets.token_urlsafe(22);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';admin=conn=None;started=False
 try:
  cmd('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True;port=cmd('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for i in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  require(admin is not None,'SQL startup timeout');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();require(major==16 and 'Developer' in edition,'SQL Server version');admin.cursor().execute('CREATE DATABASE WDS_EAFO_TEST');admin.close();admin=None;conn=connect('WDS_EAFO_TEST',False);c=conn.cursor();c.execute('SET XACT_ABORT ON');c.execute('SET NOCOUNT ON')
  for path in ddl:
   for batch in path.read_text(encoding='utf8').split('\nGO\n'):
    if batch.strip():c.execute(batch)
  c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',SID,'electric-mobility','charging-infrastructure','https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road');conn.commit()
  specs=[('wds.source_snapshots',PROV,['source_id','snapshot_sha256'],list(prov.values())),('wds.charging_source_documents',DOC,['source_id','document_id'],docs),('wds.charging_infrastructure',FACT,['source_id','document_id','row_no','column_no'],core),('wds.eafo_companion_observations',FACT,['source_id','document_id','row_no','column_no'],comp)]
  proof={t:load(c,conn,t,f,k,r) for t,f,k,r in specs}
  got={tuple(r) for r in c.execute('SELECT geography,period_label,ac_points,dc_points,total_points FROM wds.v_eafo_quarterly_public_points')};require(got==expected,'quarterly view mismatch')
  c.execute('CREATE TABLE #ember(year int PRIMARY KEY,bev_registrations bigint NOT NULL)');c.executemany('INSERT INTO #ember VALUES (?,?)',list(flows.items()));pairs={tuple(r) for r in c.execute("SELECT v.observation_year,v.total_points,e.bev_registrations FROM wds.v_eafo_quarterly_public_points v JOIN #ember e ON v.observation_year=e.year WHERE v.geography='italy' AND v.observation_quarter=4")};require(pairs=={(int(p[:4]),n,flows[int(p[:4])]) for g,p,ac,dc,n in expected if g=='italy' and p.endswith('Q4') and int(p[:4]) in flows} and len(pairs)==6,'Ember stock-flow join');conn.commit()
  t=c.execute("SELECT TOP(1) source_id,document_id,row_no,column_no,value FROM wds.charging_infrastructure WHERE metric='recharging_points' AND value IS NOT NULL ORDER BY document_id,row_no,column_no").fetchone();args=tuple(t[:4]);rejected=False
  try:c.execute('UPDATE wds.charging_infrastructure SET value=-1 WHERE source_id=? AND document_id=? AND row_no=? AND column_no=?',*args)
  except pyodbc.Error:rejected=True
  finally:conn.rollback()
  require(rejected and c.execute('SELECT value FROM wds.charging_infrastructure WHERE source_id=? AND document_id=? AND row_no=? AND column_no=?',*args).fetchone()[0]==t[4],'mutation rollback')
  result={'stage':'real SQL evidence; S09 review pending','server_version':version,'server_edition':edition,'tables':proof,'checks':{'quarterly_view_rows':len(got),'ember_annual_pairs':len(pairs),'negative_mutation_rejected_and_rolled_back':True},'exports':EXPECTED,'archives':{x.name:sha(x.read_bytes()) for x in a.archives},'ddl_sha256':{x.name:sha(x.read_bytes()) for x in ddl},'runner_sha256':sha(Path(__file__).read_bytes()),'normalizer_sha256':sha((HERE/'normalize_eafo.py').read_bytes()),'ember_sha256':EMBER,'persistent_database':False};a.evidence.parent.mkdir(parents=True,exist_ok=True);a.evidence.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print('EAFO_SQL_PASS',json.dumps(result),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)
if __name__=='__main__':main()
