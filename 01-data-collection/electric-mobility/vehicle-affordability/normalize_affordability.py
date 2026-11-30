#!/usr/bin/env python3
"""Frozen IEA annual price data and chart-native positions; no implicit geography or units."""
import argparse, collections, csv, datetime as dt, hashlib, io, json, re, struct, sys, zipfile
from decimal import Decimal as D
from html.parser import HTMLParser
from pathlib import Path

SID='ELECTRIC_MOBILITY__VEHICLE_AFFORDABILITY'
TREND_SID='ELECTRIC_MOBILITY__GLOBAL_EV_TRENDS'
ARCHIVE='WDS_IEA_AFFORDABILITY_20261129_201556_887972.zip'
PIN='d94971f13d9c2e095356269b88f5a0097575bc025bf72caa601d9b7997cd1be8'
BASE='WDS_IEA_EV_20261129_185436_013878.zip'
WORKBOOK='EV data by country 2026.xlsx'
PRICE=['price_p0_2025USD','price_p25_2025USD','price_p50_2025USD','price_p75_2025USD','price_p95_2025USD','price_p100_2025USD','price_mean_2025USD']
SALE='sales-historical-price-data'
CHART_FIELDS=['source_id','source_snapshot_sha256','chart_id','title','source_url','unit_label','credit','credit_url','attributes_json','native_csv','native_options']
CELL_FIELDS=['source_id','source_snapshot_sha256','representation','source_row','source_column','component','row_label','series_label','axis_index','axis_title','panel_label','period_label','time_status','state','original_token','value','point_json']

