#!/usr/bin/env python3
"""Selected literal R3 news and webinar labels, with complete page/config disposition.
No bar-height estimates. PDF coordinates use page + reviewed ordinal, not table-cell claims.
"""
import argparse,collections,decimal,hashlib,json,re,zipfile
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
from profile_eafo_r3 import PIN,profile,require,sha,Table,D
from normalize_eafo_extension import Inline,write,geo,SID
import fitz

class Text(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.skip=0;self.parts=[];self.paragraphs=[];self.par=None;self.links=[]
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
  if t=='p':self.par=[]
  if t=='a' and dict(a).get('href'):self.links.append(dict(a)['href'])
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip-=1
  if t=='p' and self.par is not None:self.paragraphs.append(' '.join(' '.join(self.par).split()));self.par=None
 def handle_data(self,s):
  if not self.skip:
   self.parts.append(s)
   if self.par is not None:self.par.append(s)
 def text(self):return ' '.join(' '.join(self.parts).split())
def sources(v,path=''):
 if isinstance(v,dict):
  for k,x in v.items():
   if k=='source' and isinstance(x,str) and '.csv' in x:yield (path+'/'+k,x)
   else:yield from sources(x,path+'/'+k)
 elif isinstance(v,list):
  for i,x in enumerate(v):yield from sources(x,path+'/'+str(i))

def run(archive,out):
 profile(archive);require(fitz.VersionBind=='1.26.7','PyMuPDF version pin');out.mkdir(parents=True,exist_ok=False);docs=[];facts=[];audit=[];pages=[];configs=[]
 with zipfile.ZipFile(archive) as z:
  m=json.loads(z.read('manifest.json'));refs=m['references'];oldpaths={v.split('?')[0] for v in m['baseline_missing_urls']}
  def doc(r,family):
   d=dict(source_id=SID,document_id=sha((r['url']+'\n'+r['sha256']).encode()),snapshot_sha256=r['sha256'],archive_sha256=PIN,archive_name=archive.name,object_path=r['path'],source_url=r['url'],page_key=r['key'],page_sha256=r['sha256'],page_url=r['url'],retrieved_utc=r['retrieved_utc'],family=family,file_geography='multi-country',header_present=1,data_rows=0,columns=1);docs.append(d);return d
  def emit(d,row,col,g,period,freq,metric,unit,regime,label,series,token,flag,value=None):
   v=D(token.replace(',','')) if value is None else D(value)
   require(v.is_finite() and v>=0 and v==v.quantize(D('.0001')),'numeric precision')
   facts.append(dict(source_id=SID,document_id=d['document_id'],source_snapshot_sha256=d['snapshot_sha256'],row_no=row,column_no=col,geography=geo(g),original_row_label=g,period_label=period,frequency=freq,metric=metric,unit=unit,regime=regime,original_header=label,series_label=series,original_value=token,cell_state='numeric',value=format(v,'f'),quality_flag=flag))
   d['data_rows']=max(d['data_rows'],row);d['columns']=max(d['columns'],col)
  def html(r):
   p=Text();p.feed(z.read(r['path']).decode('utf8'));return p
  for r in refs:
   key=r['key']
   if r['kind']!='html':continue
   htmlparser=html(r);text=htmlparser.text();parser=Table();parser.feed(z.read(r['path']).decode('utf8'));inline=Inline();inline.feed(z.read(r['path']).decode('utf8'))
   entries=[x for x in m['chart_configurations'] if x['page_key']==key];require(len(entries)==len(inline.config),'config census '+key)
   for entry,v in zip(entries,inline.config):
    # Parse actual HTML again; compare using exact native numeric tokens only for data extraction, never float reserialization.
    require(entry['configuration'].get('service')==v.get('service'),'service mismatch')
    links=list(sources(v));require(links==list(sources(entry['configuration'])),'native config link mismatch');service=v['service'];state='external_reference_only' if links else 'inline_tracker_already_certified' if service=='charts' else 'non_data_search_config'
    require(bool(links) or service in ('charts','search'),'unclassified map')
    configs.append(dict(page=key,sha256=r['sha256'],index=entry['index'],service=service,state=state,links=[{'json_path':p,'url':u,'same_historic_missing_path':u.split('?')[0] in oldpaths} for p,u in links]))
   status='metadata_or_external_config'
   if key in ('news_july2026','news_august2026','news_september2026','news_october2026','news_november2026'):
    month,reporters,points,reg,share,growth,yoy={
     'news_july2026':('June',13,'1,170,493','238,897','25.3','18.0','41.5'),
     'news_august2026':('July',12,'1,157,551','202,597','26.3','15.2','41.8'),
     'news_september2026':('August',13,'1,159,838','182,548','31.0','13.6','50.8'),
     'news_october2026':('September',14,'1,176,554','261,067','32.4','13.9','69.5'),
     'news_november2026':('October',13,'1,200,802','259,726','32.8','16.7','64.0')}[key]
    num={'June':6,'July':7,'August':8,'September':9,'October':10}[month];period=f'2026-{num:02d}';require(re.search('Reference period:\\s*'+month+' 2026',text) and points in text,'news period/count');require(len(parser.tables)==1,'news table count');t=parser.tables[0];require(t[0]==['BEV registrations','YoY change','BEV market share','Charging YoY growth'] and [x.replace(' ','') for x in t[1]]==[reg,'+'+yoy+'%',share+'%','+'+growth+'%'],'news table exact tokens '+key)
    d=doc(r,'r3_news_flash');flag='preliminary_reporting_subset_'+str(reporters)+('_belgium_incomplete' if reporters==14 else '');emit(d,2,1,'reporting EU members',period,'month','companion_bev_registrations','vehicles','EAFO preliminary subset',t[0][0],str(reporters)+' reporting countries',t[1][0],flag)
    for j,metric,val in [(2,'companion_bev_registration_yoy_percent',yoy),(3,'companion_bev_market_share_percent',share)]:emit(d,2,j,'reporting EU members',period,'month',metric,'percent','EAFO preliminary subset',t[0][j-1],str(reporters)+' reporting countries',t[1][j-1],flag,val)
    emit(d,2,4,'EU27',period,'month','recharging_points_growth_yoy','percent','EAFO public infrastructure',t[0][3],'public points',t[1][3],'preliminary_news_vintage_geography_from_context' if num==6 else 'preliminary_news_vintage',growth)
    emit(d,3,1,'EU27',period,'month','recharging_points','points','EAFO public infrastructure','published news paragraph','public points',points,'preliminary_news_vintage_geography_from_context' if num==6 else 'preliminary_news_vintage');status='selected_summary_and_table_extracted_country_prose_not_exhaustive'
   elif key=='hdv_first':
    d=doc(r,'r3_hdv_publication');data=[('EU27','all','1,512'),('EU27','mixed-use','1,369'),('EU27','exclusive','143'),('Germany','all','479'),('Sweden','all','278'),('Netherlands','all','246'),('Denmark','all','158'),('France','all','101')];require('16 October 2025' in text and 1369+143==1512,'HDV first scope')
    for i,(g,s,t) in enumerate(data,1):require(t in text,'HDV token');emit(d,i,1,g,'publication 2025-10-16','publication','hdv_recharging_stations','stations','EU27 first HDV release','published article',''+s,t,'reference_date_not_stated')
    status='selected_article_headlines'
   elif key=='hdv_nov2025':
    d=doc(r,'r3_hdv_publication');data=[('Europe','locations','all','937'),('Europe','locations','at least one >=350 kW','313'),('Europe','locations','below 350 kW','624'),('Germany','locations','all','275'),('Sweden','locations','all','129'),('Sweden','locations','at least one >=350 kW','97'),('Netherlands','locations','all','119'),('France','locations','all','53'),('Spain','locations','all','53'),('Norway','locations','all','72'),('Finland','locations','all','40'),('Europe','stations','all','2,988'),('Europe','stations','at least one >=350 kW','1,039'),('Germany','stations','all','1,034'),('Sweden','stations','high-power','228'),('Europe','stations','mixed-use','2,516'),('Europe','stations','exclusive','472'),('Europe','stations','Fastned','423')];require('as of November 2025' in text and 313+624==937 and 2516+472==2988,'HDV Nov scope')
    for i,(g,u,s,t) in enumerate(data,1):require(t in text,'HDV token');emit(d,i,1,g,'2025-11','month','hdv_recharging_'+u,u,'Europe all HDV and high power subsets','published article',s,t,'not_equivalent_to_April_compliant_subset')
    status='selected_article_counts_operator_share_context_only'
   elif key=='hdv_apr2026':status='headline_duplicates_certified_workbook'
   elif key=='power_2024':status='already_certified_R3_table'
   elif key=='target_eu':status='already_certified_R3_inline_chart'
   elif key.startswith('news_'):status='reference_period_schedule_no_summary_table'
   audit.append(dict(page=key,sha256=r['sha256'],tables=len(parser.tables),configs=len(entries),disposition=status,numeric_paragraphs=[{'index':i,'text':t} for i,t in enumerate(htmlparser.paragraphs,1) if re.search(r'\d',t)],download_links=sorted({urljoin(r['url'],u) for u in htmlparser.links if urlsplit(urljoin(r['url'],u)).path.lower().endswith(('.pdf','.xlsx','.csv','.xls'))})))
  r=next(r for r in refs if r['kind']=='pdf');pdf=fitz.open(stream=z.read(r['path']),filetype='pdf');require(len(pdf)==44,'PDF page census');d=doc(r,'r3_webinar_printed_labels')
  def pdf_emit(n,j,g,period,freq,metric,unit,label,series,token,value,flag):
   require(token in pdf[n-1].get_text(),'PDF printed token '+str(n)+' '+token);emit(d,n,j,g,period,freq,metric,unit,'EAFO webinar / Eco-Movement',label,series,token,flag,value)
  # Reviewed visual label order, not PDF text reading order. No values estimated from geometry.
  countries=['Malta','Cyprus','Estonia','Latvia','Croatia','Slovenia','Luxembourg','Bulgaria','Slovakia','Ireland','Lithuania','Hungary','Romania','Czech Republic','Greece','Poland','Portugal','Finland','Austria','Denmark','Spain','Sweden','Italy','Belgium','France','Germany','Netherlands']
  values='113 761 1.976 2.051 2.305 2.545 3.238 4.030 4.179 3.890 4.713 5.083 7.112 7.574 8.757 14.521 15.647 19.806 34.706 50.338 46.902 62.517 70.039 98.707 186.717 200.830 202.833'.split();require(len(countries)==len(values)==27,'p30 census')
  for j,(g,t) in enumerate(zip(countries,values),1):require(g in pdf[29].get_text(),'PDF country');pdf_emit(30,j,g,'2025','year','recharging_points','points','2025 printed bar label','public points',t,t.replace('.',''),'2024_bars_unlabelled')
  countries=['Austria','Belgium','Bulgaria','Croatia','Cyprus','Czech Republic','Denmark','Estonia','Finland','France','Germany','Greece','Hungary','Ireland','Italy','Latvia','Lithuania','Luxembourg','Malta','Netherlands','Poland','Portugal','Romania','Slovakia','Slovenia','Spain','Sweden'];values='5,4 6,2 8,0 10,2 4,7 6,5 4,1 10,2 6,2 4,4 4,4 9,2 2,6 1,8 6,7 12,9 9,9 3,6 0,2 5,4 5,6 2,8 6,2 10,0 5,1 5,8 5,4'.split()
  for j,(g,t) in enumerate(zip(countries,values),1):pdf_emit(31,j,g,'undated','unknown','power_per_ev_as_reported','kW/EV as labelled','title per BEV; legend per EV','country bar',t,t.replace(',','.'),'denominator_and_reference_date_unresolved')
  for j,s,t in [(28,'EU average','6,1'),(29,'AFIR target','1,3')]:pdf_emit(31,j,'EU27','undated','unknown','power_per_ev_as_reported','kW/EV as labelled','title per BEV; legend per EV',s,t,t.replace(',','.'),'denominator_and_reference_date_unresolved')
  groups=[('AC share',['Netherlands','Malta','Cyprus','Belgium','Luxembourg'],[97,96,94,93,84]),('DC share',['Latvia','Estonia','Romania','Bulgaria','Turkey'],[57,54,50,43,43]),('L1/L2 share',['Latvia','Norway','Estonia','Finland','Lithuania'],[36,35,24,21,21])];j=0
  for s,gs,vs in groups:
   for g,v in zip(gs,vs):j+=1;pdf_emit(32,j,g,'undated','unknown','recharging_power_class_share_percent','percent','top five printed labels',s,str(v)+'%',str(v),'reference_date_unresolved')
  # 3% Netherlands DC appears explicitly in heading, not inferred complement.
  pdf_emit(32,16,'Netherlands','undated','unknown','recharging_power_class_share_percent','percent','heading','DC share','3%','3','reference_date_unresolved')
  for j,(period,t) in enumerate([('2025-12','1634'),('2026-01','2063'),('2026-02','2166')],1):pdf_emit(37,j,'EU27',period,'month','hdv_recharging_points','points','compliant HDV points 12/2025–02/2026','>=350kW locations',t,t,'slide_subtitle_January_conflicts_with_chart_February')
  for j,(s,t) in enumerate(zip(['Fastned','Milence','IONITY','Circle K','Zunder','E.ON Drive','OMV eMotion','Nima Energy','Oreve','OKQ8'],'23,82% 11,54% 8,96% 7,29% 5,12% 4,43% 3,88% 2,22% 2,12% 1,85%'.split()),4):pdf_emit(37,j,'EU27','undated','unknown','hdv_operator_share_percent','percent','CPO market share per points',s,t,t[:-1].replace(',','.'),'reference_date_conflict_January_February')
  for i,p in enumerate(pdf,1):
   t=p.get_text();state='selected_printed_labels' if i in (30,31,32,37) else 'vehicle_market_context_route_to_registration_or_fleet_review' if 6<=i<=24 else 'price_context_unit_ambiguity_route_to_cost_review' if i in (33,34) else 'unlabelled_or_context_infrastructure_no_exact_extraction' if 28<=i<=36 else 'outside_road_quantitative_scope'
   pages.append(dict(page=i,text_sha256=sha(t.encode()),characters=len(t),first_text=' '.join(t.split())[:160],disposition=state))
 require(len(configs)==266 and len(audit)==28,'HTML census');require(len({(r['document_id'],r['row_no'],r['column_no']) for r in facts})==len(facts),'duplicate native locator');require(len(docs)==8,'document census')
 write(out/'eafo_residual_documents.csv',docs);write(out/'eafo_residual_observations.csv',facts)
 result=dict(scope='selected literal news and webinar labels; no exhaustive numerical extraction claim',archive_sha256=PIN,documents=len(docs),positions=len(facts),metrics=dict(collections.Counter(r['metric'] for r in facts)),html=audit,configurations=configs,pdf_pages=pages,notes=['All PDF pages screened by native text; selected pages visually reviewed. PDF row_no = 1-based page, column_no = reviewed ordinal, not native table coordinate.','87 map CSV paths not included in prior chart-only resume; compare against frozen manifests before any acquisition.','Other relevant values not mapped: country-specific news prose, PDF vehicle charts, unlabeled bars, price chart denominator ambiguity.','No new HTTP requests.'])
 (out/'eafo_residual_audit.json').write_bytes((json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
 print('EAFO_RESIDUAL_PASS',json.dumps({'documents':len(docs),'positions':len(facts),'configurations':dict(collections.Counter(x['service'] for x in configs)),'pdf_pages':len(pages),'metrics':result['metrics']}),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--r3',type=Path,required=True);a.add_argument('--out',type=Path,required=True);q=a.parse_args();run(q.r3,q.out)
