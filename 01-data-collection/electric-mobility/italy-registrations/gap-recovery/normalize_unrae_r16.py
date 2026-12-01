#!/usr/bin/env python3
"""Selected R16 Credit & Mobility printed labels; never estimate line/bar heights."""
import argparse,calendar,collections,json,re,zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
from normalize_unrae_r15 import (SID,FIELDS,META,DOCS,FEB,ARCHIVES,build as build15,req,sha,digest,save,jwrite,box,bounds,words,image_info,AGE,PRICE,SEG,SEGUSED)
GENDER=['Donne','Uomini','Società']
BALLOON=['5,000 €','10,000 €','15,000 €','20,000 €','>20,000 €']
# Printed series, each in the declared label order. '-' signs and precision retained.
# Chart page 12 contains three subpanels in one image; separate table keys.
VIS={}
def spec(pref,p,key,heading,labels,series,flag=''):
 VIS.setdefault(pref,[]).append((p,key,heading,labels,series,flag))
def pair(pref,p,key,heading,labels,m,metrics,a,b,flag='',m2=None):
 spec(pref,p,key,heading,labels,[(metrics[0],0,m,a),(metrics[1],0,m if m2 is None else m2,b)],flag)
def triple(pref,p,key,heading,labels,m,metric,a,b,c,flag=''):
 spec(pref,p,key,heading,labels,[(metric+'_share_pct',-1,m,a),(metric+'_share_pct',0,m,b),(metric+'_reported_change_pct',0,m,c)],flag)
def gender(pref,m,new,lease,reg):
 for key,heading,metric,raw in [('new_gender_new','Richieste di Finanziamento Auto Nuova','new_car_requests_gender',new),('new_gender_lease','Richieste di Finanziamento Leasing e Renting','lease_rent_requests_gender',lease),('new_gender_reg','Immatricolazioni auto nuova, leasing e renting','registration_gender',reg)]:triple(pref,12,key,heading,GENDER,m,metric,*raw)
def demographics(pref,m,ng,na,ug,ua):
 pair(pref,10,'new_gender','Distribuzioni Genere',GENDER,m,('registration_gender_share_pct','requests_gender_share_pct'),*ng)
 pair(pref,11,'new_age','Distribuzioni età',AGE,m,('registration_age_share_pct','requests_age_share_pct'),*na,'age_denominator_unspecified')
 pair(pref,24,'used_gender','Distribuzioni Genere',GENDER,m,(('inner_' if pref=='190684e2' else '')+'legend_immatricolazioni_gender_share_pct','requests_gender_share_pct'),*ug,'used_legend_conflict')
 pair(pref,25,'used_age','Distribuzioni età',AGE,m,(('inner_' if pref=='190684e2' else '')+'legend_immatricolazioni_age_share_pct','requests_age_share_pct'),*ua,'age_denominator_unspecified;used_legend_conflict')
def prices(pref,p,m,a,b,pp=None,m2=None):
 scope='new' if p==14 else 'used';mt='registration' if p==14 else 'transfer';heading='Distribuzione fasce di prezzo'
 s=[(mt+'_price_share_pct',0,m,a),('requests_amount_share_pct',0,m if m2 is None else m2,b)]
 if pp:s.extend([(mt+'_price_printed_change_pp',0,m,pp[0]),('requests_amount_printed_change_pp',0,m if m2 is None else m2,pp[1])])
 spec(pref,p,scope+'_price',heading,PRICE,s)
