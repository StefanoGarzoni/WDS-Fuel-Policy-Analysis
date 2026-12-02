#!/usr/bin/env python3
"""IEA post-S09 native supplementary facts. Original vintage and representation are never combined."""
import argparse,csv,datetime as dt,hashlib,io,json,re,zipfile,xml.etree.ElementTree as ET
from collections import Counter,defaultdict
from decimal import Decimal as D, InvalidOperation, localcontext
from html.parser import HTMLParser
from pathlib import Path
import fitz
from profile_first import workbook,annex,req,sha,ARCHIVE,WORKBOOK,NS
RESIDUAL='07afca95aa04073cf20644e26b9e6a17b241f140acad65c5186218bc45413eaf'
WB26='cb6c056fd2c495ee0d52369e547119b5519f3a8df98cab6579a1d4c88bd3561a'
SID='ELECTRIC_MOBILITY__GLOBAL_EV_TRENDS'
TAG='iea-trends-supplement-20261202'
BASE='870721b2dc68f72d6f8380d6a82098b20004be41'
SF='source_id snapshot_sha256 raw_file_path retrieved_at published_at'.split()
DF='source_id source_snapshot_sha256 document_kind title source_url scope edition metadata_json'.split()
CF='source_id source_snapshot_sha256 locator representation edition observation_year region category parameter mode powertrain unit row_label series_label original_token cell_state value context_json'.split()
KEYS='region category parameter mode powertrain year unit'.split()
FOCUS=('Italy','Germany','France','Spain')
TREND={'EV stock','EV sales','EV sales share','EV stock share','EV charging points','Average capacity per EVSE','Electric LDVs per charging point','Average capacity per EV','Oil displacement Mlge','Oil displacement, Mbd','Electricity demand','Battery deployment','Oil displacement, million lge','Oil displacement Mbd','Battery demand'}
# Selected chart acquisitions can include cross-category material; never label policy/price observations as trend facts.
OTHER=re.compile(r'price|affordab|cost|payback|resale|ownership|spending|tariff|available-.*model|models-available|models-and|model-availability|range-of-electric|range-of-battery|sales-and-models|announcements',re.I)
class Num(str):pass
class Parser(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.primary=[];self.h=False;self.title=[]
 def handle_starttag(self,t,attrs):
  a=dict(attrs)
  if t=='h1':self.h=True
  if 'm-chart-block' in a.get('class','').split() and a.get('data-chart-listing')=='0':self.primary.append(a)
 def handle_endtag(self,t):
  if t=='h1':self.h=False
 def handle_data(self,s):
  if self.h:self.title.append(s)
def digest(p):return sha(p.read_bytes())
def j(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def js(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8',newline='\n')
def write(p,fields,rows):
 with p.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def numeric(token):
 t=token.strip()
 if not t:return 'blank',''
 if t.lower() in ('null','n/a','na'):return 'explicit_missing',''
 try:v=D(t)
 except InvalidOperation:return 'text',''
 if not v.is_finite():return 'text',''
 if v.adjusted()>=15 or v.as_tuple().exponent < -23:return 'numeric_outside_sql',''
 return 'numeric',format(v,'f')
def archive(p,pin):
 req(digest(p)==pin,'archive hash '+p.name)
 with zipfile.ZipFile(p) as z:
  req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'CRC / duplicate member')
  m=json.loads(z.read('manifest.json'));records={}
  for r in m['records']:
   req(r['label'] not in records,'duplicate label');b=z.read(r['path']) if 'path' in r else None
   if b is not None:req(sha(b)==r['sha256'] and len(b)==r['bytes'],'member hash')
   records[r['label']]=(r,b,p.name)
 return m,records

def wb26(b):
 req(sha(b)==WB26,'workbook 2026 pin')
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  req(z.testzip() is None,'workbook CRC')
  ss=[''.join(t.text or '' for t in s.findall('.//m:t',NS)) for s in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',NS)]
  root=ET.fromstring(z.read('xl/workbook.xml'));req(root.find('m:sheets/m:sheet',NS).get('name')=='GEVO_EV_2026','2026 identity');rows=[]
  for row in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('.//m:row',NS):
   a={}
   for c in row.findall('m:c',NS):
    v=c.findtext('m:v',None,NS)
    if v is not None:a[c.get('r').rstrip('0123456789')]=ss[int(v)] if c.get('t')=='s' else v
   if int(row.get('r'))==1:req(list(a.values())==['region_country']+KEYS[1:]+['value','Aggregate group'],'2026 header');continue
   req(set(a)<=set('ABCDEFGHI'),'2026 axes');rows.append(dict(zip(KEYS+['value','aggregate_group'],[a.get(c,'') for c in 'ABCDEFGHI'])))
 req(len(rows)==49375,'2026 row census')
 return rows

def compare(w25,w26):
 def index(rows):
  d={}
  for r in rows:
   if r['category']!='Historical' or r['parameter'] not in TREND:continue
   k=tuple(r[x] for x in KEYS);v=D(r['value']);req(k not in d or d[k]==v,'conflicting vintage duplicate');d[k]=v
  return d
 a,b=index(w25),index(w26);overlap=sorted(a.keys()&b.keys());out=[]
 for k in overlap:
  if a[k]!=b[k]:out.append(dict(zip(KEYS,k))|{'value_2025':str(a[k]),'value_2026':str(b[k]),'delta':str(b[k]-a[k])})
 return {'historical_keys_2025':len(a),'historical_keys_2026':len(b),'matching_native_keys':len(overlap),'identical_values':len(overlap)-len(out),'different_values':len(out),'only_2025':len(a.keys()-b.keys()),'only_2026':len(b.keys()-a.keys()),'focus_overlap':sum(k[0] in FOCUS for k in overlap),'focus_differences':sum(r['region'] in FOCUS for r in out),'comparison_note':'Exact native labels and units only; differences include source revisions and precision. No replacement or inferred semantic equivalence.'},out

# Explicit table mappings from the source captions; preserve original edition-specific units/definitions.
def legacy_meta(edition,table):
 n=int(table.split('.')[-1]);n=n-3 if edition==2017 else n
 if n<=3:return 'EV stock','Cars',('BEV and PHEV','BEV','PHEV')[n-1],'thousands of vehicles'
 if n<=6:return ('New registrations' if edition==2017 else 'EV sales'),'Cars',('BEV and PHEV','BEV','PHEV')[n-4],'thousands of vehicles'
 if n==7 or (edition!=2017 and n in (8,9)):return 'EV sales share','Cars',('BEV and PHEV','BEV','PHEV')[n-7],'percent'
 if edition==2019 and n in (10,11,12):return ('EV stock','EV sales','EV sales share')[n-10],'LCV','BEV and PHEV','percent' if n==12 else 'thousands of vehicles'
 idx=n-(8 if edition==2017 else 10 if edition==2018 else 13)
 return 'EV charging points','EVSE',( ('Publicly accessible slow','Publicly accessible fast') if edition==2017 else ('Publicly accessible slow and fast','Publicly accessible slow','Publicly accessible fast'))[idx],'number of units' if edition==2017 else 'chargers'

def normalize(first,residual,out):
 req(fitz.VersionBind=='1.26.7','PyMuPDF pin');out.mkdir(parents=True,exist_ok=False)
 m1,a=archive(first,ARCHIVE);m2,b=archive(residual,RESIDUAL)
 req(Counter(r[0]['status'] for r in a.values())=={'retrieved':92,'reused_github_original':11,'same_baseline_payload':1,'empty_response':1,'ambiguous_pdf_links':1},'first manifest census')
 req(Counter(r[0]['status'] for r in b.values())=={'retrieved':128,'transfer_existing_git':13,'owner_original_category2_reference':1} and not m2['not_attempted_extra_charts'],'residual census')
 allr={**a,**b};snaps={};docs={};cells=[];keys=set();profiles=[];pdf_inventory=[]
 def register(label,kind,title,scope,edition,meta):
  r,data,arch=allr[label];req(data is not None,'source bytes');h=r['sha256'];req(h not in docs,'duplicate document bytes')
  retrieved=r.get('original_retrieved_utc') or r.get('retrieved_utc') or ''
  if retrieved:retrieved=dt.datetime.fromisoformat(retrieved).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat()
  published=''  # version date is stored in metadata; no invented publication timestamp
  # The workbook Notes give a version publication date, not the first publication of every value.
  snaps[h]=dict(zip(SF,[SID,h,'github-release:'+TAG+'/'+arch+'#'+r['path'],retrieved,published]))
  docs[h]=dict(zip(DF,[SID,h,kind,title,r.get('source_url') or r['url'],scope,edition or '',j(meta)]));return h
 def add(h,loc,rep,token,context,edition='',year='',region='',category='',parameter='',mode='',powertrain='',unit='',row_label='',series_label='',value_token=None,state=None):
  k=(h,loc);req(k not in keys,'duplicate physical locator');keys.add(k)
  st,val=numeric(token if value_token is None else value_token)
  if state:st,val=state,''
  cells.append(dict(zip(CF,[SID,h,loc,rep,edition,year,region,category,parameter,mode,powertrain,unit,row_label,series_label,token,st,val,j(context)])))
 w,wq=workbook(allr['workbook_2025_owner'][1]);w26=wb26(allr['baseline_workbook_2026'][1]);comparison,changes=compare(w,w26)
 h=register('workbook_2025_owner','workbook','GEVO_EV_2025','trend',2025,{'version':'1.2','version_published':'2025-07-25','sheet':'GEVO_EV_2025','note':'Historical and Projection-STEPS kept separate; native aggregate lookup checked.'})
 for r in w:
  req(r['parameter'] in TREND,'unexpected 2025 parameter')
  add(h,f"sheet:GEVO_EV_2025/row:{r['row']}/col:H",'workbook',r['original_value'],{'sheet':'GEVO_EV_2025','row':r['row'],'column':'H','aggregate_group':r['aggregate_group']},2025,int(r['year']),*[r[k] for k in ('region','category','parameter','mode','powertrain','unit')])
 aq={}
 for ed in (2017,2018,2019):
  label=f'report_pdf_global-ev-outlook-{ed}';rr,q=annex(allr[label][1],ed);aq[str(ed)]=q
  h=register(label,'pdf',f'Global EV Outlook {ed} statistical annex','trend',ed,{'source_tables':q['tables'],'unit_and_definitions':'See source table captions; do not aggregate vintages.'})
  for r in rr:
   par,mode,pt,u=legacy_meta(ed,r['table']);loc=f"page:{r['page']}/table:{r['table']}/row:{r['row']}/col:{r['column']}"
   add(h,loc,'pdf_annex',r['token'],r,ed,r['year'],r['region'],'Historical',par,mode,pt,u,value_token=r['value'])
 # 2013 original printed values (no chart pixel estimates): all countries in map and both pie labels with published sales counts.
 label='report_pdf_global-ev-outlook-2013';pdf=fitz.open(stream=allr[label][1],filetype='pdf');h=register(label,'pdf','Global EV Outlook 2013','trend',2013,{'definitions':'Passenger BEV, PHEV and FCEV included in EV stock; EVSE non-residential slow/fast; source categories not equivalent to later BEV+PHEV stock.'})
 t=pdf[3].get_text();pairs=re.findall(r'^([A-Z][A-Z ]+)\nEV Stock: ([\d,]+|N/A)\nEVSE(?: Stock)?: ([\d,]+|N/A)',t,re.M);req(len(pairs)==15,'2013 map census')
 for i,(country,v,e) in enumerate(pairs,1):
  for col,token,par,u,pt in [(1,v,'EV stock','vehicles','BEV PHEV FCEV'),(2,e,'EVSE stock','non-residential charging points','slow and fast')]:
   add(h,f'page:4/map/row:{i}/col:{col}','pdf_printed',token,{'page':4,'country_label':country,'source_text':par,'note':'Finland excludes electric block heaters; South Africa N/A.'},2013,2012,country,'Historical',par,'Passenger car' if col==1 else 'EVSE',pt,u,value_token=token.replace(',',''))
 t=pdf[11].get_text();spec=[('BEV',r'Figure 6b\..*?(?=Figure 6a\.)',8),('PHEV',r'Figure 6a\..*',6)]
 for pt,pat,n in spec:
  block=re.search(pat,t,re.S).group();rows=re.findall(r'^\s*([A-Za-z][A-Za-z ]*?)\s*\n\s*([\d,]+)\s*$',block,re.M);req(len(rows)==n,('2013 sales labels',pt,rows))
  for i,(country,token) in enumerate(rows,1):add(h,f'page:12/figure:{pt}/row:{i}','pdf_printed',token,{'page':12,'figure':'6b' if pt=='BEV' else '6a','credit':'EVI, MarkLines Database'},2013,2012,country.strip(),'Historical','EV sales','Passenger car',pt,'vehicles',value_token=token.replace(',',''))
 t=pdf[5].get_text();req('45,000\n113,000' in t,'2013 approximate sales text')
 for y,token in [(2011,'45,000'),(2012,'113,000')]:add(h,f'page:6/approximate_sales/{y}','pdf_printed',token,{'page':6,'qualifier':'Approximate Annual Sales'},2013,y,'Global','Historical','EV sales','Passenger car','source EV','vehicles',value_token=token.replace(',',''))
 t=pdf[13].get_text();req('47,462' in t and '1,907' in t,'2013 charger text')
 for pt,token in [('slow','47,462'),('fast','1,907')]:add(h,f'page:14/printed_total/{pt}','pdf_printed',token,{'page':14,'scope':'EVI non-residential stock; excludes Finland block heaters'},2013,2012,'EVI countries','Historical','EVSE stock','EVSE',pt,'chargers',value_token=token.replace(',',''))
 pdf.close()
 # Fuel displacement model input assumptions: explicit rows, not observed country series.
 label='report_pdf_global-ev-outlook-2026';pdf=fitz.open(stream=allr[label][1],filetype='pdf');h=register(label,'pdf','Global EV Outlook 2026 Annex A','model_assumption',2026,{'scope':'Oil displacement model assumptions; no inferred observation year or geography.'})
 for p,par,u in [(268,'Fuel consumption of sales (test cycle)','Lge/100km'),(269,'Annual mileage','thousand km')]:
  lines=[x.strip() for x in pdf[p-1].get_text().splitlines() if x.strip()];pattern=r'^(?:Passenger car[s]?|Light-commercial vehicle[s]?|Bus(?:es)?|Medium freight truck[s]?|Heavy freight truck[s]?|Two- (?:or|and) three-wheeler[s]?)$';found=[]
  for i,l in enumerate(lines[:-2]):
   if re.fullmatch(pattern,l) and re.fullmatch(r'\d+\.\d+',lines[i+2]):found.append((l,lines[i+1],lines[i+2]))
  req(len(found)==22 and len(set((x[0],x[1]) for x in found))==22,('2026 assumptions',p))
  for i,(mode,pt,token) in enumerate(found,1):add(h,f'page:{p}/assumption/row:{i}','pdf_assumption',token,{'page':p,'model_input':True,'printed_vehicle_type':mode,'printed_powertrain':pt},2026,'','','Model assumption',par,mode,pt,u)
 pdf.close()
 label='report_pdf_global-ev-outlook-2025';pdf=fitz.open(stream=allr[label][1],filetype='pdf');h=register(label,'pdf','Global EV Outlook 2025 Annex A fuel economy','model_assumption',2025,{'scope':'TCO model fuel economy assumptions; 2024 and 2030 reference years are not observed country statistics.'})
 t=pdf[162].get_text();rows=re.findall(r'^(Diesel ICEV|BEV|FCEV)\s*\n(kWh/km|L/100 km|kg H2/100 km)\s*\n(\d+\.\d+)\s*\n(\d+\.\d+)\s*$',t,re.M);req(len(rows)==5,'2025 fuel economy table')
 for i,(pt,u,v1,v2) in enumerate(rows,1):
  for y,v in [(2024,v1),(2030,v2)]:add(h,f'page:163/fuel_economy/row:{i}/year:{y}','pdf_assumption',v,{'page':163,'model_input':True,'reference_year':y},2025,y,'','Model assumption','Heavy-duty truck fuel economy','Heavy-duty truck',pt,u)
 pdf.close()
 # July 2026 update: explicitly printed H1 country differences and global/European growth, not annual counts.
 label='report_pdf_electric-car-markets-in-a-time-of-uncertainty';pdf=fitz.open(stream=allr[label][1],filetype='pdf');h=register(label,'pdf','Electric Car Markets in a Time of Uncertainty (July 2026)','trend_periodic',2026,{'scope':'Selected explicitly reported H1/Q2 changes, not a complete monthly feed. Relative periods and rounded values preserved.'})
 t=' '.join(pdf[9].get_text().split())
 req('Germany, where 140 000 more electric cars were sold' in t and 'United Kingdom (+100 000), France (+95 000), Italy (+75 000) and Spain (+40 000)' in t,'July country text')
 for i,(country,token) in enumerate([('Germany','140 000'),('United Kingdom','+100 000'),('France','+95 000'),('Italy','+75 000'),('Spain','+40 000')],1):
  add(h,f'page:10/h1_sales_change/row:{i}','pdf_periodic',token,{'page':10,'period':'H1 2026','comparison':'H1 2025','qualifier':'reported rounded absolute change'},2026,2026,country,'Historical subannual','EV sales change','Cars','source electric cars','vehicles',value_token=token.replace(' ',''))
 t9=' '.join(pdf[8].get_text().split());req('35% higher than first-quarter sales' in t9 and 'around 1% lower compared to the same period of 2025' in t9,'July global change')
 t5=' '.join(pdf[4].get_text().split());req('4% higher year-on-year' in t5 and 'expected to reach 29%' in t5,'July Q2/forecast')
 req('2026 H1 sales being 30% higher' in t and 'electric cars represented 24%' in t and '1 percentage point higher' in t,'July H1 shares')
 for i,(page,region,period,comp,par,token,v,u,category,qualifier) in enumerate([(5,'Global','Q2 2026','Q2 2025','EV sales change','4%','4','percent','Historical subannual','reported'),(9,'Global','Q2 2026','Q1 2026','EV sales change','35%','35','percent','Historical subannual','reported'),(9,'Global','H1 2026','H1 2025','EV sales change','around 1% lower','-1','percent','Historical subannual','approximate'),(10,'Europe','H1 2026','H1 2025','EV sales change','30% higher','30','percent','Historical subannual','reported'),(10,'Global','H1 2026','','EV sales share','24%','24','percent','Historical subannual','rounded'),(10,'Global','H1 2026','H1 2025','EV sales share change','1 percentage point higher','1','percentage points','Historical subannual','rounded'),(5,'Global','2026 full year','','EV sales share','29%','29','percent','Estimate','expected, not observed')],1):
  add(h,f'page:{page}/periodic_metric/row:{i}','pdf_periodic',token,{'page':page,'period':period,'comparison':comp,'qualifier':qualifier},2026,2026,region,category,par,'Cars','source electric cars',u,value_token=v)
 pdf.close()
 # Charts: preserve native CSV rows and each explicit point, with exact axis metadata and no inferred dates/units.
 for label,(r,raw,arch) in sorted(allr.items()):
  if not label.startswith('chart_'):continue
  req(raw is not None,'chart bytes');p=Parser();p.feed(raw.decode('utf8'));req(len(p.primary)==1,'primary chart count');attrs=p.primary[0];slug=attrs['data-chart-identifier'];native=attrs.get('data-chart-csv','');options=attrs.get('data-chart-chartoptions','');rec=r['primary_charts'][0];req(sha(native.encode())==rec['csv_sha256'] and sha(options.encode())==rec['options_sha256'],'native attr hashes')
  o=json.loads(options.replace('\\"','"') or '{}',parse_int=Num,parse_float=Num);series=o.get('series',[]);rows=list(csv.reader(io.StringIO(native),delimiter=';' if ';' in native else ','));matrix=len(rows)>1 and len(rows[0])>1
  scope='cross_category_reference' if OTHER.search(slug) else 'trend_native_chart'
  title=''.join(p.title).strip();h=register(label,'chart',title,scope,'',{'chart_id':slug,'attributes':attrs,'csv_header':rows[0] if matrix else [],'x_axis':o.get('xAxis'),'y_axis':o.get('yAxis'),'series_metadata':[{k:v for k,v in s.items() if k!='data'} for s in series],'raw_csv':native,'raw_options':options,'mapping':'Source-native; CSV column labels and row labels unchanged. Options x/name retained in point context; no cross-chart harmonization. Some values encode chart geometry, not measurements.', 'rendering_warning':'Waterfall signed endpoints, zero placeholders and annotation points are not negative sales or measured zeros.' if slug=='electric-car-sales-by-region-during-the-first-half-of-the-year-2025-2026' else ''})
  before=len(cells);present=0;ragged=0;points=0
  if matrix:
   width=max(map(len,rows));header=rows[0]
   for ri,row in enumerate(rows[1:],2):
    req(len(row)>0,'empty CSV row');label0=row[0]
    for ci in range(2,width+1):
     exists=ci<=len(row);token=row[ci-1] if exists else '';present+=exists;ragged+=not exists
     add(h,f'csv/row:{ri}/col:{ci}','chart_csv',token,{'row':ri,'column':ci,'header_present':ci<=len(header),'native_row':row,'native_header':header},row_label=label0,series_label=header[ci-1] if ci<=len(header) else '',state=None if exists else 'ragged_absent')
  for si,s in enumerate(series,1):
   for pi,pt in enumerate(s.get('data',[]),1):
    points+=1
    if isinstance(pt,dict):req('y' in pt,'option y');val=pt['y'];x=pt.get('x');name=pt.get('name','')
    elif isinstance(pt,list) and len(pt)==2:x,val=pt;name=''
    else:raise ValueError(('unreviewed point',slug,pt))
    req(val is None or isinstance(val,Num),'option value type');token='null' if val is None else str(val)
    add(h,f'options/series:{si}/point:{pi}/y','chart_options',token,{'series_index':si,'point_index':pi,'point':pt,'axis_index':s.get('yAxis',0),'x':x,'name':name,'series_type':s.get('type','')},row_label=str(name or (x if x is not None else '')),series_label=s.get('name',''))
  req(len(cells)>before,'chart data missing');q=Counter(c['cell_state'] for c in cells[before:]);profiles.append({'chart_id':slug,'source_sha256':h,'scope':scope,'matrix':matrix,'csv_present':present,'ragged_absent':ragged,'options_points':points,'positions':len(cells)-before,'states':dict(q)})
 req(len(profiles)==168 and len({p['chart_id'] for p in profiles})==168,'chart identity census')
 # Report-wide source census and page screening; report body charts without printed native numbers not digitized.
 for label,(r,raw,arch) in sorted(allr.items()):
  if r.get('kind')!='pdf' or raw is None:continue
  with fitz.open(stream=raw,filetype='pdf') as d:
   hits=[]
   for i,page in enumerate(d,1):
    t=page.get_text();terms=sorted({x.lower() for x in re.findall(r'\b(?:oil displacement|fuel economy|fuel consumption|annual mileage|electricity demand|battery deployment|statistical annex|electric car stock|electric car sales|charging points)\b',t,re.I)})
    if terms:hits.append({'page':i,'terms':terms})
   pdf_inventory.append({'label':label,'sha256':r['sha256'],'pages':len(d),'first_page_text':d[0].get_text()[:250],'candidate_pages':hits,'note':'Text screening, not exhaustive quantitative transcription; policy/affordability excluded.'})
 req(len(keys)==len(cells),'key count');q=Counter(c['representation'] for c in cells);states=Counter(c['cell_state'] for c in cells);req(states['numeric_outside_sql']==0,'SQL capacity; resolve before gate')
 req(q['workbook']==16436 and q['pdf_annex']==9835 and q['pdf_printed']==48 and q['pdf_assumption']==54 and q['pdf_periodic']==12,'fact census')
 result={'status':'candidate_pending_real_sql','baseline':BASE,'archives':{first.name:ARCHIVE,residual.name:RESIDUAL},'snapshots':len(snaps),'documents':len(docs),'positions':len(cells),'by_representation':dict(q),'states':dict(states),'numeric_negative':sum(c['cell_state']=='numeric' and D(c['value'])<0 for c in cells),'numeric_zero':sum(c['cell_state']=='numeric' and D(c['value'])==0 for c in cells),'workbook':wq,'vintage_comparison':comparison,'legacy_annexes':aq,'charts':{'documents':len(profiles),'matrices':sum(x['matrix'] for x in profiles),'csv_present':sum(x['csv_present'] for x in profiles),'ragged_absent':sum(x['ragged_absent'] for x in profiles),'options_points':sum(x['options_points'] for x in profiles),'scopes':dict(Counter(x['scope'] for x in profiles)),'profiles':profiles},'pdf_inventory':pdf_inventory,'limits':['Source-native chart values, not a harmonized panel; mixed units, period and scenario labels remain in original metadata.','No inferred monthly country feed or geographic disaggregation.','2013 figures include different EV definition and approximate values.','Model assumptions not measurements.','Report body text screening not exhaustive; unprinted chart geometry not digitized.','No policy certification; policy PDF retained as category 2 reference.','No permanent database or integrated restore claim.']}
 write(out/'supplement_snapshots.csv',SF,[snaps[h] for h in sorted(snaps)]);write(out/'supplement_documents.csv',DF,[docs[h] for h in sorted(docs)]);write(out/'supplement_cells.csv',CF,sorted(cells,key=lambda x:(x['source_snapshot_sha256'],x['locator'])));js(out/'vintage_differences.json',changes);js(out/'supplement_qa.json',result)
 js(out/'candidate_manifest.json',{'baseline':BASE,'archives':result['archives'],'files':{p.name:digest(p) for p in sorted(out.iterdir())},'positions':len(cells),'snapshots':len(snaps),'documents':len(docs),'by_representation':dict(q),'states':dict(states)})
 print('IEA_SUPPLEMENT_NORMALIZATION_PASS',json.dumps({k:result[k] for k in ('snapshots','documents','positions','by_representation','states','numeric_negative','numeric_zero','vintage_comparison')},ensure_ascii=False),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--first',type=Path,required=True);p.add_argument('--residual',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();normalize(a.first,a.residual,a.out)
