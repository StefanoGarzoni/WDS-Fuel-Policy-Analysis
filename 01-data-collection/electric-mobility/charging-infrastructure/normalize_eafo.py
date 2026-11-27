#!/usr/bin/env python3
"""Normalize the two frozen EAFO acquisitions without altering original CSV bytes."""
import argparse, collections, csv, decimal, hashlib, io, json, re, zipfile
from pathlib import Path
from urllib.parse import urlsplit
D=decimal.Decimal
SID='ELECTRIC_MOBILITY__CHARGING_INFRASTRUCTURE'
HASHES=['3172170c7a9c08052546d7338540e7c17be08ebc9098a7fa4f63f741e5fd0f56','c4566b34e3beae72eb6f0b852b2f40edd478a15e54e743094f22d3616cc082e4']
EU27=set('austria belgium bulgaria croatia cyprus czech-republic denmark estonia finland france germany greece hungary ireland italy latvia lithuania luxembourg malta netherlands poland portugal romania slovakia slovenia spain sweden'.split())
MAP=dict(zip('AT BE BG HR CY CZ DK EE FI FR DE EL HU IS IE IT LV LI LT LU MT NL NO PL PT RO SK SI ES SE CH TR UK'.split(),'austria belgium bulgaria croatia cyprus czech-republic denmark estonia finland france germany greece hungary iceland ireland italy latvia liechtenstein lithuania luxembourg malta netherlands norway poland portugal romania slovakia slovenia spain sweden switzerland turkey united-kingdom'.split()))
TARGET='recharging_power_per_ev_percentage'
CORE={'recharging_points_afir':('recharging_points','points','AFIR'),'ac_public_recharging_points_afir':('recharging_points_power_class','points','AFIR'),'dc_public_recharging_points_afir':('recharging_points_power_class','points','AFIR'),'recharging_points_old':('estimated_recharging_points','points','legacy'),'growth_recharging_points_afir':('recharging_points_growth_qoq','percent','AFIR'),'growth_recharging_points_old':('estimated_recharging_points_growth_yoy','percent','legacy'),'eu_27_hdv':('hdv_recharging_points','points','HDV eligibility'),'h2_refuelling_stations':('hydrogen_refuelling_points','points_as_reported','source_native'),'h2_vehicles_per_h2_refueling_stations':('hydrogen_vehicles_per_point','vehicles_per_point','source_native'),'cng_lng_refuelling_stations':('natural_gas_refuelling_points','points_as_reported','source_native'),'cng_lng_vehicles_per_natural_gas_refueling_stations':('natural_gas_vehicles_per_point','vehicles_per_point','source_native'),'lpg_refuelling_stations':('lpg_refuelling_points','points_as_reported','source_native'),'vehicles_per_lpg_refueling_stations':('lpg_vehicles_per_point','vehicles_per_point','source_native')}
COMPARISON={'countries_overview_of_recharging_stations':('recharging_points_power_class','points'),'countries_overview_of_hdv_infrastructure':('hdv_recharging_points','points'),'countries_overview_of_hydrogen_infrastructure':('hydrogen_refuelling_points','points_as_reported'),'countries_overview_of_hydrogen_vehicles_per_station':('hydrogen_vehicles_per_point','vehicles_per_point'),'countries_overview_of_natural_gas_infrastructure':('natural_gas_refuelling_points','points_as_reported'),'countries_overview_of_natural_gas_vehicles_per_station':('natural_gas_vehicles_per_point','vehicles_per_point'),'fleet_overview_of_af_buses_m2_m3':('companion_bus_fleet','vehicles'),'fleet_overview_of_af_trucks_n2_n3':('companion_truck_fleet','vehicles'),'fleet_overview_of_af_passenger_cars_and_vans_m1_n2':('companion_car_van_fleet','vehicles'),'fleet_percentage_of_passenger_car_and_van_total_fleet_m1_n1':('companion_car_van_fleet_share','percent'),'market_share_of_new_af_passenger_car_and_van_registrations_m1_n1':('companion_registration_share','percent'),'map_fleet_overview_of_af_buses_m2_m3':('companion_bus_fleet_map','vehicles'),'map_fleet_overview_of_af_trucks_n2_n3':('companion_truck_fleet_map','vehicles'),'map_countries_overview_of_electricity_infrastructure':('recharging_points_map','points'),'map_countries_overview_of_dc_recharging_points':('dc_recharging_points_map','points')}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def write_csv(path,rows):
 with path.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def label(s):return s.replace('â‰¤','≤').replace('â‰¥','≥')
