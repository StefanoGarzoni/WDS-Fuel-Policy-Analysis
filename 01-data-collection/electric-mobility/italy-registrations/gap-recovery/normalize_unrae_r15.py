#!/usr/bin/env python3
"""R15: residual February charts and native regional labels in two older vintages.
No bar/line-height estimates. Frozen printed-label and visual geographic/series mapping.
"""
import argparse,calendar,collections,datetime as dt,json,re,zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
from normalize_unrae_r9 import SID,FIELDS,META,req,sha,digest,save,jwrite
from normalize_unrae_r14 import ARCHIVES,DOCS,FEB,REG,RAW,REGIONAL,R13_PAGES,build as build14,val

# X-axis regional order was visually checked on each source page. Older charts
# use title-year-only periods except the two explicit 2024 legends.
ORDER23REG='TRENTINO ALTO ADIGE|LOMBARDIA|EMILIA ROMAGNA|TOSCANA|PIEMONTE|LAZIO|VENETO|VALLE D\'AOSTA|CAMPANIA|PUGLIA|SICILIA|LIGURIA|FRIULI VENEZIA GIULIA|MARCHE|ABRUZZO|SARDEGNA|UMBRIA|CALABRIA|BASILICATA|MOLISE'.split('|')
ORDER23USED='LOMBARDIA|VENETO|PIEMONTE|EMILIA ROMAGNA|LAZIO|SICILIA|CAMPANIA|TOSCANA|PUGLIA|TRENTINO ALTO ADIGE|SARDEGNA|CALABRIA|MARCHE|LIGURIA|ABRUZZO|FRIULI VENEZIA GIULIA|UMBRIA|BASILICATA|MOLISE|VALLE D\'AOSTA'.split('|')
ORDER24REG='TRENTINO ALTO ADIGE|PIEMONTE|LOMBARDIA|EMILIA ROMAGNA|TOSCANA|LAZIO|VENETO|CAMPANIA|SICILIA|PUGLIA|ABRUZZO|SARDEGNA|LIGURIA|FRIULI VENEZIA GIULIA|MARCHE|UMBRIA|CALABRIA|VALLE D\'AOSTA|BASILICATA|MOLISE'.split('|')
ORDER24USED='LOMBARDIA|VENETO|EMILIA ROMAGNA|PIEMONTE|LAZIO|CAMPANIA|TOSCANA|SICILIA|PUGLIA|SARDEGNA|TRENTINO ALTO ADIGE|MARCHE|CALABRIA|ABRUZZO|LIGURIA|FRIULI VENEZIA GIULIA|UMBRIA|BASILICATA|MOLISE|VALLE D\'AOSTA'.split('|')
REQREG=[x.replace('FRIULI VENEZIA GIULIA','FRIULI').replace('TRENTINO ALTO ADIGE','TRENTINO').title() for x in REG]
NATIVE={
'ad5e47f8':[(13,'new_regional_growth',REG,'registration_regional_reported_change_pct requests_regional_reported_change_pct','VAR. % REGIONALE 2023 VS PY',12,'year_label_only'),(24,'used_regional_growth',REG,'transfer_regional_reported_change_pct requests_regional_reported_change_pct','VAR. % REGIONALE 2023 VS PY',12,'year_label_only'),(29,'commercial_registration_region',ORDER23REG,'registration_regional_share_pct registration_regional_reported_change_pct','ANDAMENTO 2023 E VARIAZIONE VS PY NUOVE IMMATRICOLAZIONI',12,'year_label_only'),(30,'commercial_transfer_region',ORDER23USED,'transfer_regional_share_pct transfer_regional_reported_change_pct','ANDAMENTO 2023 E VARIAZIONE VS PY TRASFERIMENTI PROPRIETÀ',12,'year_label_only'),(31,'commercial_request_region',REQREG,'requests_regional_share_pct requests_regional_reported_change_pct','ANDAMENTO 2023 E VARIAZIONE VS PY RICHIESTE FINANZIAMENTO',12,'year_label_only')],
'fc3b0fe1':[(16,'new_regional_growth',REG,'registration_regional_reported_change_pct requests_regional_reported_change_pct','VAR. % Regionale 2024 vs PY',12,'year_label_only'),(28,'used_regional_growth',REG,'transfer_regional_reported_change_pct requests_regional_reported_change_pct','var. % Regionale 2024 vs PY',12,'year_label_only'),(34,'commercial_registration_region',ORDER24REG,'registration_regional_share_pct registration_regional_reported_change_pct','Andamento e variazione vs PY nuove immatricolazioni',4,'jan_to_month;provisional'),(35,'commercial_transfer_region',ORDER24USED,'transfer_regional_share_pct transfer_regional_reported_change_pct','Andamento e variazione vs PY trasferimenti proprietà',3,'jan_to_month'),(36,'commercial_request_region',REQREG,'requests_regional_share_pct requests_regional_reported_change_pct','Andamento e variazione vs PY Richieste finanziamento',12,'year_label_only')]}
AGE=['18-29','30-45','46-60','61-75','oltre 75']
PRICE=['fino a 15.000','15.001 - 25.000','25.001 - 35.000','35.001 - 50.000','> 50.000']
SEG=['A-BERLINE','A-SUV','B-BERLINE','B-SUV','C-BERLINE','C-SUV','D-BERLINE','D-SUV','E/F-BERLINE','E/F-SUV','S.Wagon','MPV','Sportive']
SEGUSED=SEG[:10]+['MPV','S.Wagon','Sportive']
# Each column follows verified PDF text order, with actual series and year explicitly specified.
# mode: x (vertical chart), y (horizontal), ring (native ring labels).
# column: metric, observation-year offset, flag. 'change' is printed, never derived.
EXTRA={
'ad5e47f8':[
(10,'new_age',AGE,'DISTRIBUZIONI ETÀ 2023',12,'ring','year_label_only;age_denominator_unspecified',[('registration_age_share_pct',0,''),('requests_age_share_pct',0,'')]),
(12,'new_price',PRICE,'DISTRIBUZIONE FASCE DI PREZZO',9,'y','jan_to_month',[('registration_price_share_pct',0,''),('requests_amount_share_pct',0,'')]),
(16,'new_segment',SEG,'SEGMENTO IMMATRICOLAZIONI',9,'y','jan_to_month',[('registration_segment_share_pct',-1,''),('registration_segment_share_pct',0,''),('registration_segment_reported_change_pct',0,'printed_growth_basis_uncertain')]),
(21,'used_age',AGE,'DISTRIBUZIONI ETÀ 2023',12,'ring','year_label_only;age_denominator_unspecified;used_legend_conflict',[('inner_legend_immatricolazioni_age_share_pct',0,''),('requests_age_share_pct',0,'')]),
(23,'used_price',PRICE,'DISTRIBUZIONE FASCE DI PREZZO',9,'y','jan_to_month',[('transfer_price_share_pct',0,''),('requests_amount_share_pct',0,'')]),
(26,'used_segment',SEGUSED,'SEGMENTO TRASFERIMENTI DI PROPRIETÀ',9,'x','jan_to_month',[('transfer_segment_share_pct',-1,''),('transfer_segment_share_pct',0,''),('transfer_segment_reported_change_pct',0,'printed_growth_basis_uncertain')]),
(34,'commercial_amount',PRICE,'DISTRIBUZIONE FASCE DI PREZZO RICHIESTE FINANZIAMENTO',9,'y','jan_to_month',[('requests_amount_share_pct',-1,''),('requests_amount_share_pct',0,''),('requests_amount_reported_change_pct',0,'printed_growth_basis_uncertain')])],
'fc3b0fe1':[
(15,'new_balloon',['5,000 €','10,000 €','15,000 €','20,000 €','>20,000 €'],'Distribuzione importo Maxi Rata finale contratti finanziamento auto nuova',3,'y','jan_to_month;literal_amount_bins',[('balloon_amount_share_pct',-1,''),('balloon_amount_share_pct',0,''),('balloon_amount_reported_change_pct',0,'printed_growth_basis_uncertain')]),
(20,'new_segment',SEG,'SEGMENTI IMMATRICOLAZIONI',4,'y','jan_to_month',[('registration_segment_reported_change_pct',0,'printed_growth_basis_uncertain'),('registration_segment_share_pct',0,''),('registration_segment_share_pct',-1,'')]),
(24,'used_gender',['Donne','Uomini','Società'],'Distribuzioni Genere 4 mesi 2024',4,'ring','jan_to_month;used_legend_conflict',[('inner_legend_immatricolazioni_gender_share_pct',0,''),('requests_gender_share_pct',0,'')]),
(25,'used_age',AGE,'Distribuzioni età 4 mesi 2024',4,'ring','jan_to_month;age_denominator_unspecified;used_legend_conflict',[('inner_legend_immatricolazioni_age_share_pct',0,''),('requests_age_share_pct',0,'')]),
(27,'used_price',PRICE,'Distribuzione fasce di prezzo',3,'y','jan_to_month',[('transfer_price_share_pct',0,''),('requests_amount_share_pct',0,'')]),
(32,'used_segment',SEGUSED,'SEGMENTI TRASFERIMENTI DI PROPRIETA\'',3,'x','jan_to_month',[('transfer_segment_share_pct',-1,''),('transfer_segment_share_pct',0,''),('transfer_segment_reported_change_pct',0,'printed_growth_basis_uncertain')]),
(39,'commercial_amount',PRICE,'Distribuzione fasce di prezzo richieste finanziamento',3,'y','jan_to_month',[('requests_amount_share_pct',-1,''),('requests_amount_share_pct',0,''),('requests_amount_reported_change_pct',0,'printed_growth_basis_uncertain')])]}

