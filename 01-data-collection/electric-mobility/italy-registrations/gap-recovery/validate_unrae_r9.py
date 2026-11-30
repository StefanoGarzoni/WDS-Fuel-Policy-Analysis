#!/usr/bin/env python3
"""Independent R9 export preflight and adversarial checks, no SQL dependencies."""
import argparse,calendar,collections,csv,datetime as dt,json,re,copy
from decimal import Decimal as D
from pathlib import Path
from normalize_unrae_r9 import FIELDS,META,SID,sha,digest,req
EXPECTED_R9={'unrae_r9_cells.csv':'755ad69add806f7cf209ab855ec3e82615d134d854906a564f901e1115749c2a','unrae_r9_qa.json':'05ba31ba141c32ad579eca0651a01c2bb30ed9814795b6bee8082a81991b4d51','unrae_r9_snapshots.csv':'de044022213b868e7af555542e51e6272293d5ea096f6c171e571066858355c7'}
WIDTHS={'source_id':64,'source_snapshot_sha256':64,'snapshot_sha256':64,'cell_id':64,'archive_sha256':64,'archive_name':128,'member_path':160,'url':1000,'retrieved_at':40,'publication_date_status':40,'family':16,'table_key':64,'geo':2,'market_scope':40,'source_heading':255,'label':100,'role':32,'parent_label':100,'metric':64,'original_token':64,'cell_state':16,'bbox':128,'quality_flag':128}
DOCS={'91cead0d':(192,'2021-01-04','2020-12-01',2),'d4a72683':(192,'2020-12-01','2020-11-01',2),'a3c53c4e':(18,'2019-01-02',None,3),'eac6f7b8':(82,'2025-01-02','2024-12-01',None)}
METRICS={'press_co2_channel_count':192,'press_co2_channel_change_pct':192,'self_registration_stock_count':9,'self_registration_stock_share_pct':9,'press_market_count':4,'press_market_change_pct':2,'press_user_count':5,'press_user_share_pct':5,'press_electric_count':5,'press_electric_change_pct':5,'press_electric_share_pct':5,'press_fuel_count':8,'press_fuel_share_pct':8,'press_area_share_pct':10,'press_co2_band_share_pct':6,'press_co2_unspecified_g_km':1,'press_co2_change_pct':1,'press_fleet_euro_share_pct':8,'press_fleet_count':2,'press_fleet_fuel_share_pct':7}
TABLES={'press_co2_channel_month':{'press_co2_channel_count','press_co2_channel_change_pct'},'press_co2_channel_ytd':{'press_co2_channel_count','press_co2_channel_change_pct'},'press_self_registration_stock':{'self_registration_stock_count','self_registration_stock_share_pct'},'press_market_headline':{'press_market_count','press_market_change_pct'},'press_users_dec24':{'press_user_count','press_user_share_pct'},'press_electric_dec24':{'press_electric_count','press_electric_change_pct','press_electric_share_pct'},'press_fuels_dec24':{'press_fuel_count','press_fuel_share_pct'},'press_area_share_2024':{'press_area_share_pct'},'press_co2_band_2024':{'press_co2_band_share_pct'},'press_co2_mean_2024':{'press_co2_unspecified_g_km','press_co2_change_pct'},'press_fleet_euro':{'press_fleet_euro_share_pct','press_fleet_count'},'press_fleet_fuel':{'press_fleet_fuel_share_pct','press_fleet_count'}}
def read_csv(p,fields):
 with p.open(encoding='utf8',newline='') as f:
  rr=csv.DictReader(f);req(rr.fieldnames==fields,'header');return list(rr)
def read_exports(data):
 for n,h in EXPECTED_R9.items():req(digest(data/n)==h,'R9 export pin '+n)
 return read_csv(data/'unrae_r9_cells.csv',FIELDS),read_csv(data/'unrae_r9_snapshots.csv',META),json.loads((data/'unrae_r9_qa.json').read_text(encoding='utf8'))
