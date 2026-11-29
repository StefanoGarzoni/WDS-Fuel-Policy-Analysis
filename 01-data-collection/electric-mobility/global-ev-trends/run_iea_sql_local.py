#!/usr/bin/env python3
"""Exact field/row verification in disposable real SQL Server; never modify persistent DB."""
import argparse,collections,csv,datetime as dt,hashlib,json,os,secrets,subprocess,time
from pathlib import Path
from decimal import Decimal as D
from normalize_iea import SID,FIELDS,PROV,digest,req,js
PROVT=dict(zip(PROV,['varchar(64)','char(64)','nvarchar(500)','datetime2(0)','datetime2(0)']))
FACTT=dict(zip(FIELDS,['varchar(64)','char(64)','varchar(128)','varchar(8)','int','nvarchar(128)','int','int','int','nvarchar(128)','nvarchar(64)','nvarchar(96)','nvarchar(64)','nvarchar(96)','int','nvarchar(96)','nvarchar(64)','nvarchar(128)','decimal(38,23)','nvarchar(256)']))
DDL001='d8f7917a8c18a14b456273b6415e251076daae023ea291641eed1089be7f64e7'
REF_PATH='01-data-collection/electric-mobility/eurostat-charging/processed/sql_integration_evidence.json'
REF_BLOB='f1cd420fde86d20a3a3f02db0a07cc887d68cf0e'
def cmd(*a,env=None):
 r=subprocess.run(a,capture_output=True,text=True,encoding='utf8',errors='replace',env=env);req(r.returncode==0,' '.join(a[:3])+': '+r.stderr);return r.stdout.strip()
