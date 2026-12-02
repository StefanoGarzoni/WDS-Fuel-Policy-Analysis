#!/usr/bin/env python3
"""One disposable SQL Server gate; exact baseline + supplement, no production deployment."""
import argparse,csv,datetime as dt,itertools,json,os,re,secrets,subprocess,time
from collections import Counter
from decimal import Decimal as D
from pathlib import Path
from normalize_supplement import normalize,req,digest,sha,js,BASE,SID,SF,DF,CF,ARCHIVE,RESIDUAL
AFF='ELECTRIC_MOBILITY__VEHICLE_AFFORDABILITY'
CAT='01-data-collection/electric-mobility'
TREND=CAT+'/global-ev-trends';PRICE=CAT+'/vehicle-affordability'
ANNUAL='source_id source_snapshot_sha256 locator format edition section source_page source_row source_column region category parameter mode powertrain year unit aggregate_group original_value value bbox_json'.split()
CHART='source_id source_snapshot_sha256 chart_id title source_url unit_label credit credit_url attributes_json native_csv native_options'.split()
CHART_CELLS='source_id source_snapshot_sha256 representation source_row source_column component row_label series_label axis_index axis_title panel_label period_label time_status state original_token value point_json'.split()
TYPES={**{k:'nvarchar(512)' for k in set(SF+DF+CF+ANNUAL+CHART+CHART_CELLS)},'source_id':'varchar(64)','snapshot_sha256':'char(64)','source_snapshot_sha256':'char(64)','raw_file_path':'nvarchar(500)','retrieved_at':'datetime2(0)','published_at':'datetime2(0)','document_kind':'varchar(16)','scope':'varchar(32)','source_url':'nvarchar(1000)','metadata_json':'nvarchar(max)','context_json':'nvarchar(max)','attributes_json':'nvarchar(max)','native_csv':'nvarchar(max)','native_options':'nvarchar(max)','point_json':'nvarchar(max)','credit':'nvarchar(1000)','credit_url':'nvarchar(1000)','locator':'varchar(128)','representation':'varchar(20)','cell_state':'varchar(24)','format':'varchar(8)','component':'varchar(16)','time_status':'varchar(16)','state':'varchar(20)','value':'decimal(38,23)',**{k:'int' for k in ('edition','observation_year','year','source_page','source_row','source_column','axis_index')}}
DDL_PINS={'001_provenance.sql':'d8f7917a8c18a14b456273b6415e251076daae023ea291641eed1089be7f64e7','043_iea_ev_observations.sql':'f7423640e3689e5f569d3e8a471b69a0425bf352cbc958865019d155acbed8ad','045_iea_affordability.sql':'e26eb2309e6eec2375824e66cdfec498dfadfa82c298e06ede9e86c9728dfd5e'}
PINS={'iea_observations.csv':'7ba1f7959e57db876a4fda8c34d7b7f6fa56f71b7b2d551da1a2605c4c02b3e9','iea_snapshots.csv':'f7c5465d4f96928fc67a47ef1ed6076f368b2b5a7f457e0c94d5c888a080605c','affordability_annual.csv':'42089ced00eb5808c8bb29edd5b2b8f0a07dd732366264eec32e790bd6cf9523','affordability_chart_cells.csv':'090398098d74b023fbb206064947781f1060b6b9f9955e3f7403d2721785f8a6','affordability_charts.csv':'a7249b63a7a222e1a057892373bc9f79d8cd6a7f834ee35abbfd8b14d503f86f','affordability_snapshots.csv':'b1d30c79d7eda2b76f2ff66043870df72e245a062ba7c305340d16bb60ba7852'}
VIEWS={'v_iea_ev_2026_canonical':26778,'v_iea_ev_historical':25512,'v_iea_ev_projections':1261,'v_iea_ev_legacy':3615,'v_iea_affordability_annual':26007,'v_iea_affordability_price_means':3072,'v_iea_chart_numeric_positions':1346}
KEY_S=['source_id','snapshot_sha256'];KEY_D=['source_id','source_snapshot_sha256'];KEY_F=KEY_D+['locator'];KEY_C=KEY_D+['representation','source_row','source_column','component']