# November 2024 edition (nine-month main scope, eight-month balloon).
p='190684e2';demographics(p,9,('23.8 33.2 43.0','30.9 55.2 13.9'),('7.6 22.6 36.5 26.8 6.5','8.7 25.8 39.6 22.2 3.7'),('36.7 57.7 5.6','34.4 62.4 3.2'),('12.9 28.3 36.1 18.0 4.6','18.6 30.4 34.0 15.5 1.6'))
gender(p,9,('35.4 59.1 5.5','36.2 58.5 5.4','7.1 4.0 2.9'),('12.7 43.6 43.7','12.5 43.5 44.0','-1.5 -0.3 0.4'),('22.2 32.7 45.1','23.8 33.2 43.0','9.2 3.6 -2.9'))
prices(p,14,9,'8.6 41.0 27.4 14.7 5.6','23.1 38.3 21.6 11.0 5.9')
triple(p,15,'new_balloon','Distribuzione importo Maxi Rata finale contratti finanziamento auto nuova',BALLOON,8,'balloon_amount','1.6 15.5 36.8 28.3 17.8','1.6 12.9 35.1 28.4 22.0','23.9 0.0 14.0 20.3 47.9','literal_amount_bins')
triple(p,20,'new_segment','SEGMENTI IMMATRICOLAZIONI',SEG,9,'registration_segment','11.0 1.6 19.2 27.5 5.2 20.4 1.0 6.5 0.2 1.3 3.5 1.7 0.8','10.5 2.1 21.4 27.2 4.4 19.3 1.1 6.0 0.2 1.5 3.5 2.0 0.8','-3.0 35.6 13.2 0.8 -13.0 -3.5 17.4 -6.7 14.9 16.9 0.6 18.6 -6.7')
prices(p,27,9,'76.5 15.3 5.1 2.0 1.1','68.1 23.0 6.2 2.1 0.6')
triple(p,32,'used_segment',"SEGMENTI TRASFERIMENTI DI PROPRIETA'",SEGUSED,9,'transfer_segment','18.5 0.4 26.7 8.8 10.0 8.3 1.7 4.8 0.7 1.4 9.9 6.3 2.4','18.3 0.5 26.5 10.5 9.4 9.3 1.6 4.8 0.6 1.3 9.3 5.7 2.2','5.5 18.6 6.1 26.8 0.6 19.4 -4.6 6.5 -6.0 5.9 -0.6 -3.4 -2.8')
triple(p,39,'commercial_amount','Distribuzione fasce di prezzo richieste finanziamento',PRICE,9,'requests_amount','43.9 32.6 16.4 6.2 0.9','48.5 32.6 12.9 5.4 0.6','3.7 -6.3 -25.9 -17.5 -34.4')
# July 2025 edition. Balloon chart explicitly three months.
p='576a88a7';demographics(p,4,('22.0 30.4 47.7','32.5 53.5 14.0'),('6.8 22.3 35.7 28.1 6.9','8.2 24.7 38.8 24.0 4.4'),('37.0 57.6 5.4','34.7 62.0 3.3'),('12.5 27.8 36.0 18.8 4.9','18.1 29.2 34.1 16.8 1.9'))
gender(p,4,('38.0 56.3 5.8','37.8 56.5 5.8','-14.8 -13.9 -14.1'),('13.5 43.6 42.9','13.6 42.7 43.7','-2.6 -4.9 -1.1'),('22.8 31.8 45.4','22.0 30.4 47.7','-4.9 -5.6 3.7'))
prices(p,14,4,'7.9 41.1 28.7 14.3 8.0','25.0 37.5 22.0 10.3 5.2',('-1.32 -0.81 +1.25 +0.92 -0.05','-5.26 -0.37 +2.95 +1.51 +1.15'))
triple(p,15,'new_balloon','Distribuzione importo Maxi Rata finale contratti finanziamento auto nuova',BALLOON,3,'balloon_amount','1.0 12.9 37.4 28.9 19.9','2.3 12.5 29.4 29.9 25.9','108.7 -10.1 -27.4 -4.2 20.1','literal_amount_bins')
triple(p,20,'new_segment','SEGMENTI IMMATRICOLAZIONI',SEG,4,'registration_segment','11.1 1.9 21.5 27.9 4.5 18.3 0.8 5.9 0.2 1.4 3.9 1.9 0.8','9.9 2.0 17.8 31.4 4.8 19.6 0.9 6.3 0.2 1.4 2.8 2.3 0.7','-12.0 0.8 -18.1 11.3 7.1 5.5 9.1 6.7 -4.5 0.7 -30.1 16.2 -9.2')
prices(p,27,4,'74.8 16.3 5.5 2.2 1.2','64.8 25.4 6.9 2.2 0.7',('-1.01 +0.54 +0.31 +0.11 +0.05','-1.01 +0.54 +0.31 +0.11 +0.05'))
triple(p,32,'used_segment',"SEGMENTI TRASFERIMENTI DI PROPRIETA'",SEGUSED,4,'transfer_segment','18.4 0.5 26.5 10.3 9.5 9.1 1.6 4.9 0.6 1.4 9.3 5.8 2.2','17.5 0.6 25.9 11.9 9.4 10.0 1.5 5.1 0.5 1.3 8.9 5.3 2.1','-2.3 27.4 0.4 19.3 2.2 12.4 -1.4 5.3 -8.1 -0.8 -2.6 -6.1 0.9')
triple(p,39,'commercial_amount','Distribuzione fasce di prezzo richieste finanziamento',PRICE,4,'requests_amount','49.1 30.7 13.5 6.0 0.7','53.7 30.8 12.2 2.6 0.7','15.2 5.5 -5.1 -54.2 9.1')
# September 2026 edition. Used transfer price and segment windows only five months.
p='99b7bf0e';demographics(p,6,('22.2 30.5 47.3','33.0 53.6 13.4'),('6.7 22.8 35.7 27.9 6.9','9.1 24.8 38.0 24.0 4.2'),('37.3 57.0 5.7','35.5 61.1 3.4'),('13.0 27.4 35.2 19.2 5.2','18.5 29.0 33.4 17.3 1.9'))
gender(p,6,('37.0 57.2 5.8','38.2 56.4 5.4','13.3 8.5 3.2'),('12.1 38.5 49.4','13.0 42.8 44.2','2.9 6.4 -14.4'),('21.5 30.1 48.4','22.2 30.5 47.3','13.7 11.1 7.2'))
prices(p,14,6,'7.8 38.8 31.3 14.9 7.3','26.6 37.4 20.9 10.2 4.9',('+0.71 -1.93 +2.04 -0.00 -0.82','+1.82 +1.03 -0.97 -0.09 -1.78'))
triple(p,15,'new_balloon','Distribuzione importo Maxi Rata finale contratti finanziamento auto nuova',BALLOON,6,'balloon_amount','6.0 13.1 26.6 27.3 26.9','6.4 14.4 29.6 24.8 24.9','3.0 6.6 8.0 -12.2 -10.5','literal_amount_bins')
triple(p,20,'new_segment','SEGMENTI IMMATRICOLAZIONI',SEG,6,'registration_segment','9.3 2.1 17.1 31.1 5.0 19.8 0.9 7.0 0.2 1.4 2.8 2.5 0.8','11.0 2.5 15.3 29.2 3.7 23.2 0.9 7.6 0.2 1.2 2.5 2.1 0.8','29.7 27.7 -1.8 2.9 -17.8 28.6 7.2 18.1 -1.2 -8.2 -1.8 -8.5 8.9')
prices(p,27,5,'74.2 16.5 5.7 2.4 1.2','61.3 27.2 8.2 2.6 0.7',('-0.75 +0.32 +0.17 +0.25 +0.02','-2.95 +1.47 +1.15 +0.33 +0.00'),m2=6)
triple(p,32,'used_segment',"SEGMENTI TRASFERIMENTI DI PROPRIETA'",SEGUSED,5,'transfer_segment','17.5 0.6 25.9 11.9 9.4 9.9 1.5 5.0 0.5 1.3 8.9 5.3 2.2','18.0 0.8 25.3 13.3 8.8 10.3 1.4 5.1 0.5 1.2 8.2 4.7 2.2','0.9 41.5 -3.7 9.4 -7.8 1.9 -7.4 -0.6 -11.2 -8.4 -9.4 -12.3 1.4')
triple(p,39,'commercial_amount','Distribuzione fasce di prezzo richieste finanziamento',PRICE,6,'requests_amount','55.0 29.9 11.5 3.0 0.7','49.2 29.7 14.0 5.9 1.3','1.4 12.8 38.4 44.7 55.6')
# June 2024 ring charts. Other 2023 charts are native.
p='fc3b0fe1';pair(p,10,'new_gender','Distribuzione Genere 4 mesi 2024',GENDER,4,('registration_gender_share_pct','requests_gender_share_pct'),'22.8 31.8 45.4','32.8 55.7 11.5');pair(p,11,'new_age','Distribuzioni età 4 mesi 2024',AGE,4,('registration_age_share_pct','requests_age_share_pct'),'7.6 22.6 36.5 26.9 6.4','8.7 25.9 39.1 22.6 3.8','age_denominator_unspecified')
# Native monthly label mappings, visual chart legend/color and explicit month;
# source order is stable, axes are excluded by explicit index.
MONTHLY={
'ad5e47f8':{
6:('new_monthly_distribution','ANDAMENTO 2022 – 2023 (QUOTA % TUTTI I MESI)',[('registration_monthly_chart_share_pct','2206 2208 2303 2304 2305 2308 2309'),('requests_monthly_chart_share_pct','2203 2208 2301 2304 2305 2308 2309')],14,'chart_window_2022_2023'),
7:('new_monthly_growth','VARIAZIONE VS PY',[('requests_monthly_reported_change_pct','2201 2204 2208 2212 2301 2302 2307 2308 2309'),('registration_monthly_reported_change_pct','2201 2204 2208 2212 2301 2303 2307 2308 2309')],18,''),
18:('used_monthly_distribution','ANDAMENTO 2022 – 2023 (QUOTA % SU TUTTI I MESI)',[('transfer_monthly_chart_share_pct','2201 2203 2208 2209 2212 2301 2303 2304 2305 2306 2307 2308'),('requests_monthly_chart_share_pct','2201 2203 2208 2209 2212 2301 2303 2304 2305 2306 2307 2308 2309')],33,'chart_window_2022_2023'),
19:('used_monthly_growth','ANDAMENTO VARIAZIONE VS PY',[('transfer_monthly_reported_change_pct','2201 2204 2206 2207 2208 2209 2301 2303 2306 2307 2308'),('requests_monthly_reported_change_pct','2201 2206 2207 2208 2209 2301 2303 2306 2307 2308 2309')],34,'')},
'fc3b0fe1':{
22:('used_monthly_distribution','Andamento 2022 - 2024',[('requests_monthly_chart_share_pct','2201 2203 2205 2208 2209 2212 2303 2304 2307 2310 2312 2402 2403'),('transfer_monthly_chart_share_pct','2201 2203 2205 2208 2209 2212 2303 2304 2307 2310 2312 2402 2403')],37,'denominator_unspecified'),
23:('used_monthly_growth','Andamento variazione vs PY',[('requests_monthly_reported_change_pct','2201 2202 2205 2206 2208 2210 2212 2301 2302 2303 2306 2308 2310 2312 2401 2402 2403'),('transfer_monthly_reported_change_pct','2201 2202 2204 2207 2209 2211 2301 2302 2303 2305 2308 2310 2312 2401 2402 2403')],45,'')}}
# Native ring / three bar panels, exact ordered tokens on the original pages.
NATIVE_GENDER={8:('new_gender','GENERE', [('registration_gender_share_pct',0,9),('requests_gender_share_pct',0,9)]),20:('used_gender','GENERE',[('inner_legend_immatricolazioni_gender_share_pct',0,9),('requests_gender_share_pct',0,9)])}
NATIVE_TRIPLES=[('new_gender_new','RICHIESTE DI FINANZIAMENTO AUTO NUOVA','new_car_requests_gender'),('new_gender_lease','RICHIESTE DI FINANZIAMENTO LEASING E RENTING','lease_rent_requests_gender'),('new_gender_reg','IMMATRICOLAZIONI AUTO NUOVA, LEASING E RENTING','registration_gender')]
# Expected exact tokens for native series, including original punctuation. Axis
# labels not selected. This independently pins token ordering from reviewed pages.
NATIVE_TOKENS={
('ad5e47f8',6):'5,1 2,8 6,7 5,0 6,0 3,2 5,5 5,60 2,59 5,56 3,96 5,55 3,71 6,17',
('ad5e47f8',7):'-20,1 -23,7 -24,3 +2,5 +36,8 +2,3 +20,1 +43,3 +31,0 -19,4 -32,7 +10,3 +20,3 +19,3 +40,2 +8,9 +12,5 +23,2',
('ad5e47f8',8):'22,2 32,7 45,1 33,2 53,3 13,6',
('ad5e47f8',9):'37,1 57,9 5,1 37,7 56,1 6,2 +15,2 +10,2 +38,3 13,0 41,0 46,0 12,1 39,6 48,3 -11,2 -7,9 +0,2 24,6 34,5 40,8 22,2 32,7 45,1 +8,5 +14,3 +33,4',
('ad5e47f8',18):'4,6 5,5 3,7 5,2 5,1 5,0 6,1 4,7 5,7 5,2 5,2 3,8 4,09 4,91 3,71 5,36 4,25 5,06 5,53 4,23 5,16 4,82 5,01 3,72 5,32',
('ad5e47f8',19):'-7,5 -13,9 -17,9 -18,0 -5,8 -12,7 +8,3 +10,9 +8,6 +6,9 +4,0 -7,1 +0,9 +2,4 +12,3 +4,8 +23,8 +12,7 -4,2 -0,2 +0,3 -0,9',
('ad5e47f8',20):'35,7 58,0 6,3 33,6 61,9 4,5',
('fc3b0fe1',22):'3.1 3.7 3.9 2.8 4.0 3.2 4.2 3.2 3.7 4.3 3.3 4.2 4.4 3.3 3.9 3.7 2.6 3.7 3.7 4.4 3.4 3.8 4.4 3.6 4.2 3.9',
('fc3b0fe1',23):'-7.1 -10.1 3.1 0.9 12.3 5.6 5.2 23.8 8.3 12.7 -4.2 0.3 1.8 -6.9 16.9 13.3 5.1 -7.5 -10.0 -13.9 -17.9 -12.6 -6.6 8.5 0.8 11.2 10.4 6.4 12.4 -1.5 15.1 13.4 -2.8'}

