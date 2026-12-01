#!/usr/bin/env python3
"""Frozen R11 handoff: GitHub-only inputs, isolated joint SQL, candidate publication."""
import argparse, datetime as dt, hashlib, json, shutil, subprocess, sys, uuid, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
REL=Path('01-data-collection/electric-mobility/italy-registrations')
SCHEMA=Path('01-data-collection/database/schema')
SCRIPTS=('normalize_unrae_r11.py','validate_unrae_r11.py','run_unrae_r11_sql.py','run_unrae_r11_handoff.py')
R3_TAG='electric-mobility-unrae-r3-20261130'
R3_NAME='WDS_UNRAE_GAP_R3_20261130-120903.zip'
R3_HASH='2bd443b0180fc80096513ed924c90604b1523b4fdf68ce94b1b37b03fa568f3b'
R10_HASH='59a241eb05279a8b780771bbd8423af8ed16a2612799239876b43a664601adac'
R9_HASH='8149a9a34324673ad2a5745176807b1850d23e559da7c18d5f14e6a3756cf9bf'
R8_HASH='3e0c981865ff9876074f748e40026c89884c4dd03bf1e5275f3bcc4c52796a0f'
DDL='047_unrae_european_market_observations.sql'
DDL_HASH='74e682f5d430a139947fcff6255a8b39c5ccc4b24db04fe2eccebf3d3a919cf3'
def req(ok,msg):
 if not ok:raise RuntimeError(msg)
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(*args):subprocess.run(list(map(str,args)),check=True)
def output(*args):return subprocess.check_output(list(map(str,args)),text=True).strip()
def writej(path,obj):path.write_bytes((json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
FULL_ARTICLE='https://unrae.it/pubblicazioni/osservatorio-credit-mobility/7529/osservatorio-credit-mobility'
FULL_PDF='https://unrae.it/files/Osservatorio%20Credit%20%20Mobility%20-%20Febbraio%202026%20-%20finale_6996d806a9b29.pdf'
def recover_full_report(out):
 """Independent original acquisition; no upload or inclusion in R11 certification."""
 import urllib.request,fitz
 attempts=[]
 for url in (FULL_PDF,FULL_PDF.replace('https://unrae.it/','https://www.unrae.it/')):
  try:
   req0=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/pdf,*/*','Referer':FULL_ARTICLE})
   with urllib.request.urlopen(req0,timeout=60) as response:
    body=response.read(100*1024*1024+1);final=response.geturl();mime=response.headers.get('Content-Type','')
   req(0<len(body)<=100*1024*1024 and body.startswith(b'%PDF-'),'not a bounded PDF response');req(final.startswith(('https://unrae.it/','https://www.unrae.it/')),'unexpected redirect host')
   with fitz.open(stream=body,filetype='pdf') as doc:
    req(len(doc)==41 and 'Credit' in doc[0].get_text() and 'Mobility' in doc[0].get_text(),'full report identity/page census');pages=len(doc)
   sh=hashlib.sha256(body).hexdigest();record={'scope':'unreviewed raw acquisition only; not R11 SQL or S09','source_article':FULL_ARTICLE,'article_publication_date':'2026-02-19','requested_url':url,'final_url':final,'retrieved_at':dt.datetime.now(dt.timezone.utc).isoformat(),'content_type':mime,'bytes':len(body),'sha256':sh,'pages':pages,'member_path':'pdf/'+sh+'.pdf','prior_failed_attempts':attempts}
   path=out/'WDS_UNRAE_CREDIT_MOBILITY_FULL_REVIEW.zip';tmp=path.with_suffix('.tmp')
   with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as z:
    z.writestr(record['member_path'],body);z.writestr('acquisition_manifest.json',(json.dumps(record,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
   with zipfile.ZipFile(tmp) as z:req(z.testzip() is None and hashlib.sha256(z.read(record['member_path'])).hexdigest()==sh,'review bundle integrity')
   tmp.replace(path);print('R11_FULL_REPORT_REVIEW_BUNDLE_PASS',path,'SHA256='+h(path),'PDF_SHA256='+sh,flush=True);return
  except Exception as exc:attempts.append({'url':url,'error':str(exc)[:400]})
 writej(out/'full_report_acquisition_failed.json',{'source_article':FULL_ARTICLE,'attempts':attempts});print('R11_FULL_REPORT_REVIEW_BUNDLE_PENDING',json.dumps(attempts),flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--base',required=True);p.add_argument('--handoff',type=Path,required=True);p.add_argument('--out',type=Path,required=True);q=p.parse_args();repo=q.repo.resolve();out=q.out.resolve();package=q.handoff.resolve();out.mkdir(parents=True,exist_ok=False)
 with zipfile.ZipFile(package) as z:
  req(z.testzip() is None and set(z.namelist())==set(SCRIPTS) and len(z.namelist())==len(SCRIPTS),'handoff inventory')
  for f in SCRIPTS:req(z.read(f)==(HERE/f).read_bytes(),'handoff member '+f)
 req(output('gh','repo','view',REPO,'--json','visibility','--jq','.visibility')=='PRIVATE','private repo required');req(output('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');run('git','-C',repo,'fetch','origin','main');req(output('git','-C',repo,'rev-parse','origin/main')==q.base,'main changed; contact reviewer')
 suffix=dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];branch='work/unrae-r11-s09-'+suffix;work=out/'worktree';run('git','-C',repo,'worktree','add','-b',branch,work,q.base);root=work/REL;gap=root/'gap-recovery';cp=gap/'recovery_20261130/r11_contract.json';contract=json.loads(cp.read_text(encoding='utf8'))
 req(contract['source_archive_sha256']==R3_HASH and contract['handoff_sha256']==h(package) and all(contract['scripts'][f]==h(HERE/f) for f in SCRIPTS),'frozen R11 contract');req(h(gap/'run_unrae_r8_sql.py')==R8_HASH and h(gap/'run_unrae_r9_sql.py')==R9_HASH and h(gap/'run_unrae_r10_sql.py')==R10_HASH,'prior runner pins');req(h(work/SCHEMA/DDL)==DDL_HASH and len(list((work/SCHEMA).glob('[0-9][0-9][0-9]_*.sql')))==47,'canonical migration pin/census')
 cache=out/'inputs';cache.mkdir();run('gh','release','download',R3_TAG,'--repo',REPO,'--pattern',R3_NAME,'--dir',cache);archive=cache/R3_NAME;req(archive.is_file() and archive.stat().st_size==89050817 and h(archive)==R3_HASH,'R3 release pin');print('R11_RELEASE_RETRIEVAL_PASS',flush=True)
 for f in SCRIPTS[:-1]:req(not (gap/f).exists(),'R11 script already exists '+f);shutil.copyfile(HERE/f,gap/f)
 data=out/'normalized';run(sys.executable,gap/'normalize_unrae_r11.py','--archive',archive,'--out',data);req(all(h(data/n)==v for n,v in contract['exports'].items()),'R11 export mismatch');run(sys.executable,gap/'validate_unrae_r11.py','--data',data);run(sys.executable,gap/'run_unrae_r11_sql.py','--data',data)
 ev=json.loads((data/'sql_integration_evidence.json').read_text(encoding='utf8'));eu=ev['european']
 req(ev['view_full_regression'] and ev['view_rows']==464 and ev['negative_count_rollback'] and not ev['persistent_database'] and ev['lineage_rows']==61099 and ev['r7_sql_aggregates']==211 and ev['r7_numeric']==1616 and ev['r6_sql_aggregates']==51 and ev['mit_sql_aggregates']==40 and ev['mit_grand_total']==131921 and ev['ember_pairs']==40 and ev['mase_pairs']==80 and ev['domestic_positions']==61099 and ev['european_positions']==255 and ev['combined_positions']==61354 and ev['combined_snapshots']==223 and ev['migration_sha256']==DDL_HASH,'joint prior SQL proof')
 req(ev['r9_positions']==484 and ev['r9_new_snapshots']==4 and ev['r9_sql_aggregates']==27 and ev['r9_revision_flags']==43 and ev['r9_negative_checks']==2 and ev['r9_full_post_load_regression'] and not ev['r9_schema_change'] and ev['r8_runner_sha256']==R8_HASH and ev['r9_runner_sha256']==R9_HASH,'R9 regression')
 req(ev['r10_positions']==278 and ev['r10_new_snapshots']==7 and ev['r10_sql_aggregates']==51 and ev['r10_visual_flags']==278 and ev['r10_variant_flags']==38 and ev['r10_discrepancy_flags']==1 and ev['r10_negative_checks']==2 and ev['r10_full_post_load_regression'] and not ev['r10_schema_change'] and ev['r10_runner_sha256']==R10_HASH,'R10 regression')
 req(ev['r11_positions']==26 and ev['r11_new_snapshots']==1 and ev['r11_sql_aggregates']==13 and ev['r11_native_claim_flags']==26 and ev['r11_negative_sign_flags']==2 and ev['r11_unspecified_denominator_flags']==2 and ev['r11_jan_nov_flags']==3 and ev['r11_negative_checks']==2 and ev['r11_full_post_load_regression'] and not ev['r11_schema_change'] and ev['r11_exports']==contract['exports'],'R11 SQL proof')
 req(eu=={'first_load':255,'second_load':0,'exact_readback_twice':True,'lineage':255,'area_aggregates':48,'aggregate_rows':15,'country_rows':240,'negative_checks':5,'migration_runs':2,'trusted_fk_and_checks':True},'R8 SQL evidence')
 req(all(ev[k][t]['second_load']==0 and ev[k][t]['exact_readback_twice'] for k in ('baseline','r3','r4','r5','r6','extension','r9','r10','r11') for t in ('wds.source_snapshots','wds.unrae_report_snapshots','wds.unrae_registration_observations')),'repeat loads');req(ev['r11']['wds.unrae_registration_observations']['first_load']==26 and ev['r11']['wds.source_snapshots']['first_load']==ev['r11']['wds.unrae_report_snapshots']['first_load']==1,'R11 first loads')
 target=gap/'recovery_20261130/r11';target.mkdir(parents=True,exist_ok=False);hist=gap/'replay/history';staged=[]
 for f in sorted(data.iterdir()):
  if f.is_file():shutil.copyfile(f,target/f.name);staged.append(target/f.name)
 shutil.copyfile(HERE/SCRIPTS[-1],hist/SCRIPTS[-1]);staged.append(hist/SCRIPTS[-1]);hp=hist/'WDS_UNRAE_R11_SQL_HANDOFF.zip';shutil.copyfile(package,hp);staged.append(hp);staged.extend([gap/f for f in SCRIPTS[:-1]])
 arc=target/'fresh_release_retrieval.json';writej(arc,{'asset_id':812472192,'name':R3_NAME,'bytes':89050817,'sha256':R3_HASH,'fresh_download_pass':True,'base_commit':q.base});staged.append(arc)
 attrs=root/'.gitattributes';lines=['/gap-recovery/recovery_20261130/r11/*','/gap-recovery/recovery_20261130/r11_contract.json']+['/gap-recovery/'+f for f in SCRIPTS[:-1]]+['/gap-recovery/replay/history/'+SCRIPTS[-1],'/gap-recovery/replay/history/WDS_UNRAE_R11_SQL_HANDOFF.zip'];attrs.write_bytes(attrs.read_bytes().replace(b'\r\n',b'\n').rstrip(b'\n')+b'\n\n# R11 frozen bytes\n'+''.join(x+' -text -filter -working-tree-encoding\n' for x in lines).encode());staged.append(attrs);cp.write_bytes(cp.read_bytes().replace(b'\r\n',b'\n'));staged.append(cp)
 items=[]
 for f in staged:
  b=f.read_bytes();path=f.relative_to(work).as_posix();blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest();items.append({'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':blob})
 am=target/'artifact_manifest.json';writej(am,{'base_commit':q.base,'scope':'owner real SQL candidate; independent S09 review pending','items':items});staged.append(am);run('git','-C',work,'-c','core.autocrlf=false','add','--',*[f.relative_to(work).as_posix() for f in staged])
 for x in items:req(output('git','-C',work,'rev-parse',':'+x['path'])==x['git_blob'],'index pin '+x['path'])
 run('git','-C',work,'commit','-m','test(unrae): retain R11 credit market prose observations and real SQL proof');run('git','-C',work,'push','-u','origin',branch);head=output('git','-C',work,'rev-parse','HEAD');req(output('git','-C',work,'ls-remote','origin','refs/heads/'+branch).split()[0]==head,'remote candidate SHA');print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+head);print('ALL_STEPS_PASS',flush=True)
 try:recover_full_report(out)
 except Exception as exc:print('R11_FULL_REPORT_REVIEW_BUNDLE_PENDING',str(exc),flush=True)
if __name__=='__main__':main()
