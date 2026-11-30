#!/usr/bin/env python3
"""Frozen native fuel-demand, mileage and historical CO2 observations; no chart-height inference."""
import argparse, collections, csv, hashlib, json, re, zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
PIN='2bd443b0180fc80096513ed924c90604b1523b4fdf68ce94b1b37b03fa568f3b'
SID='ELECTRIC_MOBILITY__ITALY_REGISTRATIONS'
FIELDS='source_id source_snapshot_sha256 cell_id family page table_key row_no column_no geo market_scope source_heading label role parent_label metric period_start period_end report_month report_year comparison_year original_token cell_state value bbox quality_flag'.split()
META='source_id snapshot_sha256 archive_sha256 archive_name member_path url published_date retrieved_at publication_date_status'.split()
# Page, edition, exact chart years, native year-label y coordinate, growth-label years.
FUEL=[('227b92e9',37,2019,[2008,2016,2017,2018,2019],432.1,[2018,2019]),('f9fb3191',37,2019,[2008,2016,2017,2018,2019],459.2,[2018,2019]),('dd513b63',40,2020,[2008,2017,2018,2019,2020],452.2,[2019,2020]),('c2287c2a',46,2021,[2008,2018,2019,2020,2021],402.1,[2021]),('90416d21',46,2022,[2008,2019,2020,2021,2022],375.9,[2022]),('ee4241fe',52,2023,[2008,2019,2020,2021,2022,2023],373.5,[2023]),('ecd32674',53,2024,[2008,2019,2020,2021,2022,2023,2024],395.8,[2024]),('fecbc861',55,2025,[2008,2019,2020,2021,2022,2023,2024,2025],395.8,[2025])]
MILE=[('227b92e9',38,2019,[2000,2016,2017,2018],418.4,432.5,'up'),('f9fb3191',38,2019,[2000,2016,2017,2018],444.6,459.7,'up'),('dd513b63',41,2020,[2000,2017,2019],441.2,460.5,'ncbs')]
INT=re.compile(r'\d{1,3}(?:\.\d{3})+')
PCT=re.compile(r'[+-]?\d+(?:,\d+)?%')
def require(v,m):
 if not v: raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def cx(w):return (w[0]+w[2])/2
def cy(w):return (w[1]+w[3])/2
def number(w):return D(w[4].rstrip('%').replace('.','').replace(',','.'))
def one(seq,context):
 require(len(seq)==1,(context,seq));return seq[0]
