#!/usr/bin/env python3
"""Frozen R14 export validation and adversarial mutations."""
import argparse,calendar,collections,copy,datetime as dt,json,re,shutil,tempfile
from decimal import Decimal as D
from pathlib import Path
from normalize_unrae_r14 import SID,FIELDS,META,DOCS,FEB,ARCHIVES,RAW,REGIONAL,NATIVE,make_rows,checks,digest,req,val
from validate_unrae_r9 import WIDTHS,read_csv
EXPECTED_R14={'unrae_r14_cells.csv':'44593ada7ac1e983d99b163b9a2951993c1f28a7dd4f812768dab577b27ae775','unrae_r14_qa.json':'0e6b25548092438481da7fa3bedfb0c6d8039393f05199ed00253d83a9076de8','unrae_r14_snapshots.csv':'22ea4501aac5876bfa7abcc300eb7c32fb460088abdcdd8f6a38de22fc6c6abb'}
FLAGS={'chart_region_bbox':494,'cross_vintage_difference':34,'jan_nov':40,'jan_to_month':471,'manual_visual_printed_label':494,'native_printed_label':174,'native_word_bbox':174,'printed_growth_basis_uncertain':157,'provisional':39,'year_label_only':78}
SCOPES={'credit_full_commercial':193,'credit_full_new':235,'credit_full_used':240}
def canon(rows):return [{k:'' if v is None else str(v) for k,v in r.items()} for r in rows]
def read_exports(data):
 for n,h in EXPECTED_R14.items():req(digest(data/n)==h,'R14 export pin '+n)
 return read_csv(data/'unrae_r14_cells.csv',FIELDS),read_csv(data/'unrae_r14_snapshots.csv',META),json.loads((data/'unrae_r14_qa.json').read_text(encoding='utf8'))
