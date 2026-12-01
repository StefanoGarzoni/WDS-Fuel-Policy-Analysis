#!/usr/bin/env python3
"""Replay R16 from exact private originals and verify R17A without SQL or persistent DB."""
import argparse,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import fitz
import normalize_r17a as n
import verify_r16_source_inputs as v

HERE=Path(__file__).resolve().parent
R16=HERE/'recovery_20261130/r16'
R17=HERE/'recovery_20261130/r17a'
RELEASES=[
 ('electric-mobility-unrae-credit-mobility-20260219','WDS_UNRAE_CREDIT_MOBILITY_FULL_REVIEW.zip','944735d0645be224908345097c4990e5ea16457382045c7c3a722ea2422585c8'),
 ('electric-mobility-unrae-credit-mobility-2023-2025','WDS_UNRAE_CREDIT_OTHER_EDITIONS_RETRY.zip','7669404b4100ef726eba1e6b869f763c1716dc6b97651bc5ffaf7b48f8011760'),
 ('electric-mobility-unrae-credit-mobility-20260903','WDS_UNRAE_CREDIT_OTHER_EDITIONS_REVIEW.zip','07b35511d6d23248d8a2d411085aec4c291e936379c2ee1c89a1e94e6e867f39')]
def req(ok,msg):
 if not ok: raise RuntimeError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*args):subprocess.run([str(x) for x in args],check=True)
def negative(docs,spec,paths):
 mutations={'native_token':spec.replace('117|48%','117|49%',1),'duplicate':spec+'ad5e47f8|3|117|48%|new|registration_price_share_pct|fino a 25000 EUR|12|year_label_only|\n','rank':spec.replace('LOMBARDIA:15.2;TRENTINO ALTO ADIGE:14.6','LOMBARDIA:14.0;TRENTINO ALTO ADIGE:14.6',1),'bad_page':spec.replace('ad5e47f8|3|117','ad5e47f8|2|117',1),'invalid_share':spec.replace('LOMBARDIA:15.2;TRENTINO ALTO ADIGE:14.6','LOMBARDIA:115.2;TRENTINO ALTO ADIGE:14.6',1)}
 passed=[]
 for name,m in mutations.items():
  try:n.build(docs,m)
  except (ValueError,IndexError,KeyError):passed.append(name)
  else:raise RuntimeError('negative accepted '+name)
 with tempfile.TemporaryDirectory() as td:
  bad=Path(td)/paths[0].name;bad.write_bytes(paths[0].read_bytes()+b' ')
  try:n.sources([bad,*paths[1:]])
  except ValueError:passed.append('archive_hash')
  else:raise RuntimeError('archive mutation accepted')
 return passed
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--cache',type=Path,default=Path.home()/'Downloads');p.add_argument('--repo',default='StefanoGarzoni/WDS-Fuel-Policy-Analysis');a=p.parse_args()
 req(fitz.VersionBind=='1.26.7','PyMuPDF 1.26.7 required');a.out.mkdir(parents=True,exist_ok=False);archives=a.out/'archives';archives.mkdir();paths=[]
 for tag,name,digest in RELEASES:
  dst=archives/name;stem=Path(name).stem;srcs=[a.cache/name,*sorted(a.cache.glob(stem+'(*).zip'))]
  source=next((x for x in srcs if x.is_file() and sha(x)==digest),None)
  if source:dst.write_bytes(source.read_bytes())
  else:run('gh','release','download',tag,'--repo',a.repo,'--pattern',name,'--dir',archives)
  req(sha(dst)==digest,'archive pin '+name);paths.append(dst)
 contract=json.loads((HERE/'recovery_20261130/r16_contract.json').read_text(encoding='utf-8'))
 for name in ('normalize_unrae_r16.py','validate_unrae_r16.py','run_unrae_r16_sql.py'):
  req(sha(HERE/name)==contract['scripts'][name],'R16 script pin '+name)
 for name,digest in contract['exports'].items():req(sha(R16/name)==digest,'R16 retained export '+name)
 r16=[]
 for i in (1,2):
  out=a.out/('r16_replay_'+str(i))
  run(sys.executable,HERE/'normalize_unrae_r16.py','--archives',*paths,'--out',out)
  run(sys.executable,HERE/'validate_unrae_r16.py','--data',out)
  result={name:sha(out/name) for name in contract['exports']};req(result==contract['exports'],'R16 output hash equality');r16.append(result)
 print('R16_TWO_CANONICAL_REPLAYS_PASS',json.dumps(r16,sort_keys=True),flush=True)
 x=v.run(paths);req(x==v.run(paths),'source input replay');print('R16_SOURCE_INPUT_REPLAY_PASS',json.dumps(x,sort_keys=True),flush=True)
 review=json.loads((R17/'offline_review.json').read_text(encoding='utf-8'))
 req(sha(HERE/'normalize_r17a.py')==review['script_sha256'] and sha(R17/'spec_r17a.txt')==review['spec_sha256'] and sha(HERE/'verify_r16_source_inputs.py')==review['r16_source_verifier_sha256'],'R17A code/spec pins')
 docs=n.sources(paths);spec=(R17/'spec_r17a.txt').read_text(encoding='utf-8');rows,loc,coverage=n.build(docs,spec);expected=review['exports'];req({f.name:sha(f) for f in R17.glob('unrae_r17a_*')}==expected,'retained export census and pins')
 r17=[]
 for i in (1,2):
  rr,ll,cc=n.build(n.sources(paths),spec);res=n.save(a.out/('r17a_replay_'+str(i)),rr,ll,cc);req(res==expected,'R17A retained export equality');r17.append(res)
 neg=negative(docs,spec,paths);req(len(neg)==6,'negative tests')
 proof=dict(r16_replays=r16,r16_source_inputs=x,r17a_replays=r17,r17a_positions=len(rows),r17a_negative_tests=neg,sql_executed=False,pymupdf=fitz.VersionBind)
 (a.out/'replay_evidence.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n',encoding='utf-8');print('R17A_TWO_REPLAYS_AND_NEGATIVES_PASS',json.dumps(r17,sort_keys=True),neg,flush=True);print('ALL_REPLAYS_PASS',flush=True)
if __name__=='__main__':main()