# February monthly charts: tokens only where printed and unambiguously linked.
# ? = no printed/unambiguous token selected. Never fill from a repeated chart.
MONTHS={
6:('new_monthly_growth','Andamento variazione vs PY - 2024/2025',[
('requests_monthly_reported_change_pct','-10.0 -0.7 4.9 ? ? ? ? -12.1 ? 3.9 ? -1.8 ? -14.2 -9.3 -12.8 -16.3 -24.0 -11.1 -13.2 -3.8 1.0 11.2 10.1'),
('registration_monthly_reported_change_pct','? 12.6 -3.6 7.5 ? ? ? ? -11.3 ? ? -5.2 ? -6.7 5.7 2.2 -0.7 -17.5 -5.4 -2.8 4.0 -0.6 -0.2 1.9')]),
7:('new_monthly_distribution','Andamento 2024 - 2025 (Quota% su tutti i mesi)',[
('requests_monthly_chart_share_pct','4.1 5.0 5.0 4.1 4.6 4.8 4.3 2.5 4.5 5.0 ? 3.6 4.5 4.6 4.7 3.6 3.8 3.6 ? ? 4.4 5.0 4.4 4.0'),
('registration_monthly_chart_share_pct','4.6 4.8 5.3 4.4 4.5 5.2 4.1 2.2 3.9 4.1 ? 3.5 4.3 4.5 5.6 4.5 4.5 4.3 ? ? 4.1 4.1 4.0 3.5')]),
8:('new_monthly_growth_grants','Andamento variazione vs PY - 2024/2025',[
('requests_monthly_reported_change_pct','-10.0 -0.7 4.9 ? ? ? ? -12.1 ? 3.9 ? -1.8 ? ? -9.3 -12.8 -16.3 -24.0 -11.1 -13.2 -3.8 1.0 11.2 10.1'),
('registration_monthly_reported_change_pct','? 12.6 -3.6 7.5 ? ? ? ? -11.3 ? ? -5.2 ? ? 5.7 2.2 -0.7 -17.5 ? -2.8 4.0 -0.6 -0.2 1.9'),
('grants_monthly_reported_change_pct','? ? ? ? -10.7 17.0 ? ? ? ? ? ? ? ? -9.2 -8.6 -5.0 -28.4 -15.9 -14.7 -8.8 -12.1 -25.4 -23.8')]),
9:('new_monthly_distribution_grants','Andamento 2024 - 2025 (Quota% su tutti i mesi)',[
('requests_monthly_chart_share_pct','4.1 ? ? ? ? 4.8 ? 2.5 ? ? ? ? ? 4.6 4.7 3.6 3.8 3.6 ? ? 4.4 5.0 4.4 4.0'),
('registration_monthly_chart_share_pct','? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ?'),
('grants_monthly_chart_share_pct','? ? 4.9 ? ? 5.4 ? 2.7 ? ? ? 4.0 ? 4.3 4.5 3.8 4.1 3.9 4.1 2.3 ? 4.3 3.3 3.0')]),
22:('used_monthly_distribution','Andamento 2024 - 2025',[
('requests_monthly_chart_share_pct','? ? 4.2 4.2 ? ? ? ? ? 4.7 ? 3.5 ? 4.3 4.5 4.1 4.5 4.2 ? ? ? 4.8 ? 3.8'),
('transfer_monthly_chart_share_pct','? ? 4.5 4.2 ? ? ? ? ? 5.1 ? 4.2 ? 4.6 ? 4.3 4.4 4.1 ? ? 4.7 5.1 4.2 ?')]),
23:('used_monthly_growth','Andamento variazione vs PY',[
('requests_monthly_reported_change_pct','11.3 5.7 -3.7 ? ? 9.5 ? 6.6 ? 12.1 ? 12.9 12.9 7.9 8.5 -2.2 0.3 4.6 6.3 ? 7.5 0.7 -0.4 9.0'),
('transfer_monthly_reported_change_pct','16.2 15.5 -1.9 ? 5.5 ? ? -1.4 ? 11.4 ? 9.6 5.0 1.9 4.0 3.2 -3.1 1.2 4.6 ? 6.8 -0.8 -3.0 ?')])}
# Map label associations are visually derived from the region shapes, not text.
MAPS={
17:[(78,'new_requests_region_map','requests_regional_share_pct','Distribuzione richieste di finanziamento per regione - 12 mesi 2025','2.4 0.6 2.9 6.5 8.6 1.7 11.7 ? 19.9 2.3 0.3 6.0 4.6 1.7 7.0 9.6 1.8 1.6 0.2 8.0',''),(80,'new_registration_region_map','registration_regional_share_pct','Distribuzione immatricolazioni per regione - 12 mesi 2025','1.4 0.4 1.5 3.5 7.8 1.4 12.5 ? 15.6 1.8 0.2 11.8 2.6 1.3 3.8 11.2 13.3 1.1 0.3 6.7','')],
18:[(84,'new_requests_top5_map','requests_regional_share_pct','Top 5 Regioni per finanziamenti richiesti - 12 mesi 2025','? ? ? ? 8.6 ? 11.7 ? 19.9 ? ? ? ? ? ? 9.6 ? ? ? 8.0','top5'),(86,'new_registration_top5_map','registration_regional_share_pct','Top 5 Regioni per immatricolazioni - 12 mesi 2025','? ? ? ? ? ? 12.5 ? 15.6 ? ? 11.8 ? ? ? 11.2 13.3 ? ? ?','top5')],
29:[(128,'used_requests_region_map','requests_regional_share_pct','Distribuzione richieste di finanziamento per regione 2025','1.8 0.8 3.8 12.6 6.6 1.4 9.3 ? 13.3 2.1 0.6 5.6 8.7 2.7 12.8 7.0 0.8 1.4 0.2 7.0','year_label_only'),(130,'used_transfer_region_map','transfer_regional_share_pct','Distribuzione trasferimenti proprietà per regione 2025','2.3 0.9 3.3 9.0 7.4 2.1 9.9 ? 15.9 2.5 ? 7.5 7.1 3.1 8.5 5.9 2.2 1.7 ? 7.9','year_label_only')],
30:[(134,'used_requests_top5_map','requests_regional_share_pct','Top 5 Regioni per finanziamenti richiesti 2025','? ? ? 12.6 ? ? 9.3 ? 13.3 ? ? ? 8.7 ? 12.8 ? ? ? ? ?','top5;year_label_only'),(136,'used_transfer_top5_map','transfer_regional_share_pct','Top 5 Regioni per trasferimenti proprietà 2025','? ? ? 9.0 ? ? 9.9 ? 15.9 ? ? ? ? ? 8.5 ? ? ? ? 7.9','top5;year_label_only')],
37:[(162,'commercial_requests_top5_map','requests_regional_share_pct','Top 5 Regioni per finanziamenti richiesti 2025','? ? ? 10.3 ? ? 6.9 ? 14.2 ? ? ? ? ? 13.8 ? ? ? ? ?','top5;year_label_only'),(162,'commercial_registration_top5_map','registration_regional_share_pct','Top 5 Regioni per immatricolazioni 2025','? ? ? ? ? ? 13.3 ? 14.2 ? ? 20.9 ? ? ? 10.2 9.6 ? ? ?','top5;year_label_only'),(162,'commercial_transfer_top5_map','transfer_regional_share_pct','Top 5 Regioni per trasferimenti proprietà 2025','? ? ? ? 8.5 ? 8.3 ? 16.4 ? ? 8.9 ? ? ? ? ? ? ? 9.3','top5;year_label_only')]}
# Exact native summary tokens and explicit period semantics. Approximate/ambiguous
# population shares are retained in QA exclusions, not treated as exact metrics.
CLAIMS={3:[('11.2%','new','requests_monthly_reported_change_pct','Novembre 2025',11,True,True),('-5.6%','new','requests_annual_reported_change_pct','2025',12,True,False),('-2.5%','new','registration_annual_reported_change_pct','2025',12,True,False),('44.3%','new','registration_fuel_share_pct','HEV',12,False,False),('6.2%','new','registration_fuel_share_pct','BEV',12,False,False)],4:[('+1.8%,','used','transfer_annual_reported_change_pct','2025',12,True,False),('4.5%','used','requests_annual_reported_change_pct','2025',12,True,False),('10.4%','used','requests_duration_reported_change_pct','oltre 5 anni',12,True,False),('10.2%','used','transfer_fuel_share_pct','HEV',12,False,False),('+34.8%','used','transfer_fuel_reported_change_pct','HEV',12,True,False),('+43.1%','commercial','requests_duration_reported_change_pct','2-3 anni',12,True,False)]}

