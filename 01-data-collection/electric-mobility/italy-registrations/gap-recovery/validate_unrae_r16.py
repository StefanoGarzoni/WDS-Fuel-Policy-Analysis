#!/usr/bin/env python3
"""Validate R16 frozen printed-label extraction and documented discrepancy."""
import argparse,calendar,collections,copy,datetime as dt,json,re,shutil,tempfile
from decimal import Decimal as D
from pathlib import Path
from normalize_unrae_r16 import SID,FIELDS,META,DOCS,FEB,ARCHIVES,VIS,MONTHLY,NATIVE_TOKENS,make_rows,checks,vintage_groups,digest,req,value
from validate_unrae_r9 import WIDTHS,read_csv
EXPECTED_R16={'unrae_r16_cells.csv':'c218e4e6a4f427d961664245246bc93d2479ac2f948143b4443ebfea9ab4e711','unrae_r16_qa.json':'3460d425c3182621313da65508512f5e7df46dc9ab3e9c0c3a0b81cd4cdea374','unrae_r16_snapshots.csv':'382a4ba4588adcbe159d04f591dc0c012e70dd76c5df5a10ecb8063a39b52c8d'}
COUNT=794
SOURCE_COUNTS={'190684e2':187,'576a88a7':207,'99b7bf0e':207,'ad5e47f8':118,'fc3b0fe1':75}
FLAGS={'age_denominator_unspecified':70,'chart_region_bbox':617,'chart_window_2022_2023':39,'comparison_unspecified':40,'cross_vintage_difference':22,'denominator_unspecified':26,'duplicate_pp_labels':10,'jan_to_month':656,'literal_amount_bins':45,'manual_visual_printed_label':617,'mixed_series_windows':20,'monthly_printed_only':138,'native_printed_label':177,'native_word_bbox':177,'printed_growth_basis_uncertain':144,'printed_share_sum_difference':5,'repeat_chart_label':24,'report_window_inferred':12,'used_legend_conflict':54,'visual_series_order':177}
SCOPES={'credit_full_commercial':45,'credit_full_new':422,'credit_full_used':327}

def canon(rows):return [{k:'' if v is None else str(v) for k,v in r.items()} for r in rows]
def read_exports(data):
 for n,h in EXPECTED_R16.items():req(digest(data/n)==h,'R16 export pin '+n)
 return read_csv(data/'unrae_r16_cells.csv',FIELDS),read_csv(data/'unrae_r16_snapshots.csv',META),json.loads((data/'unrae_r16_qa.json').read_text(encoding='utf8'))

def validate(rows,meta,qa):
 req(len(rows)==COUNT and not meta,'census/no new snapshots')
 req(collections.Counter(r['source_snapshot_sha256'][:8] for r in rows)==SOURCE_COUNTS,'source counts')
 req(len({r['cell_id'] for r in rows})==len({tuple(r[k] for k in ('source_snapshot_sha256','page','table_key','row_no','column_no')) for r in rows})==COUNT,'unique physical keys')
 req(len({(r['source_snapshot_sha256'],r['page'],r['bbox'],r['original_token']) for r in rows if 'native_word_bbox' in r['quality_flag']})==177,'native token physical uniqueness')
 for r in rows:
  req(r['source_id']==SID and all(len(r[k])<=v for k,v in WIDTHS.items() if k in r),'source/width')
  n=D(r['value']);req(n==value(r['original_token']) and n==n.quantize(D('.0001')) and (not r['metric'].endswith('_share_pct') or 0<=n<=100),'numeric token/range')
  req(r['family']=='annual' and r['geo']=='IT' and not r['report_month'] and r['cell_state']=='numeric' and r['metric'].startswith('r16_'),'scope')
  a,b=map(dt.date.fromisoformat,(r['period_start'],r['period_end']));req(2022<=a.year<=b.year<=2026 and a.year==b.year and a<=b and a.day==1 and b.day==calendar.monthrange(b.year,b.month)[1],'period')
  req(r['report_year']==str(DOCS[r['source_snapshot_sha256']][4]),'report vintage')
  req(r['comparison_year']==str(a.year-1) if r['metric'].endswith('_change_pct') else not r['comparison_year'],'comparison year')
  req((a.month==b.month and r['label']==a.strftime('%Y-%m')) if 'monthly_printed_only' in r['quality_flag'] else a.month==1,'period grain')
  req(r['original_token'].endswith(' pp') if r['metric'].endswith('_pp') else r['original_token'].endswith('%'),'units')
 charts=qa['charts'];req(set(charts)==set(DOCS)|{FEB} and sum(len(g) for g in charts.values())==44,'chart census')
 for h,cc in charts.items():
  pref=h[:8];pages={p for p,*_ in VIS.get(pref,[])}|set(MONTHLY.get(pref,{}));pages|={8,9,20} if pref=='ad5e47f8' else set();req(set(cc)=={str(x) for x in pages},'page census')
  for p,info in cc.items():
   method='native' if (pref,int(p)) in NATIVE_TOKENS else 'visual';req(info['method']==method,'method')
   if method=='native':
    tokens=info['tokens'];req(len({tuple(w['locator']) for w in tokens})==len(tokens) and len({tuple(w['bbox']) for w in tokens})==len(tokens),'native locator uniqueness');boxes=[w['bbox'] for w in tokens]
   else:
    x=info['image'];req(x['xref']>0 and x['width']>0 and x['height']>0 and re.fullmatch('[a-f0-9]{32}',x['decoded_md5']),'chart image identity');boxes=[x['bbox']]
   for b in boxes:req(len(b)==4 and 0<=b[0]<b[2]<=960 and 0<=b[1]<b[3]<=540,'bbox range')
  inv=qa['page_inventory'][h];count=41 if h==FEB else DOCS[h][3];req([x['page'] for x in inv]==list(range(1,count+1)) and {x['page'] for x in inv if x['status']=='selected_r16'}==pages,'page inventory')
 req(collections.Counter(x['status'] for inv in qa['page_inventory'].values() for x in inv)=={'pending_review':72,'context':42,'selected_r16':44,'selected_r15':37,'certified_r14':30,'certified_r13':16},'all edition inventory')
 rr,om=make_rows(charts);req(rows==canon(rr),'literal semantic equality');cc=checks(rr);bad=[x for x in cc if not x['passed']]
 req(len(cc)==104 and len(bad)==1 and bad[0]['key'][0].startswith('190684e2') and bad[0]['key'][1:4]==[14,'r16_new_price','r16_registration_price_share_pct'] and bad[0]['actual']=='97.3' and bad[0]['tolerance']=='0.25','known printed discrepancy only')
 req(qa['checks']==cc and qa['failed_checks']==bad and len(om)==138 and qa['omitted_grid_positions']==om,'reconciliation/omission QA')
 vv=[dict(key=[g[0][k] for k in ('market_scope','metric','label','period_start','period_end')],positions=[dict(source=r['source_snapshot_sha256'],page=r['page'],token=r['original_token'],value=r['value']) for r in g]) for g in vintage_groups(rr)]
 req(len(vv)==11 and vv==qa['cross_vintage_groups'],'vintage differences')
 req(qa['positions']==COUNT and qa['new_snapshots']==0 and qa['grouped_checksums']==112 and qa['metric_counts']==dict(collections.Counter(r['metric'] for r in rows)),'QA census')
 req({a['name']:a['sha256'] for a in qa['archives']}==ARCHIVES and qa['source_pdf_sha256']==sorted(set(DOCS)|{FEB}),'archive pins');req(dict(collections.Counter(r['market_scope'] for r in rows))==qa['scope_counts']==SCOPES and dict(collections.Counter(f for r in rows for f in r['quality_flag'].split(';')))==qa['flag_counts']==FLAGS,'flags/scopes')

