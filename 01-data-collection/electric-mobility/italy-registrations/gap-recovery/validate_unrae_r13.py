#!/usr/bin/env python3
"""Frozen R13 printed-label export validation; hash and semantic mutation checks."""
import argparse,collections,copy,json,re,shutil,tempfile
from decimal import Decimal as D
from pathlib import Path
from normalize_unrae_r13 import SID,FIELDS,META,DOC,PIN,PAGES,PENDING,FLAG,records,metadata,checks,cross_checks,digest,req
from validate_unrae_r9 import WIDTHS,read_csv
EXPECTED_R13={'unrae_r13_cells.csv':'68504b3a653f207025d4c678986c08de002000dcefe6abbab04833c56294407f','unrae_r13_qa.json':'6b5ba8bf66c03ce3dc41c62c4b5806239ec850a21c32e489d7aff1f7ec46d169','unrae_r13_snapshots.csv':'b2f49f00cd68ed2f0d1a940c0f5858f2fa68fb6f1b9a6bcde6849c9fb4e9dc10'}
FLAGS={'manual_visual_printed_label':289,'chart_region_bbox':289,'jan_nov':72,'age_denominator_unspecified':20,'literal_amount_bins':15,'printed_growth_basis_uncertain':15,'duplicate_pp_labels':10,'comparison_unspecified':10,'used_legend_conflict':8,'prose_rounding_difference':2}
SCOPES={'credit_full_new':146,'credit_full_used':113,'credit_full_commercial':30}
def read_exports(data):
 for n,h in EXPECTED_R13.items():req(digest(data/n)==h,'R13 export pin '+n)
 return read_csv(data/'unrae_r13_cells.csv',FIELDS),read_csv(data/'unrae_r13_snapshots.csv',META),json.loads((data/'unrae_r13_qa.json').read_text(encoding='utf8'))
def canon(rows):return [{k:'' if v is None else str(v) for k,v in r.items()} for r in rows]
def validate(rows,meta,qa):
 req(len(rows)==289 and meta==canon(metadata()),'census/source metadata');req(len({r['cell_id'] for r in rows})==len({tuple(r[k] for k in ('source_snapshot_sha256','page','table_key','row_no','column_no')) for r in rows})==289,'unique physical keys')
 charts={int(k):v for k,v in qa['charts'].items()};req(set(charts)==set(PAGES) and len(charts)==16,'selected page census')
 for p,x in charts.items():
  bb=x['bbox'];req(len(bb)==4 and 0<=bb[0]<bb[2]<=960 and 0<=bb[1]<bb[3]<=540 and x['xref']>0 and x['width']>1000 and x['height']>500 and re.fullmatch('[a-f0-9]{32}',x['decoded_md5']),'chart identity/coordinates')
 rr=records(charts);req(rows==canon(rr),'frozen literal/semantic equality');req(qa['source_archive_sha256']==PIN and qa['source_pdf_sha256']==DOC and qa['positions']==289 and qa['new_snapshots']==1 and qa['documents']==1,'QA identities');req(qa['grouped_checksums']==38 and qa['metric_counts']==dict(collections.Counter(r['metric'] for r in rows)),'grouped checks')
 cc=checks(rr);req(len(cc)==40 and all(x['passed'] for x in cc) and qa['checks']==cc and qa['failed_checks']==[] and qa['conditional_cross_checks']==cross_checks(rr),'QA arithmetic and conditional comparisons');req(qa['omitted_grid_positions']==[dict(page=32,label='B-BERLINE',series='var.%',reason='overlapping category text; not sufficiently legible')],'omission')
 inventory=qa['page_inventory'];req([x['page'] for x in inventory]==list(range(1,42)) and {x['page'] for x in inventory if x['status']=='selected_chart'}==set(PAGES) and {x['page'] for x in inventory if x['status']=='pending_chart'}==set(PENDING),'page inventory')
 for r in rows+meta:req(r['source_id']==SID and all(len(r[k])<=v for k,v in WIDTHS.items() if k in r),'source/width')
 for r in rows:
  n=D(r['value']);req(n==n.quantize(D('.0001')) and (not r['metric'].endswith('_share_pct') or 0<=n<=100),'numeric range/precision');req(r['quality_flag'].startswith(FLAG),'chart provenance')
 req(dict(collections.Counter(r['market_scope'] for r in rows))==SCOPES and dict(collections.Counter(f for r in rows for f in r['quality_flag'].split(';')))==FLAGS,'scope/flag census')
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);a=p.parse_args();rows,meta,qa=read_exports(a.data);validate(rows,meta,qa)
 tests=[('duplicate',lambda r,m,q:r.__setitem__(1,r[0].copy())),('foreign',lambda r,m,q:r[0].update(geo='DE')),('ID',lambda r,m,q:r[0].update(cell_id='0'*64)),('token',lambda r,m,q:r[0].update(original_token='0%')),('value',lambda r,m,q:r[0].update(value='101')),('metric',lambda r,m,q:r[0].update(metric='monthly_count')),('period',lambda r,m,q:next(x for x in r if 'jan_nov' in x['quality_flag']).update(period_end='2025-12-31')),('flag',lambda r,m,q:r[0].update(quality_flag='manual_visual_printed_label')),('bbox',lambda r,m,q:r[0].update(bbox='[0,0,1,1]')),('digest format',lambda r,m,q:q['charts']['10'].update(decoded_md5='invalid')),('snapshot',lambda r,m,q:m[0].update(published_date='2025-12-31')),('subtotal',lambda r,m,q:next(x for x in r if x['role']=='subtotal').update(role='category')),('pp',lambda r,m,q:next(x for x in r if x['metric'].endswith('_pp')).update(metric='r13_reported_change_pct')),('source comparison',lambda r,m,q:q['conditional_cross_checks'][3].update(within_rounding=True)),('omission',lambda r,m,q:q.update(omitted_grid_positions=[])),('inventory',lambda r,m,q:q['page_inventory'][5].update(status='selected_chart'))]
 for name,mutation in tests:
  rr,mm,qq=copy.deepcopy((rows,meta,qa));mutation(rr,mm,qq)
  try:validate(rr,mm,qq)
  except (ValueError,KeyError):continue
  raise RuntimeError('negative accepted '+name)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for n in EXPECTED_R13:shutil.copyfile(a.data/n,d/n)
  for n in EXPECTED_R13:
   (d/n).write_bytes((d/n).read_bytes()+b' ')
   try:read_exports(d)
   except ValueError:pass
   else:raise RuntimeError('hash mutation accepted '+n)
   shutil.copyfile(a.data/n,d/n)
 print('R13_OFFLINE_VALIDATION_PASS',len(rows),len(meta),len(tests),3,flush=True)
if __name__=='__main__':main()