def row(doc,p,key,i,j,heading,scope,label,role,metric,start,end,year,comparison,token,bbox,flags,parent=None):
 cid=sha(json.dumps([doc,p,'r15_'+key,i,j],separators=(',',':')).encode());return dict(zip(FIELDS,(SID,doc,cid,'annual',p,'r15_'+key,i,j,'IT','credit_full_'+scope,heading,label,role,parent,'r15_'+metric,start,end,None,year,comparison,token,'numeric',str(val(token.rstrip(',.)'))),json.dumps(bbox,separators=(',',':')),flags)))

def box(w):return [round(float(x),3) for x in w[:4]]
def words(page):return [{'token':w[4],'bbox':box(w),'locator':list(w[5:])} for w in page.get_text('words') if re.fullmatch(r'[+-]?\d+[.,]\d+%?',w[4])]
def image_info(page,xref):
 ims=[x for x in page.get_image_info(xrefs=True) if x['xref']==xref];req(len(ims)==1,'image identity');i=ims[0];return dict(xref=xref,decoded_md5=i['digest'].hex(),width=i['width'],height=i['height'],bbox=box(i['bbox']))
def bounds(y,m,monthly=False):return (f'{y}-{m:02d}-01' if monthly else f'{y}-01-01',f'{y}-{m:02d}-{calendar.monthrange(y,m)[1]}')
def make_rows(charts):
 rows=[];om=[]
 for doc,info in sorted(charts.items()):
  pref=doc[:8]
  if doc!=FEB:
   y=DOCS[doc][4]
   for p,key,labels,metrics,heading,m,flags in NATIVE.get(pref,[]):
    ww=info[str(p)]['tokens'];req(len(ww)==40 and len(labels)==20 and len(set(labels))==20,'native chart census');metrics=metrics.split();xs=[(w['bbox'][0]+w['bbox'][2])/2 for w in ww]
    req(all(a<b for a,b in zip(xs[:19],xs[1:20])) and all(a<b for a,b in zip(xs[20:39],xs[21:40])) and all(abs(xs[i]-xs[i+20])<30 for i in range(20)),'native column/row coordinate check')
    for i,lab in enumerate(labels,1):
     for j,metric in enumerate(metrics,1):
      w=ww[(j-1)*20+i-1];t=w['token']
      if not t.endswith('%'):
       req(pref=='ad5e47f8' and p==13 and i==19 and j==1 and t=='-0,2','unexpected unitless token');om.append(dict(doc=doc,page=p,table=key,row=i,column=j,reason='unitless label inconsistent with chart visual scale; literal retained, no conversion',token=t,bbox=w['bbox']));continue
      rows.append(row(doc,p,key,i,j,heading,key.split('_')[0],lab,'category',metric,*bounds(y,m),y,y-1 if metric.endswith('change_pct') else None,t,w['bbox'],'native_printed_label;native_word_bbox;visual_region_order;'+flags))
   for p,key,labels,heading,m,axis,flags,cols in EXTRA.get(pref,[]):
    ww=info[str(p)]['tokens'];n=len(labels);req(len(ww)==n*len(cols),'extra native token census')
    if axis!='ring':
     coord=0 if axis=='x' else 1
     centers=[(w['bbox'][coord]+w['bbox'][coord+2])/2 for w in ww]
     for j in range(len(cols)):
      cc=centers[j*n:(j+1)*n];req(all(a<b for a,b in zip(cc,cc[1:])) or all(a>b for a,b in zip(cc,cc[1:])),'native series ordering')
    for j,(metric,offset,flag) in enumerate(cols,1):
     for i,lab in enumerate(labels,1):
      w=ww[(j-1)*n+i-1];t=w['token'];req(t.endswith('%'),'extra unit')
      ff='native_printed_label;native_word_bbox;visual_series_order;'+flags+(';' +flag if flag else '')
      # ring labels have visually established inner/outer series and no native axis.
      rows.append(row(doc,p,key,i,j,heading,key.split('_')[0],lab,'category',metric,*bounds(y+offset,m),y,y-1 if metric.endswith('change_pct') else None,t,w['bbox'],ff))
   continue
  for p,(key,heading,series) in MONTHS.items():
   im=info[str(p)]['images'][0];scope=key.split('_')[0]
   for j,(metric,raw) in enumerate(series,1):
    tokens=raw.split();req(len(tokens)==24,'monthly grid');change=metric.endswith('change_pct')
    for i,t in enumerate(tokens,1):
     y=2024+(i-1)//12;m=(i-1)%12+1
     if t=='?':om.append(dict(doc=doc,page=p,table=key,row=i,column=j,reason='no unambiguous printed label selected'));continue
     flag='manual_visual_printed_label;chart_region_bbox;monthly_printed_only'
     if not change:flag+=';chart_window_2024_2025' if p in (7,9) else ';denominator_unspecified'
     rows.append(row(doc,p,key,i,j,heading,scope,f'{y}-{m:02d}','category',metric,*bounds(y,m,True),2025,y-1 if change else None,t+'%',im['bbox'],flag))
  for p,series in MAPS.items():
   for j,(xref,key,metric,heading,raw,flags) in enumerate(series,1):
    im=next(x for x in info[str(p)]['images'] if x['xref']==xref);tokens=raw.split();req(len(tokens)==20,'map grid')
    for i,(lab,t) in enumerate(zip(REG,tokens),1):
     if t=='?':
      if 'top5' not in flags or (p==37 and j==1 and lab=='PUGLIA'):om.append(dict(doc=doc,page=p,table=key,row=i,column=j,reason='unprinted or obscured region label'))
      continue
     rows.append(row(doc,p,key,i,j,heading,key.split('_')[0],lab,'category',metric,*bounds(2025,12),2025,None,t+'%',im['bbox'],'manual_visual_printed_label;chart_region_bbox;visual_map_region'+(';' +flags if flags else '')))
  for p,claims in CLAIMS.items():
   for i,(token,scope,metric,label,m,change,monthly) in enumerate(claims,1):
    w=info[str(p)]['tokens'][i-1];req(w['token']==token,'summary token match')
    flags='native_printed_claim;native_word_bbox'
    if p==4 and metric.startswith('transfer_fuel'):flags+=';prose_period_unspecified'
    rows.append(row(doc,p,'summary_'+scope,i,1,'Considerazioni '+('1/2' if p==3 else '2/2'),scope,label,'category',metric,*bounds(2025,m,monthly),2025,2024 if change else None,token,w['bbox'],flags))
 # Repeated labels are separate source positions, not additional observations.
 repeated=collections.defaultdict(list)
 for r in rows:
  if r['source_snapshot_sha256']==FEB and ('monthly_printed_only' in r['quality_flag'] or 'visual_map_region' in r['quality_flag']):repeated[(r['market_scope'],r['metric'],r['label'],r['period_start'],r['period_end'])].append(r)
 for g in repeated.values():
  if len(g)>1:
   for r in g:r['quality_flag']+=';repeat_chart_label'
 return rows,om