def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);a=p.parse_args();rows,meta,qa=read_exports(a.data);validate(rows,meta,qa)
 tests=[('duplicate',lambda r,m,q:r.__setitem__(1,r[0].copy())),('geo',lambda r,m,q:r[0].update(geo='DE')),('ID',lambda r,m,q:r[0].update(cell_id='0'*64)),('token',lambda r,m,q:r[0].update(original_token='0%')),('value',lambda r,m,q:r[0].update(value='101')),('metric',lambda r,m,q:r[0].update(metric='monthly_count')),('period',lambda r,m,q:r[0].update(period_end='2021-12-31')),('comparison',lambda r,m,q:next(x for x in r if x['comparison_year']).update(comparison_year='1999')),('flag',lambda r,m,q:r[0].update(quality_flag='native_printed_label')),('bbox',lambda r,m,q:r[0].update(bbox='[0,0,1,1]')),('new snapshot',lambda r,m,q:m.append({})),('source',lambda r,m,q:r[0].update(source_snapshot_sha256='0'*64)),('wrong share',lambda r,m,q:next(x for x in r if x['metric'].endswith('_share_pct')).update(original_token='120%',value='120')),('checks',lambda r,m,q:q.update(checks=[])),('omission',lambda r,m,q:q.update(omitted_grid_positions=[])),('inventory',lambda r,m,q:q['page_inventory'][next(h for h in DOCS if h.startswith('190684e2'))][9].update(status='pending_review')),('native token',lambda r,m,q:q['charts'][next(h for h in DOCS if h.startswith('ad5e47f8'))]['6']['tokens'][0].update(token='0%')),('raster digest',lambda r,m,q:q['charts'][next(h for h in DOCS if h.startswith('190684e2'))]['10']['image'].update(decoded_md5='invalid')),('archive hash',lambda r,m,q:q['archives'][0].update(sha256='0'*64)),('duplicate flags',lambda r,m,q:next(x for x in r if 'repeat_chart_label' in x['quality_flag']).update(quality_flag='manual_visual_printed_label')),('vintage group',lambda r,m,q:q.update(cross_vintage_groups=[])),('known discrepancy',lambda r,m,q:q.update(failed_checks=[])),('pp confused with pct',lambda r,m,q:next(x for x in r if x['metric'].endswith('_pp')).update(original_token='0%')),('report vintage',lambda r,m,q:r[0].update(report_year='1999'))]
 for name,mutation in tests:
  rr,mm,qq=copy.deepcopy((rows,meta,qa));mutation(rr,mm,qq)
  try:validate(rr,mm,qq)
  except (ValueError,KeyError):continue
  raise RuntimeError('negative accepted '+name)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for n in EXPECTED_R16:shutil.copyfile(a.data/n,d/n)
  for n in EXPECTED_R16:
   (d/n).write_bytes((d/n).read_bytes()+b' ')
   try:read_exports(d)
   except ValueError:pass
   else:raise RuntimeError('hash mutation accepted '+n)
   shutil.copyfile(a.data/n,d/n)
 print('R16_OFFLINE_VALIDATION_PASS',len(rows),len(meta),len(tests),3,'known_source_discrepancies=1',flush=True)
if __name__=='__main__':main()
