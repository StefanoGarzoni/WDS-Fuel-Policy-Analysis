#!/usr/bin/env python3
"""Joint disposable SQL test; baseline, certified R3 and selected R4 additions."""
import argparse,collections,csv,datetime as dt,hashlib,json,os,secrets,subprocess,sys,time
from decimal import Decimal
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from run_unrae_sql_local import (load_expected,typed,command,FIELDS,META_FIELDS,SID,URL,INTS,DATES,EMBER,MASE,DDL)
from normalize_unrae_r3 import digest,req,jsonwrite
from run_unrae_r3_sql import preflight as r3_preflight
R3_DIR=HERE/"recovery_20261130/r3"
EXPECTED={'unrae_r4_cells.csv': '3e4fb0040dcd1723fca0dbfd5a96b8152b76aa15070125b479fe66401c1bbc9d', 'unrae_r4_qa.json': '3e8eec9ca0f02b16a4b7f384518383aab40067e635e60fe277fe81b876b6ff2f', 'unrae_r4_snapshots.csv': '2fb6ba46d1051435a904d6259c0cb7be534b732c08b458705bc1a032e5ae9b2f'}
WIDTHS={'source_id':64,'source_snapshot_sha256':64,'snapshot_sha256':64,'cell_id':64,'archive_sha256':64,'archive_name':128,'member_path':160,'url':1000,'retrieved_at':40,'publication_date_status':40,'family':16,'table_key':64,'geo':2,'market_scope':40,'source_heading':255,'label':100,'role':32,'parent_label':100,'metric':64,'original_token':64,'cell_state':16,'bbox':128,'quality_flag':128}
WIDE={'archive_name','member_path','url','source_heading','label','parent_label','original_token'}
def read(p,fields):
 with p.open(encoding='utf8',newline='') as f:
  r=csv.DictReader(f);req(tuple(r.fieldnames)==fields,'header');return [dict(zip(fields,typed(x,fields))) for x in r]
def preflight(out):
 for n,h in EXPECTED.items():req(digest(out/n)==h,'extension pin '+n)
 baseline,meta,view,ember,r3facts,r3meta=r3_preflight(R3_DIR)
 facts=read(out/'unrae_r4_cells.csv',FIELDS);extra=read(out/'unrae_r4_snapshots.csv',META_FIELDS)
 req(len(facts)==1635 and len(extra)==5,'extension count')
 allfacts=baseline+r3facts+facts;allmeta=meta+r3meta+extra
 req(len({x['cell_id'] for x in allfacts})==len(allfacts)==53320,'cell key collision')
 req(len({(x['source_snapshot_sha256'],x['page'],x['table_key'],x['row_no'],x['column_no']) for x in allfacts})==53320,'physical key collision')
 req(len({x['snapshot_sha256'] for x in allmeta})==211 and {x['source_snapshot_sha256'] for x in allfacts}=={x['snapshot_sha256'] for x in allmeta},'snapshot coverage')
 req(collections.Counter(x['cell_state'] for x in facts)=={'numeric':1634,'blank':1},'states')
 for r in facts+extra:
  for k,v in r.items():
   if k in WIDTHS and v is not None:req(len(v)<=WIDTHS[k],'width '+k)
  if 'family' in r:
   req(r['geo']=='IT' and r['period_start']<=r['period_end'] and ((r['family']=='annual' and r['report_month'] is None) or (r['family']=='indexed' and r['report_month']==dt.date(2026,10,1) and r['report_year']==2026)),'schema compatibility')
   req(r['value'] is None or r['value']==r['value'].quantize(Decimal('.0001')),'decimal precision')
 for p in DDL:
  if p.name=='001_provenance.sql':continue
  canonical=DDL[0].parent/({'unrae_registration_observations.sql':'035_unrae_registration_observations.sql','unrae_registration_views.sql':'036_unrae_registration_views.sql'}[p.name]);req(p.read_bytes().replace(b'\r\n',b'\n')==canonical.read_bytes().replace(b'\r\n',b'\n'),'canonical DDL mismatch')
 print('UNRAE_R4_PREFLIGHT_PASS',json.dumps({'base':len(baseline),'r3':len(r3facts),'extension':len(facts),'combined':len(allfacts),'view':len(view),'ember':len(ember)}),flush=True)
 return baseline,meta,view,ember,r3facts,r3meta,facts,extra

