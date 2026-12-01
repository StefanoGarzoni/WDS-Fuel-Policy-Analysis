#!/usr/bin/env python3
"""Frozen R15 validation, semantic checks and negative mutations."""
import argparse,calendar,collections,copy,datetime as dt,json,re,shutil,tempfile
from decimal import Decimal as D
from pathlib import Path
from normalize_unrae_r15 import SID,FIELDS,META,DOCS,FEB,ARCHIVES,NATIVE,EXTRA,MONTHS,MAPS,CLAIMS,make_rows,check_rows,digest,req,val
from validate_unrae_r9 import WIDTHS,read_csv
EXPECTED_R15={'unrae_r15_cells.csv': '276ea988021932b7f0075aaa949621c69dc075184fb53934fd0664de05c56cdf', 'unrae_r15_qa.json': '69e86800ab76149ac61bbf49570778e992acc357aea16920ed35bcf50759615e', 'unrae_r15_snapshots.csv': '382a4ba4588adcbe159d04f591dc0c012e70dd76c5df5a10ecb8063a39b52c8d'}
FLAGS={'age_denominator_unspecified': 30, 'chart_region_bbox': 308, 'chart_window_2024_2025': 68, 'denominator_unspecified': 22, 'jan_to_month': 327, 'literal_amount_bins': 15, 'manual_visual_printed_label': 308, 'monthly_printed_only': 200, 'native_printed_claim': 11, 'native_printed_label': 666, 'native_word_bbox': 677, 'printed_growth_basis_uncertain': 67, 'prose_period_unspecified': 2, 'provisional': 40, 'repeat_chart_label': 124, 'top5': 34, 'used_legend_conflict': 26, 'visual_map_region': 108, 'visual_region_order': 399, 'visual_series_order': 267, 'year_label_only': 399}
SCOPES={'credit_full_commercial': 285, 'credit_full_new': 388, 'credit_full_used': 312}
COUNT=985
SOURCE_COUNTS={'ad5e47f8':332,'fc3b0fe1':334,'5b4667d1':319}
def canon(rows):return [{k:'' if v is None else str(v) for k,v in r.items()} for r in rows]
def read_exports(data):
 for n,h in EXPECTED_R15.items():req(digest(data/n)==h,'R15 export pin '+n)
 return read_csv(data/'unrae_r15_cells.csv',FIELDS),read_csv(data/'unrae_r15_snapshots.csv',META),json.loads((data/'unrae_r15_qa.json').read_text(encoding='utf8'))