def value(token):return D(token.replace(',','.').removesuffix('%').removesuffix(' pp'))
def add(rows,h,p,key,i,j,heading,label,metric,start,end,y,comparison,token,bbox,flags):
 cid=sha(json.dumps([h,p,'r16_'+key,i,j],separators=(',',':')).encode());rows.append(dict(zip(FIELDS,(SID,h,cid,'annual',p,'r16_'+key,i,j,'IT','credit_full_'+key.split('_')[0],heading,label,'category',None,'r16_'+metric,start,end,None,y,comparison,token,'numeric',str(value(token)),json.dumps(bbox,separators=(',',':')),flags))))
def make_rows(charts):
 rows=[];om=[]
 for h,cc in sorted(charts.items()):
  pref=h[:8];y=2025 if h==FEB else DOCS[h][4]
  for p,key,heading,labels,series,flag in VIS.get(pref,[]):
   info=cc[str(p)];req(info['method']=='visual','visual chart');im=info['image']
   for j,(metric,offset,m,raw) in enumerate(series,1):
    ts=raw.split();req(len(ts)==len(labels),'grid width')
    for i,(lab,t) in enumerate(zip(labels,ts),1):
     if t=='?':om.append(dict(doc=h,page=p,table=key,row=i,column=j,reason='unreadable printed label'));continue
     f='manual_visual_printed_label;chart_region_bbox;jan_to_month'
     if flag:f+=';'+flag
     if metric.endswith('_change_pct'):f+=';printed_growth_basis_uncertain'
     if metric.endswith('_pp'):f+=';comparison_unspecified';f+=';duplicate_pp_labels' if pref=='576a88a7' and p==27 else ''
     if pref=='190684e2' and p==14 and metric=='registration_price_share_pct':f+=';printed_share_sum_difference'
     if pref=='99b7bf0e' and p==27:f+=';mixed_series_windows'
     add(rows,h,p,key,i,j,heading,lab,metric,*bounds(y+offset,m),y,y-1 if metric.endswith('_change_pct') else None,t+(' pp' if metric.endswith('_pp') else '%'),im['bbox'],f)
  for p,(key,heading,series,total,flag) in MONTHLY.get(pref,{}).items():
   info=cc[str(p)];ww=info['tokens'];req(len(ww)==total,'native monthly census');idx=0;selected=[]
   for j,(metric,months) in enumerate(series,1):
    for ym in months.split():
     yy=2000+int(ym[:2]);m=int(ym[2:]);i=(yy-2022)*12+m;w=ww[idx];idx+=1;selected.append((i,j));f='native_printed_label;native_word_bbox;visual_series_order;monthly_printed_only'
     if flag:f+=';'+flag
     add(rows,h,p,key,i,j,heading,f'{yy}-{m:02d}',metric,*bounds(yy,m,True),y,yy-1 if metric.endswith('_change_pct') else None,w['token'],w['bbox'],f)
   req([w['token'] for w in ww[:idx]]==[t+'%' for t in NATIVE_TOKENS[pref,p].split()],'native monthly token order')
   # Grid spans the entire chart x-axis, not the actual available series.
   last=21 if pref=='ad5e47f8' else 27
   for j in range(1,len(series)+1):
    for i in range(1,last+1):
     if (i,j) not in selected:om.append(dict(doc=h,page=p,table=key,row=i,column=j,reason='no printed label selected; no interpolation'))
  if pref=='ad5e47f8':
   for p,(key,heading,series) in NATIVE_GENDER.items():
    ww=cc[str(p)]['tokens'];req([w['token'] for w in ww]==[t+'%' for t in NATIVE_TOKENS[pref,p].split()],'native ring tokens')
    for j,(metric,offset,m) in enumerate(series,1):
     for i,lab in enumerate(GENDER,1):
      w=ww[(j-1)*3+i-1];f='native_printed_label;native_word_bbox;visual_series_order;jan_to_month;report_window_inferred'+(';used_legend_conflict' if p==20 else '')
      add(rows,h,p,key,i,j,heading,lab,metric,*bounds(y+offset,m),y,None,w['token'],w['bbox'],f)
   p=9;ww=cc[str(p)]['tokens'];req([w['token'] for w in ww]==[t+'%' for t in NATIVE_TOKENS[pref,p].split()],'native gender bar tokens')
   for k,(key,heading,metric) in enumerate(NATIVE_TRIPLES):
    for j,(suffix,offset) in enumerate([('_share_pct',-1),('_share_pct',0),('_reported_change_pct',0)],1):
     for i,lab in enumerate(GENDER,1):
      w=ww[k*9+(j-1)*3+i-1];f='native_printed_label;native_word_bbox;visual_series_order;jan_to_month'+(';printed_growth_basis_uncertain' if j==3 else '')
      add(rows,h,p,key,i,j,heading,lab,metric+suffix,*bounds(y+offset,9),y,y-1 if j==3 else None,w['token'],w['bbox'],f)
 # Repeat labels across distinct charts within the same original; preserve both.
 groups=collections.defaultdict(list)
 for r in rows:groups[(r['source_snapshot_sha256'],r['market_scope'],r['metric'],r['label'],r['period_start'],r['period_end'])].append(r)
 for g in groups.values():
  if len(g)>1:
   for r in g:r['quality_flag']+=';repeat_chart_label'
 for g in vintage_groups(rows):
  for r in g:r['quality_flag']+=';cross_vintage_difference'
 return rows,om

