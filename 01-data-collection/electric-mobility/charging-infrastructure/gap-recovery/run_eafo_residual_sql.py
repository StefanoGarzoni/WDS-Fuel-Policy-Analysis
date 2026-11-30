#!/usr/bin/env python3
"""Joint certified R1/R2 + R3 + residual selected source test; disposable SQL Server."""
import argparse,collections,datetime as dt,decimal,hashlib,json,os,secrets,subprocess,sys,time
from pathlib import Path
from normalize_eafo_extension import run as normalize_new,require,sha,D,SID
from normalize_eafo_residual import run as normalize_residual
HERE=Path(__file__).resolve().parent
EXPECTED={'eafo_r3_documents.csv':'cb13110137a838d9da7ff7cf1899be10a58fb4546882c1a4f42579bbf452ac76','eafo_r3_observations.csv':'36b1524c01234938530d8a2817bfdaefbda87de4501dc6f9847c1ef7df8785d2','eafo_r3_normalization_qa.json':'688ff2ce2ee67da811200619b18d5723bc5db3ecc3d23195a4601aa0277e3ddb'}
R3='WDS_EAFO_GAP_R3_20261130-105407.zip';R4='WDS_EAFO_GAP_R4_20261130-111159-bdce7fdc.zip'
BASE=['WDS_EAFO_20261127_140004.zip','WDS_EAFO_RECOVERY_20261127_140923.zip']
DDL_NAME='046_eafo_companion_precision.sql'
def jsonval(v):
 if isinstance(v,D):return format(v,'f')
 if isinstance(v,dt.datetime):return v.isoformat()
 raise TypeError(type(v).__name__)
def getrows(c,table,fields,keys):
 columns=','.join('['+k+']' for k in fields)
 return {tuple(r[list(fields).index(k)] for k in keys):tuple(r) for r in c.execute('SELECT '+columns+' FROM '+table)}
def verify_rows(c,table,fields,keys,rows,typed):
 expect={tuple(x[k] for k in keys):tuple(x.values()) for x in (typed(r,fields) for r in rows)}
 require(len(expect)==len(rows) and getrows(c,table,fields,keys)==expect,'exact readback '+table)
def add(c,conn,table,fields,keys,old,new,typed):
 rows=[typed(r,fields) for r in new];expected=len(old)+len(new);columns=','.join('['+k+']' for k in fields);schema=','.join(f'[{k}] {v} \'$.{k}\'' for k,v in fields.items());join=' AND '.join(f't.[{k}]=s.[{k}]' for k in keys);counts=[]
 for passno in (1,2):
  before=c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0]
  for j in range(0,len(rows),500):
   c.execute(f'INSERT INTO {table} ({columns}) SELECT {",".join("s.["+k+"]" for k in fields)} FROM OPENJSON(CAST(? AS nvarchar(max))) WITH ({schema}) s WHERE NOT EXISTS (SELECT 1 FROM {table} t WHERE {join})',json.dumps(rows[j:j+500],ensure_ascii=False,default=jsonval))
  verify_rows(c,table,fields,keys,old+new,typed);after=c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0];require(after==expected and after-before==(len(new) if passno==1 else 0),'idempotency '+table);counts.append(after-before);conn.commit()
 print('EXTENSION_SQL_LOAD_PASS',table,counts,flush=True)
 return {'first_load':counts[0],'second_load':counts[1],'combined_count':expected,'all_fields_verified_twice':True}
def compare(old,new):
 quarter=collections.defaultdict(dict)
 for r in old:
  if r['metric']=='recharging_points' and r['frequency']=='quarter' and r['series_label'] in ('AC','DC'):
   k=(r['geography'],r['period_label']);require(r['series_label'] not in quarter[k],'duplicate old quarter');quarter[k][r['series_label']]=D(r['value']) if r['value'] else None
 require(len(quarter)==952,'quarter census')
 sums=collections.defaultdict(list)
 for r in new:
  if r['metric']=='recharging_points_power_class' and r['period_label']!='2026':sums[r['geography'],r['period_label']].append(D(r['value']))
 pairs=[]
 for (g,y),vs in sorted(sums.items()):
  q=quarter.get((g,y+' Q4'),{});a=q.get('AC');d=q.get('DC');total=a+d if a is not None and d is not None else None
  pairs.append(dict(geography=g,year=y,workbook_present_class_rows=len(vs),workbook_sum=str(sum(vs)),quarterly_total=None if total is None else str(total),residual=None if total is None else str(sum(vs)-total),scope='retrospective different publication vintages; missing class rows not zero'))
 power=[]
 for r in new:
  if r['metric']=='recharging_points' and r['period_label']=='2024 Q1':
   q=quarter.get((r['geography'],'2024 Q1'),{});a=q.get('AC');d=q.get('DC');total=a+d if a is not None and d is not None else None
   power.append(dict(geography=r['geography'],published_points=r['value'],prior_quarter_total=None if total is None else str(total),residual=None if total is None else str(D(r['value'])-total)))
 return pairs,power

