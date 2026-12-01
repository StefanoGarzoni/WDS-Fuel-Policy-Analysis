#!/usr/bin/env python3
"""Independent export structural/semantic preflight; no SQL dependency."""
import argparse,collections,copy,csv,datetime as dt,json,re
from decimal import Decimal as D
from pathlib import Path
from normalize_unrae_r9 import SID,FIELDS,META,req,digest,sha
from validate_unrae_r9 import WIDTHS,read_csv
from normalize_unrae_r10 import DATA,num
EXPECTED_R10={'unrae_r10_cells.csv':'590ec935645d5d4212fbc05234d96fa7d04728fd1fd2acb69aa5d964fad9014d','unrae_r10_qa.json':'695eebb7dd87b0ecbd9c42901e1b10b842960a853ef756d56e47d17aca645531','unrae_r10_snapshots.csv':'3c0b1136907dec0214e6a034dbbd1586e09e8582d16ee8ec064048eaa6242ebf'}
METRICS={'book_raster_hybrid_diesel_count':26,'book_raster_hybrid_gasoline_count':26,'book_raster_hybrid_plugin_count':8,'book_raster_registration_change_pct':68,'book_raster_registration_count':76,'book_raster_registration_share_pct':74}
DATES={'025111bc':'2018-02-12','06fe8d53':'2014-01-17','1c68bb73':'2014-01-17','60375892':'2015-01-22','806f142d':'2016-01-22','a839b295':'2017-01-24','b3600004':'2019-02-05'}
ROW_METRICS=['book_raster_registration_count','book_raster_registration_share_pct','book_raster_registration_change_pct','book_raster_hybrid_gasoline_count','book_raster_hybrid_diesel_count','book_raster_hybrid_plugin_count']
def read_exports(data):
 for n,h in EXPECTED_R10.items():req(digest(data/n)==h,'R10 export pin '+n)
 return read_csv(data/'unrae_r10_cells.csv',FIELDS),read_csv(data/'unrae_r10_snapshots.csv',META),json.loads((data/'unrae_r10_qa.json').read_text(encoding='utf8'))