def sql(data):
 import pyodbc
 baseline,meta,view,ember,r3facts,r3meta,facts,extra=data
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC18 required');req(command('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required')
 masebytes=MASE.read_bytes().replace(b'\r\n',b'\n');req(hashlib.sha256(masebytes).hexdigest()=='2ee56b6032567a65d3535fef7a7ad0bfc2409c11d9d74d9939b364b2728714dd','MASE pin')
 mase=[(r['country_code'],dt.date.fromisoformat(r['date']),r['fuel_type'],Decimal(r['retail_price_eur_l'])) for r in csv.DictReader(masebytes.decode().splitlines())];req(len(mase)==740,'MASE rows')
 expectedjoin={(x[2],x[5],x[7],x[8],m[2],m[3]) for x in view if x[5].year==2026 for m in mase if (x[4],x[5])==m[:2]};req(len(expectedjoin)==80,'MASE pairs')
 name='wds-unrae-r4-'+secrets.token_hex(5);pwd='Wds!R3'+secrets.token_urlsafe(22);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';admin=conn=None;started=False
 try:
  command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True
  port=command('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for i in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  req(admin is not None,'SQL startup');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();req(major==16 and 'Developer' in edition,'SQL version')
  admin.cursor().execute('CREATE DATABASE WDS_UNRAE_R4');admin.close();admin=None;conn=connect('WDS_UNRAE_R4',False);c=conn.cursor();c.execute('SET XACT_ABORT ON')
  for p in DDL:c.execute(p.read_text(encoding='utf8'))
  c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',SID,'electric-mobility','italy-registrations',URL);conn.commit()
  provfields=('source_id','snapshot_sha256','raw_file_path','retrieved_at','published_at')
  def prov(rows):
   return [dict(zip(provfields,(SID,r['snapshot_sha256'],r['archive_name']+'!'+r['member_path'],dt.datetime.fromisoformat(r['retrieved_at']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0) if r['retrieved_at'] else None,dt.datetime.combine(r['published_date'],dt.time()) if r['published_date'] else None))) for r in rows]
  def sizes(fields):
   return [(pyodbc.SQL_INTEGER,0,0) if k in INTS else (pyodbc.SQL_TYPE_DATE,0,0) if k in DATES else (pyodbc.SQL_TYPE_TIMESTAMP,0,0) if k in ('retrieved_at','published_at') and fields==provfields else (pyodbc.SQL_DECIMAL,19,4) if k=='value' else (pyodbc.SQL_WVARCHAR if k in WIDE or k=='raw_file_path' else pyodbc.SQL_VARCHAR,WIDTHS.get(k,1000),0) for k in fields]
  def tuples(fields,rows):return {tuple(r[k] for k in fields) for r in rows}
  def audit(table,fields,rows):
   expected=tuples(fields,rows);actual={tuple(r) for r in c.execute('SELECT '+','.join('['+k+']' for k in fields)+' FROM '+table+' WHERE source_id=?',SID)};req(len(expected)==len(rows) and actual==expected,'exact field mismatch '+table+' '+str((len(actual),len(expected))));return len(actual)
  def load(table,fields,prior,new):
   key='cell_id' if table.endswith('observations') else 'snapshot_sha256';existing={r[0] for r in c.execute('SELECT '+key+' FROM '+table+' WHERE source_id=?',SID)};pending=[r for r in new if r[key] not in existing]
   if pending:
    c.fast_executemany=fields!=provfields
    if fields!=provfields:c.setinputsizes(sizes(fields))
    stmt='INSERT INTO '+table+'('+','.join('['+k+']' for k in fields)+') VALUES ('+','.join('?' for k in fields)+')'
    for i in range(0,len(pending),1000):c.executemany(stmt,[tuple(r[k] for k in fields) for r in pending[i:i+1000]])
    c.fast_executemany=False;c.setinputsizes([])
   audit(table,fields,prior+new);conn.commit();return len(pending)
  tables=[('wds.source_snapshots',provfields,prov(meta),prov(r3meta),prov(extra)),('wds.unrae_report_snapshots',META_FIELDS,meta,r3meta,extra),('wds.unrae_registration_observations',FIELDS,baseline,r3facts,facts)];proof={'baseline':{},'r3':{},'extension':{}}
  for t,fields,b,r,e in tables:
   a=load(t,fields,[],b);b2=load(t,fields,[],b);req((a,b2)==(len(b),0),'base idempotence');proof['baseline'][t]={'first_load':a,'second_load':b2,'exact_readback_twice':True};print('BASE_SQL_PASS',t,a,b2,flush=True)
  vf='source_id,source_snapshot_sha256,cell_id,page,geo,period_start,report_month,drivetrain,registrations,published_date,quality_flag';defview=lambda:{tuple(r) for r in c.execute('SELECT '+vf+' FROM wds.v_unrae_monthly_ev_counts')}
  before=defview();req(before==set(view) and len(before)==464,'base view')
  for t,fields,b,r,e in tables:
   a=load(t,fields,b,r);b2=load(t,fields,b,r);req((a,b2)==(len(r),0),'R3 idempotence');proof['r3'][t]={'first_load':a,'second_load':b2,'combined':len(b+r),'exact_readback_twice':True};print('R3_SQL_PASS',t,a,b2,flush=True)
  req(defview()==before,'R3 view regression')
  for t,fields,b,r,e in tables:
   a=load(t,fields,b+r,e);b2=load(t,fields,b+r,e);req((a,b2)==(len(e),0),'R4 idempotence');proof['extension'][t]={'first_load':a,'second_load':b2,'combined':len(b+r+e),'exact_readback_twice':True};print('R4_SQL_PASS',t,a,b2,flush=True)
  req(defview()==before,'full view regression');req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN wds.unrae_report_snapshots r ON o.source_id=r.source_id AND o.source_snapshot_sha256=r.snapshot_sha256 JOIN wds.source_snapshots s ON r.source_id=s.source_id AND r.snapshot_sha256=s.snapshot_sha256 WHERE o.source_id=?',SID).fetchone()[0]==53320,'lineage')
  c.execute('CREATE TABLE #ember (period_start DATE NOT NULL,drivetrain NVARCHAR(80) COLLATE Latin1_General_100_BIN2 NOT NULL,registrations BIGINT NOT NULL)');c.executemany('INSERT INTO #ember VALUES (?,?,?)',ember)
  ev={tuple(r) for r in c.execute('SELECT v.period_start,v.drivetrain,v.registrations,e.registrations FROM wds.v_unrae_monthly_ev_counts v JOIN #ember e ON e.period_start=v.period_start AND e.drivetrain=v.drivetrain WHERE YEAR(v.period_start)=2026')};req(ev=={(d,k,n,n) for d,k,n in ember},'Ember pairs')
  c.execute('CREATE TABLE #mase (geo CHAR(2) COLLATE Latin1_General_100_BIN2,period_start DATE,fuel_type VARCHAR(16),price DECIMAL(19,5))');c.executemany('INSERT INTO #mase VALUES (?,?,?,?)',mase)
  pairs={tuple(r) for r in c.execute('SELECT v.cell_id,v.period_start,v.drivetrain,v.registrations,m.fuel_type,m.price FROM wds.v_unrae_monthly_ev_counts v JOIN #mase m ON m.geo=v.geo AND m.period_start=v.period_start WHERE YEAR(v.period_start)=2026')};req(pairs==expectedjoin,'MASE pairs');conn.commit()
  # Negative count rejected by existing constraint; rollback and exact audit.
  chosen=next(x['cell_id'] for x in facts if x['metric']=='regional_count');rejected=False
  try:c.execute('UPDATE wds.unrae_registration_observations SET value=-1 WHERE source_id=? AND cell_id=?',SID,chosen)
  except pyodbc.Error as exc:req('547' in str(exc),'unexpected mutation error');rejected=True
  finally:conn.rollback()
  req(rejected,'negative mutation accepted');audit('wds.unrae_registration_observations',FIELDS,baseline+r3facts+facts);conn.commit()
  proof.update(server_version=version,server_edition=edition,view_full_regression=True,view_rows=464,ember_pairs=len(ev),mase_pairs=len(pairs),lineage_rows=53320,negative_count_rollback=True,no_schema_change=True,persistent_database=False,baseline_normalization_mode='previously certified export hashes verified; full baseline PDF normalization not rerun',exports=EXPECTED,ddl_sha256={p.name:hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in DDL},runner_sha256=digest(Path(__file__)))
  return proof
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:command('docker','rm','-f',name,check=False)
def main():
 a=argparse.ArgumentParser();a.add_argument('--data',type=Path,required=True);a.add_argument('--preflight-only',action='store_true');q=a.parse_args();d=preflight(q.data)
 if not q.preflight_only:
  p=sql(d);jsonwrite(q.data/'sql_integration_evidence.json',p);print('UNRAE_R4_SQL_PASS',json.dumps(p),flush=True)
if __name__=='__main__':main()
