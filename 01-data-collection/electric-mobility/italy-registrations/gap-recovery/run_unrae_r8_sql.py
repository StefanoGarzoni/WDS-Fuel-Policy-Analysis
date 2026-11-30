#!/usr/bin/env python3
"""R8 real joint SQL regression: exact R7 regression plus European companion 047."""
from run_unrae_r7_sql import *
from run_unrae_r7_sql import preflight_r7
from normalize_unrae_r8 import FIELDS as EU_FIELDS, COUNTRY
EU_FIELDS=tuple(EU_FIELDS)
R7=HERE/'recovery_20261130/r7'
EU_DDL=DDL[0].parent/'047_unrae_european_market_observations.sql'
EXPECTED_EU={'unrae_r8_europe_cells.csv': 'c481e037aaa3c032a0035b4b1add1f355cb7080ad4f91c1d8918d3a76eb232bd', 'unrae_r8_qa.json': '4d72c6219a4579a8317b2b9a8728d4f2655a9b33bb8aadaf91c742fab60c9c95'}
EXPECTED_EU_DDL='74e682f5d430a139947fcff6255a8b39c5ccc4b24db04fe2eccebf3d3a919cf3'
METRICS={'market_total_million':40,'company_share_pct':45,'private_share_pct':45,'new_car_co2_unspecified_g_km':15,'new_car_co2_yoy_pct':15,'new_car_bev_share_pct':30,'new_car_phev_share_pct':30,'new_car_hev_share_pct':30,'market_total_count':5}
EU_INTS={'page','row_no','column_no','report_year','observation_year','comparison_year'}
EU_WIDTHS={'source_id':64,'source_snapshot_sha256':64,'cell_id':64,'table_key':64,'area_kind':32,'geo':2,'area_label':100,'label_basis':24,'source_heading':255,'source_provider':128,'metric':64,'original_token':64,'bbox':128,'quality_flag':128}
EU_TABLE='wds.unrae_european_market_observations'
EU_ALLOWED={'five_market_electrified_share':{'new_car_bev_share_pct','new_car_phev_share_pct','new_car_hev_share_pct'},'five_market_company_2012':{'market_total_count','private_share_pct','company_share_pct'},'five_market_company':{'market_total_million','private_share_pct','company_share_pct'},'five_market_co2_map':{'new_car_co2_unspecified_g_km','new_car_co2_yoy_pct'}}
def read_eu(data):
 for name,h in EXPECTED_EU.items():req(digest(data/name)==h,'R8 export pin '+name)
 with (data/'unrae_r8_europe_cells.csv').open(encoding='utf8',newline='') as f:
  r=csv.DictReader(f);req(tuple(r.fieldnames)==EU_FIELDS,'R8 header');rows=[{k:None if v=='' else int(v) if k in EU_INTS else D(v) if k=='value' else v for k,v in x.items()} for x in r]
 return rows