def save_csv(path,fields,rows):
 with path.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 require(digest(a.archive)==PIN,'archive hash');require(fitz.VersionBind=='1.26.7','PyMuPDF version');a.out.mkdir(parents=True,exist_ok=False)
 facts=[];checks=[];tables=[];used=set();revisions=collections.defaultdict(list)
 with zipfile.ZipFile(a.archive) as z:
  manifest=json.loads(z.read('review_manifest.json'));require(z.testzip() is None and len(manifest)==31 and set(z.namelist())=={x['path'] for x in manifest}|{'review_manifest.json'},'archive inventory')
  for x in manifest:
   b=z.read(x['path']);require(len(b)==x['bytes'] and sha(b)==x['sha256'],'archive member '+x['path'])
  docs={x['sha256']:x for x in json.loads(z.read('document_inventory.json'))};require(len(docs)==221,'document census')
  def open_doc(pref):
   h=one([h for h in docs if h.startswith(pref)],pref);b=z.read('supplementary_pdfs/'+h+'.pdf');require(sha(b)==h and len(b)==docs[h]['bytes'] and not docs[h]['used_in_s09'],'source identity');used.add(h);return h,fitz.open(stream=b,filetype='pdf')
  def add(h,pg,table,row,col,edition,year,label,scope,heading,metric,w,flag,prior=None,role='category'):
   require(tuple(w[:5]) in {tuple(v[:5]) for v in pg.get_text('words',sort=True)},'native token readback');v=number(w);require(v>=0 or metric.endswith('_change_pct'),'negative level')
   cell=sha(json.dumps([h,pg.number+1,table,row,col],separators=(',',':')).encode());bbox=json.dumps([round(q,3) for q in w[:4]],separators=(',',':'))
   facts.append(dict(zip(FIELDS,(SID,h,cell,'annual',pg.number+1,table,row,col,'IT',scope,heading,label,role,None,metric,f'{year}-01-01',f'{year}-12-31',None,edition,prior,w[4],'numeric',str(v),bbox,flag))))
   if prior is None:revisions[(scope,metric,label,year)].append({'sha256':h,'edition':edition,'value':str(v)})
   return v
  def change(h,pg,table,row,col,edition,year,label,scope,heading,metric,w,flag,prior,old,new,role='category'):
   v=add(h,pg,table,row,col,edition,year,label,scope,heading,metric,w,flag,prior,role);calc=(new/old-1)*100;tol=D('.05') if ',' in w[4] else D('.5');checks.append({'sha256':h,'page':pg.number+1,'label':label,'year':year,'prior':prior,'reported':str(v),'calculated':str(calc.quantize(D('.000001'))),'within_rounding':abs(v-calc)<=tol});return v
  def years_at(pg,years,y):
   ws=pg.get_text('words');ys=sorted([w for w in ws if abs(cy(w)-y)<1.5 and re.fullmatch(r'20\d\d\*?',w[4])],key=cx);require([int(w[4].rstrip('*')) for w in ys]==years,'year axis');return ws,ys
  # 2012 table: values are printed for the circulating passenger-car fleet; no protocol inferred for CO2.
  h,doc=open_doc('cf624f91');pg=doc[21];ws=pg.get_text('words');ys=sorted([w for w in ws if abs(cy(w)-227)<2 and re.fullmatch(r'20\d\d',w[4])],key=cx);require([int(w[4]) for w in ys]==list(range(2008,2013)),'2012 CO2 header')
  for i,w in enumerate(ys):
   v=one([v for v in ws if abs(cy(v)-306.9)<2 and abs(cx(v)-cx(w))<8 and re.fullmatch(r'\d{3},\d',v[4])],'2012 CO2');add(h,pg,'book_2012_co2',1,i+1,2012,int(w[4]),'car','book_car_co2','Andamento delle emissioni di CO2 (media ponderata nuove immatricolazioni – g/Km)','co2_car_protocol_unspecified_g_km',v,'printed_table;protocol_unspecified')
  tables.append({'sha256':h,'page':22,'table':'book_2012_co2','positions':5});pg=doc[24];ws=pg.get_text('words')
  for table,rows,metric,heading in [('book_car_consumption',[188.1,215.9,247.2],'car_fuel_litres_per_vehicle_year','Consumi Autovetture (parco circolante; Litri/vettura/anno)'),('book_car_mileage',[349.7,378.6,409.1],'car_distance_km_per_vehicle_year','Percorrenza Autovetture (parco circolante; Km/anno)')]:
   for i,(y,label) in enumerate(zip(rows,['Benzina','Diesel','Totale (media ponderata)']),1):
    ww=sorted([w for w in ws if abs(cy(w)-y)<2 and cx(w)>250 and re.fullmatch(r'[+-]?\d+(?:\.\d{3})*(?:,\d+)?',w[4])],key=cx);require(len(ww)==3,'2012 table row');role='market_total' if i==3 else 'category';scope='book_passenger_fleet_up';flag='printed_table;Unione_Petrolifera'
    old=add(h,pg,table,i,1,2012,2000,label,scope,heading,metric,ww[0],flag,role=role);new=add(h,pg,table,i,2,2012,2012,label,scope,heading,metric,ww[1],flag,role=role);change(h,pg,table,i,3,2012,2012,label,scope,heading,('car_distance_change_pct' if table=='book_car_mileage' else metric+'_change_pct'),ww[2],flag,2000,old,new,role)
   tables.append({'sha256':h,'page':25,'table':table,'positions':9})
  doc.close()
  # Bar pairs: native printed numeric labels, left diesel / right petrol; axis values excluded geometrically.
  for pref,page,edition,years,y,growth in FUEL:
   h,doc=open_doc(pref);pg=doc[page-1];ws,ys=years_at(pg,years,y);step=cx(ys[1])-cx(ys[0]);table='book_fuel_consumption';scope='book_fuel_consumption_as_reported';heading='Consumi carburante (000/tonn)';flag='printed_chart_label;'+('MASE' if edition==2025 else 'MISE');levels={}
   for j,w in enumerate(ys,1):
    year=int(w[4]);xx=cx(w)
    for i,(label,side) in enumerate([('Diesel',-1),('Benzina',1)],1):
     v=one([v for v in ws if INT.fullmatch(v[4]) and 0<side*(cx(v)-xx)<step*.43 and y-230<cy(v)<y-12],(pref,year,label));levels[label,year]=add(h,pg,table,i,j,edition,year,label,scope,heading,'fuel_consumption_thousand_tonnes',v,flag)
   # Percent boxes have different x-offsets from the bar labels; ordered independently by x within each series.
   pp=[w for w in ws if PCT.fullmatch(w[4]) and y-230<cy(w)<y-25];require(len(pp)==2*len(growth),(pref,'growth census',pp));pp.sort(key=cy);diesel=sorted(pp[:len(growth)],key=cx);petrol=sorted(pp[len(growth):],key=cx)
   for i,(label,seq) in enumerate([('Diesel',diesel),('Benzina',petrol)],1):
    for j,(year,w) in enumerate(zip(growth,seq),len(years)+1):change(h,pg,table,i,j,edition,year,label,scope,heading,'fuel_consumption_change_pct',w,flag,year-1,levels[label,year-1],levels[label,year])
   tables.append({'sha256':h,'page':page,'table':table,'positions':2*(len(years)+len(growth))});doc.close()
  for pref,page,edition,years,y,weighted_y,provider in MILE:
   h,doc=open_doc(pref);pg=doc[page-1];ws,ys=years_at(pg,years,y);step=cx(ys[1])-cx(ys[0]);table='book_car_mileage';scope='book_passenger_fleet_'+provider;heading='Percorrenza media autovetture (km/anno)';flag='printed_chart_label;'+('Unione_Petrolifera' if provider=='up' else 'NCBS');levels={}
   for j,w in enumerate(ys,1):
    year=int(w[4].rstrip('*'));xx=cx(w);f=flag+(';printed_estimate' if w[4].endswith('*') else '')
    for i,(label,side) in enumerate([('Diesel',-1),('Benzina',1)],1):
     v=one([v for v in ws if INT.fullmatch(v[4]) and 0<side*(cx(v)-xx)<step*.43 and y-230<cy(v)<y-12],(pref,year,label));levels[label,year]=add(h,pg,table,i,j,edition,year,label,scope,heading,'car_distance_km_per_vehicle_year',v,f)
    v=one([v for v in ws if INT.fullmatch(v[4]) and abs(cx(v)-xx)<step*.25 and abs(cy(v)-weighted_y)<2],(pref,year,'total'));add(h,pg,table,3,j,edition,year,'Totale (media ponderata)' if provider=='up' else 'Percorrenza tot.',scope,heading,'car_distance_km_per_vehicle_year',v,f,role='market_total')
   pp=sorted([w for w in ws if PCT.fullmatch(w[4]) and y-250<cy(w)<y-25],key=cy);require(len(pp)==2,'distance growth census')
   for i,(label,w) in enumerate(zip(['Diesel','Benzina'],pp),1):change(h,pg,table,i,len(years)+1,edition,years[-1],label,scope,heading,'car_distance_change_pct',w,flag+(';comparison_end_estimate' if provider=='up' else ''),years[0],levels[label,years[0]],levels[label,years[-1]])
   tables.append({'sha256':h,'page':page,'table':table,'positions':3*len(years)+2});doc.close()
 facts.sort(key=lambda r:(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']));require(len({r['cell_id'] for r in facts})==len({(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']) for r in facts})==len(facts)==sum(t['positions'] for t in tables),'physical census')
 require(len(facts)==176 and len(used)==9 and len(tables)==14,'frozen R6 census')
 require(len(checks)==34 and all(c['within_rounding'] for c in checks),'percentage checks')
 rev=[{'key':k,'values':v} for k,v in sorted(revisions.items()) if len({D(x['value']) for x in v})>1]
 qa={'scope':'selected literal fuel consumption, passenger mileage and CO2; no chart-height inference, no source harmonization','archive_sha256':PIN,'documents':len(used),'pages':len({(r['source_snapshot_sha256'],r['page']) for r in facts}),'new_snapshots':0,'positions':len(facts),'tables':tables,'percentage_checks':checks,'percentage_failures':sum(not x['within_rounding'] for x in checks),'revision_groups':rev,'metric_counts':dict(collections.Counter(r['metric'] for r in facts)),'source_snapshots':sorted(used)}
 save_csv(a.out/'unrae_r6_cells.csv',FIELDS,facts);save_csv(a.out/'unrae_r6_snapshots.csv',META,[]);(a.out/'unrae_r6_qa.json').write_bytes((json.dumps(qa,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode());print('UNRAE_R6_NORMALIZATION_PASS',json.dumps({k:qa[k] for k in ('documents','pages','positions','percentage_failures','metric_counts')}));print(json.dumps({x.name:digest(x) for x in sorted(a.out.iterdir())}))
if __name__=='__main__':main()