def main():
 a=argparse.ArgumentParser();a.add_argument('--repo',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--ddl',type=Path,required=True);a.add_argument('--preflight-only',action='store_true');q=a.parse_args();repo=q.repo.resolve();dataset=repo/'01-data-collection/electric-mobility/charging-infrastructure';schema=repo/'01-data-collection/database/schema';sys.path.insert(0,str(dataset));import run_eafo_sql_local as b
 q.out.mkdir(parents=True,exist_ok=False);old_dir=q.out/'base';new_dir=q.out/'extension';raw=dataset/'raw';b.run([raw/n for n in BASE],old_dir);normalize_new(raw/R3,raw/R4,new_dir)
 require(all(sha((old_dir/n).read_bytes())==h for n,h in b.EXPECTED.items()),'baseline replay mismatch');require(all(sha((new_dir/n).read_bytes())==h for n,h in EXPECTED.items()),'extension replay mismatch');contract_path=HERE/'extension_contract.json';contract_path=contract_path if contract_path.is_file() else HERE/'recovery_20261130/extension_contract.json';contract=json.loads(contract_path.read_text(encoding='utf8'));require(sha(q.ddl.read_bytes().replace(b'\r\n',b'\n'))==contract['ddl_sha256'],'candidate DDL mismatch')
 require(sha((HERE/'normalize_eafo_extension.py').read_bytes())==contract['normalizer_sha256'],'normalizer hash mismatch');require(sha((HERE/'profile_eafo_r3.py').read_bytes())==contract['profile_sha256'],'profile hash mismatch')
 ddls=[schema/n for n in ('001_provenance.sql','039_charging_infrastructure.sql','040_charging_infrastructure_views.sql')];require(all(sha(x.read_bytes().replace(b'\r\n',b'\n'))==b.DDL_SHA256[x.name] for x in ddls),'baseline DDL mismatch')
 docs=b.read(old_dir/'eafo_documents.csv');facts=b.read(old_dir/'eafo_observations.csv');nd=b.read(new_dir/'eafo_r3_documents.csv');nf=b.read(new_dir/'eafo_r3_observations.csv');core=[r for r in facts if not r['metric'].startswith('companion_')];comp=[r for r in facts if r['metric'].startswith('companion_')];nc=[r for r in nf if not r['metric'].startswith('companion_')];ncomp=[r for r in nf if r['metric'].startswith('companion_')]
 def provenance(rows):
  p={}
  for r in rows:
   t=dt.datetime.fromisoformat(r['retrieved_utc']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat() if r['retrieved_utc'] else None
   p.setdefault(r['snapshot_sha256'],dict(source_id=SID,snapshot_sha256=r['snapshot_sha256'],raw_file_path=r['archive_name']+'!'+r['object_path'],retrieved_at=t,published_at=None))
  return list(p.values())
 prov=provenance(docs);np=provenance(nd);require(not {r['snapshot_sha256'] for r in prov}&{r['snapshot_sha256'] for r in np},'snapshot overlap');require(not {r['document_id'] for r in docs}&{r['document_id'] for r in nd},'doc overlap')
 require(tuple(map(len,[prov,docs,core,comp,np,nd,nc,ncomp]))==(436,470,10527,1056,5,5,1514,4327),'scope census')
 precise=dict(b.FACT,value='decimal(38,20)')
 resdir=q.out/'residual';normalize_residual(raw/R3,resdir)
 rc=json.loads((HERE/'recovery_20261130/residual_contract.json').read_text(encoding='utf8'));require(sha((HERE/'normalize_eafo_residual.py').read_bytes())==rc['normalizer_sha256'],'residual normalizer hash');require(sha(Path(__file__).read_bytes())==rc['runner_sha256'],'residual runner hash');require(all(sha((resdir/n).read_bytes())==h for n,h in rc['exports'].items()),'residual replay mismatch')
 rd=b.read(resdir/'eafo_residual_documents.csv');rf=b.read(resdir/'eafo_residual_observations.csv');rp=provenance(rd);ri=[r for r in rf if not r['metric'].startswith('companion_')];rcomp=[r for r in rf if r['metric'].startswith('companion_')]
 require(tuple(map(len,[rp,rd,ri,rcomp]))==(8,8,121,15),'residual census');require(not {r['snapshot_sha256'] for r in rp}&{r['snapshot_sha256'] for r in prov+np},'residual snapshot overlap');require(not {r['document_id'] for r in rd}&{r['document_id'] for r in docs+nd},'residual document overlap')
 for rows,fields in [(rp,b.PROV),(rd,b.DOC),(ri,b.FACT),(rcomp,precise)]:
  for r in rows:b.typed(r,fields)
 for r in ri:require(D(r['value'])==D(r['value']).quantize(D('.0001')),'residual core precision')
 ws=collections.defaultdict(D)
 for r in nc:
  if r['metric']=='recharging_points_power_class' and r['period_label']=='2025':ws[r['geography']]+=D(r['value'])
 pdf={r['geography']:D(r['value']) for r in ri if r['row_no']=='30' and r['metric']=='recharging_points' and r['period_label']=='2025'};require(len(pdf)==27 and pdf==dict(ws),'2025 printed totals vs workbook')
 inventory=json.loads((resdir/'eafo_residual_audit.json').read_text(encoding='utf8'));prior_urls={r['source_url'] for r in docs};prior_paths={u.split('?')[0] for u in prior_urls};maplinks=[u['url'] for a in inventory['configurations'] if a['service']=='map' for u in a['links']];require(len(maplinks)==len(set(maplinks))==87,'map census')
 map_comparison=[dict(url=u,exact_prior_url=u in prior_urls,prior_path=u.split('?')[0] in prior_paths) for u in maplinks];rescmp={'pdf_2025_equal_workbook':27,'map_count':87,'map_exact_prior_url':sum(x['exact_prior_url'] for x in map_comparison),'map_prior_path':sum(x['prior_path'] for x in map_comparison),'map_references':map_comparison,'scope':'Matching paths are not proof of same publication vintage or content.'};(q.out/'residual_comparison.json').write_bytes((json.dumps(rescmp,sort_keys=True,indent=2)+'\n').encode());print('EAFO_RESIDUAL_PREFLIGHT_PASS',json.dumps({k:v for k,v in rescmp.items() if isinstance(v,int)}),flush=True)
 for rows,fields in [(prov+np,b.PROV),(docs+nd,b.DOC),(core+nc,b.FACT),(comp+ncomp,precise)]:
  for r in rows:b.typed(r,fields)
 for r in nc:
  if r['value']:require(D(r['value'])==D(r['value']).quantize(D('.0001')),'core precision')
 for r in ncomp:
  if r['value']:require(-D(r['value']).as_tuple().exponent<=20,'companion precision')
 pairs,power=compare(core,nc);comparison={'annual_class_sums':pairs,'q1_2024_published_points':power,'annual_comparable':sum(r['residual'] is not None for r in pairs),'annual_equal':sum(r['residual'] is not None and D(r['residual'])==0 for r in pairs),'power_comparable':sum(r['residual'] is not None for r in power),'power_equal':sum(r['residual'] is not None and D(r['residual'])==0 for r in power)}
 (q.out/'comparison.json').write_bytes((json.dumps(comparison,indent=2,sort_keys=True)+'\n').encode());print('EAFO_EXTENSION_PREFLIGHT_PASS',json.dumps({k:v for k,v in comparison.items() if isinstance(v,int)}),flush=True)
 if q.preflight_only:return
 import pyodbc
 require('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18 missing');require(b.cmd('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');name='wds-eafo-ext-'+secrets.token_hex(5);pwd='Wds!Ext9'+secrets.token_urlsafe(22);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';admin=conn=None;started=False
 try:
  b.cmd('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True;port=b.cmd('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for i in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  require(admin is not None,'SQL startup timeout');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();require(major==16 and 'Developer' in edition,'SQL Server 2022 Developer required');admin.cursor().execute('CREATE DATABASE WDS_EAFO_EXTENSION_TEST');admin.close();admin=None;conn=connect('WDS_EAFO_EXTENSION_TEST',False);c=conn.cursor();c.execute('SET XACT_ABORT ON; SET NOCOUNT ON;')
  def apply(path):
   for batch in path.read_text(encoding='utf8').split('\nGO\n'):
    if batch.strip():c.execute(batch)
  for path in ddls:apply(path)
  c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',SID,'electric-mobility','charging-infrastructure','https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road');conn.commit()
  pk=['source_id','document_id','row_no','column_no'];dk=['source_id','document_id'];sk=['source_id','snapshot_sha256'];spec=[('wds.source_snapshots',b.PROV,sk,prov,np),('wds.charging_source_documents',b.DOC,dk,docs,nd),('wds.charging_infrastructure',b.FACT,pk,core,nc),('wds.eafo_companion_observations',b.FACT,pk,comp,ncomp)];oldproof={t:b.load(c,conn,t,f,k,old) for t,f,k,old,new in spec}
  view='SELECT * FROM wds.v_eafo_quarterly_public_points';before={tuple(r) for r in c.execute(view)};require(len(before)==952,'baseline view')
  apply(q.ddl);apply(q.ddl);conn.commit();require(tuple(c.execute("SELECT precision,scale FROM sys.columns WHERE object_id=OBJECT_ID('wds.eafo_companion_observations') AND name='value'").fetchone())==(38,20),'precision')
  spec[-1]=(spec[-1][0],precise,pk,comp,ncomp)
  for t,f,k,old,new in spec:verify_rows(c,t,f,k,old,b.typed)
  proof={t:add(c,conn,t,f,k,old,new,b.typed) for t,f,k,old,new in spec};require({tuple(r) for r in c.execute(view)}==before,'quarterly view regression')
  # Independently aggregate added workbook and compare actual SQL values with preflight.
  got={(g,y,int(n),str(v)) for g,y,n,v in c.execute("SELECT i.geography,i.period_label,COUNT(*),SUM(i.value) FROM wds.charging_infrastructure i JOIN wds.charging_source_documents d ON d.source_id=i.source_id AND d.document_id=i.document_id WHERE d.family='r3_afir_workbook' AND i.period_label<>'2026' GROUP BY i.geography,i.period_label")};require({(g,y,n,D(v)) for g,y,n,v in got}=={(r['geography'],r['year'],r['workbook_present_class_rows'],D(r['workbook_sum'])) for r in pairs},'workbook SQL sums')
  sharerow=c.execute("SELECT TOP(1) source_id,document_id,row_no,column_no,value FROM wds.eafo_companion_observations WHERE metric='companion_fleet_share_fraction' AND value IS NOT NULL AND value>0 ORDER BY document_id,row_no,column_no").fetchone();rejected=False
  try:c.execute('UPDATE wds.eafo_companion_observations SET value=2 WHERE source_id=? AND document_id=? AND row_no=? AND column_no=?',*sharerow[:4])
  except pyodbc.Error:rejected=True
  finally:conn.rollback()
  require(rejected and c.execute('SELECT value FROM wds.eafo_companion_observations WHERE source_id=? AND document_id=? AND row_no=? AND column_no=?',*sharerow[:4]).fetchone()[0]==sharerow[4],'share mutation rollback');require(c.execute('SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'untrusted checks')
  third=[('wds.source_snapshots',b.PROV,sk,prov+np,rp),('wds.charging_source_documents',b.DOC,dk,docs+nd,rd),('wds.charging_infrastructure',b.FACT,pk,core+nc,ri),('wds.eafo_companion_observations',precise,pk,comp+ncomp,rcomp)]
  residual_proof={t:add(c,conn,t,f,k,old,new,b.typed) for t,f,k,old,new in third};require({tuple(r) for r in c.execute(view)}==before,'residual quarterly regression')
  row=ri[0];keys=[row[k] for k in pk];rejected=False
  try:c.execute('UPDATE wds.charging_infrastructure SET value=-1 WHERE source_id=? AND document_id=? AND row_no=? AND column_no=?',*keys)
  except pyodbc.Error:rejected=True
  finally:conn.rollback()
  require(rejected and c.execute('SELECT value FROM wds.charging_infrastructure WHERE source_id=? AND document_id=? AND row_no=? AND column_no=?',*keys).fetchone()[0]==D(row['value']),'residual mutation rollback')
  require(c.execute('SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'untrusted foreign keys')
  result={'residual':residual_proof,'residual_exports':rc['exports'],'residual_comparison':{k:v for k,v in rescmp.items() if isinstance(v,int)},'residual_mutation_rollback':True,'stage':'owner real SQL evidence, independent review pending' ,'server_version':version,'server_edition':edition,'docker_image_id':b.cmd('docker','image','inspect',image,'--format','{{.Id}}'),'baseline':oldproof,'extension':proof,'quarterly_view_full_regression':True,'quarterly_view_rows':len(before),'precision':[38,20],'ddl_applied_twice':True,'share_mutation_rollback':True,'workbook_sql_aggregation_verified':True,'comparison_counts':{k:v for k,v in comparison.items() if isinstance(v,int)},'exports':EXPECTED,'ddl_sha256':{x.name:sha(x.read_bytes().replace(b'\r\n',b'\n')) for x in ddls+[q.ddl]},'runner_sha256':sha(Path(__file__).read_bytes()),'persistent_database':False};(q.out/'sql_integration_evidence.json').write_bytes((json.dumps(result,indent=2,sort_keys=True)+'\n').encode());print('EAFO_RESIDUAL_SQL_PASS',json.dumps(result),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)
if __name__=='__main__':main()