def vintage_groups(rows):
 by=collections.defaultdict(list)
 for r in rows:
  if 'report_window_inferred' in r['quality_flag'] or r['metric'].endswith(('_monthly_chart_share_pct','_pp')):continue
  by[(r['market_scope'],r['metric'],r['label'],r['period_start'],r['period_end'])].append(r)
 return [g for k,g in sorted(by.items()) if len({r['source_snapshot_sha256'] for r in g})>1 and len({D(r['value']) for r in g})>1]

def checks(rows):
 by=collections.defaultdict(list);rep=collections.defaultdict(list)
 for r in rows:
  if r['metric'].endswith('_share_pct') and 'monthly_printed_only' not in r['quality_flag']:by[(r['source_snapshot_sha256'],r['page'],r['table_key'],r['metric'],r['period_start'],r['period_end'])].append(r)
  rep[(r['source_snapshot_sha256'],r['market_scope'],r['metric'],r['label'],r['period_start'],r['period_end'])].append(r)
 out=[]
 for k,g in sorted(by.items()):
  n=sum(D(r['value']) for r in g);tol=sum(D('.5')*D(10)**(-len(r['original_token'].removesuffix('%').replace(',','.').split('.')[-1])) for r in g)
  passed=abs(n-D(100))<=tol
  out.append(dict(kind='share_sum',key=list(k),actual=str(n),expected='100',tolerance=str(tol),passed=passed))
 for k,g in sorted(rep.items()):
  if len(g)>1:out.append(dict(kind='same_report_repeat',key=list(k),values=[dict(page=r['page'],token=r['original_token'],value=r['value']) for r in g],passed=len({D(r['value']) for r in g})==1))
 return out