def check_rows(rows):
 checks=[];groups=collections.defaultdict(list)
 for r in rows:
  if r['metric'].endswith('_share_pct') and 'native_printed_label' in r['quality_flag']:groups[(r['source_snapshot_sha256'],r['page'],r['metric'],r['period_start'],r['period_end'])].append(r)
 for k,g in sorted(groups.items()):
  total=sum(D(r['value']) for r in g);tol=sum(D('0.5')*D(10)**D(-len(r['original_token'].rstrip('%').replace(',','.').split('.')[-1])) for r in g)
  checks.append(dict(kind='native_share_sum',key=list(k),actual=str(total),expected='100',tolerance=str(tol),passed=abs(total-D(100))<=tol))
 # Duplicate chart values retained as separate physical evidence; compare only
 # exact metric/region or monthly period inside the same source.
 pairgroups=collections.defaultdict(list)
 for r in rows:
  if r['source_snapshot_sha256']==FEB and ('monthly_printed_only' in r['quality_flag'] or 'visual_map_region' in r['quality_flag']):pairgroups[(r['market_scope'],r['metric'],r['label'],r['period_start'],r['period_end'])].append(r)
 for k,g in sorted(pairgroups.items()):
  if len(g)>1:
   checks.append(dict(kind='same_report_repeated_label',key=list(k),values=[dict(page=r['page'],token=r['original_token'],value=r['value']) for r in g],passed=len({D(r['value']) for r in g})==1))
 return checks

