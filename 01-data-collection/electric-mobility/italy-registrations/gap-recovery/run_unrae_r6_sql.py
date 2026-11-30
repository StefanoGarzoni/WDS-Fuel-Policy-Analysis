#!/usr/bin/env python3
"""Joint disposable SQL Server test for certified baseline/R3–R5 and the frozen R6 candidate."""
import argparse, collections, csv, datetime as dt, hashlib, json, os, secrets, sys, time
from decimal import Decimal as D
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from run_unrae_sql_local import command, FIELDS, META_FIELDS, SID, URL, INTS, DATES, MASE, DDL
from run_unrae_r4_sql import WIDTHS, WIDE, read
from run_unrae_r5_sql import preflight as r5_preflight
from normalize_unrae_r3 import digest, req, jsonwrite
R5=HERE/'recovery_20261130/r5'
EXPECTED={'unrae_r6_cells.csv':'77ec525e7a9184333ea89f62f23b64307bc33cae70ae18bab1fe1ac46ad657c4','unrae_r6_qa.json':'29392a65f8b67f059e3164e551bfd4bcb2dfc78c07af0c5c8e573797eb2e2874','unrae_r6_snapshots.csv':'382a4ba4588adcbe159d04f591dc0c012e70dd76c5df5a10ecb8063a39b52c8d'}
COUNTS={'fuel_consumption_thousand_tonnes':92,'fuel_consumption_change_pct':22,'car_distance_km_per_vehicle_year':39,'car_distance_change_pct':9,'co2_car_protocol_unspecified_g_km':5,'car_fuel_litres_per_vehicle_year':6,'car_fuel_litres_per_vehicle_year_change_pct':3}
TOTAL=58694
EXPECTED_DDL={'001_provenance.sql':'d8f7917a8c18a14b456273b6415e251076daae023ea291641eed1089be7f64e7','unrae_registration_observations.sql':'ef2289d8d6f7bd9a85b7860560fdc3e646e40a51e29ab6fd590780e39ad84a1a','unrae_registration_views.sql':'4e870c380c98cd1f8596c48e1e0b6306b3b85f09c602165b730a9f21dae3eff9'}
def d_hash(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def validate_extension(facts,extra):
 req(len(facts)==176 and not extra,'extension census');req(collections.Counter(r['metric'] for r in facts)==COUNTS,'metric census')
 for r in facts:
  for k,v in r.items():
   if k in WIDTHS and v is not None:req(len(v)<=WIDTHS[k],'width '+k)
  req(r['source_id']==SID and r['geo']=='IT' and r['family']=='annual' and r['report_month'] is None and r['period_start']==dt.date(r['period_start'].year,1,1) and r['period_end']==dt.date(r['period_start'].year,12,31) and r['period_start'].year<=r['report_year'],'scope/date')
  req(r['cell_state']=='numeric' and r['value'] is not None and r['original_token'] is not None and r['bbox'] is not None and r['value']==r['value'].quantize(D('.0001')),'numeric state')
  req((r['comparison_year'] is not None and r['comparison_year']<r['period_start'].year) if r['metric'].endswith('_change_pct') else (r['comparison_year'] is None and r['value']>=0),'level/change semantics')
  req(r['metric']!='monthly_count','frozen view isolation')
 req(len({r['source_snapshot_sha256'] for r in facts})==9,'nine sources')
def preflight(data):
 for name,h in EXPECTED.items():req(digest(data/name)==h,'R6 pin '+name)
 req({p.name:d_hash(p) for p in DDL}==EXPECTED_DDL,'DDL pins')
 b,bm,v,ember,r3,m3,r4,m4,r5,m5=r5_preflight(R5)
 r6=read(data/'unrae_r6_cells.csv',FIELDS);m6=read(data/'unrae_r6_snapshots.csv',META_FIELDS);validate_extension(r6,m6)
 groups=[('baseline',b,bm),('r3',r3,m3),('r4',r4,m4),('r5',r5,m5),('extension',r6,m6)];facts=[r for _,g,_ in groups for r in g];meta=[r for _,_,g in groups for r in g]
 req(len(facts)==len({r['cell_id'] for r in facts})==len({(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']) for r in facts})==TOTAL,'physical/ID collision')
 req(len(meta)==len({r['snapshot_sha256'] for r in meta})==211 and {r['source_snapshot_sha256'] for r in facts}=={r['snapshot_sha256'] for r in meta},'lineage census')
 req({r['source_snapshot_sha256'] for r in r6}<={r['snapshot_sha256'] for r in m3+m4},'R6 reused snapshots');qa=json.loads((data/'unrae_r6_qa.json').read_text(encoding='utf8'));req(len(qa['percentage_checks'])==34 and not qa['percentage_failures'] and len(qa['revision_groups'])==15,'QA')
 print('UNRAE_R6_PREFLIGHT_PASS',json.dumps({'positions':len(facts),'snapshots':len(meta),'groups':[len(g) for _,g,_ in groups],'view':len(v),'ember':len(ember)}),flush=True);return groups,v,ember

def sql(groups,view,ember):
 import pyodbc
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC18 required');req(command('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');req(d_hash(MASE)=='2ee56b6032567a65d3535fef7a7ad0bfc2409c11d9d74d9939b364b2728714dd','MASE pin')
 mase=[(r['country_code'],dt.date.fromisoformat(r['date']),r['fuel_type'],D(r['retail_price_eur_l'])) for r in csv.DictReader(MASE.read_text(encoding='utf8').splitlines())];req(len(mase)==740 and len({r[:3] for r in mase})==740,'MASE census')
 expectedjoin={(x[2],x[5],x[7],x[8],m[2],m[3]) for x in view if x[5].year==2026 for m in mase if (x[4],x[5])==m[:2]};req(len(expectedjoin)==80,'MASE expected pairs')
 name='wds-unrae-r6-'+secrets.token_hex(5);pwd='Wds!R6'+secrets.token_urlsafe(22);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';admin=conn=None;started=False
 try:
  command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True
  image_id=command('docker','inspect','--format','{{.Image}}',name);port=command('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for i in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  req(admin is not None,'SQL startup');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();req(major==16 and 'Developer' in edition,'SQL version')
  admin.cursor().execute('CREATE DATABASE WDS_UNRAE_R6');admin.close();admin=None;conn=connect('WDS_UNRAE_R6',False);c=conn.cursor();c.execute('SET XACT_ABORT ON')
  for p in DDL:c.execute(p.read_text(encoding='utf8'))
  c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',SID,'electric-mobility','italy-registrations',URL);conn.commit()
  provfields=('source_id','snapshot_sha256','raw_file_path','retrieved_at','published_at')
  def prov(rows):return [dict(zip(provfields,(SID,r['snapshot_sha256'],r['archive_name']+'!'+r['member_path'],dt.datetime.fromisoformat(r['retrieved_at']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0) if r['retrieved_at'] else None,dt.datetime.combine(r['published_date'],dt.time()) if r['published_date'] else None))) for r in rows]
  def sizes(fields):return [(pyodbc.SQL_INTEGER,0,0) if k in INTS else (pyodbc.SQL_TYPE_DATE,0,0) if k in DATES else (pyodbc.SQL_TYPE_TIMESTAMP,0,0) if k in ('retrieved_at','published_at') and fields==provfields else (pyodbc.SQL_DECIMAL,19,4) if k=='value' else (pyodbc.SQL_WVARCHAR if k in WIDE or k=='raw_file_path' else pyodbc.SQL_VARCHAR,WIDTHS.get(k,1000),0) for k in fields]
  def audit(table,fields,rows):
   expected={tuple(r[k] for k in fields) for r in rows};actual=[tuple(r) for r in c.execute('SELECT '+','.join('['+k+']' for k in fields)+' FROM '+table+' WHERE source_id=?',SID)];req(len(expected)==len(rows)==len(actual) and set(actual)==expected,'exact field mismatch '+table);return len(actual)
  def load(table,fields,prior,new):
   key='cell_id' if table.endswith('observations') else 'snapshot_sha256';existing={r[0] for r in c.execute('SELECT '+key+' FROM '+table+' WHERE source_id=?',SID)};pending=[r for r in new if r[key] not in existing]
   if pending:
    c.fast_executemany=fields!=provfields
    if fields!=provfields:c.setinputsizes(sizes(fields))
    stmt='INSERT INTO '+table+'('+','.join('['+k+']' for k in fields)+') VALUES ('+','.join('?' for k in fields)+')'
    for i in range(0,len(pending),1000):c.executemany(stmt,[tuple(r[k] for k in fields) for r in pending[i:i+1000]])
    c.fast_executemany=False;c.setinputsizes([])
   audit(table,fields,prior+new);conn.commit();return len(pending)
  vf='source_id,source_snapshot_sha256,cell_id,page,geo,period_start,report_month,drivetrain,registrations,published_date,quality_flag'
  def getview():return {tuple(r) for r in c.execute('SELECT '+vf+' FROM wds.v_unrae_monthly_ev_counts')}
  prior_facts=[];prior_meta=[];proof={};expectedview=set(view);req(len(expectedview)==464,'view expected')
  for stage,facts,meta in groups:
   proof[stage]={}
   for table,fields,prior,new in [('wds.source_snapshots',provfields,prov(prior_meta),prov(meta)),('wds.unrae_report_snapshots',META_FIELDS,prior_meta,meta),('wds.unrae_registration_observations',FIELDS,prior_facts,facts)]:
    a=load(table,fields,prior,new);b=load(table,fields,prior,new);req((a,b)==(len(new),0),'idempotence '+stage);proof[stage][table]={'first_load':a,'second_load':b,'combined':len(prior+new),'exact_readback_twice':True};print(stage.upper()+'_SQL_PASS',table,a,b,flush=True)
   prior_facts+=facts;prior_meta+=meta;req(getview()==expectedview,'view regression '+stage)
  req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN wds.unrae_report_snapshots r ON o.source_id=r.source_id AND o.source_snapshot_sha256=r.snapshot_sha256 JOIN wds.source_snapshots s ON r.source_id=s.source_id AND r.snapshot_sha256=s.snapshot_sha256 WHERE o.source_id=?',SID).fetchone()[0]==TOTAL,'lineage')
  mit=[r for r in prior_facts if r['table_key']=='mit_province_brand'];req(len(mit)==4320,'MIT census');by=collections.defaultdict(list)
  for r in mit:
   if r['role']!='market_total':by[r['metric']].append(r['value'])
  exp={(k,len(v),sum(x is not None for x in v),sum(x for x in v if x is not None)) for k,v in by.items()};act={tuple(r) for r in c.execute("SELECT metric,COUNT_BIG(*),COUNT_BIG(value),SUM(value) FROM wds.unrae_registration_observations WHERE source_id=? AND table_key='mit_province_brand' AND role<>'market_total' GROUP BY metric",SID)};req(act==exp and len(act)==40,'MIT aggregates');grand=c.execute("SELECT value FROM wds.unrae_registration_observations WHERE source_id=? AND table_key='mit_province_brand' AND role='market_total' AND metric='mit_brand_totale_count'",SID).fetchall();req(len(grand)==1 and grand[0][0]==131921,'MIT grand total')
  # R6-specific grouping uses exact physical IDs, not overlapping metric names across earlier rounds.
  r6=groups[-1][1];c.execute('CREATE TABLE #r6_ids (cell_id CHAR(64) COLLATE DATABASE_DEFAULT PRIMARY KEY)');c.executemany('INSERT INTO #r6_ids VALUES (?)',[(r['cell_id'],) for r in r6]);ag=collections.defaultdict(list)
  for r in r6:ag[(r['market_scope'],r['metric'],r['label'],r['report_year'])].append(r['value'])
  exp6={(*k,len(v),sum(v)) for k,v in ag.items()};act6={tuple(r) for r in c.execute('SELECT o.market_scope,o.metric,o.label,o.report_year,COUNT_BIG(*),SUM(o.value) FROM wds.unrae_registration_observations o JOIN #r6_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.market_scope,o.metric,o.label,o.report_year',SID)};req(act6==exp6,'R6 SQL aggregate reconciliation');req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r6_ids i ON i.cell_id=o.cell_id WHERE o.source_id=?',SID).fetchone()[0]==176,'R6 SQL identity census')
  c.execute('CREATE TABLE #ember (period_start DATE NOT NULL,drivetrain NVARCHAR(80) COLLATE Latin1_General_100_BIN2 NOT NULL,registrations BIGINT NOT NULL)');c.executemany('INSERT INTO #ember VALUES (?,?,?)',ember);ev={tuple(r) for r in c.execute('SELECT v.period_start,v.drivetrain,v.registrations,e.registrations FROM wds.v_unrae_monthly_ev_counts v JOIN #ember e ON e.period_start=v.period_start AND e.drivetrain=v.drivetrain WHERE YEAR(v.period_start)=2026')};req(ev=={(d,k,n,n) for d,k,n in ember},'Ember pairs')
  c.execute('CREATE TABLE #mase (geo CHAR(2) COLLATE Latin1_General_100_BIN2,period_start DATE,fuel_type VARCHAR(16),price DECIMAL(19,5))');c.executemany('INSERT INTO #mase VALUES (?,?,?,?)',mase);pairs={tuple(r) for r in c.execute('SELECT v.cell_id,v.period_start,v.drivetrain,v.registrations,m.fuel_type,m.price FROM wds.v_unrae_monthly_ev_counts v JOIN #mase m ON m.geo=v.geo AND m.period_start=v.period_start WHERE YEAR(v.period_start)=2026')};req(pairs==expectedjoin,'MASE pairs');conn.commit()
  chosen=next(x['cell_id'] for x in mit if x['metric']=='mit_brand_totale_count' and x['role']=='category');rejected=False
  try:c.execute('UPDATE wds.unrae_registration_observations SET value=-1 WHERE source_id=? AND cell_id=?',SID,chosen)
  except pyodbc.Error as exc:req('547' in str(exc),'unexpected mutation error');rejected=True
  finally:conn.rollback()
  req(rejected,'negative count accepted');audit('wds.unrae_registration_observations',FIELDS,prior_facts);req(getview()==expectedview,'rollback view regression');conn.commit()
  proof.update(server_version=version,server_edition=edition,docker_image_id=image_id,view_full_regression=True,view_rows=464,ember_pairs=len(ev),mase_pairs=len(pairs),lineage_rows=TOTAL,mit_sql_aggregates=40,mit_grand_total=131921,r6_sql_aggregates=len(act6),r6_positions=176,negative_count_rollback=True,no_schema_change=True,persistent_database=False,baseline_normalization_mode='previously certified export hashes verified; full baseline PDF normalization not rerun',exports=EXPECTED,ddl_sha256=EXPECTED_DDL,runner_sha256=digest(Path(__file__)))
  return proof
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:command('docker','rm','-f',name,check=False)

def main():
 a=argparse.ArgumentParser();a.add_argument('--data',type=Path,required=True);a.add_argument('--preflight-only',action='store_true');q=a.parse_args();d=preflight(q.data)
 if not q.preflight_only:
  p=sql(*d);jsonwrite(q.data/'sql_integration_evidence.json',p);print('UNRAE_R6_SQL_PASS',json.dumps(p),flush=True)
if __name__=='__main__':main()
