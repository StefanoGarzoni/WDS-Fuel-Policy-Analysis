#!/usr/bin/env python3
"""One cumulative disposable SQL gate for 043/045/065 + 066. No persistent deployment."""
import argparse, csv, hashlib, json, os, secrets, subprocess, sys, time
from collections import Counter
from decimal import Decimal as D
from pathlib import Path
from normalize_affordability_supplement import normalize, req, sha, digest, js, BASE, SID, SF, DF, CF, PIN, REFS
CAT='01-data-collection/electric-mobility';TREND=CAT+'/global-ev-trends';PRICE=CAT+'/vehicle-affordability'
TREND_DIR=TREND+'/gap-recovery/supplement_20261202'
HELPER_PINS={'run_supplement_sql.py':'5dd0e149a68cf58829272d5a79d71c314f4eb10ef3877ad577f4505e19e5b74e','normalize_supplement.py':'7b89ae7cf3b9e2ebbcd6731d673da1cc2d54d376787e1ceca1d8c8e8d63cf2bb','profile_first.py':'f7eae61f9a15663c6321e9ea4c7e89498eb3f19b000df8f5b609c36e8bd63001','candidate_manifest.json':'c70b58482d113ed6d4b24717259d2bcc15d35a97b02b479f752fccbc3bbeb1d0'}
EXTRA_DDL_PIN='65415f545b02648be2a9d43e1c292a0396bfe34689e788c59332f8adba45b995'
EXTRA_VIEWS={'v_iea_ev_2025_vintage':16424,'v_iea_ev_legacy_supplement':5282,'v_iea_ev_model_assumptions':54,'v_iea_ev_periodic_supplement':12,'v_iea_trend_chart_native_positions':7968}
NEW_VIEWS={'v_iea_affordability_supplement_native_chart_positions':934,'v_iea_affordability_printed_claims':27,'v_iea_affordability_corrigendum_values':24,'v_iea_affordability_tco_country':27,'v_iea_affordability_trend_chart_references':624}