def build(archives):
 # Re-run certified R14 from exact three archive identities. Validate all raw
 # members, and compare the prior selected page sets to the new extraction.
 prior,meta,qa14=build14(archives)
 req(len(prior)==668 and len(meta)==5 and not qa14['failed_checks'],'prior R14 replay')
 source={}
 for ap in archives:
  req(ARCHIVES.get(ap.name)==digest(ap),'source archive pin')
  with zipfile.ZipFile(ap) as z:
   req(z.testzip() is None,'archive CRC');a=json.loads(z.read('acquisition_manifest.json'));records=[a] if ap.name.startswith('WDS_UNRAE_CREDIT_MOBILITY_FULL') else a['records']
   for r in records:
    h=r['sha256'];b=z.read(r['member_path']);req(sha(b)==h and len(b)==r['bytes'],'PDF identity');source[h]=b
 req(set(source)==set(DOCS)|{FEB},'source census');charts={};inventory={}
 for h,b in sorted(source.items()):
  pref=h[:8];sel=set(MONTHS)|set(MAPS)|set(CLAIMS) if h==FEB else {r[0] for r in NATIVE.get(pref,[])}|{r[0] for r in EXTRA.get(pref,[])}
  prev=set(int(x) for x in qa14['charts'][h]);req(not sel&prev and (h!=FEB or not sel&set(R13_PAGES)),'prior selected page overlap')
  with fitz.open(stream=b,filetype='pdf') as d:
   charts[h]={}
   for i in sorted(sel):
    p=d[i-1]
    if h!=FEB:
     ww=words(p)
     if any(x[0]==i for x in EXTRA.get(pref,[])):ww=[x for x in ww if x['token'].endswith('%')]
     charts[h][str(i)]={'method':'native','tokens':ww}
    elif i in MONTHS:charts[h][str(i)]={'method':'visual','images':[image_info(p,x['xref']) for x in p.get_image_info(xrefs=True) if x['xref']!=17]};req(len(charts[h][str(i)]['images'])==1,'monthly chart image')
    elif i in MAPS:charts[h][str(i)]={'method':'visual','images':[image_info(p,x['xref']) for x in p.get_image_info(xrefs=True) if x['xref']!=17]}
    else:
     ww=p.get_text('words');out=[]
     for c in CLAIMS[i]:
      m=[w for w in ww if w[4]==c[0]];req(len(m)==1,'unique claim token');w=m[0];out.append(dict(token=w[4],bbox=box(w),locator=list(w[5:])))
     charts[h][str(i)]={'method':'native_claim','tokens':out}
   inventory[h]=[dict(page=i,native_text_chars=len(p.get_text()),status='selected_r15' if i in sel else 'certified_r14' if i in prev else 'certified_r13' if h==FEB and i in R13_PAGES else 'context' if i in (1,2,5,21 if len(d)==41 else 17,33 if len(d)==41 else 28,len(d)-1,len(d)) else 'pending_review') for i,p in enumerate(d,1)]
 rows,om=make_rows(charts);checks=check_rows(rows)
 qa=dict(scope='selected native labels and frozen manual printed labels only; no inferred values or independent pixel rereading',positions=len(rows),new_snapshots=0,source_pdf_sha256=sorted(source),archives=qa14['archives'],charts=charts,page_inventory=inventory,omitted_grid_positions=om,summary_exclusions=['p3 approximate 80% financing request share denominator/period unclear','p3 modal amount and duration categories, not quantitative outcomes','p4 approximate age share 34%, no exact value','p4 qualitative price ranges and commercial amounts are bin limits, not measurements'],checks=checks,failed_checks=[x for x in checks if not x['passed']],grouped_checksums=len({(r['source_snapshot_sha256'],r['table_key'],r['metric']) for r in rows}),metric_counts=dict(collections.Counter(r['metric'] for r in rows)),scope_counts=dict(collections.Counter(r['market_scope'] for r in rows)),flag_counts=dict(collections.Counter(f for r in rows for f in r['quality_flag'].split(';'))))
 return rows,[],qa

def main():
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=3,type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();rows,meta,qa=build(a.archives);a.out.mkdir(parents=True,exist_ok=False);save(a.out/'unrae_r15_cells.csv',FIELDS,rows);save(a.out/'unrae_r15_snapshots.csv',META,meta);jwrite(a.out/'unrae_r15_qa.json',qa);print('UNRAE_R15_NORMALIZATION_PASS',len(rows),len(meta),len(qa['checks']),len(qa['failed_checks']),qa['grouped_checksums']);print({f.name:digest(f) for f in sorted(a.out.iterdir())})
if __name__=='__main__':main()