def validate(rows,meta,qa):
 req(len(rows)==668 and len(meta)==5 and {r['snapshot_sha256'] for r in meta}==set(DOCS),'census');req(len({r['cell_id'] for r in rows})==len({tuple(r[k] for k in ('source_snapshot_sha256','page','table_key','row_no','column_no')) for r in rows})==668,'unique keys')
 req({r['source_snapshot_sha256'] for r in rows}==set(DOCS)|{FEB},'source coverage')
 for r in rows+meta:req(r['source_id']==SID and all(len(r[k])<=v for k,v in WIDTHS.items() if k in r),'source/width')
 for r in meta:
  aid,date,title,pages,y=DOCS[r['snapshot_sha256']];req(r['published_date']==date and r['publication_date_status']=='official_article_unique' and r['member_path']=='pdf/'+r['snapshot_sha256']+'.pdf' and ARCHIVES.get(r['archive_name'])==r['archive_sha256'] and r['archive_name']!='WDS_UNRAE_CREDIT_MOBILITY_FULL_REVIEW.zip','metadata provenance');req(dt.datetime.fromisoformat(r['retrieved_at']).tzinfo is not None and r['url'].startswith(('https://unrae.it/','https://gw173.unrae.it/','https://www.unrae.it/')),'metadata retrieval')
 charts=qa['charts'];req(set(charts)==set(DOCS)|{FEB} and sum(len(g) for g in charts.values())==30,'chart census')
 for h,cc in charts.items():
  pages={str(x[0]) for x in (REGIONAL if h==FEB else RAW[h[:8]])};req(set(cc)==pages,'page census')
  for p,info in cc.items():
   native=int(p) in NATIVE.get(h[:8],set());req(info['method']==('native' if native else 'visual'),'extraction method')
   if native:
    tokens=info['tokens'];req(len({tuple(w['locator']) for w in tokens})==len(tokens) and len({tuple(w['bbox']) for w in tokens})==len(tokens),'native locator uniqueness');boxes=[w['bbox'] for w in tokens]
   else:
    req(info['xref']>0 and info['width']>500 and info['height']>300 and re.fullmatch('[a-f0-9]{32}',info['decoded_md5']),'chart image identity');boxes=[info['bbox']]
   for b in boxes:req(len(b)==4 and 0<=b[0]<b[2]<=960 and 0<=b[1]<b[3]<=540,'bbox range')
  inv=qa['page_inventory'][h];count=41 if h==FEB else DOCS[h][3];req([x['page'] for x in inv]==list(range(1,count+1)) and {str(x['page']) for x in inv if x['status']=='selected_r14'}==pages,'page inventory')
 rr,om=make_rows(charts);req(rows==canon(rr),'literal semantic equality');cc,rev=checks(rr);req(len(cc)==77 and all(x['passed'] for x in cc) and qa['checks']==cc and qa['failed_checks']==[] and len(rev)==17 and qa['revision_groups']==rev and len(om)==3 and qa['omitted_grid_positions']==om,'arithmetic/revision/omission QA');req(qa['positions']==668 and qa['new_snapshots']==5 and qa['grouped_checksums']==60 and qa['metric_counts']==dict(collections.Counter(r['metric'] for r in rows)),'QA census')
 req({a['name']:a['sha256'] for a in qa['archives']}==ARCHIVES and qa['source_pdf_sha256']==sorted(set(DOCS)|{FEB}),'QA source archive')
 for r in rows:
  n=D(r['value']);req(n==val(r['original_token']) and n==n.quantize(D('.0001')) and (not r['metric'].endswith('_share_pct') or 0<=n<=100),'numeric bounds');req(r['family']=='annual' and r['geo']=='IT' and not r['report_month'] and r['cell_state']=='numeric' and r['metric']!='monthly_count','scope')
 req(dict(collections.Counter(r['market_scope'] for r in rows))==qa['scope_counts']==SCOPES and dict(collections.Counter(f for r in rows for f in r['quality_flag'].split(';')))==qa['flag_counts']==FLAGS,'flags/scopes')
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);a=p.parse_args();rows,meta,qa=read_exports(a.data);validate(rows,meta,qa)
 tests=[('duplicate',lambda r,m,q:r.__setitem__(1,r[0].copy())),('geo',lambda r,m,q:r[0].update(geo='DE')),('ID',lambda r,m,q:r[0].update(cell_id='0'*64)),('token',lambda r,m,q:r[0].update(original_token='0%')),('value',lambda r,m,q:r[0].update(value='101')),('metric',lambda r,m,q:r[0].update(metric='monthly_count')),('period',lambda r,m,q:r[0].update(period_end='2023-12-31')),('flag',lambda r,m,q:r[0].update(quality_flag='native_printed_label')),('bbox',lambda r,m,q:r[0].update(bbox='[0,0,1,1]')),('snapshot',lambda r,m,q:m[0].update(published_date='2025-12-31')),('subtotal',lambda r,m,q:next(x for x in r if x['role']=='subtotal').update(role='category')),('archive',lambda r,m,q:m[0].update(archive_sha256='0'*64)),('missing source',lambda r,m,q:m.pop()),('revision',lambda r,m,q:q.update(revision_groups=[])),('omission',lambda r,m,q:q.update(omitted_grid_positions=[])),('inventory',lambda r,m,q:q['page_inventory'][FEB][5].update(status='selected_r14')),('native token',lambda r,m,q:q['charts'][next(h for h in DOCS if h.startswith('ad5e47f8'))]['11']['tokens'][0].update(token='0%')),('raster digest',lambda r,m,q:q['charts'][FEB]['16'].update(decoded_md5='invalid'))]
 for name,mutation in tests:
  rr,mm,qq=copy.deepcopy((rows,meta,qa));mutation(rr,mm,qq)
  try:validate(rr,mm,qq)
  except (ValueError,KeyError):continue
  raise RuntimeError('negative accepted '+name)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for n in EXPECTED_R14:shutil.copyfile(a.data/n,d/n)
  for n in EXPECTED_R14:
   (d/n).write_bytes((d/n).read_bytes()+b' ')
   try:read_exports(d)
   except ValueError:pass
   else:raise RuntimeError('hash mutation accepted '+n)
   shutil.copyfile(a.data/n,d/n)
 print('R14_OFFLINE_VALIDATION_PASS',len(rows),len(meta),len(tests),3,flush=True)
if __name__=='__main__':main()