def validate(rows,meta,qa):
 req(len(rows)==278 and len(meta)==7,'census');req(collections.Counter(r['metric'] for r in rows)==METRICS,'metrics')
 req(len({r['cell_id'] for r in rows})==len({tuple(r[k] for k in ('source_snapshot_sha256','page','table_key','row_no','column_no')) for r in rows})==278,'physical keys')
 snaps={m['snapshot_sha256']:m for m in meta};req(len(snaps)==7 and {r['source_snapshot_sha256'] for r in rows}==set(snaps),'snapshot coverage')
 for r in rows+meta:
  req(r['source_id']==SID and all(len(r[k])<=v for k,v in WIDTHS.items() if k in r),'source/width')
 for h,m in snaps.items():
  req(re.fullmatch('[0-9a-f]{64}',h) and h[:8] in DATA,'snapshot hash');req(m['publication_date_status']=='official_article_unique' and m['published_date']==DATES[h[:8]] and m['member_path']=='pdf/'+h+'.pdf','snapshot date/path');req(m['archive_sha256']=='d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f' and m['archive_name']=='WDS_UNRAE_20261126_153548.zip' and m['url'].startswith('https://www.unrae.it/files/'),'archive lineage');req(dt.datetime.fromisoformat(m['retrieved_at']).tzinfo is not None,'retrieval time')
 chartmap={(c['snapshot_sha256'],c['page'],c['table_key']):c for c in qa['charts']};req(len(chartmap)==14,'chart census')
 for r in rows:
  h=r['source_snapshot_sha256'];page,i,j,yr=map(int,(r['page'],r['row_no'],r['column_no'],r['report_year']));d=DATA[h[:8]];t=r['table_key'];metric=r['metric'];v=D(r['value']);req(t in ('book_raster_electric','book_raster_hybrid'),'table');hy=t.endswith('hybrid');req(r['geo']=='IT' and yr==d[0] and page==d[1]-int(hy) and 1<=i<=(6 if hy else 3) and 1<=j<=yr-d[2]+1,'geo/coordinates');req(metric==ROW_METRICS[i-1],'metric');seq=d[6:] if hy else d[3:6];req(seq[i-1] is not None and r['original_token']==seq[i-1].split()[j-1] and r['original_token']!='-','frozen visual token');req(r['cell_id']==sha(json.dumps([h,page,t,i,j],separators=(',',':')).encode()),'cell identity');bbox=json.loads(r['bbox']);req(bbox==chartmap[h,page,t]['chart_bbox'] and len(bbox)==4 and bbox[0]<bbox[2] and bbox[1]<bbox[3],'chart region');req(r['cell_state']=='numeric' and v==num(r['original_token']) and v==v.quantize(D('.0001')),'numeric token');req(v>=-100 if i==3 else v>=0,'range');req(i!=2 or v<=100,'share range');req(i in (2,3) or v==v.to_integral_value(),'count precision');y=d[2]+j-1;req(r['family']=='annual' and not r['report_month'] and r['period_start']==f'{y}-01-01' and r['period_end']==f'{y}-12-31' and r['comparison_year']==(str(y-1) if i==3 else ''),'annual period');req(r['market_scope']=='book_raster_as_reported' and 'manual_visual_printed_label;chart_region_bbox' in r['quality_flag'],'scope/method');lab='Ibride' if hy else 'Elettriche';req(r['label']==(lab if i<=3 else ['Benzina','Diesel','Plug-in'][i-4]) and r['parent_label']==('' if i<=3 else lab) and r['role']==('category' if i<=3 else 'subset'),'label/subset');req(('identical_chart_variant' in r['quality_flag'])==(h[:8] in ('06fe8d53','1c68bb73')),'variant flag')
 req(sum('printed_yoy_difference' in r['quality_flag'] for r in rows)==1,'difference flag');req(qa['positions']==278 and qa['documents']==7 and qa['metric_counts']==METRICS and len(qa['checks'])==84 and len(qa['failed_checks'])==1 and sum(not x['passed'] for x in qa['checks'])==1 and len(qa['revision_groups'])==21 and len(qa['omitted'])==10,'QA census');req(qa['failed_checks'][0]['snapshot_sha256'].startswith('025111bc') and qa['failed_checks'][0]['year']==2016 and qa['failed_checks'][0]['actual']=='47.4','QA discrepancy');req(len({(r['source_snapshot_sha256'],r['table_key'],r['metric']) for r in rows})==qa['grouped_checksums']==51,'grouped checksum census')
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);a=p.parse_args();rows,meta,qa=read_exports(a.data);validate(rows,meta,qa)
 tests=[('duplicate row',lambda r,m,q:r.__setitem__(1,r[0].copy())),('foreign geography',lambda r,m,q:r[0].update(geo='DE')),('wrong cell ID',lambda r,m,q:r[0].update(cell_id='0'*64)),('wrong visual token',lambda r,m,q:r[0].update(original_token='0')),('wrong comparison year',lambda r,m,q:next(x for x in r if x['comparison_year']).update(comparison_year='1970')),('missing snapshot',lambda r,m,q:m.pop()),('wrong publication date',lambda r,m,q:m[0].update(published_date='2020-01-01')),('wrong period',lambda r,m,q:r[0].update(period_end='1970-01-01')),('fractional count',lambda r,m,q:next(x for x in r if x['metric'].endswith('_count')).update(value='1.1',original_token='1,1')),('false QA',lambda r,m,q:q.update(failed_checks=[])),('scope violation',lambda r,m,q:r[0].update(market_scope='whole_market_as_reported')),('wrong chart region',lambda r,m,q:r[0].update(bbox='[0,0,1,1]')),('lost variant flag',lambda r,m,q:next(x for x in r if 'identical_chart_variant' in x['quality_flag']).update(quality_flag='manual_visual_printed_label;chart_region_bbox'))]
 for name,mutation in tests:
  rr,mm,qq=copy.deepcopy((rows,meta,qa));mutation(rr,mm,qq)
  try:validate(rr,mm,qq)
  except (ValueError,KeyError):continue
  raise RuntimeError('negative accepted '+name)
 # Test exact hash rejection without changing the source exports.
 import tempfile,shutil
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for n in EXPECTED_R10:shutil.copyfile(a.data/n,d/n)
  for n in EXPECTED_R10:
   (d/n).write_bytes((d/n).read_bytes()+b' ')
   try:read_exports(d)
   except ValueError:pass
   else:raise RuntimeError('hash mutation accepted '+n)
   shutil.copyfile(a.data/n,d/n)
 print('R10_OFFLINE_VALIDATION_PASS',len(rows),len(meta),len(tests),3,flush=True)
if __name__=='__main__':main()