def validate(rows,meta,qa):
 req(len(rows)==484 and len(meta)==4,'census');req(collections.Counter(r['metric'] for r in rows)==METRICS,'metrics')
 req(len({r['cell_id'] for r in rows})==len({tuple(r[k] for k in ('source_snapshot_sha256','page','table_key','row_no','column_no')) for r in rows})==len({tuple(r[k] for k in ('source_snapshot_sha256','page','bbox','original_token')) for r in rows})==484,'physical uniqueness')
 snaps={m['snapshot_sha256']:m for m in meta};req(len(snaps)==4 and {r['source_snapshot_sha256'] for r in rows}==set(snaps),'snapshot coverage')
 req(collections.Counter(r['source_snapshot_sha256'][:8] for r in rows)=={k:x[0] for k,x in DOCS.items()},'source census')
 for r in rows+meta:
  req(r['source_id']==SID,'source ID');req(all(len(r[k])<=v for k,v in WIDTHS.items() if k in r),'width')
 for h,m in snaps.items():
  req(re.fullmatch('[0-9a-f]{64}',h) and h[:8] in DOCS,'snapshot hash');req(m['publication_date_status']=='official_article_unique' and m['published_date']==DOCS[h[:8]][1] and m['member_path']=='pdf/'+h+'.pdf','snapshot date/path');req(m['archive_sha256']=='d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f' and m['archive_name']=='WDS_UNRAE_20261126_153548.zip' and m['url'].startswith('https://www.unrae.it/files/'),'archive lineage');req(dt.datetime.fromisoformat(m['retrieved_at']).tzinfo is not None,'retrieval time')
 for r in rows:
  h=r['source_snapshot_sha256'];page,row,col,yr=map(int,(r['page'],r['row_no'],r['column_no'],r['report_year']));t=r['table_key'];metric=r['metric'];v=D(r['value']);start,end=map(dt.date.fromisoformat,(r['period_start'],r['period_end']));month=r['report_month'];comp=r['comparison_year'];bbox=json.loads(r['bbox']);req(r['geo']=='IT' and min(page,row,col)>=1 and (page==DOCS[h[:8]][3] if DOCS[h[:8]][3] else 4<=page<=7),'geo/page');req(t in TABLES and metric in TABLES[t],'table/metric');req(r['cell_id']==sha(json.dumps([h,page,t,row,col],separators=(',',':')).encode()),'cell identity');req(r['cell_state']=='numeric' and len(bbox)==4 and bbox[0]<bbox[2] and bbox[1]<bbox[3],'cell state/box');req(v==D(r['original_token'].rstrip('%').replace('.','').replace(',','.')) and v==v.quantize(D('.0001')),'numeric token/precision');req(v>=-100 if metric.endswith('_change_pct') else v>=0,'range');req(not metric.endswith('_count') or v==v.to_integral_value(),'integer count');req(not metric.endswith('_share_pct') or v<=100,'share range');req((comp==str(start.year-1)) if metric.endswith('_change_pct') else not comp,'comparison year');req(1970<=start.year<=end.year<=yr<=2026 and start<=end,'period bounds');
  if t in ('press_self_registration_stock','press_fleet_euro','press_fleet_fuel'):
   req(r['family']=='annual' and not month and start==end==dt.date.fromisoformat('2018-08-31' if t=='press_self_registration_stock' else '2024-06-30'),'point stock date')
  else:
   req(r['family']=='indexed' and month==DOCS[h[:8]][2] and yr==int(month[:4]),'report month');req(end.month==int(month[5:7]) and end.day==calendar.monthrange(end.year,end.month)[1] and start.day==1 and start.month in (1,end.month),'period shape');req(start.year==end.year,'period year')
  if t.startswith('press_co2_channel_'):
   req(r['parent_label'] in ('Privati','Noleggio','Società','Totale') and r['market_scope']=='press_co2_channel_as_reported','channel semantics');req(start.month==(1 if t.endswith('_ytd') else end.month),'YTD vs month');req('protocol_unspecified' in r['quality_flag'],'protocol flag')
  req(metric!='monthly_count','view isolation')
 req(sum('cross_vintage_cumulative_difference' in r['quality_flag'] for r in rows)==43,'revision flag census');req(sum('duplicate_text_layer_collapsed' in r['quality_flag'] for r in rows)==14,'duplicate-layer flags');req(qa['positions']==qa['native_token_matches']==484 and qa['documents']==4 and qa['pages']==7 and qa['tables']==14 and qa['metric_counts']==METRICS,'QA census');req(len(qa['checks'])==190 and len(qa['failed_checks'])==43 and sum(not x['passed'] for x in qa['checks'])==43 and all(x['kind']=='cross_vintage_cumulative' for x in qa['failed_checks']),'QA discrepancies');req(qa['method_denominator_derived']=='107645' and qa['headline_month_count']==105715,'denominator semantics');req(len({(r['source_snapshot_sha256'],r['table_key'],r['metric']) for r in rows})==27,'grouped checksum census')
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);a=p.parse_args();rows,meta,qa=read_exports(a.data);validate(rows,meta,qa)
 tests=[('duplicate row',lambda r,m,q:r.__setitem__(1,r[0].copy())),('foreign geography',lambda r,m,q:r[0].update(geo='DE')),('wrong cell ID',lambda r,m,q:r[0].update(cell_id='0'*64)),('wrong token',lambda r,m,q:r[0].update(original_token='0')),('wrong comparison year',lambda r,m,q:next(x for x in r if x['comparison_year']).update(comparison_year='1970')),('missing snapshot',lambda r,m,q:m.pop()),('wrong publication date',lambda r,m,q:m[0].update(published_date='2020-01-01')),('wrong period',lambda r,m,q:r[0].update(period_end='1970-01-01')),('fractional count',lambda r,m,q:next(x for x in r if x['metric'].endswith('_count')).update(value='1.1',original_token='1,1')),('false QA',lambda r,m,q:q.update(failed_checks=[])),('scope violation',lambda r,m,q:next(x for x in r if x['table_key'].startswith('press_co2_channel')).update(market_scope='whole_market_as_reported'))]
 for name,mutation in tests:
  rr,mm,qq=copy.deepcopy((rows,meta,qa));mutation(rr,mm,qq)
  try:validate(rr,mm,qq)
  except (ValueError,KeyError):continue
  raise RuntimeError('negative accepted '+name)
 print('R9_OFFLINE_VALIDATION_PASS',len(rows),len(meta),len(tests),[x[0] for x in tests],flush=True)
if __name__=='__main__':main()
