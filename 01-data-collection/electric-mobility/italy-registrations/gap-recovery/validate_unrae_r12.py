#!/usr/bin/env python3
"""Validate frozen manual transcriptions, page provenance and semantic flags."""
import argparse,collections,copy,json,tempfile,shutil,re
from decimal import Decimal as D
from pathlib import Path
from normalize_unrae_r12 import DOCS,PAGES,FLAG,records,check
from normalize_unrae_r9 import SID,FIELDS,META,req,digest
from validate_unrae_r9 import WIDTHS,read_csv
EXPECTED_R12={'unrae_r12_cells.csv':'e5cbfc222aa5efb44b92b0232ee1cb918b1064c835d9acdc1dd49e590f56aaad','unrae_r12_qa.json':'1d38998a91836fe74878c665f0ebbfd6ed857310414187fb66e58486e3c7fe4a','unrae_r12_snapshots.csv':'382a4ba4588adcbe159d04f591dc0c012e70dd76c5df5a10ecb8063a39b52c8d'}
def read_exports(data):
 for n,h in EXPECTED_R12.items():req(digest(data/n)==h,'R12 export pin '+n)
 return read_csv(data/'unrae_r12_cells.csv',FIELDS),read_csv(data/'unrae_r12_snapshots.csv',META),json.loads((data/'unrae_r12_qa.json').read_text(encoding='utf8'))
def validate(rows,meta,qa):
 req(len(rows)==334 and not meta,'census/no new metadata');req(len({r['cell_id'] for r in rows})==len({tuple(r[k] for k in ('source_snapshot_sha256','page','table_key','row_no','column_no')) for r in rows})==334,'unique keys');req(set(qa['panels'])==set(DOCS),'panel source identities');req(qa['panels'][DOCS[0]]==qa['panels'][DOCS[1]],'identical panel pairs');expected=[];checks=[]
 for h in DOCS:
  pp={int(p):v for p,v in qa['panels'][h].items()};req(set(pp)==set(PAGES),'panel pages')
  for p,x in pp.items():
   req(len(x['parts'])==2 and all(re.fullmatch('[a-f0-9]{32}',i['decoded_md5']) and i['width']>=1394 and i['height']>=483 for i in x['parts']),'image digest/dimensions');bb=x['bbox'];req(len(bb)==4 and 0<=bb[0]<bb[2]<=596 and 0<=bb[1]<bb[3]<=842,'bbox');req(bb==[min(i['bbox'][k] for i in x['parts']) if k<2 else max(i['bbox'][k] for i in x['parts']) for k in range(4)],'bbox union')
  rr=records(h,pp);expected.extend(rr);checks.extend(dict(snapshot_sha256=h,**x) for x in check(rr))
 expected=[{k:'' if v is None else str(v) for k,v in r.items()} for r in expected];req(rows==expected,'frozen literal/semantic cell equality')
 for r in rows:
  req(r['source_id']==SID and all(len(r[k])<=v for k,v in WIDTHS.items() if k in r),'width/source');n=D(r['value']);req(n==n.quantize(D('.0001')),'precision');req(not r['metric'].endswith('_count') or (n>=0 and n==n.to_integral_value()),'count');req(not r['metric'].endswith('_share_pct') or 0<=n<=100,'share');req(not r['metric'].endswith('_rank') or (n>0 and n==n.to_integral_value()),'rank');req(r['quality_flag'].startswith(FLAG),'variant flag')
 req(qa['positions']==334 and qa['documents']==2 and qa['new_snapshots']==0 and qa['checks']==checks and len(checks)==94 and all(x['passed'] for x in checks) and qa['failed_checks']==[] and qa['grouped_checksums']==28 and qa['metric_counts']==dict(collections.Counter(r['metric'] for r in rows)),'QA census')
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);a=p.parse_args();rows,meta,qa=read_exports(a.data);validate(rows,meta,qa)
 tests=[('duplicate',lambda r,m,q:r.__setitem__(1,r[0].copy())),('foreign',lambda r,m,q:r[0].update(geo='DE')),('ID',lambda r,m,q:r[0].update(cell_id='0'*64)),('literal',lambda r,m,q:r[0].update(original_token='0')),('period',lambda r,m,q:r[0].update(period_end='2013-12-31')),('metric',lambda r,m,q:r[0].update(metric='monthly_count')),('flag',lambda r,m,q:r[0].update(quality_flag='manual_visual_printed_label')),('bbox',lambda r,m,q:r[0].update(bbox='[0,0,1,1]')),('digest',lambda r,m,q:q['panels'][DOCS[0]]['17']['parts'][0].update(decoded_md5='0'*32)),('QA',lambda r,m,q:q.update(grouped_checksums=0)),('snapshot',lambda r,m,q:m.append({})),('value',lambda r,m,q:r[0].update(value='101')),('subset',lambda r,m,q:next(x for x in r if x['role']=='subset').update(role='category')),('Jan-Sep',lambda r,m,q:next(x for x in r if 'jan_sep' in x['quality_flag']).update(period_end='2013-12-31'))]
 for name,mutation in tests:
  rr,mm,qq=copy.deepcopy((rows,meta,qa));mutation(rr,mm,qq)
  try:validate(rr,mm,qq)
  except (ValueError,KeyError):continue
  raise RuntimeError('negative accepted '+name)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for n in EXPECTED_R12:shutil.copyfile(a.data/n,d/n)
  for n in EXPECTED_R12:
   (d/n).write_bytes((d/n).read_bytes()+b' ')
   try:read_exports(d)
   except ValueError:pass
   else:raise RuntimeError('hash mutation accepted '+n)
   shutil.copyfile(a.data/n,d/n)
 print('R12_OFFLINE_VALIDATION_PASS',len(rows),len(meta),len(tests),3,flush=True)
if __name__=='__main__':main()