def command(*args,env=None):
 r=subprocess.run(args,capture_output=True,text=True,encoding='utf8',errors='replace',env=env);req(r.returncode==0,'command failed '+args[0]+': '+r.stderr);return r.stdout.strip()
def csv_rows(p,fields,pin=None):
 if pin:req(digest(p)==pin,'CSV pin '+p.name)
 csv.field_size_limit(20_000_000);rows=[]
 with p.open(encoding='utf8',newline='') as f:
  rr=csv.DictReader(f);req(rr.fieldnames==fields,'header '+p.name)
  for r in rr:
   req(None not in r and None not in r.values(),'row shape');vals=[]
   for k in fields:
    v=r[k];t=TYPES[k]
    if t=='int':v=int(v) if v else None
    elif t.startswith('decimal'):v=D(v) if v else None
    elif t.startswith('datetime'):v=dt.datetime.fromisoformat(v) if v else None
    vals.append(v)
   rows.append(tuple(vals))
 return rows
def decimal_wire(value):
 # SQL Server decimal accepts fixed-point text, not scientific notation.
 # No float conversion or Decimal arithmetic subject to context rounding.
 req(isinstance(value,D) and value.is_finite(),'non-finite or non-Decimal value')
 if value.is_zero():return '0'
 digits=value.as_tuple().digits;scale=value.as_tuple().exponent
 # Insignificant trailing zeros may be removed for representability only.
 while digits and digits[-1]==0:digits=digits[:-1];scale+=1
 req(scale>=-23 and len(digits)+scale<=15,'value outside decimal(38,23): '+str(value))
 token=format(value,'f')
 req(re.fullmatch(r'-?[0-9]+(?:\.[0-9]+)?',token) is not None and D(token)==value,'lossless fixed-point wire')
 return token

def wire_default(value):
 if isinstance(value,D):return decimal_wire(value)
 if isinstance(value,dt.datetime):return value.isoformat(sep=' ')
 raise TypeError('unsupported SQL JSON type: '+type(value).__name__)

def encode_batch(fields,rows):
 return json.dumps([dict(zip(fields,r)) for r in rows],default=wire_default,ensure_ascii=False,allow_nan=False)

def wire_preflight(groups):
 numeric=exponents=0
 for table,fields,rows in groups:
  if 'value' not in fields:continue
  ix=fields.index('value');n=e=0
  for row in rows:
   v=row[ix]
   if v is not None:
    decimal_wire(v);n+=1;e+=('e' in str(v).lower())
  numeric+=n;exponents+=e
  print('SQL_DECIMAL_WIRE_PREFLIGHT',table,json.dumps({'numeric':n,'scientific_tokens_converted':e}),flush=True)
 return {'numeric_values':numeric,'scientific_tokens_converted':exponents,'fixed_point_exact':True}

def ordering(fields,keys,rows):
 ix=[fields.index(k) for k in keys];result=sorted(rows,key=lambda r:tuple(r[i] for i in ix));req(len({tuple(r[i] for i in ix) for r in rows})==len(rows),'duplicate primary key');return result
def readback(c,table,fields,keys,rows):
 expected=ordering(fields,keys,rows);sql='SELECT '+','.join('['+k+']' for k in fields)+' FROM '+table+' ORDER BY '+','.join('['+k+']' for k in keys);sentinel=object();n=0
 for a,b in itertools.zip_longest(expected,c.execute(sql),fillvalue=sentinel):
  req(a is not sentinel and b is not sentinel and a==tuple(b),f'exact readback {table} at {n}');n+=1
 return n
def insert(c,table,fields,keys,rows):
 cols=','.join('['+k+']' for k in fields);types=','.join(f"[{k}] {TYPES[k]} '$.{k}'" for k in fields);join=' AND '.join(f't.[{k}]=s.[{k}]' for k in keys)
 sql=f"INSERT INTO {table} ({cols}) SELECT {','.join('s.['+k+']' for k in fields)} FROM OPENJSON(CAST(? AS nvarchar(max))) WITH ({types}) s WHERE NOT EXISTS(SELECT 1 FROM {table} t WHERE {join})"
 for start in range(0,len(rows),500):
  batch=rows[start:start+500];payload=encode_batch(fields,batch)
  try:c.execute(sql,payload)
  except Exception:
   # Report bounded source coordinates, not a full data dump. Preserve failure.
   ix=[fields.index(k) for k in keys]
   print('SQL_INSERT_FAILED',table,'batch_start',start,'batch_size',len(batch),'first_key',repr(tuple(batch[0][i] for i in ix)),'last_key',repr(tuple(batch[-1][i] for i in ix)),flush=True)
   raise