def validate(rows,meta,qa):
 req(len(rows)==COUNT and not meta,'census/no new snapshots')
 req(collections.Counter(r['source_snapshot_sha256'][:8] for r in rows)==SOURCE_COUNTS,'source counts')
 req(len({r['cell_id'] for r in rows})==len({tuple(r[k] for k in ('source_snapshot_sha256','page','table_key','row_no','column_no')) for r in rows})==COUNT,'unique physical keys')
 req(len({(r['source_snapshot_sha256'],r['page'],r['bbox'],r['original_token']) for r in rows if 'native_word_bbox' in r['quality_flag']})==677,'native token physical uniqueness')
 for r in rows:
  req(r['source_id']==SID and all(len(r[k])<=v for k,v in WIDTHS.items() if k in r),'source/width');n=D(r['value']);req(n==val(r['original_token'].rstrip(',.)')) and n==n.quantize(D('.0001')) and (not r['metric'].endswith('_share_pct') or 0<=n<=100),'numeric token/range');req(r['family']=='annual' and r['geo']=='IT' and not r['report_month'] and r['cell_state']=='numeric' and r['metric'].startswith('r15_'),'scope');a,b=map(dt.date.fromisoformat,(r['period_start'],r['period_end']));req(2022<=a.year<=b.year<=2025 and a.year==b.year and a<=b and a.day==1 and b.day==calendar.monthrange(b.year,b.month)[1],'period');req(r['comparison_year']==str(a.year-1) if r['metric'].endswith('_change_pct') else not r['comparison_year'],'comparison year');req((a.month==b.month and r['label']==a.strftime('%Y-%m')) if 'monthly_printed_only' in r['quality_flag'] else True,'monthly period')
 charts=qa['charts'];req(set(charts)==set(DOCS)|{FEB} and sum(len(g) for g in charts.values())==37,'chart census')
 for h,cc in charts.items():
  pages=set(MONTHS)|set(MAPS)|set(CLAIMS) if h==FEB else {x[0] for x in NATIVE.get(h[:8],[])}|{x[0] for x in EXTRA.get(h[:8],[])};req(set(cc)=={str(x) for x in pages},'page census')
  for p,info in cc.items():
   method='native' if h!=FEB else 'native_claim' if int(p) in CLAIMS else 'visual';req(info['method']==method,'method')
   if method.startswith('native'):
    tokens=info['tokens'];req(len({tuple(w['locator']) for w in tokens})==len(tokens) and len({tuple(w['bbox']) for w in tokens})==len(tokens),'native locator uniqueness');boxes=[w['bbox'] for w in tokens]
   else:
    images=info['images'];req(len({x['xref'] for x in images})==len(images) and all(x['xref']>0 and x['width']>0 and x['height']>0 and re.fullmatch('[a-f0-9]{32}',x['decoded_md5']) for x in images),'chart image identity');boxes=[x['bbox'] for x in images]
   for b in boxes:req(len(b)==4 and 0<=b[0]<b[2]<=960 and 0<=b[1]<b[3]<=540,'bbox range')
  inv=qa['page_inventory'][h];count=41 if h==FEB else DOCS[h][3];req([x['page'] for x in inv]==list(range(1,count+1)) and {x['page'] for x in inv if x['status']=='selected_r15'}==pages,'page inventory')
 req(collections.Counter(x['status'] for inv in qa['page_inventory'].values() for x in inv)=={'pending_review':116,'context':42,'selected_r15':37,'certified_r14':30,'certified_r13':16},'all edition inventory')
 rr,om=make_rows(charts);req(rows==canon(rr),'literal semantic equality');cc=check_rows(rr);req(len(cc)==96 and all(x['passed'] for x in cc) and qa['checks']==cc and qa['failed_checks']==[] and len(om)==144 and qa['omitted_grid_positions']==om,'arithmetic/repeat/omission QA');req(qa['positions']==COUNT and qa['new_snapshots']==0 and qa['grouped_checksums']==82 and qa['metric_counts']==dict(collections.Counter(r['metric'] for r in rows)),'QA census')
 req({a['name']:a['sha256'] for a in qa['archives']}==ARCHIVES and qa['source_pdf_sha256']==sorted(set(DOCS)|{FEB}),'archive pins');req(dict(collections.Counter(r['market_scope'] for r in rows))==qa['scope_counts']==SCOPES and dict(collections.Counter(f for r in rows for f in r['quality_flag'].split(';')))==qa['flag_counts']==FLAGS,'flags/scopes')
 req(len(qa['summary_exclusions'])==4,'summary exclusions')
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);a=p.parse_args();rows,meta,qa=read_exports(a.data);validate(rows,meta,qa)
 tests=[('duplicate',lambda r,m,q:r.__setitem__(1,r[0].copy())),('geo',lambda r,m,q:r[0].update(geo='DE')),('ID',lambda r,m,q:r[0].update(cell_id='0'*64)),('token',lambda r,m,q:r[0].update(original_token='0%')),('value',lambda r,m,q:r[0].update(value='101')),('metric',lambda r,m,q:r[0].update(metric='monthly_count')),('period',lambda r,m,q:r[0].update(period_end='2021-12-31')),('comparison',lambda r,m,q:next(x for x in r if x['comparison_year']).update(comparison_year='1999')),('flag',lambda r,m,q:r[0].update(quality_flag='native_printed_label')),('bbox',lambda r,m,q:r[0].update(bbox='[0,0,1,1]')),('new snapshot',lambda r,m,q:m.append({})),('source',lambda r,m,q:r[0].update(source_snapshot_sha256='0'*64)),('wrong share',lambda r,m,q:next(x for x in r if x['metric'].endswith('_share_pct')).update(original_token='120%',value='120')),('checks',lambda r,m,q:q.update(checks=[])),('omission',lambda r,m,q:q.update(omitted_grid_positions=[])),('inventory',lambda r,m,q:q['page_inventory'][FEB][5].update(status='pending_review')),('native token',lambda r,m,q:q['charts'][next(h for h in DOCS if h.startswith('ad5e47f8'))]['13']['tokens'][0].update(token='0%')),('raster digest',lambda r,m,q:q['charts'][FEB]['6']['images'][0].update(decoded_md5='invalid')),('archive hash',lambda r,m,q:q['archives'][0].update(sha256='0'*64)),('duplicate flags',lambda r,m,q:next(x for x in r if 'repeat_chart_label' in x['quality_flag']).update(quality_flag='manual_visual_printed_label'))]
 for name,mutation in tests:
  rr,mm,qq=copy.deepcopy((rows,meta,qa));mutation(rr,mm,qq)
  try:validate(rr,mm,qq)
  except (ValueError,KeyError):continue
  raise RuntimeError('negative accepted '+name)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for n in EXPECTED_R15:shutil.copyfile(a.data/n,d/n)
  for n in EXPECTED_R15:
   (d/n).write_bytes((d/n).read_bytes()+b' ')
   try:read_exports(d)
   except ValueError:pass
   else:raise RuntimeError('hash mutation accepted '+n)
   shutil.copyfile(a.data/n,d/n)
 print('R15_OFFLINE_VALIDATION_PASS',len(rows),len(meta),len(tests),3,flush=True)
if __name__=='__main__':main()