def build(archives):
 prior,meta,q15=build15(archives);req(len(prior)==985 and not meta and not q15['failed_checks'],'prior R15 normalization')
 sources={}
 for ap in archives:
  req(ARCHIVES.get(ap.name)==digest(ap),'source archive pin')
  with zipfile.ZipFile(ap) as z:
   req(z.testzip() is None,'archive CRC');a=json.loads(z.read('acquisition_manifest.json'));rr=[a] if ap.name.startswith('WDS_UNRAE_CREDIT_MOBILITY_FULL') else a['records']
   for r in rr:
    h=r['sha256'];b=z.read(r['member_path']);req(sha(b)==h and len(b)==r['bytes'],'PDF identity');sources[h]=b
 req(set(sources)==set(DOCS)|{FEB},'source census');charts={};inventory=q15['page_inventory']
 for h,b in sorted(sources.items()):
  pref=h[:8];sel={p for p,*_ in VIS.get(pref,[])}|set(MONTHLY.get(pref,{}));sel|={8,9,20} if pref=='ad5e47f8' else set()
  prev={x['page'] for x in inventory[h] if x['status']!='pending_review'};req(not sel&prev,'prior selected page overlap');charts[h]={}
  with fitz.open(stream=b,filetype='pdf') as d:
   for p in sorted(sel):
    pg=d[p-1]
    if (pref,p) in NATIVE_TOKENS:charts[h][str(p)]={'method':'native','tokens':words(pg)}
    else:
     ims=[i for i in pg.get_image_info(xrefs=True) if i['xref']!=17];req(len(ims)==1,'single chart image');charts[h][str(p)]={'method':'visual','image':image_info(pg,ims[0]['xref'])}
   for i in inventory[h]:
    if i['page'] in sel:i['status']='selected_r16'
 rows,om=make_rows(charts);cc=checks(rows)
 failed=[x for x in cc if not x['passed']]
 req(len(failed)==1 and failed[0]['key'][0].startswith('190684e2') and failed[0]['key'][1:4]==[14,'r16_new_price','r16_registration_price_share_pct'] and failed[0]['actual']=='97.3','unexpected reconciliation discrepancy')
 qa=dict(scope='selected native and frozen manual printed labels only; no inferred values or independent pixel rereading',positions=len(rows),new_snapshots=0,source_pdf_sha256=sorted(sources),archives=q15['archives'],charts=charts,page_inventory=inventory,omitted_grid_positions=om,cross_vintage_groups=[dict(key=[g[0][k] for k in ('market_scope','metric','label','period_start','period_end')],positions=[dict(source=r['source_snapshot_sha256'],page=r['page'],token=r['original_token'],value=r['value']) for r in g]) for g in vintage_groups(rows)],checks=cc,failed_checks=[x for x in cc if not x['passed']],grouped_checksums=len({(r['source_snapshot_sha256'],r['table_key'],r['metric']) for r in rows}),metric_counts=dict(collections.Counter(r['metric'] for r in rows)),scope_counts=dict(collections.Counter(r['market_scope'] for r in rows)),flag_counts=dict(collections.Counter(f for r in rows for f in r['quality_flag'].split(';'))))
 return rows,[],qa

def main():
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=3,type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();rows,meta,qa=build(a.archives);a.out.mkdir(parents=True,exist_ok=False);save(a.out/'unrae_r16_cells.csv',FIELDS,rows);save(a.out/'unrae_r16_snapshots.csv',META,meta);jwrite(a.out/'unrae_r16_qa.json',qa);print('UNRAE_R16_NORMALIZATION_PASS',len(rows),len(meta),len(qa['checks']),len(qa['failed_checks']),qa['grouped_checksums']);print({f.name:digest(f) for f in sorted(a.out.iterdir())})
if __name__=='__main__':main()
