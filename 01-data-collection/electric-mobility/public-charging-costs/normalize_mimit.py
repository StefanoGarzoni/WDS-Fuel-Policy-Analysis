#!/usr/bin/env python3
"""Frozen MIMIT reports: printed values, manually transcribed labels, calibrated PDF vectors."""
import argparse,collections,csv,datetime as dt,hashlib,json,re,statistics,zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
SID='ELECTRIC_MOBILITY__PUBLIC_CHARGING_COSTS'
ARCHIVES={'WDS_MIMIT_CHARGING_20261129_193707_038402.zip':'b5bb98d073236f738c098f8e527aae6a146f5f6df7f6a67e1866f7f2792e2004','WDS_MIMIT_CHARGING_RECOVERY_20261129_194246_246875.zip':'e7de6175eb65ecb2354f5f3ea257631bd742d34eaa5ce0e9ed492030a92d51a5'}
REPORT=['source_id','source_snapshot_sha256','report_month','acquisition_kind','archive_sha256','original_url','retrieval_url','capture_timestamp','pdf_creation_date','pages']
PROV=['source_id','snapshot_sha256','raw_file_path','retrieved_at','published_at']
FIELDS=['source_id','source_snapshot_sha256','locator','report_month','observation_month','page_no','metric','charging_class','operator_group','tariff_basis','unit','method','original_token','value','uncertainty','quality_flag','source_coordinates']
MONTHS='gen feb mar apr mag giu lug ago set ott nov dic'.split()
FULLMONTHS='gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split()
def req(ok,msg):
 if not ok:raise ValueError(msg)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def js(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8',newline='\n')
def export(p,fields,rows):
 with p.open('w',encoding='utf8',newline='') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def ym(k):return f'{k//12:04d}{k%12+1:02d}'
def idx(m):return int(m[:4])*12+int(m[4:])-1
def months(a,b):return [ym(k) for k in range(idx(a),idx(b)+1)]
def rgb(d):return tuple(round(c,2) for c in (d['color'] or d['fill'] or ()))
def pos(x):return [round(float(v),3) for v in x]
def decode_month_labels(text):return [f'20{y}{MONTHS.index(m)+1:02d}' for m,y in re.findall(r'\b(gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)-(\d\d)\b',text.lower())]
# Manual, image-based transcription: printed labels, not pixel-derived values.
# Source snapshots and exact image/ordinal locators pinned below. Retain original comma-decimal token.
LABELS={
 '202508':{
 'AC':['67 67 67 67 67 66 66 65 65 63','66 66 66 66 66 65 65 64 64 62'],
 'DC':['81 81 81 81 81 80 80 79 79 78','81 81 81 81 82 80 79 78 79 77'],
 'HPC':['88 88 87 88 88 86 86 85 87 87','89 89 88 88 89 87 86 86 89 89']},
 '202609':{
 'AC':['67 67 67 66 66 65 65 63 64 64 65 64 65 64 64 65 65 64 64 64 64','66 66 66 65 65 64 64 62 63 63 64 63 65 65 63 64 64 62 62 62 63'],
 'DC':['81 81 81 80 80 79 79 78 78 78 77 77 76 76 75 75 75 74 74 74 74','81 81 82 80 79 78 79 77 78 78 79 78 78 79 75 75 75 72 72 72 73'],
 'HPC':['87 88 88 86 86 85 87 87 87 86 85 85 84 83 83 83 83 83 82 82 81','88 88 89 87 86 86 89 89 89 90 89 89 87 88 86 86 86 81 81 82 80']}}


# Approximate visual readings of the dashed extrema against the printed raster grid.
# Each tuple: all min, all max, major min, major max; integer cents; not original labels.
# Only the two endpoint editions; preserve separate method and allowance.
EXTREMA={
 '202508':{
 'AC':['50 50 50 50 50 50 45 40 40 40','89 89 89 89 89 81 81 81 81 81','60 60 60 60 60 60 60 49 49 49','72 72 72 72 72 72 72 72 72 72'],
 'DC':['50 50 50 50 50 50 45 40 40 40','99 99 99 99 99 99 99 90 90 90','65 65 65 65 65 65 65 55 55 55','89 89 89 89 89 89 89 89 89 89'],
 'HPC':['50 50 50 50 50 50 45 40 40 40','109 109 109 109 109 109 109 99 99 99','70 70 70 70 80 65 65 65 80 80','99 99 99 99 99 99 99 99 99 99']},
 '202609':{
 'AC':['50 50 50 50 45 40 40 40 50 50 50 49 50 50 56 56 56 53 53 53 53','89 89 89 81 81 81 81 81 81 81 81 81 81 81 81 81 81 81 81 81 81','60 60 60 60 60 49 49 49 49 49 49 49 59 59 56 56 56 53 53 53 53','72 72 72 72 72 72 72 72 72 72 72 72 72 72 72 72 72 72 72 72 72'],
 'DC':['50 50 50 50 45 40 40 40 50 50 50 50 50 50 59 59 59 59 59 59 60','99 99 99 99 99 90 90 90 90 90 89 89 89 88 88 90 90 90 90 90 90','65 65 65 65 65 55 55 55 55 55 55 55 68 68 59 59 59 59 59 59 60','89 89 89 89 89 89 89 89 89 89 89 89 89 88 87 90 90 90 90 90 90'],
 'HPC':['50 50 50 50 45 40 40 40 50 50 50 50 50 50 64 64 65 65 65 65 65','109 109 109 109 109 99 99 99 99 99 99 99 98 98 95 97 97 97 97 97 97','70 70 80 65 65 65 80 80 80 84 80 80 79 79 79 79 79 65 65 65 65','99 99 99 99 99 99 99 99 99 99 99 99 98 98 95 97 97 97 97 97 97']}}

def get_archives(inputs):
 out=[];meta=[];verified=0
 for i,(filename,h) in enumerate(ARCHIVES.items()):
  p=inputs/filename;req(digest(p)==h,'archive hash '+filename)
  with zipfile.ZipFile(p) as z:
   req(z.testzip() is None,'ZIP CRC');m=json.loads(z.read('manifest.json'));req(m['source_id']==SID,'source ID')
   if i:req(m['input_zip_sha256']==list(ARCHIVES.values())[0],'recovery input')
   got={}
   for r in m['requests']:
    if r.get('status')=='OK' and r.get('path'):
     b=z.read(r['path']);req(sha(b)==r['sha256'] and len(b)==r['bytes'],'manifest '+r['path']);got[r['path']]=r;verified+=1
   req(set(got)==set(z.namelist())-{'manifest.json'},'archive member set')
   for name,r in got.items():
    if not name.endswith('.pdf'):continue
    month=name.split('/')[1];archived=bool(i);source=r.get('indexed_url',r['url']);capture=m['results'][month]['capture_timestamp'] if archived else ''
    if archived:req(m['results'][month]['sha256']==r['sha256'] and m['results'][month]['captured_url']==source and capture in r['url'],'archive provenance')
    out.append((month,z.read(name),r,{'archive':filename,'archive_sha256':h,'path':name,'source_url':source,'retrieval_url':r['final_url'],'capture_timestamp':capture,'acquisition_kind':'archived_capture_identity_unverified' if archived else 'official_live'}))
   meta.append({'archive':filename,'sha256':h,'manifest_sha256':sha(z.read('manifest.json')),'verified_members':len(got)})
 req(sorted(x[0] for x in out)==months('202508','202609'),'14 contiguous reports')
 return sorted(out),meta,verified

def grids(page):
 gg=[d for d in page.get_drawings() if d['type']=='s' and d['color'] and max(d['color'])-min(d['color'])<.01 and len(d['items'])>=4 and all(a[0]=='l' and abs(a[1].y-a[2].y)<.01 for a in d['items']) and d['rect'].width>100]
 return sorted(gg,key=lambda d:d['seqno'])
def calibrate(grid,step,base):
 ys=sorted([a[1].y for a in grid['items']]);delta=statistics.median(b-a for a,b in zip(ys,ys[1:]));req(delta>3 and max(abs((b-a)-delta) for a,b in zip(ys,ys[1:]))<.2,'nonuniform grid')
 return ys[-1]+delta,delta,step,base

def main():
 p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 req(fitz.VersionBind=='1.26.7','pin PyMuPDF 1.26.7')
 originals,meta,verified=get_archives(a.inputs);facts=[];snap=[];inventory=[];flags=[];current={};approx=[]
 for month,b,r,docmeta in originals:
  h=sha(b);d=fitz.open(stream=b,filetype='pdf');req(len(d)==9,'page census '+month);t=d[1].get_text();req(FULLMONTHS[int(month[4:])-1]+' '+month[:4] in t.lower(),'month mismatch '+month)
  retr=dt.datetime.fromisoformat(r['retrieved_utc']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat();snap.append(dict(zip(PROV,[SID,h,docmeta['archive']+'!'+docmeta['path'],retr,''])))
  def add(pg,obs,metric,cl,group,basis,unit,method,token,value,coord,unc='0',flag=''):
   loc=f'p{pg}:{metric}:{cl}:{group}:{basis}:{obs}'
   facts.append(dict(zip(FIELDS,[SID,h,loc,month,obs,str(pg),metric,cl,group,basis,unit,method,token,str(value),str(unc),flag,json.dumps(coord,ensure_ascii=True,sort_keys=True,separators=(',',':'))])))
  # Page 2 survey counts: ordered printed table cells and explicit sample prose.
  pat=r'Tariffe pay x use\s+(\d+)\s+(\d+)\s+Tariffe in abbonamento\s+(\d+)\s+(\d+)'
  mm=re.search(pat,t);req(mm,'survey table '+month);invited=re.search(r'stato richiesto a (\d+) operatori',t);req(invited,'survey denominator')
  for j,(v,g,basis) in enumerate(zip(mm.groups(),['all','major','all','major'],['pay_per_use','pay_per_use','subscription','subscription'])):
   add(2,month,'respondents','NA',g,basis,'operators','printed_text',v,v,{'table_cell':j+1})
  add(2,month,'invited','NA','all','survey','operators','printed_text',invited[1],invited[1],{'phrase':'stato richiesto a N operatori'})
  cov=re.search(r'circa l[’\'](\d+)%',t)
  if cov:add(2,month,'coverage_approx','NA','all','survey','percent','printed_text',cov[1]+'%',cov[1],{'phrase':'circa l’N%'},flag='source_approximate')
  req(int(mm[1])<=int(invited[1]) and int(mm[2])<=int(mm[1]) and int(mm[3])<=int(invited[1]) and int(mm[4])<=int(mm[3]),'survey bounds')
  # Page 8 five labelled bar values. Reading order + x ordering, labels must precede axis.
  words=d[7].get_text('words'); ww=[w for w in words if re.fullmatch(r'\d+,\d\d',w[4])][:5];req(len(ww)==5 and all(x[0]<y[0] for x,y in zip(ww,ww[1:])),'page8 label order '+month)
  for w,cl in zip(ww,['PUN','HOME','AC','DC','HPC']):
   v=D(w[4].replace(',','.'));add(8,month,'mean_price',cl,'all' if cl in ('AC','DC','HPC') else 'NA','pay_per_use' if cl in ('AC','DC','HPC') else ('domestic_variable' if cl=='HOME' else 'wholesale'),'EUR/kWh','printed_text',w[4],v,{'bbox':pos(w[:4])});current[(month,cl)]=v
  # Native raster labels: two frozen representative vintages, not all 42 raster graphs.
  if month in LABELS:
   start='202411' if month=='202508' else '202501';ms=months(start,month)
   for pg,cl in enumerate(['AC','DC','HPC'],3):
    for group,seq in zip(['all','major'],LABELS[month][cl]):
     vals=seq.split();req(len(vals)==len(ms),'transcription count')
     for j,(obs,v) in enumerate(zip(ms,vals)):
      add(pg,obs,'mean_price',cl,group,'pay_per_use','EUR/kWh','printed_image_label','0,'+v,D(v)/100,{'chart_month_ordinal':j+1,'label_color':'blue' if group=='all' else 'yellow'},flag='manual_transcription')
   for pg,cl in enumerate(['AC','DC','HPC'],3):
    for (group,metric),seq in zip([('all','min_price'),('all','max_price'),('major','min_price'),('major','max_price')],EXTREMA[month][cl]):
     vals=seq.split();req(len(vals)==len(ms),'extrema count')
     for j,(obs,v) in enumerate(zip(ms,vals)):
      add(pg,obs,metric,cl,group,'pay_per_use','EUR/kWh','raster_estimate','',D(v)/100,{'chart_month_ordinal':j+1,'line_color':'blue' if group=='all' else 'orange','line_style':'dashed','reading':'manual grid estimate'},'0.02','geometry_approximate')
  # Page 6 line vectors: grid is .1... .9, baseline 0; separate PUN replicas by chart.
  for pg in (6,7,9):
   page=d[pg-1];draws=page.get_drawings();gg=grids(page)
   if pg==9 and not gg:
    flags.append({'report_month':month,'page':pg,'status':'raster_not_digitized','reason':'cost series present in image; other vintages cover same calendar months'});continue
   req(len(gg)==(1 if pg==9 else 3),'grid count '+month+str(pg))
   for k,g in enumerate(gg):
    end=gg[k+1]['seqno'] if k+1<len(gg) else 999999
    candidates=[x for x in draws if g['seqno']<x['seqno']<end and x['rect'].width>100 and len(x['items'])>=5 and len(rgb(x))==3 and max(rgb(x))-min(rgb(x))>.05]
    if pg==7:
     ss=[x for x in candidates if x['type']=='f' and all(a[0]=='re' for a in x['items'])];req(len(ss)==2 and [rgb(x) for x in ss]==[(0.0,.12,.38),(.77,.35,.07)],'bar colors')
     step=.01 if k==0 and month>='202604' else .02;base=0
    else:
     ss=[x for x in candidates if x['type']=='s' and all(a[0]=='l' for a in x['items'])];req(len(ss)==(5 if pg==9 else 2),'line series count '+month+str(pg));step=1 if pg==9 else .1;base=8 if pg==9 else 0
     expected=[(.93,.49,.19),(.27,.45,.77),(.33,.51,.21),(.44,.68,.28),(.66,.82,.56)] if pg==9 else [(.77,.35,.07),[(.22,.34,.14),(0.,.69,.31),(.66,.82,.56)][k]]
     req([rgb(x) for x in ss]==expected,'line color mapping')
    y0,dy,st,bs=calibrate(g,step,base);cl=['AC','DC','HPC'][k] if pg!=9 else None
    start='202501' if month>='202608' else '202411';last='202505' if pg==7 and month=='202508' else month;ms=months(start,last)
    # Independently validate printed axis labels when text available; other axes were outlined glyphs.
    labels=decode_month_labels(page.get_text());req(not labels or len(labels)%len(ms)==0 and labels==ms*(len(labels)//len(ms)) and len(labels)//len(ms)<=(1 if pg==9 else 3),'axis month labels '+month+str(pg)+str(labels[:30]))
    for j,s in enumerate(ss):
     if pg==7:
      pp=[((a[1].x0+a[1].x1)/2,a[1].y0) for a in s['items']];req(all(abs(a[1].y1-y0)<.25 for a in s['items']),'bar baseline')
      metric='stddev_price';group=['all','major'][j];cc=cl;basis='pay_per_use'
     else:
      it=s['items'];req(all(abs(x[2].x-y[1].x)<.02 and abs(x[2].y-y[1].y)<.02 for x,y in zip(it,it[1:])),'line continuity');pp=[tuple(it[0][1])]+[tuple(x[2]) for x in it]
      metric='cost_per_100km' if pg==9 else ('pun_chart' if j==0 else 'mean_price');group='all' if pg==9 or j==1 else 'NA';cc=['DIESEL','GASOLINE','AC','DC','HPC'][j] if pg==9 else cl;basis=('self_service' if j<2 else 'pay_per_use') if pg==9 else ('wholesale' if j==0 else 'pay_per_use')
     req(len(pp)==len(ms),'point count '+month+str(pg));xx=[p[0] for p in pp];dx=statistics.median(b-a for a,b in zip(xx,xx[1:]));req(dx>3 and max(abs(b-a-dx) for a,b in zip(xx,xx[1:]))<.3,'uniform monthly grid')
     for obs,(x,y) in zip(ms,pp):
      val=bs+(y0-y)*st/dy;req(0<=val<30,'vector range');prec=2 if pg==9 else (4 if pg==7 else 3);v=f'{val:.{prec}f}';unc='0.05' if pg==9 else ('0.001' if pg==7 else '0.003')
      add(pg,obs,metric,cc,group,basis,'EUR/100km' if pg==9 else 'EUR/kWh','vector_estimate','',v,{'drawing_seqno':s['seqno'],'point':pos((x,y)),'grid_seqno':g['seqno'],'baseline_y':round(y0,3),'grid_step_pt':round(dy,3),'grid_step_value':st,'baseline_value':bs},unc,'geometry_approximate')
  # Page inventory retains source hashes and image occurrences; no loss of original bytes.
  for pg,p in enumerate(d,1):
   ims=p.get_image_info(hashes=True);inventory.append({'report_month':month,'snapshot_sha256':h,'page':pg,'text_sha256':sha(p.get_text().encode('utf8')),'drawings':len(p.get_drawings()),'images':[{'bbox':pos(im['bbox']),'width':im['width'],'height':im['height'],'pixel_md5':im['digest'].hex()} for im in ims]})
  docmeta.update({'report_month':month,'sha256':h,'pages':len(d),'pdf_creation_date_unverified_publication':d.metadata.get('creationDate','')});meta.append(docmeta);d.close()
 # Quality checks: same-report page 8 against vectors and printed chart labels.
 req(len({(r['source_snapshot_sha256'],r['locator']) for r in facts})==len(facts),'unique locators')
 dif=[];vint=collections.defaultdict(list)
 for r in facts:
  v=D(r['value']);req(v>=0 and r['observation_month']<=r['report_month'],'valid value/month');key=(r['metric'],r['charging_class'],r['operator_group'],r['tariff_basis'],r['observation_month'],r['unit']);vint[key].append(r)
  if r['page_no']=='6' and r['observation_month']==r['report_month']:
   cl='PUN' if r['metric']=='pun_chart' else r['charging_class'];res=abs(v-current[(r['report_month'],cl)]);dif.append({'month':r['report_month'],'chart':r['charging_class'],'metric':r['metric'],'difference':str(res),'within_0_008':res<=D('.008')})
  if r['method']=='printed_image_label' and r['operator_group']=='all' and (r['observation_month'],r['charging_class']) in current and r['report_month']==r['observation_month']:
   req(v==current[(r['observation_month'],r['charging_class'])],'printed same-edition mismatch')
 # PUN chart replicas comparison and overlapping exact label vintages.
 pun=collections.defaultdict(list)
 for r in facts:
  if r['metric']=='pun_chart':pun[(r['report_month'],r['observation_month'])].append(D(r['value']))
 req(all(len(v)==3 for v in pun.values()),'PUN replica count');pun_bad=[{'report':k[0],'month':k[1],'spread':str(max(v)-min(v))} for k,v in pun.items() if max(v)-min(v)>D('.006')]
 exact=collections.defaultdict(list)
 for r in facts:
  if r['method'] in ('printed_text','printed_image_label') and r['metric']=='mean_price':exact[(r['observation_month'],r['charging_class'],r['operator_group'],r['tariff_basis'])].append(r)
 exact_diff=[{'key':list(k),'values':sorted({r['value'] for r in v}), 'editions':sorted({r['report_month'] for r in v})} for k,v in exact.items() if len({D(r['value']) for r in v})>1]
 extremes=collections.defaultdict(dict)
 for r in facts:
  if r['method'] in ('printed_image_label','raster_estimate'):
   extremes[(r['report_month'],r['observation_month'],r['charging_class'],r['operator_group'])][r['metric']]=D(r['value'])
 req(all(set(x)=={'mean_price','min_price','max_price'} for x in extremes.values()),'extrema coverage')
 ext_bad=[{'key':list(k),'values':{m:str(v) for m,v in x.items()}} for k,x in extremes.items() if x['min_price']>x['mean_price']+D('.02') or x['max_price']<x['mean_price']-D('.02')]
 # Explicit canonical exact preference: most recent report, then page 8 text over manual.
 latest=[]
 for k,v in exact.items():latest.append(max(v,key=lambda r:(r['report_month'],r['method']=='printed_text',r['locator'])))
 q={'archive_members_verified':verified,'reports':len(snap),'pages':len(inventory),'facts':len(facts),'by_method':dict(collections.Counter(r['method'] for r in facts)),'by_page':dict(collections.Counter(r['page_no'] for r in facts)),'exact_latest_keys':len(latest),'raster_extrema_checks':len(extremes),'raster_extrema_outside_allowance':ext_bad,'page8_vector_checks':dif,'page8_vector_over_tolerance':sum(not r['within_0_008'] for r in dif),'pun_replica_pairs':len(pun),'pun_replica_over_tolerance':pun_bad,'exact_cross_edition_differences':exact_diff,'excluded_raster_pages':flags,'limitations':['Pages 3–5 all 14 reports are raster. Printed mean labels transcribed for August 2025 and September 2026 only; Min/max curves visually estimated for those same two editions; remaining 12 editions pending.','Four page 9 raster vintages not digitized; calendar coverage retained by vector vintages.','Uncertainty values are working digitization allowances, not statistical confidence intervals.','No release date inferred from PDF creation or archive capture.','No interpolation or source corrections.']}
 reports=[dict(zip(REPORT,[SID,r['sha256'],r['report_month'],r['acquisition_kind'],r['archive_sha256'],r['source_url'],r['retrieval_url'],r['capture_timestamp'],r['pdf_creation_date_unverified_publication'],r['pages']])) for r in meta if 'report_month' in r]
 export(a.output/'mimit_report_metadata.csv',REPORT,reports)
 export(a.output/'mimit_snapshots.csv',PROV,snap);export(a.output/'mimit_observations.csv',FIELDS,facts);js(a.output/'source_inventory.json',{'archives_and_reports':meta,'pages':inventory});js(a.output/'qa_summary.json',q)
 print('MIMIT_NORMALIZE_PASS',len(snap),len(facts),q['by_method'],q['by_page'],len(latest));print('MIMIT_QA',len(dif),q['page8_vector_over_tolerance'],len(pun),len(pun_bad),len(exact_diff))
if __name__=='__main__':main()