def req(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def jstr(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def js(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8',newline='\n')
def write(p,fields,rows):
 with p.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def archive(path,pin):
 req(digest(path)==pin,'archive hash '+path.name);objects={};meta={}
 with zipfile.ZipFile(path) as z:
  req(z.testzip() is None,'CRC '+path.name);m=json.loads(z.read('manifest.json'))
  for r in m['results']:
   if r.get('status')=='OK':
    name=r['path'];req(name not in objects,'duplicate manifest path');b=z.read(name);req(sha(b)==r['sha256'] and len(b)==r['bytes'],'member '+name);objects[name]=b;meta[name]=r
 return objects,meta

def timestamp(r):return dt.datetime.fromisoformat(r['retrieved_utc']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat()
class Parser(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.charts=[];self.in_h1=False;self.title=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='h1':self.in_h1=True
  if 'm-chart-block' in a.get('class','').split() and a.get('data-chart-listing')=='0':self.charts.append(a)
 def handle_endtag(self,tag):
  if tag=='h1':self.in_h1=False
 def handle_data(self,data):
  if self.in_h1:self.title.append(data)
class Num(str):pass

def numeric(token):
 t=token.strip()
 if not t:return 'blank',''
 if t.lower()=='null':return 'explicit_null',''
 try:v=D(t)
 except Exception:return 'text',''
 req(v.is_finite() and v.adjusted()<15 and v.as_tuple().exponent>=-23,'decimal capacity '+t)
 return 'numeric',format(v,'f')

def chart_cells(b,meta,h):
 p=Parser();p.feed(b.decode('utf8'));req(len(p.charts)==1,'primary chart');a=p.charts[0];slug=a['data-chart-identifier'];native=a.get('data-chart-csv','');opts=a.get('data-chart-chartoptions','');o=json.loads(opts.replace('\\"','"') or '{}',parse_int=Num,parse_float=Num);ser=o.get('series',[]);xaxis=o.get('xAxis',{});req(isinstance(xaxis,dict),'xaxis shape');yaxis=o.get('yAxis',{});axes=yaxis if isinstance(yaxis,list) else [yaxis];cats=xaxis.get('categories',[]);rows=list(csv.reader(io.StringIO(native),delimiter=';' if ';' in native else ','));matrix=len(rows)>1 and len(rows[0])>1;out=[];present=0;points=0
 doc=dict(source_id=SID,source_snapshot_sha256=h,chart_id=slug,title=''.join(p.title).strip(),source_url=meta['url'],unit_label=a.get('data-chart-units',''),credit=a.get('data-chart-credit',''),credit_url=a.get('data-chart-crediturl',''),attributes_json=jstr(a),native_csv=native,native_options=opts)
 # Preserve explicit axis metadata and panel boundaries, not inferred global units.
 def add(rep,row,col,comp,label,series,axis,x,token,point='',absent=False):
  axis=int(axis);req(0<=axis<len(axes),'axis index');ax=axes[axis];title=ax.get('title',{}).get('text','') or '';panel='';period='';time_status='unspecified'
  if x is not None:
   group=[(D(str(l['value'])),l.get('label',{}).get('text','')) for l in xaxis.get('plotLines',[]) if l.get('label',{}).get('text') and 'value' in l]
   group=[(v,l) for v,l in group if v<=D(str(x))];panel=max(group,key=lambda q:q[0])[1] if group else ''
  if re.fullmatch(r'20\d\d|19\d\d',label.strip()):period=label.strip()
  elif xaxis.get('type')=='datetime' and re.fullmatch(r'\d{13}',label.strip()):period=dt.datetime.fromtimestamp(int(label)/1000,dt.timezone.utc).isoformat()
  if slug=='car-model-availability-by-powertrain-2020-2029' and period:time_status='announced' if int(period)>2025 else 'historical'
  if slug=='number-of-available-car-models-in-2023-and-expected-new-ones-by-powertrain-country-or-region-and-segment-2024-2028':
   time_status='announced' if label=='Launch (EV)' else 'historical'
   period='2024-2028' if time_status=='announced' else '2023'
  if slug=='price-range-distribution-of-available-and-announced-car-models-in-selected-markets-2024-2026':time_status='announced' if '(announced)' in label else 'available'
  state,val=('ragged_absent','') if absent else numeric(token)
  out.append(dict(source_id=SID,source_snapshot_sha256=h,representation=rep,source_row=row,source_column=col,component=comp,row_label=label,series_label=series,axis_index=axis,axis_title=title,panel_label=panel,period_label=period,time_status=time_status,state=state,original_token=token,value=val,point_json=point))
 if matrix:
  for ri,r in enumerate(rows[1:],2):
   req(1<=len(r)<=len(rows[0]),'CSV width '+slug);label=r[0];idx=ri-2
   # Categories supplied by the chart can replace positional labels for interpretation only;
   # original CSV labels remain in native_csv, not overwritten.
   logical=cats[idx] if cats and idx<len(cats) else label
   for ci,series in enumerate(rows[0][1:],2):
    present+=ci<=len(r);cfg=ser[ci-2] if ci-2<len(ser) else {};add('CSV',ri,ci,'value',str(logical),series,cfg.get('yAxis',0),idx,r[ci-1] if ci<=len(r) else '',absent=ci>len(r))
 for si,s in enumerate(ser,1):
  for pi,point in enumerate(s.get('data',[]),1):
   points+=1;px=point.get('x',pi-1) if isinstance(point,dict) else pi-1;idx=int(D(str(px))) if D(str(px))==D(str(px)).to_integral_value() else None;label=str(cats[idx]) if idx is not None and 0<=idx<len(cats) else str(px)
   if s.get('type')=='boxplot':req(isinstance(point,list) and len(point)==5,'boxplot shape');vals=list(zip(['low','q1','median','q3','high'],point));req(all(D(str(v))<=D(str(w)) for v,w in zip(point,point[1:])),'boxplot order')
   elif isinstance(point,dict):req('y' in point,'point y');vals=[('y',point['y'])]
   else:raise ValueError('unreviewed point representation '+slug)
   for comp,val in vals:
    req(val is None or isinstance(val,Num),'point type');add('OPTIONS',pi,si,comp,label,s.get('name',''),s.get('yAxis',0),px,'null' if val is None else str(val),jstr(point))
 req(out,'empty chart');req(len({(r['representation'],r['source_row'],r['source_column'],r['component']) for r in out})==len(out),'physical chart key')
 profile=dict(chart_id=slug,title=doc['title'],unit_label=doc['unit_label'],credit=doc['credit'],csv_present=present,options_points=points,positions=len(out),states=dict(collections.Counter(r['state'] for r in out)),row_labels=[r[0] for r in rows[1:]] if matrix else [],column_labels=rows[0][1:] if matrix else [],axes=axes,xaxis=xaxis,series_names=[s.get('name','') for s in ser],series_axis=[int(s.get('yAxis',0)) for s in ser],axis_label_conflict=(slug in ('government-spending-on-electric-cars-by-type-2016-2021','number-of-available-car-models-in-2023-and-expected-new-ones-by-powertrain-country-or-region-and-segment-2024-2028')))
 return doc,out,profile

def main(inputs,trend_dir,out):
 sys.path.insert(0,str(trend_dir));import normalize_iea as t
 req(sha((trend_dir/'normalize_iea.py').read_bytes().replace(b'\r\n',b'\n'))=='3ebf6a9ca1352a54d54b1d8b85dc538f38f16ce438b2a58f444f9c563b489d2e','trend parser pin');out.mkdir(parents=True,exist_ok=False)
 core,meta=archive(inputs/BASE,t.FILES[BASE]);comp,cm=archive(inputs/ARCHIVE,PIN);req(len(comp)==49,'companion manifest count');wb=(inputs/WORKBOOK).read_bytes();req(sha(wb)==t.FILES[WORKBOOK],'workbook pin')
 a=t.csv_rows(core['raw/historical_2010_2025.csv']);w,definitions,_=t.workbook(wb);req(len(a)==51539 and len(w)==49375,'source census');price_set=set(PRICE+[SALE]);key=lambda r:tuple(r[k] for k in t.KEYS)
 ca=[(i,r) for i,r in enumerate(a,2) if r['parameter'] in price_set];cw=[(i,r) for i,r in enumerate(w,2) if r['parameter'] in price_set];am={key(r):r for _,r in ca};wm={key(r):r for _,r in cw};req(len(ca)==len(am)==26007 and len(cw)==len(wm)==22582,'price census/duplicates');req(set(wm)<=set(am) and len(set(am)-set(wm))==3425 and all(k[2]==SALE for k in set(am)-set(wm)),'price-only key scope');neq=sum(D(am[k]['value'])!=D(wm[k]['value']) for k in wm);req(all(struct.pack('!f',float(am[k]['value']))==struct.pack('!f',float(wm[k]['value'])) for k in wm),'format disagreement');req(all(r['category']=='Historical' and r['unit']=='' and 2010<=int(r['year'])<=2025 and r['year']!='2020' for _,r in ca+cw),'native price dimensions')
 groups=collections.defaultdict(dict)
 for _,r in ca:groups[tuple(r[k] for k in t.KEYS if k!='parameter')][r['parameter']]=D(r['value'])
 complete=0;only_sales=0
 for g in groups.values():
  if SALE in g and len(g)==1:only_sales+=1;continue
  req(set(PRICE)<=set(g),'missing price quantile');q=[g[k] for k in PRICE[:6]];req(q==sorted(q) and q[0]<=g[PRICE[-1]]<=q[-1],'price order');complete+=1
 req(complete==3226 and only_sales==199,'group counts')
 snaps=[];facts=[];docs=[];cells=[];profiles=[];pdfs=[]
 def snap(b,path,retr=''):
  h=sha(b);snaps.append(dict(source_id=SID,snapshot_sha256=h,raw_file_path=path,retrieved_at=retr,published_at=''));return h
 h=snap(core['raw/historical_2010_2025.csv'],'../global-ev-trends/raw/'+BASE+'!raw/historical_2010_2025.csv',timestamp(meta['raw/historical_2010_2025.csv']))
 for i,r in ca:facts.append(dict(t.record(h,'CSV',2026,'raw/historical_2010_2025.csv',f'row:{i}',i,8,'',r,r['value']),source_id=SID))
 h=snap(wb,'../global-ev-trends/raw/'+WORKBOOK)
 for i,r in cw:facts.append(dict(t.record(h,'XLSX',2026,'GEVO_EV_2026',f'row:{i}',i,8,'',r,r['value']),source_id=SID))
 import fitz
 req(fitz.VersionBind=='1.26.7','pinned PyMuPDF version')
 for name,b in sorted(comp.items()):
  if name.startswith('raw/chart_pages/'):
   h=snap(b,'raw/'+ARCHIVE+'!'+name,timestamp(cm[name]));doc,cc,prof=chart_cells(b,cm[name],h);docs.append(doc);cells.extend(cc);profiles.append(prof)
  if name.startswith('raw/reports/'):
   with fitz.open(stream=b,filetype='pdf') as pdf:
    # Screening only: identify pages with relevant terms, not a chart/table extraction.
    hits=[]
    for pi,page in enumerate(pdf,1):
     text=page.get_text();terms=sorted(set(re.findall(r'\b(?:affordability|vehicle prices?|car prices?|battery (?:pack )?prices?|purchase incentives?|government spending|model availability)\b',text,re.I)),key=lambda x:(x.casefold(),x))
     if terms:hits.append({'page':pi,'matched_terms':terms})
    pdfs.append(dict(path=name,sha256=sha(b),pages=len(pdf),candidate_pages=hits,scope='text keyword screening only; additional PDF-only facts not extracted'))
 req(len(docs)==33 and len({d['chart_id'] for d in docs})==33 and sum(x['csv_present'] for x in profiles)==1431 and sum(x['options_points'] for x in profiles)==78,'chart census');req(len(snaps)==35 and len({s['snapshot_sha256'] for s in snaps})==35,'snapshot census');req(len(facts)==48589,'fact census');req(len(cells)==1551,'chart scalar positions')
 coverage={k:{'api_rows':sum(r['region']==k for _,r in ca),'years':sorted({int(r['year']) for _,r in ca if r['region']==k})} for k in ['Italy','France','Germany','Spain','']};req(coverage['']['api_rows']==1238,'blank geo')
 quality=dict(core_api_rows=len(ca),core_workbook_rows=len(cw),core_fact_rows=len(facts),common_price_keys=len(wm),exact_decimal_matches=len(wm)-neq,float32_equivalent_nonexact=neq,api_only_sales_keys=3425,complete_price_groups=complete,sales_only_groups=only_sales,coverage=coverage,original_unit_blank=True,workbook_definitions=[x for x in definitions if 'price' in x.get('A','').lower()],charts=len(docs),csv_present_positions=1431,options_points=78,scalar_positions=len(cells),chart_states=dict(collections.Counter(r['state'] for r in cells)),chart_numeric_negative=sum(r['state']=='numeric' and D(r['value'])<0 for r in cells),chart_numeric_zero=sum(r['state']=='numeric' and D(r['value'])==0 for r in cells),chart_profiles=profiles,pdf_screening=pdfs,scope='Native annual facts and all embedded chart scalar positions; axes/labels retained, not a fully harmonized cross-chart fact cube. No PDF-only numerical extraction, no imputation.')
 write(out/'affordability_snapshots.csv',t.PROV,snaps);write(out/'affordability_annual.csv',t.FIELDS,facts);write(out/'affordability_charts.csv',CHART_FIELDS,docs);write(out/'affordability_chart_cells.csv',CELL_FIELDS,cells);js(out/'affordability_qa.json',quality)
 print('AFFORDABILITY_NORMALIZATION_PASS',json.dumps({k:v for k,v in quality.items() if k not in ('chart_profiles','pdf_screening','workbook_definitions')},ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--trend-dir',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();main(a.inputs,a.trend_dir,a.out)
