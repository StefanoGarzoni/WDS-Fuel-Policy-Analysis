#!/usr/bin/env python3
"""Structural/semantic checks and negative tests of the frozen R11 claims."""
import argparse,collections,copy,datetime as dt,json,re,tempfile,shutil
from decimal import Decimal as D
from pathlib import Path
from normalize_unrae_r11 import CLAIMS,DOC,TABLE,HEADING,numeric_token, FULL_URL
from normalize_unrae_r9 import SID,FIELDS,META,req,digest,sha
from validate_unrae_r9 import WIDTHS,read_csv
EXPECTED_R11={'unrae_r11_cells.csv':'2c6a52214a936b0849946328cc4cd2fcff5cb2d2bbe9f0429048b9063b87ce00','unrae_r11_qa.json':'f3afff3fa495b8d3d049fd28483c1432af45a3066c7e74ca250452f33c8a8e6d','unrae_r11_snapshots.csv':'6490358b7948d93e7db5aa934cd5d4db8a096e885825ebbe1a474ee86000c197'}
def read_exports(data):
 for n,h in EXPECTED_R11.items():req(digest(data/n)==h,'R11 export pin '+n)
 return read_csv(data/'unrae_r11_cells.csv',FIELDS),read_csv(data/'unrae_r11_snapshots.csv',META),json.loads((data/'unrae_r11_qa.json').read_text(encoding='utf8'))
def validate(rows,meta,qa):
 req(len(rows)==26 and len(meta)==1,'census');req(len({r['cell_id'] for r in rows})==len({tuple(r[k] for k in ('source_snapshot_sha256','page','table_key','row_no','column_no')) for r in rows})==len({(r['page'],r['bbox']) for r in rows})==26,'physical uniqueness')
 m=meta[0];req(m['snapshot_sha256']==DOC and m['member_path']=='pdf/'+DOC+'.pdf','snapshot identity');req(m['published_date']=='2026-02-19' and m['publication_date_status']=='official_article_unique','publication date');req(m['archive_sha256']=='d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f' and m['archive_name']=='WDS_UNRAE_20261126_153548.zip' and m['url'].startswith('https://www.unrae.it/files/'),'archive lineage');req(dt.datetime.fromisoformat(m['retrieved_at']).tzinfo is not None,'retrieval time')
 for r in rows+meta:req(r['source_id']==SID and all(len(r[k])<=v for k,v in WIDTHS.items() if k in r),'source/width')
 loc={x['row_no']:x for x in qa['locators']};req(len(loc)==26,'native locator census');req({int(r['row_no']) for r in rows}==set(range(1,27)),'row sequence')
 for r in rows:
  i=int(r['row_no']);page,wl,tok,v,metric,seg,label,period,comp,extra=CLAIMS[i-1];flags='native_prose_claim'+(';' + extra if extra else '')
  req(r['source_snapshot_sha256']==DOC and r['geo']=='IT' and r['table_key']==TABLE and int(r['page'])==page and r['column_no']=='1','identity/coordinates');req(r['cell_id']==sha(json.dumps([DOC,page,TABLE,i,1],separators=(',',':')).encode()),'cell identity');req(r['metric']==metric and r['market_scope']=='credit_press_'+seg and r['label']==label and r['source_heading']==HEADING and r['role']=='category' and not r['parent_label'],'semantic scope');req(r['family']=='annual' and r['report_year']=='2025' and not r['report_month'] and (r['period_start'],r['period_end'])==period and r['comparison_year']==(str(comp) if comp else ''),'period');req(r['quality_flag']==flags and r['original_token']==tok and r['cell_state']=='numeric','token/quality flags');n=D(r['value']);req(n==D(v)==numeric_token(tok,flags) and n==n.quantize(D('.0001')),'numeric normalization');req(not metric.endswith('_count') or (n>=0 and n==n.to_integral_value()),'count precision');req(not metric.endswith('_share_pct') or 0<=n<=100,'share range');req(not metric.endswith('_yoy_pct') or n>=-100,'change range');bbox=json.loads(r['bbox']);p=loc[i];req(len(bbox)==4 and bbox[0]<bbox[2] and bbox[1]<bbox[3] and p['bbox']==bbox and p['page']==page and p['word_locator']==list(wl) and p['token']==tok and re.fullmatch('[0-9a-f]{64}',p['paragraph_sha256']) and p['metric']==metric and p['scope']==seg and p['period']==list(period) and p['comparison_year']==comp,'native locator')
 req(qa['positions']==26 and qa['documents']==1 and qa['pages']==2 and qa['native_token_matches']==26 and qa['metric_counts']==dict(collections.Counter(r['metric'] for r in rows)) and qa['scope_counts']=={'credit_press_new':10,'credit_press_used':13,'credit_press_commercial':3} and qa['grouped_checksums']==13 and qa['full_report_pdf']==FULL_URL and qa['full_report_included'] is False,'QA census')
 req(sum('negative_from_prose' in r['quality_flag'] for r in rows)==2 and sum('denominator_market_unspecified' in r['quality_flag'] for r in rows)==2 and sum('jan_nov_comparison' in r['quality_flag'] for r in rows)==3,'semantic flags')
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);a=p.parse_args();rows,meta,qa=read_exports(a.data);validate(rows,meta,qa)
 tests=[('duplicate row',lambda r,m,q:r.__setitem__(1,r[0].copy())),('foreign geography',lambda r,m,q:r[0].update(geo='DE')),('wrong cell ID',lambda r,m,q:r[0].update(cell_id='0'*64)),('wrong token',lambda r,m,q:r[0].update(original_token='0')),('wrong comparison year',lambda r,m,q:r[0].update(comparison_year='1970')),('missing snapshot',lambda r,m,q:m.pop()),('wrong publication date',lambda r,m,q:m[0].update(published_date='2025-01-01')),('wrong period',lambda r,m,q:r[19].update(period_end='2025-12-31')),('fractional count',lambda r,m,q:r[1].update(value='1.1')),('false QA',lambda r,m,q:q.update(full_report_included=True)),('scope violation',lambda r,m,q:r[2].update(metric='credit_granted_count')),('wrong native region',lambda r,m,q:r[0].update(bbox='[0,0,1,1]')),('lost negative sign',lambda r,m,q:r[6].update(value='15.3',quality_flag='native_prose_claim')),('percentage points misclassified',lambda r,m,q:r[4].update(metric='credit_request_vehicle_price_share_change_pct')),('lost denominator flag',lambda r,m,q:r[5].update(quality_flag='native_prose_claim'))]
 for name,mutation in tests:
  rr,mm,qq=copy.deepcopy((rows,meta,qa));mutation(rr,mm,qq)
  try:validate(rr,mm,qq)
  except (ValueError,KeyError):continue
  raise RuntimeError('negative accepted '+name)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for n in EXPECTED_R11:shutil.copyfile(a.data/n,d/n)
  for n in EXPECTED_R11:
   (d/n).write_bytes((d/n).read_bytes()+b' ')
   try:read_exports(d)
   except ValueError:pass
   else:raise RuntimeError('hash mutation accepted '+n)
   shutil.copyfile(a.data/n,d/n)
 print('R11_OFFLINE_VALIDATION_PASS',len(rows),len(meta),len(tests),3,flush=True)
if __name__=='__main__':main()
