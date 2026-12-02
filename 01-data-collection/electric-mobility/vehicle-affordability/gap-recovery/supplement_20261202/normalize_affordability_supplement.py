#!/usr/bin/env python3
"""Frozen native affordability supplement. No imputed MSRP, no cross-scope duplication."""
import argparse,csv,datetime as dt,hashlib,io,json,re,zipfile
from collections import Counter,defaultdict
from decimal import Decimal as D, InvalidOperation
from pathlib import Path
from html.parser import HTMLParser
import fitz
PIN='00f24230742a3d642809137f8993f6a8bd902a350598b03c8f4def7bccdb81c2'
COMP='d94971f13d9c2e095356269b88f5a0097575bc025bf72caa601d9b7997cd1be8'
ANNUAL='42089ced00eb5808c8bb29edd5b2b8f0a07dd732366264eec32e790bd6cf9523'
BASE='a7c51df615a7ce0188e41a3b8de338c2f0520ae5'
SID='ELECTRIC_MOBILITY__VEHICLE_AFFORDABILITY'
TAG='iea-affordability-supplement-20261202'
SF='source_id snapshot_sha256 raw_file_path retrieved_at published_at'.split()
DF='source_id source_snapshot_sha256 document_kind title source_url scope edition metadata_json'.split()
CF='source_id source_snapshot_sha256 locator representation edition observation_year region category parameter mode powertrain unit row_label series_label original_token cell_state value context_json'.split()
TCO='total-cost-of-ownership-difference-between-bev-and-ice-cars-and-bev-payback-period'
REFS=['480eb1e1bfebbf7b26d026135bf685238fec01e024eef51098a480dfee1aba2c','4a7cda58c9ffc2db7c710145f2daa564a26f3dbbc416f2e69c41bb8736b1cc20','70f2d62307eec860ce1c2914d2426703b17369b95d3f0af53a3b4d2a449311df','7d85d475b22a5689be64b1f782d9ac5da293dd586e79bea70669679b3cfd8a5a','814a394b0e722580f0ef2af81ece432afa4d43ce08521be03c268d772a4617b9','a18eede9e81c7170a98682019a30976c0b313c99f75d0a5cf2505b349f958435','b0fe3bc5e7b4231677c31293e9759a914140b7d12106ea154ab9cd9c9562ebb7']
def req(x,msg):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
def j(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def js(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')
def write(p,fields,rows):
 with p.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def stamp(s):return dt.datetime.fromisoformat(s).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat() if s else ''
class Num(str):pass
class Parser(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.primary=[];self.title=[];self.h=False
 def handle_starttag(self,t,attrs):
  a=dict(attrs)
  if t=='h1':self.h=True
  if 'm-chart-block' in a.get('class','').split() and a.get('data-chart-listing')=='0':self.primary.append(a)
 def handle_endtag(self,t):
  if t=='h1':self.h=False
 def handle_data(self,d):
  if self.h:self.title.append(d)
def number(token,absent=False):
 if absent:return 'ragged_absent',''
 t=token.strip()
 if not t:return 'blank',''
 if t.lower()=='null':return 'explicit_missing',''
 try:v=D(t)
 except InvalidOperation:return 'text',''
 req(v.is_finite(),'non-finite token')
 digits=v.as_tuple().digits;e=v.as_tuple().exponent
 while digits and digits[-1]==0:digits=digits[:-1];e+=1
 req(v.is_zero() or (e>=-23 and len(digits)+e<=15),'decimal capacity '+t)
 return 'numeric',format(v,'f')
def cell(h,loc,rep,token,context,edition='',year='',region='',category='',parameter='',mode='',powertrain='',unit='',row_label='',series_label='',absent=False):
 state,val=number(token,absent)
 return dict(zip(CF,[SID,h,loc,rep,edition,year,region,category,parameter,mode,powertrain,unit,row_label,series_label,token,state,val,j(context)]))
def chart(b,r):
 h=sha(b);p=Parser();p.feed(b.decode('utf8'));req(len(p.primary)==1,'primary chart count');a=p.primary[0];slug=a['data-chart-identifier'];native=a.get('data-chart-csv','');options=a.get('data-chart-chartoptions','');pin=r['primary_charts'][0];req(len(r['primary_charts'])==1 and slug==pin['id'] and sha(native.encode())==pin['csv_sha256'] and sha(options.encode())==pin['options_sha256'],'chart attribute pin')
 o=json.loads(options.replace('\\"','"') or '{}',parse_int=Num,parse_float=Num);rs=list(csv.reader(io.StringIO(native),delimiter=';' if ';' in native else ','));req(len(rs)>1 and len(rs[0])>1,'matrix');head=rs[0];ser=o.get('series',[]);xaxis=o.get('xAxis',{});yaxis=o.get('yAxis',{});axes=yaxis if isinstance(yaxis,list) else [yaxis];req(isinstance(xaxis,dict),'xaxis');cats=xaxis.get('categories',[]);out=[]
 for ri,row in enumerate(rs[1:],2):
  req(1<=len(row)<=len(head),'CSV width');label=row[0];idx=ri-2
  for ci,s in enumerate(head[1:],2):
   token=row[ci-1] if ci<=len(row) else '';cfg=ser[ci-2] if ci-2<len(ser) else {};axis=int(cfg.get('yAxis',0));req(0<=axis<len(axes),'axis range')
   flags=[]
   if slug==TCO and label=='Slovakia':flags.append('duplicate_country_label')
   if slug=='price-and-installed-capacity-of-li-ion-batteries-2010-2017':flags.append('placeholder_csv_not_observation')
   if slug=='price-of-selected-battery-materials-and-lithium-ion-batteries-2015-2023' and s=='Battery' and token=='-1':flags.append('possible_plot_placeholder_not_price')
   if slug=='value-retention-of-electric-cars-compared-to-overall-car-market-for-major-regions-2021-2025':flags.append('repeated_year_labels_preserved')
   if slug=='car-model-availability-by-powertrain-2015-2027' and label in ('2026','2027'):flags.append('announced_model')
   if slug==TCO:flags.append('modelled_tco_not_msrp')
   panels=[(D(str(v['value'])),v.get('label',{}).get('text','')) for v in xaxis.get('plotLines',[]) if 'value' in v and v.get('label',{}).get('text') and D(str(v['value']))<=idx]
   ctx={'row':ri,'column':ci,'native_row_label':label,'native_series_label':s,'logical_category':cats[idx] if idx<len(cats) else '', 'axis_index':axis,'axis_title':axes[axis].get('title',{}).get('text',''),'series_tooltip':cfg.get('tooltip',{}),'panel_label':max(panels)[1] if panels else '', 'flags':flags,'semantics':'native chart position; not a harmonized observation'}
   out.append(cell(h,f'csv/row:{ri}/col:{ci}','chart_csv',token,ctx,row_label=label,series_label=s,absent=ci>len(row)))
 for si,s in enumerate(ser,1):
  for pi,point in enumerate(s.get('data',[]),1):
   if isinstance(point,dict):
    req('x' in point and 'y' in point,'scatter x/y');parts=[('x',point['x']),('y',point['y'])]
   elif isinstance(point,list):
    req(len(point)==2,'pair shape');parts=[('low',point[0]),('high',point[1])] if s.get('type')=='errorbar' else [('x',point[0]),('y',point[1])]
   else:raise ValueError('unreviewed point shape')
   for comp,v in parts:
    req(v is None or isinstance(v,Num),'point numeric type');ctx={'series':si,'point':pi,'component':comp,'native_point':point,'series_type':s.get('type',''),'series_name':s.get('name',''),'axis_index':int(s.get('yAxis',0)),'flags':['plot_geometry_or_sensitivity'] if s.get('type') in ('line','errorbar') else [],'semantics':'native option component; no duplicate observations implied'}
    out.append(cell(h,f'options/series:{si}/point:{pi}/{comp}','chart_options','null' if v is None else str(v),ctx,row_label=str(pi),series_label=str(s.get('name',''))))
 doc={'source_id':SID,'source_snapshot_sha256':h,'document_kind':'chart','title':''.join(p.title).strip(),'source_url':r['url'],'scope':'affordability_native_chart','edition':'','metadata_json':j({'chart_id':slug,'attributes':a,'parsed_options':o,'native_csv':native,'native_options':options})}
 return doc,out,{'chart_id':slug,'matrix_present':sum(len(row)-1 for row in rs[1:]),'matrix_ragged':sum(len(head)-len(row) for row in rs[1:]),'option_points':sum(len(s.get('data',[])) for s in ser),'options_scalar_components':sum(c['representation']=='chart_options' for c in out),'positions':len(out),'states':dict(Counter(c['cell_state'] for c in out)),'unit_label':a.get('data-chart-units','')}
# Pinned explicit source statements. Pattern is checked against the exact page text;
# approximate and inequality qualifiers are retained; no implicit annual/country backfill.
CLAIMS={
2021:[(23,2020,'World','mean_vehicle_price','BEV','All cars','USD','40 000','around',r'global average BEV price was around USD 40 000'),(23,2020,'World','mean_vehicle_price','PHEV','All cars','USD','50 000','around',r'around USD 50 000 for a PHEV'),(23,2020,'World','consumer_spending','EV','All cars','billion USD','120','reported rounded',r'Consumers spent USD 120 billion'),(23,2020,'World','government_purchase_support','EV','All cars','billion USD','14','reported rounded',r'Governments across the world spent USD 14 billion'),(23,2020,'China','price_change_yoy','BEV','All cars','percent','-3','reported decline',r'BEV cars sold in China were 3% cheaper in 2020'),(23,2020,'Europe','price_change_yoy','PHEV','All cars','percent','-8','reported decline',r'PHEV cars in Europe were 8% cheaper')],
2022:[(27,2021,'World','sales_weighted_average_price','BEV','All cars','USD (2021)','36 000','just over',r'average price of BEVs in 2021 was just over USD 36 000'),(27,2021,'World','sales_weighted_average_price','PHEV','All cars','USD (2021)','51 000','reported rounded',r'stable at USD 51 000 for a PHEV'),(28,2021,'World excluding China','sales_weighted_average_price','BEV','All cars','USD (2021)','50 000','just under',r'average BEV price was just under USD 50 000'),(28,2021,'World excluding China','sales_weighted_average_price','PHEV','All cars','USD (2021)','57 000','over',r'over USD 57 000 for the average PHEV'),(28,2021,'China','sales_weighted_average_price','BEV','All cars','USD (2021)','27 000','about',r'average BEV cost about USD 27 000'),(28,2021,'China','sales_weighted_average_price','PHEV','All cars','USD (2021)','40 000','reported rounded',r'USD 40 000 for a PHEV'),(28,2021,'Europe','sales_weighted_average_price','BEV','All cars','USD (2021)','48 000','about',r'average BEV cost about USD 48 000'),(28,2021,'Europe','sales_weighted_average_price','PHEV','All cars','USD (2021)','58 000','over',r'over USD 58 000 for a PHEV'),(28,2021,'United States','sales_weighted_average_price','BEV','All cars','USD (2021)','51 000','over',r'over USD 51 000'),(28,2021,'United States','sales_weighted_average_price','PHEV','All cars','USD (2021)','50 000','about',r'average PHEV cost about USD 50 000')],
2025:[(51,2024,'Germany','price_premium_vs_ice','BEV','Small','percent','45','around',r'price premium for small battery electric cars fell slightly in 2024 to around 45%'),(51,2024,'Germany','price_premium_vs_ice','BEV','SUV','percent','20','reported rounded',r'price premium for battery electric SUVs increased to reach 20% in 2024'),(51,2024,'Germany','price_premium_vs_ice','PHEV','Medium','percent','30','more than',r'reaching more than 30% for medium-size cars'),(51,2024,'Germany','price_premium_vs_ice','PHEV','SUV','percent','50','reported rounded',r'50% for SUV-type cars in 2024')],
2026:[(55,2025,'Germany','price_premium_vs_ice','BEV','Small','percent','20','around',r'falling to around 20%'),(55,2025,'Germany','price_premium_vs_ice','BEV','Medium','percent','15','around',r'average premium of around 15%'),(55,2025,'Germany','price_premium_vs_ice','BEV','SUV','percent','10','around',r'average price premium declined to around 10%'),(55,2025,'Germany','price_premium_vs_ice','BEV','All cars','percent','20','around',r'declined for the first time since 2021 to around 20%'),(55,2025,'Germany','share_bev_sales_below_average_ice_price','BEV','All cars','percent','30','surpassed',r'ICE equivalents surpassed 30% in 2025'),(108,2026,'European Union','annual_energy_cost_savings_at_30000_km','BEV','All cars','USD/year','2 800','modelled April 2026 prices',r'could save USD 2 800 per year with April 2026 prices'),(108,2026,'European Union','incremental_annual_savings_vs_2025_at_30000_km','BEV','All cars','USD/year','700','modelled April 2026 prices',r'USD 700 more than in 2025')]
}
CORR={'original':{'China':(720,-620,-550,-500),'United States':(1440,-860,-310,190),'European Union':(1330,-740,-200,40)},'corrected':{'China':(720,-620,-550,-500),'United States':(1470,-890,-340,160),'European Union':(1290,-710,-170,80)}}
def normalize(archive,out):
 req(fitz.VersionBind=='1.26.7','PyMuPDF pin');req(digest(archive)==PIN,'archive pin');out.mkdir(parents=True,exist_ok=False)
 snaps=[];docs=[];facts=[];profiles=[];screen=[];tco=[]
 def add_doc(h,path,retr,pub,kind,title,url,scope,edition,metadata):
  snaps.append(dict(zip(SF,[SID,h,path,stamp(retr),pub])));docs.append(dict(zip(DF,[SID,h,kind,title,url,scope,edition,j(metadata)])))
 with zipfile.ZipFile(archive) as z:
  req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'ZIP CRC');m=json.loads(z.read('manifest.json'));req(len(m['records'])==48 and not m['deferred_charts'],'frontier');req(Counter(r['status'] for r in m['records'])=={'retrieved':20,'reused_original':28},'statuses')
  for r in m['records']:
   if 'path' in r:
    b=z.read(r['path']);req(len(b)==r['bytes'] and sha(b)==r['sha256'],'object pin')
    if r['label'].startswith('chart_'):
     doc,cc,pr=chart(b,r);h=doc['source_snapshot_sha256'];snaps.append(dict(zip(SF,[SID,h,'release:'+TAG+'/'+archive.name+'!'+r['path'],stamp(r['retrieved_utc']),''])));docs.append(doc);facts+=cc;profiles.append(pr)
     if pr['chart_id']==TCO:
      rows=defaultdict(dict)
      for c in cc:rows[json.loads(c['context_json'])['row']][c['series_label']]=c
      counts=Counter(x['Payback period']['row_label'] for x in rows.values());req(counts['Slovakia']==2 and 'Estonia' not in counts and len(rows)==27,'TCO label census')
      for ri,cs in sorted(rows.items()):
       label=cs['Payback period']['row_label'];tco.append({'row':ri,'country_label':label,'cost_difference_eur_2025_mer':cs['Total cost of ownership difference']['value'],'payback_years':cs['Payback period']['value'],'quality_flag':'duplicate_country_label' if counts[label]>1 else ''})
  # Independent baseline transfer hash (not a new source).
  a=z.read(m['transfer']['annual']['path']);req(sha(a)==ANNUAL,'annual pin');rows=list(csv.DictReader(io.StringIO(a.decode('utf8'))));req(len(rows)==48589 and len({(r['source_id'],r['source_snapshot_sha256'],r['locator']) for r in rows})==48589,'baseline annual census')
  cb=z.read(m['transfer']['companion']['path']);req(sha(cb)==COMP,'companion pin');comp=zipfile.ZipFile(io.BytesIO(cb));req(comp.testzip() is None,'companion CRC');cm=json.loads(comp.read('manifest.json'))
  for r in cm['results']:
   if r['status']!='OK':continue
   b=comp.read(r['path']);req(sha(b)==r['sha256'] and len(b)==r['bytes'],'companion member pin')
   if r.get('kind')!='pdf':continue
   y=int(r['path'][-8:-4]);h=sha(b);d=fitz.open(stream=b,filetype='pdf');pages=[' '.join(p.get_text().split()) for p in d];hits=[i for i,t in enumerate(pages,1) if re.search(r'\b(?:affordability|vehicle prices?|car prices?|battery (?:pack )?prices?|purchase incentives?|government spending|model availability|payback|total cost of ownership)\b',t,re.I)]
   screen.append({'edition':y,'pages':len(d),'candidate_pages':hits,'sha256':h});add_doc(h,'raw/'+m['transfer']['companion']['path'].split('/')[-1]+'!'+r['path'],r.get('retrieved_utc'),'','pdf','Global EV Outlook '+str(y),r['url'],'selected_printed_claims',y,{'pages':len(d),'screened_pages':hits,'scope':'selected explicit printed claims; no full report transcription'})
   for i,(page,year,geo,metric,pt,mode,unit,token,qual,pat) in enumerate(CLAIMS[y],1):
    match=re.search(pat,pages[page-1],re.I);req(match is not None,('claim anchor',y,page,pat));native=token;val=token.replace(' ','');ctx={'page':page,'claim_index':i,'qualifier':qual,'source_anchor':match.group(),'scope':'explicit rounded/qualified source statement; not canonical MSRP', 'original_printed_token':token}
    # Signs are interpretation of explicitly stated declines; preserve original wording in anchor.
    if token.startswith('-'):ctx['original_printed_token']=token[1:];ctx['sign_basis']='source explicitly says cheaper'
    facts.append(cell(h,f'pdf/page:{page}/claim:{i}','pdf_claim',val,ctx,edition=y,year=year,region=geo,category='modelled' if year==2026 else 'reported',parameter=metric,mode=mode,powertrain=pt,unit=unit))
   if y==2026:
    # Current archived report has corrected p109, and corrected 2035 text at p209.
    text=pages[108];req(all(x in text for x in ('$-890','$-710','$-620','$-550','$-500','$-340','$-170','$+80','$+160','$720','$1 470','$1 290')),'report p109 corrected tokens');req('sales shares exceeding 40% by 2035' in pages[208],'report p209 corrected year')
  rr=next(r for r in m['records'] if r['label']=='2026_corrigenda');b=z.read(rr['path']);h=sha(b);d=fitz.open(stream=b,filetype='pdf');req(len(d)==9 and 'Corrigendum' in d[0].get_text(),'corrigendum identity');add_doc(h,'release:'+TAG+'/'+archive.name+'!'+rr['path'],rr['retrieved_utc'],'','corrigendum','Global EV Outlook 2026 — Corrigendum',rr['url'],'revision_evidence',2026,{'pages':9,'affected_report_pages':[18,26,85,108,109,209],'p109_status':'archived report corrected; before/after printed values manually transcribed from corrigendum pp1–2','p108_status':'replacement chart no printed bar labels; no pixel estimates','other_corrections':'preserve notice; no automatic change to annual workbook or trend sources'})
  # Images of original/replacement p109 carry the printed labels; no OCR or pixel estimation.
  for status,geos in CORR.items():
   page=1 if status=='original' else 2
   for geo,vals in geos.items():
    for i,(label,v) in enumerate(zip(('gasoline','home charging','slow public','fast charging'),vals),1):
     facts.append(cell(h,f'corr/page:{page}/{geo.replace(" ","_")}/{i}','corrigendum_value',str(v),{'notice_page':page,'report_page':109,'revision':status,'transcription':'visually verified printed label','definition':'gasoline absolute annual cost; EV signed difference vs gasoline (negative savings, positive penalty)','source_label':label},edition=2026,year=2025,region=geo,category=status,parameter='annual_gasoline_operating_cost' if i==1 else 'annual_ev_operating_cost_difference',mode=label,powertrain='ICEV' if i==1 else 'BEV',unit='USD/year'))
 req(len(docs)==len(snaps)==20 and len(profiles)==15,'document census');req(len({x['snapshot_sha256'] for x in snaps})==len(snaps),'duplicate snapshots');req(len({(x['source_snapshot_sha256'],x['locator']) for x in facts})==len(facts),'duplicate cells');req({x['source_snapshot_sha256'] for x in facts}=={x['snapshot_sha256'] for x in snaps},'FK coverage')
 for rows,keys in ((snaps,('source_id','snapshot_sha256')),(docs,('source_id','source_snapshot_sha256')),(facts,('source_id','source_snapshot_sha256','locator'))):rows.sort(key=lambda r:tuple(r[k] for k in keys))
 q={'positions':len(facts),'documents':len(docs),'snapshots':len(snaps),'by_representation':dict(Counter(x['representation'] for x in facts)),'states':dict(Counter(x['cell_state'] for x in facts)),'numeric_zero':sum(x['cell_state']=='numeric' and D(x['value'])==0 for x in facts),'numeric_negative':sum(x['cell_state']=='numeric' and D(x['value'])<0 for x in facts),'charts':profiles,'pdf_screening':screen,'tco':tco,'cross_category_trend_snapshot_references':REFS,'corrigendum':{'notice_pages':9,'report_pages':[18,26,85,108,109,209],'archived_report_p109_and_p209_corrected':True,'before_after_printed_positions':24,'no_annual_replacement':True},'limitations':'Source native charts and selected printed claims. No MSRP gaps imputed; no figure pixel estimates; incomplete PDF transcription; chart values not harmonized.'}
 for name,fields,rows in [('aff_supp_snapshots.csv',SF,snaps),('aff_supp_documents.csv',DF,docs),('aff_supp_cells.csv',CF,facts)]:write(out/name,fields,rows)
 js(out/'aff_supp_qa.json',q)
 manifest={'baseline':BASE,'archive_sha256':PIN,'positions':len(facts),'documents':len(docs),'snapshots':len(snaps),'states':q['states'],'by_representation':q['by_representation'],'files':{p.name:digest(p) for p in sorted(out.iterdir())}}
 js(out/'candidate_manifest.json',manifest);print('AFF_SUPPLEMENT_NORMALIZATION_PASS',j({k:v for k,v in q.items() if k not in ('charts','pdf_screening','tco','cross_category_trend_snapshot_references')}),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();normalize(a.archive,a.out)