def load(c,conn,table,fields,keys,rows,expected_before=None):
 expected=rows if expected_before is None else expected_before+rows;counts=[]
 for i in (0,1):
  before=c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0];insert(c,table,fields,keys,rows);n=readback(c,table,fields,keys,expected);req(n==len(expected) and n-before==(len(rows) if i==0 else 0),'idempotency '+table);conn.commit();counts.append(n-before)
 print('SQL_LOAD_PASS',table,counts,flush=True);return {'first_load':counts[0],'second_load':counts[1],'exact_all_fields_twice':True}
def apply(c,conn,paths):
 for p in paths:
  for b in p.read_text(encoding='utf8').replace('\r\n','\n').split('\nGO\n'):
   if b.strip():c.execute(b)
 conn.commit()
def old_views(c):
 out={}
 for v,n in VIEWS.items():
  out[v]=Counter(tuple(x) for x in c.execute('SELECT * FROM wds.'+v));req(sum(out[v].values())==n,'baseline view '+v)
 return out

def check_native_domain(snaps,docs,facts):
 # Full physical period census, not an assumption based on the edition title.
 dc=[dict(zip(DF,row)) for row in docs];fc=[dict(zip(CF,row)) for row in facts]
 sk={(r[0],r[1]) for r in snaps};dk={(r['source_id'],r['source_snapshot_sha256']) for r in dc}
 req(len(sk)==len(snaps) and len(dk)==len(dc) and sk==dk,'supplement snapshot/document identity')
 req(len({(r['source_id'],r['source_snapshot_sha256'],r['locator']) for r in fc})==len(fc),'supplement primary keys')
 req(all((r['source_id'],r['source_snapshot_sha256']) in dk for r in fc),'supplement document foreign keys')
 periods=Counter((r['category'],r['observation_year']) for r in fc if r['representation']=='workbook')
 expected_projection={2020:281,2021:296,2022:293,2023:289,2024:315,2030:346}
 req({y:n for (cat,y),n in periods.items() if cat=='Projection-STEPS'}==expected_projection,'2025 projection native year census')
 req(sum(n for (cat,y),n in periods.items() if cat=='Historical' and y is not None and 2010<=y<=2024)==14616 and sum(periods.values())==16436,'2025 historical native year census')
 print('IEA_NATIVE_PERIOD_PREFLIGHT_PASS',json.dumps({'workbook':16436,'projection_year_counts':expected_projection,'cells':len(fc),'documents':len(dc)},sort_keys=True),flush=True)
 return expected_projection

def sql_constraint_preflight(c,conn,table,fields,keys,rows):
 # Use the actual SQL Server column types and actual CHECK predicates of the new DDL.
 # No disabled constraints on canonical tables; the staging table is temporary and empty initially.
 temp='#wds_iea_constraint_stage';cols=','.join('['+k+']' for k in fields)
 c.execute('SELECT TOP (0) '+cols+' INTO '+temp+' FROM '+table)
 insert(c,temp,fields,keys,rows)
 req(readback(c,temp,fields,keys,rows)==len(rows),'SQL typed staging exact readback '+table)
 definitions=list(c.execute('SELECT name,definition FROM sys.check_constraints WHERE parent_object_id=OBJECT_ID(?) ORDER BY name',table))
 req(len(definitions)==(3 if table.endswith('_documents') else 4),'unexpected CHECK inventory '+table)
 checked={}
 for name,definition in definitions:
  # CHECK rejects FALSE; UNKNOWN is accepted by SQL Server but not our explicit native domain.
  condition='CASE WHEN ('+definition+') THEN 1 ELSE 0 END=0'
  n=c.execute('SELECT COUNT_BIG(*) FROM '+temp+' WHERE '+condition).fetchone()[0]
  if n:
   sample=[tuple(x) for x in c.execute('SELECT TOP(10) '+','.join('['+k+']' for k in keys)+' FROM '+temp+' WHERE '+condition+' ORDER BY '+','.join('['+k+']' for k in keys))]
   print('SQL_CONSTRAINT_PREFLIGHT_FAILED',table,name,n,repr(sample),flush=True)
  checked[name]=int(n)
 req(not any(checked.values()),'native constraints '+table+' '+repr(checked))
 c.execute('DROP TABLE '+temp);conn.commit()
 print('SQL_CONSTRAINT_PREFLIGHT_PASS',table,len(rows),json.dumps(checked,sort_keys=True),flush=True)
 return {'rows':len(rows),'exact_typed_readback':True,'violations':checked}