def rows(p):
 with p.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def typed(r,fields):
 out={}
 for k,t in fields.items():
  v=r[k]
  if t=='int':v=int(v) if v!='' else None
  elif t.startswith('decimal'):v=D(v) if v!='' else None
  elif t.startswith('datetime'):v=dt.datetime.fromisoformat(v) if v else None
  elif 'char' in t:
   width=int(t.split('(')[1].split(')')[0]);req((len(v.encode('utf-16le'))//2 if t.startswith('n') else len(v.encode('ascii')))<=width,'width '+k)
  out[k]=v
 return out
def enc(v):
 if isinstance(v,D):return format(v,'f')
 if isinstance(v,dt.datetime):return v.isoformat()
 raise TypeError(type(v).__name__)
def load(c,conn,table,fields,keys,rr):
 columns=','.join('['+k+']' for k in fields);rr=[typed(r,fields) for r in rr];ix=[list(fields).index(k) for k in keys];expected={tuple(r[k] for k in keys):tuple(r.values()) for r in rr};req(len(expected)==len(rr),'duplicate physical key');schema=','.join(f'[{k}] {t} \'$.{k}\'' for k,t in fields.items());join=' AND '.join(f't.[{k}]=s.[{k}]' for k in keys);counts=[]
 for i in (1,2):
  before=c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0]
  for j in range(0,len(rr),300):
   q=f'INSERT INTO {table} ({columns}) SELECT {",".join("s.["+k+"]" for k in fields)} FROM OPENJSON(CAST(? AS nvarchar(max))) WITH ({schema}) s WHERE NOT EXISTS(SELECT 1 FROM {table} t WHERE {join})'
   c.execute(q,json.dumps(rr[j:j+300],ensure_ascii=False,default=enc))
  got={tuple(r[k] for k in ix):tuple(r) for r in c.execute('SELECT '+columns+' FROM '+table)};req(got==expected,'exact field readback '+table);added=len(got)-before;req(added==(len(rr) if i==1 else 0),'idempotency');counts.append(added);conn.commit()
 print('SQL_LOAD_PASS',table,counts,flush=True);return {'first_load':counts[0],'second_load':counts[1],'exact_all_fields_verified_twice':True}
def preflight(a):
 p=a.data;expected=json.loads(a.contract.read_text(encoding='utf8'));req(all(digest(p/n)==h for n,h in expected['exports'].items()),'frozen export hash mismatch');s=rows(p/'iea_snapshots.csv');f=rows(p/'iea_observations.csv');req(len(s)==6 and len(f)==60285,'census');req(len({(r['source_snapshot_sha256'],r['locator']) for r in f})==len(f),'physical keys');req({r['source_snapshot_sha256'] for r in f}=={r['snapshot_sha256'] for r in s},'snapshot links');req(all(r['source_id']==SID for r in s+f),'source ID')
 for r in s:typed(r,PROVT)
 for r in f:typed(r,FACTT)
 canonical={}
 for r in f:
  if r['format']=='XLSX':
   k=tuple(r[x] for x in ('region','category','parameter','mode','powertrain','year','unit'));canonical.setdefault(k,r)
 req(len(canonical)==26778,'canonical count');legacy=[r for r in f if r['format']=='PDF' and r['value']];req(len(legacy)==3615,'legacy count');bad=[r for r in canonical.values() if r['unit']=='percent' and D(r['value'])>100];req(len(bad)==5,'share flags')
 views={'wds.v_iea_ev_2026_canonical':list(canonical.values()),'wds.v_iea_ev_historical':[r for r in canonical.values() if r['category']=='Historical' and r not in bad],'wds.v_iea_ev_projections':[r for r in canonical.values() if r['category'].startswith('Projection-') and r not in bad],'wds.v_iea_ev_legacy':legacy};req([len(x) for x in views.values()]==[26778,25512,1261,3615],'view counts');print('IEA_PREFLIGHT_PASS',len(s),len(f),[len(x) for x in views.values()],flush=True);return s,f,views,expected

def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--contract',type=Path,required=True);p.add_argument('--repo',type=Path);p.add_argument('--ddl',type=Path);p.add_argument('--evidence',type=Path);p.add_argument('--preflight-only',action='store_true');a=p.parse_args();s,f,views,contract=preflight(a)
 if a.preflight_only:return
 req(a.repo and a.ddl and a.evidence,'SQL arguments');ddl001=a.repo/'01-data-collection/database/schema/001_provenance.sql';norm=lambda p:hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest();req(norm(ddl001)==DDL001 and norm(a.ddl)==contract['ddl_043_sha256'],'DDL pin');ref=a.repo/REF_PATH;req(cmd('git','-C',str(a.repo),'hash-object',str(ref))==REF_BLOB or cmd('git','-C',str(a.repo),'rev-parse','HEAD:'+REF_PATH)==REF_BLOB,'reference blob');refjson=json.loads(ref.read_text(encoding='utf8'));req(len(refjson['annual_comparison'])==2 and refjson['checks']['annual_cross_source_pairs']==2,'reference evidence');
 # Also verify LF-normalized file blob to prevent worktree drift.
 rb=ref.read_bytes().replace(b'\r\n',b'\n');req(hashlib.sha1(b'blob '+str(len(rb)).encode()+b'\0'+rb).hexdigest()==REF_BLOB,'reference bytes')
 import pyodbc
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC18 required');req(cmd('docker','info','--format','{{.OSType}}')=='linux','Docker Linux required');name='wds-iea-'+secrets.token_hex(5);pwd='Wds!Iea9'+secrets.token_urlsafe(22);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';admin=conn=None;started=False
 try:
  cmd('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True;port=cmd('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for _ in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  req(admin is not None,'SQL startup');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();req(major==16 and 'Developer' in edition,'SQL version');admin.cursor().execute('CREATE DATABASE WDS_IEA_TEST');admin.close();admin=None;conn=connect('WDS_IEA_TEST',False);c=conn.cursor();c.execute('SET XACT_ABORT ON');c.execute('SET NOCOUNT ON')
  for path in (ddl001,a.ddl):
   for batch in path.read_text(encoding='utf8').split('\nGO\n'):
    if batch.strip():c.execute(batch)
  c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',SID,'electric-mobility','global-ev-trends','https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer');conn.commit()
  proof={'wds.source_snapshots':load(c,conn,'wds.source_snapshots',PROVT,['source_id','snapshot_sha256'],s),'wds.iea_ev_observations':load(c,conn,'wds.iea_ev_observations',FACTT,['source_id','source_snapshot_sha256','locator'],f)}
  view_proof={}
  for table,rr in views.items():
   e={(r['source_snapshot_sha256'],r['locator'],D(r['value'])) for r in rr};g={tuple(r) for r in c.execute('SELECT source_snapshot_sha256,locator,value FROM '+table)};req(g==e,'view exact '+table);view_proof[table]=len(g)
  req(c.execute("SELECT COUNT_BIG(*) FROM wds.v_iea_ev_2026_canonical WHERE quality_flag='share_out_of_range'").fetchone()[0]==5,'share flags');req(c.execute('SELECT COUNT_BIG(*) FROM wds.v_iea_ev_legacy WHERE [year]<2010').fetchone()[0]==335,'legacy pre2010');
  c.execute('CREATE TABLE #reference([year] int PRIMARY KEY,ember_bev bigint,eafo bigint,motus bigint,eurostat bigint)');c.executemany('INSERT INTO #reference VALUES (?,?,?,?,?)',[(r['year'],r['ember_bev_registrations'],r['eafo_afir_points'],r['motus_installed'],int(D(r['eurostat_points']))) for r in refjson['annual_comparison']]);pairs=[dict(zip(['year','iea_bev_sales','ember_bev_registrations','eafo_afir_points','motus_installed','eurostat_points'],[r[0],str(r[1]),*r[2:]])) for r in c.execute("SELECT v.[year],v.value,r.ember_bev,r.eafo,r.motus,r.eurostat FROM wds.v_iea_ev_historical v JOIN #reference r ON v.[year]=r.[year] WHERE v.region='Italy' AND v.parameter='EV sales' AND v.mode='Cars' AND v.powertrain='BEV' AND v.unit='Vehicles' ORDER BY v.[year]")];req(len(pairs)==2 and [D(r['iea_bev_sales']) for r in pairs]==[D(66000),D(95000)],'annual comparisons');conn.commit()
  target=c.execute("SELECT TOP(1) source_snapshot_sha256,locator,value FROM wds.iea_ev_observations WHERE value IS NOT NULL ORDER BY source_snapshot_sha256,locator").fetchone();rejected=False
  try:c.execute('UPDATE wds.iea_ev_observations SET value=-1 WHERE source_id=? AND source_snapshot_sha256=? AND locator=?',SID,target[0],target[1])
  except pyodbc.Error as e:rejected='CK_iea_ev_value' in str(e)
  finally:conn.rollback()
  req(rejected and c.execute('SELECT value FROM wds.iea_ev_observations WHERE source_id=? AND source_snapshot_sha256=? AND locator=?',SID,target[0],target[1]).fetchone()[0]==target[2],'negative rollback');result={'stage':'real SQL evidence; S09 review pending','server_version':version,'server_edition':edition,'docker_image_id':cmd('docker','image','inspect',image,'--format','{{.Id}}'),'tables':proof,'views':view_proof,'checks':{'share_out_of_range_flags':5,'legacy_numeric_pre2010':335,'cross_source_pairs':2,'negative_mutation_rejected_and_rolled_back':True},'annual_comparison':pairs,'contract_sha256':digest(a.contract),'exports':contract['exports'],'ddl_normalized_sha256':{'001_provenance.sql':norm(ddl001),'043_iea_ev_observations.sql':norm(a.ddl)},'runner_sha256':digest(Path(__file__)),'reference_git_blob':REF_BLOB,'persistent_database':False};js(a.evidence,result);print('IEA_SQL_PASS',json.dumps(result),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)
if __name__=='__main__':main()