def run(archives,out):
 out.mkdir(parents=True,exist_ok=False);docs={};pages={};refs=0;manifests=[]
 for path,h in zip(archives,HASHES):
  require(sha(path.read_bytes())==h,'archive hash '+path.name)
  with zipfile.ZipFile(path) as z:
   require(z.testzip() is None,'CRC');m=json.loads(z.read('manifest.json'));manifests.append(m)
   for r in m['references']:
    b=z.read(r['path']);require(sha(b)==r['sha256'] and len(b)==r['bytes'],'manifest reference');refs+=1
    if r['kind']=='http_html':pages[r['key']]=r
    if r['kind']=='http_data_response':
     require(r['url'] not in docs,'duplicate URL');docs[r['url']]=(r,b,h,path.name)
 require(len(docs)==470 and refs==666,'frozen input census');declared=set(manifests[1]['declared_csv']);missing=declared-set(docs);require(len(missing)==25 and missing==set(manifests[1]['missing_csv']),'missing census')
 sources=[];facts=[];tables={};states=collections.Counter();family=collections.Counter();label_fixes=0
 for url,(r,b,h,archive_name) in sorted(docs.items()):
  path=urlsplit(url).path;geo,name=path.split('/')[-2:];name=name.removesuffix('.csv');is_map=name.startswith('map_');rows=list(csv.reader(io.StringIO(b.decode('utf-8-sig')),strict=True));header=['Country code','Map value'] if is_map else rows[0];start=0 if is_map else 1;require(all(len(row)==len(header) for row in rows[start:]),'ragged CSV '+url)
  require((geo,name) not in tables,'duplicate geography/family');tables[geo,name]=rows
  doc_id=sha((url+'\n'+r['sha256']).encode());page=pages.get(r.get('key'),{});sources.append(dict(source_id=SID,document_id=doc_id,snapshot_sha256=r['sha256'],archive_sha256=h,archive_name=archive_name,object_path=r['path'],source_url=url,page_key=r.get('key',''),page_sha256=page.get('sha256',''),page_url=page.get('url',''),retrieved_utc=r.get('retrieved_utc',''),family=name,file_geography=geo,header_present=int(not is_map),data_rows=len(rows)-start,columns=len(header)))
  for i,row in enumerate(rows[start:],start+1):
   for j in range(0 if name==TARGET else 1,len(row)):
    raw=row[j];v=D(raw) if raw else None;require(v is None or (v.is_finite() and abs(v)<D('1e16') and -v.as_tuple().exponent<=2),'numeric range');state='blank' if v is None else 'numeric';period='';freq='undated_comparison';g=geo;flag='';regime='comparison';row_label='' if name==TARGET else row[0];series=label(header[j]);label_fixes+=int(series!=header[j])
    if name in CORE:
     metric,unit,regime=CORE[name];period=row[0];freq='quarter' if re.fullmatch(r'20\d\d Q[1-4]',period) else 'year';require(re.fullmatch(r'20\d\d(?: Q[1-4])?',period),'period format')
     if period.startswith('2026'):flag='2026_partial_or_unverified_cutoff'
     if name=='growth_recharging_points_afir':flag+=';source_yoy_text_qoq_values'
    elif name==TARGET:
     metric,unit=('afir_target_power_as_reported','kW_label_unverified_scale') if j==0 else ('afir_target_attainment','percent');freq='mixed_reference_period';flag='target_not_actual_power;scale_unverified' if j==0 else 'mixed_fleet_and_infrastructure_dates';regime='AFIR_target'
    else:
     metric,unit=COMPARISON[name];g=MAP[row[0]] if is_map else row[0].lower().replace(' ','-');require(g in MAP.values(),'unknown comparison geography');flag='map_vintage_unverified' if is_map else 'comparison_reference_date_review';
     if name=='countries_overview_of_hydrogen_vehicles_per_station':flag+=';column_label_Austria_as_printed'
     if name=='fleet_overview_of_af_passenger_cars_and_vans_m1_n2':flag+=';filename_N2_vs_page_N1'
    require(v is None or v>=0 or 'growth' in metric,'negative non-growth');require(v is None or unit not in ('points','vehicles','points_as_reported') or v==v.to_integral_value(),'nonintegral count')
    facts.append(dict(source_id=SID,document_id=doc_id,source_snapshot_sha256=r['sha256'],row_no=i,column_no=j+1,geography=g,original_row_label=row_label,period_label=period,frequency=freq,metric=metric,unit=unit,regime=regime,original_header=header[j] if not is_map else '',series_label=series,original_value=raw,cell_state=state,value='' if v is None else str(v),quality_flag=flag.strip(';')));states['blank' if v is None else 'negative' if v<0 else 'zero' if v==0 else 'positive']+=1;family[name]+=1
 require(len(facts)==11583 and len({(r['document_id'],r['row_no'],r['column_no']) for r in facts})==len(facts),'fact census')
 checks=collections.Counter();residuals=[]
 for (g,name),rs in sorted(tables.items()):
  if name in ('growth_recharging_points_afir','growth_recharging_points_old'):
   stock=tables[g,name.removeprefix('growth_')];require([x[0] for x in rs[1:]]==[x[0] for x in stock[1:]],'period mismatch')
   for i,row in enumerate(rs[1:],1):
    for j,t in enumerate(row[1:],1):
     if not t:continue
     for lag,kind in [(1,'qoq' if name.endswith('afir') else 'yoy')]+([(4,'afir_yoy')] if name.endswith('afir') else []):
      if i<=lag or not stock[i][j] or not stock[i-lag][j] or D(stock[i-lag][j])==0:continue
      checks[kind+'_checks']+=1;v=(D(stock[i][j])/D(stock[i-lag][j])-1)*100
      if abs(v-D(t))<=D('.00501'):checks[kind+'_matches']+=1
  if name=='recharging_points_afir':
   for typ,j in [('ac',1),('dc',2)]:
    for row in tables[g,typ+'_public_recharging_points_afir'][1:]:
     t=next(r[j] for r in rs[1:] if r[0]==row[0]+' Q4');checks['class_total_checks']+=1
     if not t or any(not v for v in row[1:]):checks['class_total_partial']+=1;continue
     delta=sum(map(D,row[1:]))-D(t);checks['class_total_matches']+=int(delta==0)
     if delta:residuals.append([g,typ,row[0],str(delta)])
  if g=='european-union-eu27' and name in ('recharging_points_afir','recharging_points_old'):
   for i,row in enumerate(rs[1:],1):
    for j,t in enumerate(row[1:],1):
     vals=[tables[c,name][i][j] for c in EU27]
     if not t or any(not v for v in vals):checks['eu_partial']+=1;continue
     checks['eu_checks']+=1;delta=D(t)-sum(map(D,vals));checks['eu_matches']+=int(delta==0)
     if delta:residuals.append([g,name,row[0],j,str(delta)])
 # Physical readback using untouched parsed CSV tokens, including both target columns and headerless maps.
 by_id={x['document_id']:x for x in sources}
 for f in facts:
  x=by_id[f['document_id']];rs=tables[x['file_geography'],x['family']];require(rs[f['row_no']-1][f['column_no']-1]==f['original_value'],'readback mismatch')
 write_csv(out/'eafo_documents.csv',sources);write_csv(out/'eafo_observations.csv',facts)
 report=dict(status='S06 candidate, SQL pending',archives=HASHES,manifest_references=refs,documents=len(sources),unique_snapshot_hashes=len({s['snapshot_sha256'] for s in sources}),declared_urls=len(declared),missing_urls=sorted(missing),missing_target_candidates=manifests[1]['missing_target_candidates'],states=dict(states),observations=len(facts),family_positions=dict(family),companion_positions=sum(f['metric'].startswith('companion_') for f in facts),label_repairs=label_fixes,physical_readback=len(facts),checks=dict(checks),residuals=residuals,hashes={n:sha((out/n).read_bytes()) for n in ['eafo_documents.csv','eafo_observations.csv']})
 (out/'eafo_qa.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=2,type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.archives,a.out)