def validate_eu(rows,qa,snapshots,italian_ids):
 req(len(rows)==255 and collections.Counter(r['metric'] for r in rows)==METRICS,'R8 metric census')
 req(collections.Counter(r['area_kind'] for r in rows)=={'country':240,'four_major_markets_ex_it':15},'R8 area census')
 req(len({r['cell_id'] for r in rows})==len({(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']) for r in rows})==255,'R8 keys');req(not ({r['cell_id'] for r in rows}&italian_ids),'R8 collides with domestic ID')
 req(len({r['source_snapshot_sha256'] for r in rows})==9 and {r['source_snapshot_sha256'] for r in rows}<=snapshots,'R8 snapshot census')
 for r in rows:
  req(r['source_id']==SID and r['page']>=1 and r['row_no']>=1 and r['column_no']>=1,'identity');req(r['table_key'] in EU_ALLOWED and r['metric'] in EU_ALLOWED[r['table_key']],'metric/table')
  for k,w in EU_WIDTHS.items():req(r[k] is None or len(r[k])<=w,'width '+k)
  req(r['area_label'] in COUNTRY and COUNTRY[r['area_label']]==r['geo'],'literal geographic label')
  req((r['area_kind']=='country' and r['geo'] is not None) or (r['area_kind']=='four_major_markets_ex_it' and r['geo'] is None and r['table_key']=='five_market_electrified_share'),'area semantics')
  req(r['label_basis']==('flag_visual' if r['table_key']=='five_market_co2_map' else 'native_label'),'label basis')
  req(1970<=r['observation_year']<=r['report_year']<=2026 and (r['comparison_year']==r['observation_year']-1 if r['metric']=='new_car_co2_yoy_pct' else r['comparison_year'] is None),'period')
  v=r['value'];req(v==v.quantize(D('.0001')) and (0<=v<=100 if r['metric'].endswith('share_pct') else v>=-100 if r['metric']=='new_car_co2_yoy_pct' else v>=0),'numeric');req(r['metric']!='market_total_count' or v==v.to_integral_value(),'count integral')
  req(r['original_token'] is not None and r['bbox'] is not None and len(json.loads(r['bbox']))==4,'physical token')
  req(D(r['original_token'].rstrip('%').replace('.','').replace(',','.'))==v,'numeric token mismatch')
 req(qa['positions']==255 and qa['native_token_matches']==255 and qa['documents']==9 and len(qa['tables'])==17 and len(qa['checks'])==80 and sum(not v['pass'] for v in qa['checks'])==4 and qa['flagged_repeated_totals']==4,'QA')
 req(sum('cross_edition_yoy_mismatch' in r['quality_flag'] for r in rows)==4 and sum('same_printed_total_as_prior_edition' in r['quality_flag'] for r in rows)==4,'discrepancy flags')

def preflight_r8(data):
 req(d_hash(EU_DDL)==EXPECTED_EU_DDL,'047 DDL pin');groups,view,ember=preflight_r7(R7);rows=read_eu(data);meta=[r for _,_,m in groups for r in m];facts=[r for _,f,_ in groups for r in f];req(len(meta)==211 and len(facts)==60311,'domestic scope');qa=json.loads((data/'unrae_r8_qa.json').read_text(encoding='utf8'));validate_eu(rows,qa,{r['snapshot_sha256'] for r in meta},{r['cell_id'] for r in facts});print('UNRAE_R8_PREFLIGHT_PASS',json.dumps({'domestic':len(facts),'european':len(rows),'combined':len(facts)+len(rows),'snapshots':len(meta)}),flush=True);return groups,view,ember,rows

def european_sql(c,conn,rows,pyodbc,audit,getview,expectedview,prior_facts,prior_meta):
 for _ in range(2):c.execute(EU_DDL.read_text(encoding='utf8'));conn.commit()
 def readback():
  expected={tuple(r[k] for k in EU_FIELDS) for r in rows};actual=[tuple(r) for r in c.execute('SELECT '+','.join('['+k+']' for k in EU_FIELDS)+' FROM '+EU_TABLE+' WHERE source_id=?',SID)];req(len(expected)==len(actual)==255 and set(actual)==expected,'R8 exact readback');return len(actual)
 counts=[]
 for _ in range(2):
  existing={r[0] for r in c.execute('SELECT cell_id FROM '+EU_TABLE+' WHERE source_id=?',SID)};pending=[r for r in rows if r['cell_id'] not in existing]
  if pending:
   c.fast_executemany=False;c.setinputsizes([]);c.executemany('INSERT INTO '+EU_TABLE+'('+','.join('['+k+']' for k in EU_FIELDS)+') VALUES ('+','.join('?' for k in EU_FIELDS)+')',[tuple(r[k] for k in EU_FIELDS) for r in pending])
  readback();counts.append(len(pending));conn.commit()
 req(counts==[255,0],'R8 idempotence')
 req(c.execute('SELECT COUNT_BIG(*) FROM '+EU_TABLE+' e JOIN wds.unrae_report_snapshots r ON r.source_id=e.source_id AND r.snapshot_sha256=e.source_snapshot_sha256 JOIN wds.source_snapshots s ON s.source_id=r.source_id AND s.snapshot_sha256=r.snapshot_sha256 WHERE e.source_id=?',SID).fetchone()[0]==255,'R8 lineage')
 req(c.execute('SELECT COUNT_BIG(*) FROM '+EU_TABLE+' e JOIN wds.unrae_registration_observations o ON e.source_id=o.source_id AND e.cell_id=o.cell_id').fetchone()[0]==0,'R8 cross-table physical IDs')
 ag=collections.defaultdict(list)
 for r in rows:ag[(r['area_kind'],r['geo'],r['metric'])].append(r['value'])
 expected={(*k,len(v),sum(v)) for k,v in ag.items()};actual={tuple(r) for r in c.execute('SELECT area_kind,geo,metric,COUNT_BIG(*),SUM(value) FROM '+EU_TABLE+' WHERE source_id=? GROUP BY area_kind,geo,metric',SID)};req(actual==expected,'R8 grouped checksum')
 req(tuple(c.execute("SELECT COUNT_BIG(*),SUM(CASE WHEN geo IS NULL THEN 1 ELSE 0 END) FROM "+EU_TABLE).fetchone())==(255,15),'R8 country/aggregate distinction')
 req(c.execute("SELECT COUNT(*) FROM sys.check_constraints WHERE parent_object_id=OBJECT_ID(?) AND (is_disabled=1 OR is_not_trusted=1)",EU_TABLE).fetchone()[0]==0,'R8 trusted checks');req(c.execute("SELECT COUNT(*) FROM sys.foreign_keys WHERE parent_object_id=OBJECT_ID(?) AND is_disabled=0 AND is_not_trusted=0",EU_TABLE).fetchone()[0]==1,'R8 trusted FK')
 country=next(r['cell_id'] for r in rows if r['metric']=='new_car_bev_share_pct' and r['geo']=='DE');aggregate=next(r['cell_id'] for r in rows if r['area_kind']=='four_major_markets_ex_it');co2=next(r['cell_id'] for r in rows if r['metric']=='new_car_co2_yoy_pct')
 negatives=[("geo='ZZ'",country),("geo='IT'",aggregate),("value=101",country),("source_snapshot_sha256=REPLICATE('0',64)",country),("comparison_year=NULL",co2)]
 for assignment,cell in negatives:
  rejected=False
  try:c.execute('UPDATE '+EU_TABLE+' SET '+assignment+' WHERE source_id=? AND cell_id=?',SID,cell)
  except pyodbc.Error as exc:req('547' in str(exc),'unexpected R8 constraint error');rejected=True
  finally:conn.rollback()
  req(rejected,'R8 negative accepted '+assignment);readback();conn.commit()
 audit('wds.unrae_registration_observations',FIELDS,prior_facts);audit('wds.unrae_report_snapshots',META_FIELDS,prior_meta);req(getview()==expectedview,'R8 domestic regression');conn.commit()
 print('R8_EUROPE_SQL_PASS',json.dumps({'first_load':counts[0],'second_load':counts[1],'aggregates':len(actual),'lineage':255,'negative_checks':len(negatives)}),flush=True)
 return {'first_load':255,'second_load':0,'exact_readback_twice':True,'lineage':255,'area_aggregates':len(actual),'aggregate_rows':15,'country_rows':240,'negative_checks':len(negatives),'migration_runs':2,'trusted_fk_and_checks':True}

def sql(groups,view,ember,rows):
 import pyodbc
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC18 required');req(command('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');req(d_hash(MASE)=='2ee56b6032567a65d3535fef7a7ad0bfc2409c11d9d74d9939b364b2728714dd','MASE pin')
 mase=[(r['country_code'],dt.date.fromisoformat(r['date']),r['fuel_type'],D(r['retail_price_eur_l'])) for r in csv.DictReader(MASE.read_text(encoding='utf8').splitlines())];req(len(mase)==740 and len({r[:3] for r in mase})==740,'MASE census')
 expectedjoin={(x[2],x[5],x[7],x[8],m[2],m[3]) for x in view if x[5].year==2026 for m in mase if (x[4],x[5])==m[:2]};req(len(expectedjoin)==80,'MASE expected pairs')
 name='wds-unrae-r8-'+secrets.token_hex(5);pwd='Wds!R8'+secrets.token_urlsafe(22);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';admin=conn=None;started=False
 try:
  command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True
  image_id=command('docker','inspect','--format','{{.Image}}',name);port=command('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for i in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  req(admin is not None,'SQL startup');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();req(major==16 and 'Developer' in edition,'SQL version')
  admin.cursor().execute('CREATE DATABASE WDS_UNRAE_R8');admin.close();admin=None;conn=connect('WDS_UNRAE_R8',False);c=conn.cursor();c.execute('SET XACT_ABORT ON')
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
  r6=groups[-2][1];c.execute('CREATE TABLE #r6_ids (cell_id CHAR(64) COLLATE DATABASE_DEFAULT PRIMARY KEY)');c.executemany('INSERT INTO #r6_ids VALUES (?)',[(r['cell_id'],) for r in r6]);ag=collections.defaultdict(list)
  for r in r6:ag[(r['market_scope'],r['metric'],r['label'],r['report_year'])].append(r['value'])
  exp6={(*k,len(v),sum(v)) for k,v in ag.items()};act6={tuple(r) for r in c.execute('SELECT o.market_scope,o.metric,o.label,o.report_year,COUNT_BIG(*),SUM(o.value) FROM wds.unrae_registration_observations o JOIN #r6_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.market_scope,o.metric,o.label,o.report_year',SID)};req(act6==exp6,'R6 SQL aggregate reconciliation');req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r6_ids i ON i.cell_id=o.cell_id WHERE o.source_id=?',SID).fetchone()[0]==176,'R6 SQL identity census')
  # Separate R7 checks preserve NULL positions and do not treat sums of means as scientific estimates.
  r7=groups[-1][1];c.execute('CREATE TABLE #r7_ids (cell_id CHAR(64) COLLATE DATABASE_DEFAULT PRIMARY KEY)');c.executemany('INSERT INTO #r7_ids VALUES (?)',[(r['cell_id'],) for r in r7]);ag7=collections.defaultdict(list)
  for r in r7:ag7[(r['market_scope'],r['metric'],r['label'],r['report_year'])].append(r['value'])
  exp7={(*k,len(v),sum(x is not None for x in v),sum(x for x in v if x is not None) if any(x is not None for x in v) else None) for k,v in ag7.items()};act7={tuple(r) for r in c.execute('SELECT o.market_scope,o.metric,o.label,o.report_year,COUNT_BIG(*),COUNT_BIG(o.value),SUM(o.value) FROM wds.unrae_registration_observations o JOIN #r7_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.market_scope,o.metric,o.label,o.report_year',SID)};req(act7==exp7 and len(act7)==211,'R7 aggregate reconciliation');req(tuple(c.execute('SELECT COUNT_BIG(*),COUNT_BIG(o.value) FROM wds.unrae_registration_observations o JOIN #r7_ids i ON i.cell_id=o.cell_id WHERE o.source_id=?',SID).fetchone())==(1617,1616),'R7 SQL identity and NULL census')
  c.execute('CREATE TABLE #ember (period_start DATE NOT NULL,drivetrain NVARCHAR(80) COLLATE Latin1_General_100_BIN2 NOT NULL,registrations BIGINT NOT NULL)');c.executemany('INSERT INTO #ember VALUES (?,?,?)',ember);ev={tuple(r) for r in c.execute('SELECT v.period_start,v.drivetrain,v.registrations,e.registrations FROM wds.v_unrae_monthly_ev_counts v JOIN #ember e ON e.period_start=v.period_start AND e.drivetrain=v.drivetrain WHERE YEAR(v.period_start)=2026')};req(ev=={(d,k,n,n) for d,k,n in ember},'Ember pairs')
  c.execute('CREATE TABLE #mase (geo CHAR(2) COLLATE Latin1_General_100_BIN2,period_start DATE,fuel_type VARCHAR(16),price DECIMAL(19,5))');c.executemany('INSERT INTO #mase VALUES (?,?,?,?)',mase);pairs={tuple(r) for r in c.execute('SELECT v.cell_id,v.period_start,v.drivetrain,v.registrations,m.fuel_type,m.price FROM wds.v_unrae_monthly_ev_counts v JOIN #mase m ON m.geo=v.geo AND m.period_start=v.period_start WHERE YEAR(v.period_start)=2026')};req(pairs==expectedjoin,'MASE pairs');conn.commit()
  chosen=next(x['cell_id'] for x in mit if x['metric']=='mit_brand_totale_count' and x['role']=='category');rejected=False
  try:c.execute('UPDATE wds.unrae_registration_observations SET value=-1 WHERE source_id=? AND cell_id=?',SID,chosen)
  except pyodbc.Error as exc:req('547' in str(exc),'unexpected mutation error');rejected=True
  finally:conn.rollback()
  req(rejected,'negative count accepted');audit('wds.unrae_registration_observations',FIELDS,prior_facts);req(getview()==expectedview,'rollback view regression');conn.commit()
  proof.update(server_version=version,server_edition=edition,docker_image_id=image_id,view_full_regression=True,view_rows=464,ember_pairs=len(ev),mase_pairs=len(pairs),lineage_rows=TOTAL,mit_sql_aggregates=40,mit_grand_total=131921,r6_sql_aggregates=len(act6),r6_positions=176,r7_positions=1617,r7_numeric=1616,r7_sql_aggregates=len(act7),negative_count_rollback=True,no_schema_change=True,persistent_database=False,baseline_normalization_mode='previously certified export hashes verified; full baseline PDF normalization not rerun',exports=EXPECTED_R7,ddl_sha256=EXPECTED_DDL,runner_sha256=digest(Path(__file__)))
  proof['european']=european_sql(c,conn,rows,pyodbc,audit,getview,expectedview,prior_facts,prior_meta);proof.update(no_schema_change=False,additive_migration='047',migration_sha256=EXPECTED_EU_DDL,domestic_positions=60311,european_positions=255,combined_positions=60566,european_exports=EXPECTED_EU)
  return proof
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:command('docker','rm','-f',name,check=False)

def main():
 a=argparse.ArgumentParser();a.add_argument('--data',type=Path,required=True);a.add_argument('--preflight-only',action='store_true');q=a.parse_args();d=preflight_r8(q.data)
 if not q.preflight_only:
  p=sql(*d);jsonwrite(q.data/'sql_integration_evidence.json',p);print('UNRAE_R8_SQL_PASS',json.dumps(p),flush=True)
if __name__=='__main__':main()