def gate(candidate,repo,ddl_path):
 import pyodbc
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18');req(command('docker','info','--format','{{.OSType}}')=='linux','Docker Linux');req(command('git','-C',str(repo),'rev-parse','HEAD')==BASE,'baseline checkout pin')
 schema=repo/'01-data-collection/database/schema';ddl=[schema/k for k in DDL_PINS]
 for p in ddl:req(sha(p.read_bytes().replace(b'\r\n',b'\n'))==DDL_PINS[p.name],'DDL pin '+p.name)
 tr=repo/TREND/'processed';pr=repo/PRICE/'processed';base_s=csv_rows(tr/'iea_snapshots.csv',SF,PINS['iea_snapshots.csv'])+csv_rows(pr/'affordability_snapshots.csv',SF,PINS['affordability_snapshots.csv']);annual=csv_rows(tr/'iea_observations.csv',ANNUAL,PINS['iea_observations.csv'])+csv_rows(pr/'affordability_annual.csv',ANNUAL,PINS['affordability_annual.csv']);chart=csv_rows(pr/'affordability_charts.csv',CHART,PINS['affordability_charts.csv']);chart_cells=csv_rows(pr/'affordability_chart_cells.csv',CHART_CELLS,PINS['affordability_chart_cells.csv'])
 req([len(x) for x in (base_s,annual,chart,chart_cells)]==[41,108874,33,1551],'baseline source census')
 snaps=csv_rows(candidate/'supplement_snapshots.csv',SF);docs=csv_rows(candidate/'supplement_documents.csv',DF);facts=csv_rows(candidate/'supplement_cells.csv',CF);q=json.loads((candidate/'supplement_qa.json').read_bytes());req([len(snaps),len(docs),len(facts)]==[176,176,35051],'supplement census')
 projection_year_counts=check_native_domain(snaps,docs,facts)
 wire_proof=wire_preflight([('baseline_annual',ANNUAL,annual),('baseline_chart_cells',CHART_CELLS,chart_cells),('supplement_cells',CF,facts)])
 image='mcr.microsoft.com/mssql/server:2022-latest';name='wds-iea-supplement-'+secrets.token_hex(5);pwd='Wds!Iea9'+secrets.token_urlsafe(24);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;started=False;admin=conn=None
 try:
  command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True
  port=command('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for _ in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  req(admin is not None,'SQL startup');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();req(major==16 and 'Developer' in edition,'SQL version')
  admin.cursor().execute('CREATE DATABASE WDS_IEA_SUPPLEMENT_TEST');admin.close();admin=None;conn=connect('WDS_IEA_SUPPLEMENT_TEST',False);c=conn.cursor();c.execute('SET XACT_ABORT ON');c.execute('SET NOCOUNT ON')
  # Exercise the actual SQL Server OPENJSON conversion using the offending notation's
  # exact fixed-point equivalent, signed values, boundaries, and missing values.
  probe=[D('9.9999999999999995E-7'),D('1E-23'),D('-1E-23'),D('999999999999999.99999999999999999999999'),D('0E-23'),None]
  got=[r[0] for r in c.execute("SELECT v.[value] FROM OPENJSON(CAST(? AS nvarchar(max))) a CROSS APPLY OPENJSON(a.[value]) WITH ([value] decimal(38,23) '$.value') v ORDER BY CONVERT(int,a.[key])",encode_batch(['value'],[(v,) for v in probe]))]
  req(got==probe,'actual SQL decimal wire probe');print('SQL_DECIMAL_WIRE_PROBE_PASS',len(probe),flush=True)
  wire_proof['sql_probe_cases']=len(probe)
  apply(c,conn,ddl)
  c.execute('INSERT INTO wds.data_sources VALUES (?,?,?,?)',SID,'electric-mobility','global-ev-trends','https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer');c.execute('INSERT INTO wds.data_sources VALUES (?,?,?,?)',AFF,'electric-mobility','vehicle-affordability','https://www.iea.org/reports/global-ev-outlook-2026');conn.commit()
  proof={};bs='wds.source_snapshots';ba='wds.iea_ev_observations';bd='wds.iea_chart_documents';bc='wds.iea_chart_observations';nd='wds.iea_trend_supplement_documents';nf='wds.iea_trend_supplement_cells'
  def old_view_definitions():
   return {v:c.execute('SELECT OBJECT_DEFINITION(OBJECT_ID(?))','wds.'+v).fetchone()[0] for v in VIEWS}
  baseline_view_definitions=old_view_definitions();req(all(baseline_view_definitions.values()),'baseline view definitions present')
  apply(c,conn,[ddl_path]);apply(c,conn,[ddl_path]);req(old_view_definitions()==baseline_view_definitions,'baseline view definitions unchanged');constraint_proof={'documents':sql_constraint_preflight(c,conn,nd,DF,KEY_D,docs),'cells':sql_constraint_preflight(c,conn,nf,CF,KEY_F,facts)}
  for key,table,fields,keys,rows in [('baseline_snapshots',bs,SF,KEY_S,base_s),('baseline_annual',ba,ANNUAL,KEY_F,annual),('baseline_chart_documents',bd,CHART,KEY_D,chart),('baseline_chart_cells',bc,CHART_CELLS,KEY_C,chart_cells)]:proof[key]=load(c,conn,table,fields,keys,rows)
  before=old_views(c);proof['new_snapshots']=load(c,conn,bs,SF,KEY_S,snaps,base_s);proof['new_documents']=load(c,conn,nd,DF,KEY_D,docs);proof['new_cells']=load(c,conn,nf,CF,KEY_F,facts)
  req(old_views(c)==before,'baseline view full regression')
  states=dict((r[0],r[1]) for r in c.execute('SELECT cell_state,COUNT_BIG(*) FROM '+nf+' GROUP BY cell_state'));req(states==q['states'],'SQL state census')
  reps=dict((r[0],r[1]) for r in c.execute('SELECT representation,COUNT_BIG(*) FROM '+nf+' GROUP BY representation'));req(reps==q['by_representation'],'SQL representation census')
  actual=tuple(c.execute('SELECT SUM(CASE WHEN value<0 THEN 1 ELSE 0 END),SUM(CASE WHEN value=0 THEN 1 ELSE 0 END) FROM '+nf).fetchone());req(actual==(q['numeric_negative'],q['numeric_zero']),'signed/zero census')
  counts={v:c.execute('SELECT COUNT_BIG(*) FROM wds.'+v).fetchone()[0] for v in ['v_iea_ev_2025_vintage','v_iea_ev_legacy_supplement','v_iea_ev_model_assumptions','v_iea_ev_periodic_supplement','v_iea_trend_chart_native_positions']}
  expected_charts=sum(p['positions'] for p in q['charts']['profiles'] if p['scope']=='trend_native_chart');req(counts=={'v_iea_ev_2025_vintage':16424,'v_iea_ev_legacy_supplement':5282,'v_iea_ev_model_assumptions':54,'v_iea_ev_periodic_supplement':12,'v_iea_trend_chart_native_positions':expected_charts},'new view counts')
  # Independent SQL exact-label cross-vintage comparison; no source value is replaced.
  pairs=tuple(c.execute("""SELECT COUNT_BIG(*),SUM(CASE WHEN a.value<>b.value THEN 1 ELSE 0 END),SUM(CASE WHEN a.region IN ('Italy','Germany','France','Spain') THEN 1 ELSE 0 END),SUM(CASE WHEN a.region IN ('Italy','Germany','France','Spain') AND a.value<>b.value THEN 1 ELSE 0 END) FROM wds.v_iea_ev_2025_vintage a JOIN wds.v_iea_ev_2026_canonical b ON a.region=b.region AND a.category=b.category AND a.parameter=b.parameter AND a.mode=b.mode AND a.powertrain=b.powertrain AND a.observation_year=b.[year] AND a.unit=b.unit WHERE a.category='Historical'""").fetchone());req(pairs==(10904,2152,1338,276),'cross-vintage SQL comparisons')
  req(c.execute('SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'trusted FK')
  req(c.execute('SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'trusted CHECK')
  conn.commit();target=tuple(c.execute(f"SELECT TOP(1) source_snapshot_sha256,locator FROM {nf} WHERE representation='workbook' ORDER BY locator").fetchone());pred=' WHERE source_snapshot_sha256=? AND locator=?';negatives=[("cell_state='blank'",'CK_iea_trend_supp_cell_state'),('value=-1','CK_iea_trend_supp_cell_sign'),("category='Estimate'",'CK_iea_trend_supp_cell_period'),("category='Projection-STEPS',observation_year=2029",'CK_iea_trend_supp_cell_period'),("context_json='not-json'",'CK_iea_trend_supp_cell_json'),("source_snapshot_sha256='"+'a'*64+"'",'FK_iea_trend_supp_cell_document')]
  for change,constraint in negatives:
   rejected=False
   try:c.execute('UPDATE '+nf+' SET '+change+pred,*target)
   except pyodbc.Error as e:rejected=constraint in str(e)
   finally:conn.rollback()
   req(rejected,'negative rollback '+constraint)
  # Full readback of all seven logical load groups after rollback, with both baseline datasets present.
  for table,fields,keys,rows in [(bs,SF,KEY_S,base_s+snaps),(ba,ANNUAL,KEY_F,annual),(bd,CHART,KEY_D,chart),(bc,CHART_CELLS,KEY_C,chart_cells),(nd,DF,KEY_D,docs),(nf,CF,KEY_F,facts)]:req(readback(c,table,fields,keys,rows)==len(rows),'post-rollback '+table)
  req(old_views(c)==before,'post-rollback view regression')
  result={'stage':'real_sql_evidence_pending_S09_review','baseline':BASE,'server_version':version,'server_edition':edition,'image_id':command('docker','image','inspect',image,'--format','{{.Id}}'),'persistent_database':False,'tables':proof,'checks':{'decimal_wire':wire_proof,'constraint_preflight':constraint_proof,'projection_year_counts':projection_year_counts,'old_views_exact_regression':VIEWS,'new_views':counts,'cross_vintage_pairs':list(pairs),'states':states,'representations':reps,'negative_numeric':actual[0],'zero_numeric':actual[1],'negative_rollbacks':len(negatives),'foreign_keys_trusted':True,'check_constraints_trusted':True,'old_view_definitions_unchanged':True,'post_rollback_exact_all_tables':True},'candidate_manifest_sha256':digest(candidate/'candidate_manifest.json'),'ddl_sha256':{x.name:sha(x.read_bytes().replace(b'\r\n',b'\n')) for x in ddl+[ddl_path]},'runner_sha256':digest(Path(__file__)),'normalizer_sha256':digest(Path(__file__).with_name('normalize_supplement.py')),'first_archive_sha256':ARCHIVE,'residual_archive_sha256':RESIDUAL}
  js(candidate/'sql_evidence.json',result);print('IEA_SUPPLEMENT_SQL_PASS',json.dumps(result,sort_keys=True),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)

def main():
 p=argparse.ArgumentParser();p.add_argument('--first',type=Path,required=True);p.add_argument('--residual',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--expected',type=Path,required=True);p.add_argument('--repo',type=Path);p.add_argument('--ddl',type=Path,default=Path(__file__).with_name('065_iea_trend_supplement.sql'));p.add_argument('--sql',action='store_true');a=p.parse_args();normalize(a.first,a.residual,a.out);req((a.out/'candidate_manifest.json').read_bytes()==a.expected.read_bytes(),'frozen candidate manifest mismatch')
 if a.sql:req(a.repo is not None,'repo required');gate(a.out,a.repo,a.ddl)
if __name__=='__main__':main()