def gate(candidate,repo,ddl_path,first,residual):
 import pyodbc
 helper=repo/TREND_DIR
 for name,pin in HELPER_PINS.items():req(sha((helper/name).read_bytes().replace(b'\r\n',b'\n'))==pin,'certified helper pin '+name)
 sys.path.insert(0,str(helper))
 import run_supplement_sql as h
 import normalize_supplement as tn
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18');req(h.command('docker','info','--format','{{.OSType}}')=='linux','Docker Linux');req(h.command('git','-C',str(repo),'rev-parse','HEAD')==BASE,'baseline checkout pin')
 # Replay existing 065 directly from its pinned source archives, not an old local candidate.
 tdir=candidate.parent/'trend_065_replay';tn.normalize(first,residual,tdir)
 req((tdir/'candidate_manifest.json').read_bytes()==(helper/'candidate_manifest.json').read_bytes(),'065 manifest regression')
 tcontract=json.loads((helper/'candidate_manifest.json').read_bytes())
 for name,pin in tcontract['files'].items():req(digest(tdir/name)==pin,'065 replay pin '+name)
 schema=repo/'01-data-collection/database/schema';ddl=[schema/k for k in h.DDL_PINS]+[schema/'065_iea_trend_supplement.sql']
 for p in ddl:req(sha(p.read_bytes().replace(b'\r\n',b'\n'))==(EXTRA_DDL_PIN if p.name.startswith('065') else h.DDL_PINS[p.name]),'DDL pin '+p.name)
 tr=repo/TREND/'processed';pr=repo/PRICE/'processed';base_s=h.csv_rows(tr/'iea_snapshots.csv',SF,h.PINS['iea_snapshots.csv'])+h.csv_rows(pr/'affordability_snapshots.csv',SF,h.PINS['affordability_snapshots.csv']);annual=h.csv_rows(tr/'iea_observations.csv',h.ANNUAL,h.PINS['iea_observations.csv'])+h.csv_rows(pr/'affordability_annual.csv',h.ANNUAL,h.PINS['affordability_annual.csv']);chart=h.csv_rows(pr/'affordability_charts.csv',h.CHART,h.PINS['affordability_charts.csv']);chart_cells=h.csv_rows(pr/'affordability_chart_cells.csv',h.CHART_CELLS,h.PINS['affordability_chart_cells.csv'])
 ts=h.csv_rows(tdir/'supplement_snapshots.csv',SF);td=h.csv_rows(tdir/'supplement_documents.csv',DF);tf=h.csv_rows(tdir/'supplement_cells.csv',CF)
 snaps=h.csv_rows(candidate/'aff_supp_snapshots.csv',SF);docs=h.csv_rows(candidate/'aff_supp_documents.csv',DF);facts=h.csv_rows(candidate/'aff_supp_cells.csv',CF);q=json.loads((candidate/'aff_supp_qa.json').read_bytes())
 req([len(x) for x in (base_s,annual,chart,chart_cells,ts,td,tf,snaps,docs,facts)]==[41,108874,33,1551,176,176,35051,20,20,985],'source census')
 bs='wds.source_snapshots';ba='wds.iea_ev_observations';bd='wds.iea_chart_documents';bc='wds.iea_chart_observations';tdd='wds.iea_trend_supplement_documents';tff='wds.iea_trend_supplement_cells';nd='wds.iea_affordability_supplement_documents';nf='wds.iea_affordability_supplement_cells'
 ks=h.KEY_S;kd=h.KEY_D;kf=h.KEY_F;kc=h.KEY_C;groups=[('baseline_snapshots',bs,SF,ks,base_s),('baseline_annual',ba,h.ANNUAL,kf,annual),('baseline_chart_documents',bd,h.CHART,kd,chart),('baseline_chart_cells',bc,h.CHART_CELLS,kc,chart_cells),('trend_snapshots',bs,SF,ks,ts),('trend_documents',tdd,DF,kd,td),('trend_cells',tff,CF,kf,tf),('new_snapshots',bs,SF,ks,snaps),('new_documents',nd,DF,kd,docs),('new_cells',nf,CF,kf,facts)]
 for _,table,fields,keys,rows in groups:h.ordering(fields,keys,rows)
 h.ordering(SF,ks,base_s+ts+snaps);req({(r[0],r[1]) for r in docs}=={(r[0],r[1]) for r in snaps} and {(r[0],r[1]) for r in facts}=={(r[0],r[1]) for r in docs},'new FK coverage')
 wire=h.wire_preflight([(label,fields,rows) for label,_,fields,_,rows in groups]);req(wire['numeric_values']==137684,'decimal count')
 image='mcr.microsoft.com/mssql/server:2022-latest';name='wds-iea-aff-supp-'+secrets.token_hex(5);pwd='Wds!Iea9'+secrets.token_urlsafe(24);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;started=False;admin=conn=None
 try:
  h.command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True
  port=h.command('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for _ in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  req(admin is not None,'SQL startup');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();req(major==16 and 'Developer' in edition,'SQL version')
  admin.cursor().execute('CREATE DATABASE WDS_IEA_AFF_SUPPLEMENT_TEST');admin.close();admin=None;conn=connect('WDS_IEA_AFF_SUPPLEMENT_TEST',False);c=conn.cursor();c.execute('SET XACT_ABORT ON');c.execute('SET NOCOUNT ON')
  probe=[D('9.9999999999999995E-7'),D('1E-23'),D('-1E-23'),D('999999999999999.99999999999999999999999'),D('0E-23'),None]
  got=[r[0] for r in c.execute("SELECT v.[value] FROM OPENJSON(CAST(? AS nvarchar(max))) a CROSS APPLY OPENJSON(a.[value]) WITH ([value] decimal(38,23) '$.value') v ORDER BY CONVERT(int,a.[key])",h.encode_batch(['value'],[(v,) for v in probe]))];req(got==probe,'actual SQL decimal wire probe');wire['sql_probe_cases']=6;print('SQL_DECIMAL_WIRE_PROBE_PASS',6,flush=True)
  h.apply(c,conn,ddl);h.apply(c,conn,ddl)
  c.execute('INSERT INTO wds.data_sources VALUES (?,?,?,?)',h.SID,'electric-mobility','global-ev-trends','https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer');c.execute('INSERT INTO wds.data_sources VALUES (?,?,?,?)',SID,'electric-mobility','vehicle-affordability','https://www.iea.org/reports/global-ev-outlook-2026');conn.commit()
  h.VIEWS.update(EXTRA_VIEWS)
  def definitions():return {v:c.execute('SELECT OBJECT_DEFINITION(OBJECT_ID(?))','wds.'+v).fetchone()[0] for v in h.VIEWS}
  old_defs=definitions();req(all(old_defs.values()),'old definitions')
  # Before bulk load, exercise actual 066 types and predicates. All 066 DDL is additive.
  h.apply(c,conn,[ddl_path]);h.apply(c,conn,[ddl_path]);req(definitions()==old_defs,'baseline definitions after DDL');preflight={'documents':h.sql_constraint_preflight(c,conn,nd,DF,kd,docs),'cells':h.sql_constraint_preflight(c,conn,nf,CF,kf,facts)}
  proof={};existing=base_s
  for label,table,fields,keys,rows in groups[:7]:
   proof[label]=h.load(c,conn,table,fields,keys,rows,existing if label=='trend_snapshots' else None)
   if label=='trend_snapshots':existing=base_s+ts
  old=h.old_views(c);req(definitions()==old_defs,'baseline definitions before new load')
  for label,table,fields,keys,rows in groups[7:]:proof[label]=h.load(c,conn,table,fields,keys,rows,existing if label=='new_snapshots' else None)
  req(h.old_views(c)==old and definitions()==old_defs,'12 baseline view regressions')
  views={v:c.execute('SELECT COUNT_BIG(*) FROM wds.'+v).fetchone()[0] for v in NEW_VIEWS};req(views==NEW_VIEWS,'new view census '+repr(views))
  states=dict((r[0],r[1]) for r in c.execute('SELECT cell_state,COUNT_BIG(*) FROM '+nf+' GROUP BY cell_state'));req(states==q['states'],'SQL state census')
  reps=dict((r[0],r[1]) for r in c.execute('SELECT representation,COUNT_BIG(*) FROM '+nf+' GROUP BY representation'));req(reps==q['by_representation'],'SQL representation census')
  signed=tuple(c.execute('SELECT SUM(CASE WHEN value<0 THEN 1 ELSE 0 END),SUM(CASE WHEN value=0 THEN 1 ELSE 0 END) FROM '+nf).fetchone());req(signed==(45,29),'signed/zero census')
  tco=[tuple(r) for r in c.execute('SELECT source_row,country_label,cost_difference_eur_2025_mer,payback_years,quality_flag FROM wds.v_iea_affordability_tco_country ORDER BY source_row')];expected=[(r['row'],r['country_label'],D(r['cost_difference_eur_2025_mer']),D(r['payback_years']),r['quality_flag']) for r in q['tco']];req(tco==expected,'exact TCO pairs');req(sum(r[-1]=='duplicate_country_label' for r in tco)==2,'TCO duplicate flags')
  focus={r[1]:[str(r[2]),str(r[3])] for r in tco if r[1] in ('Italy','Germany','France','Spain')};req({k:tuple(D(v) for v in vals) for k,vals in focus.items()}=={'Italy':(D('5545'),D('12.3')),'Germany':(D('3736'),D('9.5')),'France':(D('1745'),D('6.6')),'Spain':(D('4889'),D('10.4'))},'TCO focus')
  pairs=tuple(c.execute("SELECT COUNT_BIG(*), SUM(CASE WHEN a.value<>b.value THEN 1 ELSE 0 END) FROM wds.v_iea_affordability_corrigendum_values a JOIN wds.v_iea_affordability_corrigendum_values b ON a.region=b.region AND a.parameter=b.parameter AND a.mode=b.mode WHERE a.category='original' AND b.category='corrected'").fetchone());req(pairs==(12,8),'corrigendum pair census')
  refs={r[0] for r in c.execute('SELECT DISTINCT source_snapshot_sha256 FROM wds.v_iea_affordability_trend_chart_references')};req(refs==set(REFS),'reuse identities');req(c.execute('SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'trusted FK');req(c.execute('SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'trusted CHECK');conn.commit()
  target=tuple(c.execute(f"SELECT TOP(1) source_snapshot_sha256,locator FROM {nf} WHERE representation='pdf_claim' AND parameter='mean_vehicle_price' ORDER BY locator").fetchone());pred=' WHERE source_snapshot_sha256=? AND locator=?';negatives=[("cell_state='blank'",'CK_iea_aff_supp_cell_state'),('value=-1','CK_iea_aff_supp_cell_signed'),("observation_year=2030",'CK_iea_aff_supp_cell_domain'),("context_json='not-json'",'CK_iea_aff_supp_cell_json'),("source_snapshot_sha256='"+'a'*64+"'",'FK_iea_aff_supp_cell_document')]
  for change,constraint in negatives:
   rejected=False
   try:c.execute('UPDATE '+nf+' SET '+change+pred,*target)
   except pyodbc.Error as e:rejected=constraint in str(e)
   finally:conn.rollback()
   req(rejected,'negative rollback '+constraint)
  dtarget=docs[0][1];rejected=False
  try:c.execute('UPDATE '+nd+" SET metadata_json='not-json' WHERE source_snapshot_sha256=?",dtarget)
  except pyodbc.Error as e:rejected='CK_iea_aff_supp_doc_json' in str(e)
  finally:conn.rollback()
  req(rejected,'negative document rollback')
  for table,fields,keys,rows in [(bs,SF,ks,base_s+ts+snaps),(ba,h.ANNUAL,kf,annual),(bd,h.CHART,kd,chart),(bc,h.CHART_CELLS,kc,chart_cells),(tdd,DF,kd,td),(tff,CF,kf,tf),(nd,DF,kd,docs),(nf,CF,kf,facts)]:req(h.readback(c,table,fields,keys,rows)==len(rows),'post-rollback '+table)
  req(h.old_views(c)==old and definitions()==old_defs,'post rollback regression')
  result={'stage':'real_sql_evidence_pending_S09_review','baseline':BASE,'server_version':version,'server_edition':edition,'image_id':h.command('docker','image','inspect',image,'--format','{{.Id}}'),'persistent_database':False,'tables':proof,'checks':{'decimal_wire':wire,'constraint_preflight':preflight,'old_views_exact_regression':h.VIEWS,'old_view_definitions_unchanged':True,'new_views':views,'states':states,'representations':reps,'negative_numeric':signed[0],'zero_numeric':signed[1],'tco_focus':focus,'tco_duplicate_labels':2,'corrigendum_pairs':list(pairs),'negative_rollbacks':6,'foreign_keys_trusted':True,'check_constraints_trusted':True,'post_rollback_exact_all_tables':True,'trend_replay_exact':True},'candidate_manifest_sha256':digest(candidate/'candidate_manifest.json'),'ddl_sha256':{x.name:sha(x.read_bytes().replace(b'\r\n',b'\n')) for x in ddl+[ddl_path]},'runner_sha256':digest(Path(__file__)),'normalizer_sha256':digest(Path(__file__).with_name('normalize_affordability_supplement.py')),'archive_sha256':PIN}
  js(candidate/'sql_evidence.json',result);print('AFF_SUPPLEMENT_SQL_PASS',json.dumps(result,sort_keys=True),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)

def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--first',type=Path);p.add_argument('--residual',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--expected',type=Path,required=True);p.add_argument('--repo',type=Path);p.add_argument('--ddl',type=Path);p.add_argument('--sql',action='store_true');a=p.parse_args();normalize(a.archive,a.out);req((a.out/'candidate_manifest.json').read_bytes()==a.expected.read_bytes(),'frozen candidate manifest mismatch')
 if a.sql:req(all(x is not None for x in (a.first,a.residual,a.repo,a.ddl)),'SQL inputs required');gate(a.out,a.repo,a.ddl,a.first,a.residual)
if __name__=='__main__':main()
