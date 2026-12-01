#!/usr/bin/env python3
"""R16 cumulative SQL regression; append to frozen R15 body."""
from run_unrae_r15_sql import *
from run_unrae_r15_sql import preflight_r15
from validate_unrae_r16 import read_exports as read_r16_exports,validate as validate_r16,EXPECTED_R16,FLAGS as R16_FLAGS,SCOPES as R16_SCOPES
R15_RUNNER_PIN='122ba9a9f720550e62a24d30b7186efdc1c066dd95b08ba1d807d0e4854088c8'
R15_DIR=HERE/'recovery_20261130/r15'
def preflight_r16(data):
 req(digest(HERE/'run_unrae_r15_sql.py')==R15_RUNNER_PIN,'R15 runner pin')
 groups,view,ember,eu,r9facts,r9meta,r10facts,r10meta,r11facts,r11meta,r12facts,r13facts,r13meta,r14facts,r14meta,r15facts=preflight_r15(R15_DIR)
 raw,rawmeta,qa=read_r16_exports(data);validate_r16(raw,rawmeta,qa);r16facts=read(data/'unrae_r16_cells.csv',FIELDS)
 oldfacts=[r for _,g,_ in groups for r in g]+r9facts+r10facts+r11facts+r12facts+r13facts+r14facts+r15facts;meta=[r for _,_,g in groups for r in g]+r9meta+r10meta+r11meta+r13meta+r14meta;facts=oldfacts+r16facts
 req(len(oldfacts)==63375 and len(meta)==len({r['snapshot_sha256'] for r in meta})==229 and not rawmeta,'R16 prior census')
 req(len(facts)==len({r['cell_id'] for r in facts})==64169,'R16 domestic IDs');req(len({(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']) for r in facts})==64169,'R16 physical keys');req({r['source_snapshot_sha256'] for r in facts}=={r['snapshot_sha256'] for r in meta},'R16 lineage');req({r['source_snapshot_sha256'] for r in r16facts}<={r['snapshot_sha256'] for r in meta},'R16 reused source identities')
 req(not ({r['cell_id'] for r in facts}&{r['cell_id'] for r in eu}),'cross-table ID collision');req(not ({(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']) for r in facts}&{(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']) for r in eu}),'cross-table physical collision')
 req(not ({(r['source_snapshot_sha256'],r['page']) for r in oldfacts}&{(r['source_snapshot_sha256'],r['page']) for r in r16facts}),'prior selected page overlap')
 print('UNRAE_R16_PREFLIGHT_PASS',json.dumps({'domestic':len(facts),'european':len(eu),'combined':len(facts)+len(eu),'snapshots':len(meta)}),flush=True);return groups,view,ember,eu,r9facts,r9meta,r10facts,r10meta,r11facts,r11meta,r12facts,r13facts,r13meta,r14facts,r14meta,r15facts,r16facts

def sql(groups,view,ember,rows,r9facts,r9meta,r10facts,r10meta,r11facts,r11meta,r12facts,r13facts,r13meta,r14facts,r14meta,r15facts,r16facts):
 import pyodbc
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC18 required');req(command('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');req(d_hash(MASE)=='2ee56b6032567a65d3535fef7a7ad0bfc2409c11d9d74d9939b364b2728714dd','MASE pin')
 mase=[(r['country_code'],dt.date.fromisoformat(r['date']),r['fuel_type'],D(r['retail_price_eur_l'])) for r in csv.DictReader(MASE.read_text(encoding='utf8').splitlines())];req(len(mase)==740 and len({r[:3] for r in mase})==740,'MASE census')
 expectedjoin={(x[2],x[5],x[7],x[8],m[2],m[3]) for x in view if x[5].year==2026 for m in mase if (x[4],x[5])==m[:2]};req(len(expectedjoin)==80,'MASE expected pairs')
 name='wds-unrae-r16-'+secrets.token_hex(5);pwd='Wds!R16'+secrets.token_urlsafe(22);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';admin=conn=None;started=False
 try:
  command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True
  image_id=command('docker','inspect','--format','{{.Image}}',name);port=command('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for i in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  req(admin is not None,'SQL startup');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();req(major==16 and 'Developer' in edition,'SQL version')
  admin.cursor().execute('CREATE DATABASE WDS_UNRAE_R16');admin.close();admin=None;conn=connect('WDS_UNRAE_R16',False);c=conn.cursor();c.execute('SET XACT_ABORT ON')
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
  # R9 after the complete frozen R8 regression. Same database and shared provenance.
  proof['r9']={}
  for table,fields,prior,new in [('wds.source_snapshots',provfields,prov(prior_meta),prov(r9meta)),('wds.unrae_report_snapshots',META_FIELDS,prior_meta,r9meta),('wds.unrae_registration_observations',FIELDS,prior_facts,r9facts)]:
   a=load(table,fields,prior,new);b=load(table,fields,prior,new);req((a,b)==(len(new),0),'R9 idempotence '+table);proof['r9'][table]={'first_load':a,'second_load':b,'combined':len(prior+new),'exact_readback_twice':True};print('R9_SQL_PASS',table,a,b,flush=True)
  allfacts=prior_facts+r9facts;allmeta=prior_meta+r9meta
  req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN wds.unrae_report_snapshots r ON r.source_id=o.source_id AND r.snapshot_sha256=o.source_snapshot_sha256 JOIN wds.source_snapshots s ON s.source_id=r.source_id AND s.snapshot_sha256=r.snapshot_sha256 WHERE o.source_id=?',SID).fetchone()[0]==60795,'R9 full lineage')
  c.execute('CREATE TABLE #r9_ids (cell_id CHAR(64) COLLATE DATABASE_DEFAULT PRIMARY KEY)');c.executemany('INSERT INTO #r9_ids VALUES (?)',[(r['cell_id'],) for r in r9facts]);ag9=collections.defaultdict(list)
  for r in r9facts:ag9[(r['source_snapshot_sha256'],r['table_key'],r['metric'])].append(r['value'])
  exp9={(*k,len(v),sum(v)) for k,v in ag9.items()};act9={tuple(r) for r in c.execute('SELECT o.source_snapshot_sha256,o.table_key,o.metric,COUNT_BIG(*),SUM(o.value) FROM wds.unrae_registration_observations o JOIN #r9_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.source_snapshot_sha256,o.table_key,o.metric',SID)};req(act9==exp9 and len(act9)==27,'R9 SQL aggregate reconciliation');req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r9_ids i ON i.cell_id=o.cell_id WHERE o.source_id=?',SID).fetchone()[0]==484,'R9 SQL identity census')
  req(c.execute("SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r9_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? AND o.quality_flag LIKE '%cross_vintage_cumulative_difference%'",SID).fetchone()[0]==43,'R9 revision flags')
  def audit_all():
   audit('wds.unrae_registration_observations',FIELDS,allfacts);audit('wds.unrae_report_snapshots',META_FIELDS,allmeta);audit('wds.source_snapshots',provfields,prov(allmeta));audit(EU_TABLE,EU_FIELDS,rows);req(getview()==expectedview,'R9 view regression');req(c.execute('SELECT COUNT_BIG(*) FROM '+EU_TABLE+' e JOIN wds.unrae_registration_observations o ON e.source_id=o.source_id AND e.cell_id=o.cell_id').fetchone()[0]==0,'R9 EU/domestic collisions')
  audit_all();conn.commit();chosen=next(r['cell_id'] for r in r9facts if r['metric'].endswith('_count'))
  for assignment in ("value=-1","source_snapshot_sha256=REPLICATE('0',64)"):
   rejected=False
   try:c.execute('UPDATE wds.unrae_registration_observations SET '+assignment+' WHERE source_id=? AND cell_id=?',SID,chosen)
   except pyodbc.Error as exc:req('547' in str(exc),'unexpected R9 constraint error');rejected=True
   finally:conn.rollback()
   req(rejected,'R9 negative accepted '+assignment);audit_all();conn.commit()
  proof.update(r9_positions=484,r9_new_snapshots=4,r9_sql_aggregates=len(act9),r9_revision_flags=43,r9_negative_checks=2,r9_full_post_load_regression=True,r9_schema_change=False,domestic_positions=60795,european_positions=255,combined_positions=61050,combined_snapshots=215,lineage_rows=60795,r9_exports=EXPECTED_R9,r8_runner_sha256=R8_RUNNER_PIN)
  # R10 follows R9 within the same SQL transaction environment; no schema change.
  proof['r10']={}
  for table,fields,prior,new in [('wds.source_snapshots',provfields,prov(allmeta),prov(r10meta)),('wds.unrae_report_snapshots',META_FIELDS,allmeta,r10meta),('wds.unrae_registration_observations',FIELDS,allfacts,r10facts)]:
   a=load(table,fields,prior,new);b=load(table,fields,prior,new);req((a,b)==(len(new),0),'R10 idempotence '+table);proof['r10'][table]={'first_load':a,'second_load':b,'combined':len(prior+new),'exact_readback_twice':True};print('R10_SQL_PASS',table,a,b,flush=True)
  finalfacts=allfacts+r10facts;finalmeta=allmeta+r10meta
  req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN wds.unrae_report_snapshots r ON r.source_id=o.source_id AND r.snapshot_sha256=o.source_snapshot_sha256 JOIN wds.source_snapshots s ON s.source_id=r.source_id AND s.snapshot_sha256=r.snapshot_sha256 WHERE o.source_id=?',SID).fetchone()[0]==61073,'R10 full lineage')
  c.execute('CREATE TABLE #r10_ids (cell_id CHAR(64) COLLATE DATABASE_DEFAULT PRIMARY KEY)');c.executemany('INSERT INTO #r10_ids VALUES (?)',[(r['cell_id'],) for r in r10facts]);ag10=collections.defaultdict(list)
  for r in r10facts:ag10[(r['source_snapshot_sha256'],r['table_key'],r['metric'])].append(r['value'])
  exp10={(*k,len(v),sum(v)) for k,v in ag10.items()};act10={tuple(r) for r in c.execute('SELECT o.source_snapshot_sha256,o.table_key,o.metric,COUNT_BIG(*),SUM(o.value) FROM wds.unrae_registration_observations o JOIN #r10_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.source_snapshot_sha256,o.table_key,o.metric',SID)};req(act10==exp10 and len(act10)==51,'R10 SQL aggregate reconciliation');req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r10_ids i ON i.cell_id=o.cell_id WHERE o.source_id=?',SID).fetchone()[0]==278,'R10 SQL identity census')
  def flagcount(pattern):return c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r10_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? AND o.quality_flag LIKE ?',SID,pattern).fetchone()[0]
  req(flagcount('%manual_visual_printed_label%')==278 and flagcount('%identical_chart_variant%')==38 and flagcount('%printed_yoy_difference%')==1,'R10 method/variant/discrepancy flags')
  def audit_final():
   audit('wds.unrae_registration_observations',FIELDS,finalfacts);audit('wds.unrae_report_snapshots',META_FIELDS,finalmeta);audit('wds.source_snapshots',provfields,prov(finalmeta));audit(EU_TABLE,EU_FIELDS,rows);req(getview()==expectedview,'R10 view regression');req(c.execute('SELECT COUNT_BIG(*) FROM '+EU_TABLE+' e JOIN wds.unrae_registration_observations o ON e.source_id=o.source_id AND e.cell_id=o.cell_id').fetchone()[0]==0,'R10 EU/domestic collisions')
  audit_final();conn.commit();chosen=next(r['cell_id'] for r in r10facts if r['metric'].endswith('_count'))
  for assignment in ("value=-1","source_snapshot_sha256=REPLICATE('0',64)"):
   rejected=False
   try:c.execute('UPDATE wds.unrae_registration_observations SET '+assignment+' WHERE source_id=? AND cell_id=?',SID,chosen)
   except pyodbc.Error as exc:req('547' in str(exc),'unexpected R10 constraint error');rejected=True
   finally:conn.rollback()
   req(rejected,'R10 negative accepted '+assignment);audit_final();conn.commit()
  proof.update(r10_positions=278,r10_new_snapshots=7,r10_sql_aggregates=len(act10),r10_visual_flags=278,r10_variant_flags=38,r10_discrepancy_flags=1,r10_negative_checks=2,r10_full_post_load_regression=True,r10_schema_change=False,domestic_positions=61073,european_positions=255,combined_positions=61328,combined_snapshots=222,lineage_rows=61073,r10_exports=EXPECTED_R10,r9_runner_sha256=R9_RUNNER_PIN)
  # R11 follows the complete prior R10 SQL regression, in the same disposable database.
  proof['r11']={}
  for table,fields,prior,new in [('wds.source_snapshots',provfields,prov(finalmeta),prov(r11meta)),('wds.unrae_report_snapshots',META_FIELDS,finalmeta,r11meta),('wds.unrae_registration_observations',FIELDS,finalfacts,r11facts)]:
   a=load(table,fields,prior,new);b=load(table,fields,prior,new);req((a,b)==(len(new),0),'R11 idempotence '+table);proof['r11'][table]={'first_load':a,'second_load':b,'combined':len(prior+new),'exact_readback_twice':True};print('R11_SQL_PASS',table,a,b,flush=True)
  facts11=finalfacts+r11facts;meta11=finalmeta+r11meta
  req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN wds.unrae_report_snapshots r ON r.source_id=o.source_id AND r.snapshot_sha256=o.source_snapshot_sha256 JOIN wds.source_snapshots s ON s.source_id=r.source_id AND s.snapshot_sha256=r.snapshot_sha256 WHERE o.source_id=?',SID).fetchone()[0]==61099,'R11 full lineage')
  c.execute('CREATE TABLE #r11_ids (cell_id CHAR(64) COLLATE DATABASE_DEFAULT PRIMARY KEY)');c.executemany('INSERT INTO #r11_ids VALUES (?)',[(r['cell_id'],) for r in r11facts]);ag11=collections.defaultdict(list)
  for r in r11facts:ag11[(r['source_snapshot_sha256'],r['table_key'],r['metric'])].append(r['value'])
  exp11={(*k,len(v),sum(v)) for k,v in ag11.items()};act11={tuple(r) for r in c.execute('SELECT o.source_snapshot_sha256,o.table_key,o.metric,COUNT_BIG(*),SUM(o.value) FROM wds.unrae_registration_observations o JOIN #r11_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.source_snapshot_sha256,o.table_key,o.metric',SID)};req(act11==exp11 and len(act11)==13,'R11 technical aggregate reconciliation')
  def flagcount11(pattern):return c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r11_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? AND o.quality_flag LIKE ?',SID,pattern).fetchone()[0]
  req(flagcount11('%native_prose_claim%')==26 and flagcount11('%negative_from_prose%')==2 and flagcount11('%denominator_market_unspecified%')==2 and flagcount11('%jan_nov_comparison%')==3,'R11 semantic flags')
  scopes={tuple(r) for r in c.execute('SELECT o.market_scope,COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r11_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.market_scope',SID)};req(scopes=={('credit_press_new',10),('credit_press_used',13),('credit_press_commercial',3)},'R11 segment scope')
  def audit11():
   audit('wds.unrae_registration_observations',FIELDS,facts11);audit('wds.unrae_report_snapshots',META_FIELDS,meta11);audit('wds.source_snapshots',provfields,prov(meta11));audit(EU_TABLE,EU_FIELDS,rows);req(getview()==expectedview,'R11 view regression');req(c.execute('SELECT COUNT_BIG(*) FROM '+EU_TABLE+' e JOIN wds.unrae_registration_observations o ON e.source_id=o.source_id AND e.cell_id=o.cell_id').fetchone()[0]==0,'R11 EU/domestic collisions')
  audit11();conn.commit();chosen=next(r['cell_id'] for r in r11facts if r['metric'].endswith('_count'))
  for assignment in ("value=-1","source_snapshot_sha256=REPLICATE('0',64)"):
   rejected=False
   try:c.execute('UPDATE wds.unrae_registration_observations SET '+assignment+' WHERE source_id=? AND cell_id=?',SID,chosen)
   except pyodbc.Error as exc:req('547' in str(exc),'unexpected R11 constraint error');rejected=True
   finally:conn.rollback()
   req(rejected,'R11 negative accepted '+assignment);audit11();conn.commit()
  proof.update(r11_positions=26,r11_new_snapshots=1,r11_sql_aggregates=len(act11),r11_native_claim_flags=26,r11_negative_sign_flags=2,r11_unspecified_denominator_flags=2,r11_jan_nov_flags=3,r11_negative_checks=2,r11_full_post_load_regression=True,r11_schema_change=False,domestic_positions=61099,european_positions=255,combined_positions=61354,combined_snapshots=223,lineage_rows=61099,r11_exports=EXPECTED_R11,r10_runner_sha256=R10_RUNNER_PIN)
  # R12 reuses two R10 snapshot IDs; no new provenance records.
  proof['r12']={}
  for table,fields,prior,new in [('wds.source_snapshots',provfields,prov(meta11),[]),('wds.unrae_report_snapshots',META_FIELDS,meta11,[]),('wds.unrae_registration_observations',FIELDS,facts11,r12facts)]:
   a=load(table,fields,prior,new);b=load(table,fields,prior,new);req((a,b)==(len(new),0),'R12 idempotence '+table);proof['r12'][table]={'first_load':a,'second_load':b,'combined':len(prior+new),'exact_readback_twice':True};print('R12_SQL_PASS',table,a,b,flush=True)
  facts12=facts11+r12facts
  req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN wds.unrae_report_snapshots r ON r.source_id=o.source_id AND r.snapshot_sha256=o.source_snapshot_sha256 JOIN wds.source_snapshots s ON s.source_id=r.source_id AND s.snapshot_sha256=r.snapshot_sha256 WHERE o.source_id=?',SID).fetchone()[0]==61433,'R12 full lineage')
  c.execute('CREATE TABLE #r12_ids (cell_id CHAR(64) COLLATE DATABASE_DEFAULT PRIMARY KEY)');c.executemany('INSERT INTO #r12_ids VALUES (?)',[(r['cell_id'],) for r in r12facts]);ag12=collections.defaultdict(list)
  for r in r12facts:ag12[(r['source_snapshot_sha256'],r['table_key'],r['metric'])].append(r['value'])
  exp12={(*k,len(v),sum(v)) for k,v in ag12.items()};act12={tuple(r) for r in c.execute('SELECT o.source_snapshot_sha256,o.table_key,o.metric,COUNT_BIG(*),SUM(o.value) FROM wds.unrae_registration_observations o JOIN #r12_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.source_snapshot_sha256,o.table_key,o.metric',SID)};req(act12==exp12 and len(act12)==28,'R12 technical aggregate reconciliation')
  def flagcount12(pattern):return c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r12_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? AND o.quality_flag LIKE ?',SID,pattern).fetchone()[0]
  req(flagcount12('%manual_visual_printed_label%')==334 and flagcount12('%identical_panel_variant%')==334 and flagcount12('%jan_sep%')==50 and flagcount12('%provisional%')==16,'R12 semantic flags')
  def audit12():
   audit('wds.unrae_registration_observations',FIELDS,facts12);audit('wds.unrae_report_snapshots',META_FIELDS,meta11);audit('wds.source_snapshots',provfields,prov(meta11));audit(EU_TABLE,EU_FIELDS,rows);req(getview()==expectedview,'R12 view regression');req(c.execute('SELECT COUNT_BIG(*) FROM '+EU_TABLE+' e JOIN wds.unrae_registration_observations o ON e.source_id=o.source_id AND e.cell_id=o.cell_id').fetchone()[0]==0,'R12 EU/domestic collisions')
  audit12();conn.commit();chosen=next(r['cell_id'] for r in r12facts if r['metric'].endswith('_count'))
  for assignment in ("value=-1","source_snapshot_sha256=REPLICATE('0',64)"):
   rejected=False
   try:c.execute('UPDATE wds.unrae_registration_observations SET '+assignment+' WHERE source_id=? AND cell_id=?',SID,chosen)
   except pyodbc.Error as exc:req('547' in str(exc),'unexpected R12 constraint error');rejected=True
   finally:conn.rollback()
   req(rejected,'R12 negative accepted '+assignment);audit12();conn.commit()
  proof.update(r12_positions=334,r12_new_snapshots=0,r12_sql_aggregates=len(act12),r12_visual_flags=334,r12_variant_flags=334,r12_jan_sep_flags=50,r12_provisional_flags=16,r12_negative_checks=2,r12_full_post_load_regression=True,r12_schema_change=False,domestic_positions=61433,european_positions=255,combined_positions=61688,combined_snapshots=223,lineage_rows=61433,r12_exports=EXPECTED_R12,r11_runner_sha256=R11_RUNNER_PIN)
  # R13 appends one new source identity and all selected printed chart positions.
  proof['r13']={}
  for table,fields,prior,new in [('wds.source_snapshots',provfields,prov(meta11),prov(r13meta)),('wds.unrae_report_snapshots',META_FIELDS,meta11,r13meta),('wds.unrae_registration_observations',FIELDS,facts12,r13facts)]:
   a=load(table,fields,prior,new);b=load(table,fields,prior,new);req((a,b)==(len(new),0),'R13 idempotence '+table);proof['r13'][table]={'first_load':a,'second_load':b,'combined':len(prior+new),'exact_readback_twice':True};print('R13_SQL_PASS',table,a,b,flush=True)
  facts13=facts12+r13facts;meta13=meta11+r13meta
  req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN wds.unrae_report_snapshots r ON r.source_id=o.source_id AND r.snapshot_sha256=o.source_snapshot_sha256 JOIN wds.source_snapshots s ON s.source_id=r.source_id AND s.snapshot_sha256=r.snapshot_sha256 WHERE o.source_id=?',SID).fetchone()[0]==61722,'R13 full lineage')
  c.execute('CREATE TABLE #r13_ids (cell_id CHAR(64) COLLATE DATABASE_DEFAULT PRIMARY KEY)');c.executemany('INSERT INTO #r13_ids VALUES (?)',[(r['cell_id'],) for r in r13facts]);ag13=collections.defaultdict(list)
  for r in r13facts:ag13[(r['source_snapshot_sha256'],r['table_key'],r['metric'])].append(r['value'])
  exp13={(*k,len(v),sum(v)) for k,v in ag13.items()};act13={tuple(r) for r in c.execute('SELECT o.source_snapshot_sha256,o.table_key,o.metric,COUNT_BIG(*),SUM(o.value) FROM wds.unrae_registration_observations o JOIN #r13_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.source_snapshot_sha256,o.table_key,o.metric',SID)};req(act13==exp13 and len(act13)==38,'R13 technical aggregate reconciliation')
  def flagcount13(flag):return c.execute("SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r13_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? AND CHARINDEX(?,';'+o.quality_flag+';')>0",SID,';'+flag+';').fetchone()[0]
  flags13={f:flagcount13(f) for f in R13_FLAGS};req(flags13==R13_FLAGS,'R13 semantic flags')
  scopes13={tuple(r) for r in c.execute('SELECT o.market_scope,COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r13_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.market_scope',SID)};req(scopes13==set(R13_SCOPES.items()),'R13 scopes')
  def audit13():
   audit('wds.unrae_registration_observations',FIELDS,facts13);audit('wds.unrae_report_snapshots',META_FIELDS,meta13);audit('wds.source_snapshots',provfields,prov(meta13));audit(EU_TABLE,EU_FIELDS,rows);req(getview()==expectedview,'R13 view regression');req(c.execute('SELECT COUNT_BIG(*) FROM '+EU_TABLE+' e JOIN wds.unrae_registration_observations o ON e.source_id=o.source_id AND e.cell_id=o.cell_id').fetchone()[0]==0,'R13 EU/domestic collisions')
  audit13();conn.commit();chosen=r13facts[0]['cell_id']
  for assignment in ("value=NULL","geo='DE'","source_snapshot_sha256=REPLICATE('0',64)"):
   rejected=False
   try:c.execute('UPDATE wds.unrae_registration_observations SET '+assignment+' WHERE source_id=? AND cell_id=?',SID,chosen)
   except pyodbc.Error as exc:req('547' in str(exc),'unexpected R13 constraint error');rejected=True
   finally:conn.rollback()
   req(rejected,'R13 negative accepted '+assignment);audit13();conn.commit()
  proof.update(r13_positions=289,r13_new_snapshots=1,r13_sql_aggregates=len(act13),r13_flags=flags13,r13_scopes=R13_SCOPES,r13_negative_checks=3,r13_full_post_load_regression=True,r13_schema_change=False,domestic_positions=61722,european_positions=255,combined_positions=61977,combined_snapshots=224,lineage_rows=61722,r13_exports=EXPECTED_R13,r12_runner_sha256=R12_RUNNER_PIN)
  # R14: five new report identities and one reused February snapshot.
  proof['r14']={}
  for table,fields,prior,new in [('wds.source_snapshots',provfields,prov(meta13),prov(r14meta)),('wds.unrae_report_snapshots',META_FIELDS,meta13,r14meta),('wds.unrae_registration_observations',FIELDS,facts13,r14facts)]:
   a=load(table,fields,prior,new);b=load(table,fields,prior,new);req((a,b)==(len(new),0),'R14 idempotence '+table);proof['r14'][table]={'first_load':a,'second_load':b,'combined':len(prior+new),'exact_readback_twice':True};print('R14_SQL_PASS',table,a,b,flush=True)
  facts14=facts13+r14facts;meta14=meta13+r14meta
  req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN wds.unrae_report_snapshots r ON r.source_id=o.source_id AND r.snapshot_sha256=o.source_snapshot_sha256 JOIN wds.source_snapshots s ON s.source_id=r.source_id AND s.snapshot_sha256=r.snapshot_sha256 WHERE o.source_id=?',SID).fetchone()[0]==62390,'R14 lineage')
  c.execute('CREATE TABLE #r14_ids (cell_id CHAR(64) COLLATE DATABASE_DEFAULT PRIMARY KEY)');c.executemany('INSERT INTO #r14_ids VALUES (?)',[(r['cell_id'],) for r in r14facts]);ag14=collections.defaultdict(list)
  for r in r14facts:ag14[(r['source_snapshot_sha256'],r['table_key'],r['metric'])].append(r['value'])
  exp14={(*k,len(v),sum(v)) for k,v in ag14.items()};act14={tuple(r) for r in c.execute('SELECT o.source_snapshot_sha256,o.table_key,o.metric,COUNT_BIG(*),SUM(o.value) FROM wds.unrae_registration_observations o JOIN #r14_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.source_snapshot_sha256,o.table_key,o.metric',SID)};req(act14==exp14 and len(act14)==60,'R14 aggregate reconciliation')
  flags14={f:c.execute("SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r14_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? AND CHARINDEX(?,';'+o.quality_flag+';')>0",SID,';'+f+';').fetchone()[0] for f in R14_FLAGS};req(flags14==R14_FLAGS,'R14 semantic flags')
  scopes14={tuple(r) for r in c.execute('SELECT o.market_scope,COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r14_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.market_scope',SID)};req(scopes14==set(R14_SCOPES.items()),'R14 scopes')
  def audit14():
   audit('wds.unrae_registration_observations',FIELDS,facts14);audit('wds.unrae_report_snapshots',META_FIELDS,meta14);audit('wds.source_snapshots',provfields,prov(meta14));audit(EU_TABLE,EU_FIELDS,rows);req(getview()==expectedview,'R14 view regression');req(c.execute('SELECT COUNT_BIG(*) FROM '+EU_TABLE+' e JOIN wds.unrae_registration_observations o ON e.source_id=o.source_id AND e.cell_id=o.cell_id').fetchone()[0]==0,'R14 EU/domestic collisions')
  audit14();conn.commit();chosen=r14facts[0]['cell_id']
  for assignment in ("value=NULL","geo='DE'","source_snapshot_sha256=REPLICATE('0',64)"):
   rejected=False
   try:c.execute('UPDATE wds.unrae_registration_observations SET '+assignment+' WHERE source_id=? AND cell_id=?',SID,chosen)
   except pyodbc.Error as exc:req('547' in str(exc),'unexpected R14 constraint error');rejected=True
   finally:conn.rollback()
   req(rejected,'R14 negative accepted '+assignment);audit14();conn.commit()
  proof.update(r14_positions=668,r14_new_snapshots=5,r14_sql_aggregates=len(act14),r14_flags=flags14,r14_scopes=R14_SCOPES,r14_negative_checks=3,r14_full_post_load_regression=True,r14_schema_change=False,domestic_positions=62390,european_positions=255,combined_positions=62645,combined_snapshots=229,lineage_rows=62390,r14_exports=EXPECTED_R14,r13_runner_sha256=R13_RUNNER_PIN)
  # R15: reused source identities; no new provenance rows.
  proof['r15']={}
  for table,fields,prior,new in [('wds.source_snapshots',provfields,prov(meta14),[]),('wds.unrae_report_snapshots',META_FIELDS,meta14,[]),('wds.unrae_registration_observations',FIELDS,facts14,r15facts)]:
   a=load(table,fields,prior,new);b=load(table,fields,prior,new);req((a,b)==(len(new),0),'R15 idempotence '+table);proof['r15'][table]={'first_load':a,'second_load':b,'combined':len(prior+new),'exact_readback_twice':True};print('R15_SQL_PASS',table,a,b,flush=True)
  facts15=facts14+r15facts;meta15=meta14
  req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN wds.unrae_report_snapshots r ON r.source_id=o.source_id AND r.snapshot_sha256=o.source_snapshot_sha256 JOIN wds.source_snapshots s ON s.source_id=r.source_id AND s.snapshot_sha256=r.snapshot_sha256 WHERE o.source_id=?',SID).fetchone()[0]==63375,'R15 lineage')
  c.execute('CREATE TABLE #r15_ids (cell_id CHAR(64) COLLATE DATABASE_DEFAULT PRIMARY KEY)');c.executemany('INSERT INTO #r15_ids VALUES (?)',[(r['cell_id'],) for r in r15facts]);ag15=collections.defaultdict(list)
  for r in r15facts:ag15[(r['source_snapshot_sha256'],r['table_key'],r['metric'])].append(r['value'])
  exp15={(*k,len(v),sum(v)) for k,v in ag15.items()};act15={tuple(r) for r in c.execute('SELECT o.source_snapshot_sha256,o.table_key,o.metric,COUNT_BIG(*),SUM(o.value) FROM wds.unrae_registration_observations o JOIN #r15_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.source_snapshot_sha256,o.table_key,o.metric',SID)};req(act15==exp15 and len(act15)==82,'R15 aggregate reconciliation')
  flags15={f:c.execute("SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r15_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? AND CHARINDEX(?,';'+o.quality_flag+';')>0",SID,';'+f+';').fetchone()[0] for f in R15_FLAGS};req(flags15==R15_FLAGS,'R15 semantic flags')
  scopes15={tuple(r) for r in c.execute('SELECT o.market_scope,COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r15_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.market_scope',SID)};req(scopes15==set(R15_SCOPES.items()),'R15 scopes')
  def audit15():
   audit('wds.unrae_registration_observations',FIELDS,facts15);audit('wds.unrae_report_snapshots',META_FIELDS,meta15);audit('wds.source_snapshots',provfields,prov(meta15));audit(EU_TABLE,EU_FIELDS,rows);req(getview()==expectedview,'R15 view regression');req(c.execute('SELECT COUNT_BIG(*) FROM '+EU_TABLE+' e JOIN wds.unrae_registration_observations o ON e.source_id=o.source_id AND e.cell_id=o.cell_id').fetchone()[0]==0,'R15 EU/domestic collisions')
  audit15();conn.commit();chosen=r15facts[0]['cell_id']
  for assignment in ("value=NULL","geo='DE'","source_snapshot_sha256=REPLICATE('0',64)"):
   rejected=False
   try:c.execute('UPDATE wds.unrae_registration_observations SET '+assignment+' WHERE source_id=? AND cell_id=?',SID,chosen)
   except pyodbc.Error as exc:req('547' in str(exc),'unexpected R15 constraint error');rejected=True
   finally:conn.rollback()
   req(rejected,'R15 negative accepted '+assignment);audit15();conn.commit()
  proof.update(r15_positions=985,r15_new_snapshots=0,r15_sql_aggregates=len(act15),r15_flags=flags15,r15_scopes=R15_SCOPES,r15_negative_checks=3,r15_full_post_load_regression=True,r15_schema_change=False,domestic_positions=63375,european_positions=255,combined_positions=63630,combined_snapshots=229,lineage_rows=63375,r15_exports=EXPECTED_R15,r14_runner_sha256=R14_RUNNER_PIN)
  # R16: reused source identities; no new provenance rows.
  proof['r16']={}
  for table,fields,prior,new in [('wds.source_snapshots',provfields,prov(meta15),[]),('wds.unrae_report_snapshots',META_FIELDS,meta15,[]),('wds.unrae_registration_observations',FIELDS,facts15,r16facts)]:
   a=load(table,fields,prior,new);b=load(table,fields,prior,new);req((a,b)==(len(new),0),'R16 idempotence '+table);proof['r16'][table]={'first_load':a,'second_load':b,'combined':len(prior+new),'exact_readback_twice':True};print('R16_SQL_PASS',table,a,b,flush=True)
  facts16=facts15+r16facts;meta16=meta15
  req(c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN wds.unrae_report_snapshots r ON r.source_id=o.source_id AND r.snapshot_sha256=o.source_snapshot_sha256 JOIN wds.source_snapshots s ON s.source_id=r.source_id AND s.snapshot_sha256=r.snapshot_sha256 WHERE o.source_id=?',SID).fetchone()[0]==64169,'R16 lineage')
  c.execute('CREATE TABLE #r16_ids (cell_id CHAR(64) COLLATE DATABASE_DEFAULT PRIMARY KEY)');c.executemany('INSERT INTO #r16_ids VALUES (?)',[(r['cell_id'],) for r in r16facts]);ag16=collections.defaultdict(list)
  for r in r16facts:ag16[(r['source_snapshot_sha256'],r['table_key'],r['metric'])].append(r['value'])
  exp16={(*k,len(v),sum(v)) for k,v in ag16.items()};act16={tuple(r) for r in c.execute('SELECT o.source_snapshot_sha256,o.table_key,o.metric,COUNT_BIG(*),SUM(o.value) FROM wds.unrae_registration_observations o JOIN #r16_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.source_snapshot_sha256,o.table_key,o.metric',SID)};req(act16==exp16 and len(act16)==112,'R16 aggregate reconciliation')
  flags16={f:c.execute("SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r16_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? AND CHARINDEX(?,';'+o.quality_flag+';')>0",SID,';'+f+';').fetchone()[0] for f in R16_FLAGS};req(flags16==R16_FLAGS,'R16 semantic flags')
  scopes16={tuple(r) for r in c.execute('SELECT o.market_scope,COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN #r16_ids i ON i.cell_id=o.cell_id WHERE o.source_id=? GROUP BY o.market_scope',SID)};req(scopes16==set(R16_SCOPES.items()),'R16 scopes')
  def audit16():
   audit('wds.unrae_registration_observations',FIELDS,facts16);audit('wds.unrae_report_snapshots',META_FIELDS,meta16);audit('wds.source_snapshots',provfields,prov(meta16));audit(EU_TABLE,EU_FIELDS,rows);req(getview()==expectedview,'R16 view regression');req(c.execute('SELECT COUNT_BIG(*) FROM '+EU_TABLE+' e JOIN wds.unrae_registration_observations o ON e.source_id=o.source_id AND e.cell_id=o.cell_id').fetchone()[0]==0,'R16 EU/domestic collisions')
  audit16();conn.commit();chosen=r16facts[0]['cell_id']
  for assignment in ("value=NULL","geo='DE'","source_snapshot_sha256=REPLICATE('0',64)"):
   rejected=False
   try:c.execute('UPDATE wds.unrae_registration_observations SET '+assignment+' WHERE source_id=? AND cell_id=?',SID,chosen)
   except pyodbc.Error as exc:req('547' in str(exc),'unexpected R16 constraint error');rejected=True
   finally:conn.rollback()
   req(rejected,'R16 negative accepted '+assignment);audit16();conn.commit()
  proof.update(r16_positions=794,r16_new_snapshots=0,r16_sql_aggregates=len(act16),r16_flags=flags16,r16_scopes=R16_SCOPES,r16_negative_checks=3,r16_full_post_load_regression=True,r16_schema_change=False,domestic_positions=64169,european_positions=255,combined_positions=64424,combined_snapshots=229,lineage_rows=64169,r16_exports=EXPECTED_R16,r15_runner_sha256=R15_RUNNER_PIN)
  return proof
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:command('docker','rm','-f',name,check=False)

def main():
 a=argparse.ArgumentParser();a.add_argument('--data',type=Path,required=True);a.add_argument('--preflight-only',action='store_true');q=a.parse_args();d=preflight_r16(q.data)
 if not q.preflight_only:
  proof=sql(*d);jsonwrite(q.data/'sql_integration_evidence.json',proof);print('UNRAE_R16_SQL_PASS',json.dumps(proof),flush=True)
if __name__=='__main__':main()
