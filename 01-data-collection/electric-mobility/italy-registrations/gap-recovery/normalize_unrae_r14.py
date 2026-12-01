#!/usr/bin/env python3
"""R14: comparable duration/fuel series in five vintages and February regional charts.
Native text labels checked by exact ordered word tokens; raster labels frozen by visual review.
"""
import argparse,calendar,collections,datetime as dt,json,re,zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
from normalize_unrae_r9 import SID,FIELDS,META,req,sha,digest,save,jwrite
from normalize_unrae_r13 import DOC as FEB, PIN as FEB_PIN, ARCHIVE as FEB_NAME, PAGES as R13_PAGES
ARCHIVES={FEB_NAME:FEB_PIN,'WDS_UNRAE_CREDIT_OTHER_EDITIONS_RETRY.zip':'7669404b4100ef726eba1e6b869f763c1716dc6b97651bc5ffaf7b48f8011760','WDS_UNRAE_CREDIT_OTHER_EDITIONS_REVIEW.zip':'07b35511d6d23248d8a2d411085aec4c291e936379c2ee1c89a1e94e6e867f39'}
# verified article dates and exact frontispiece titles (separate from reference periods)
DOCS={
'ad5e47f8c3294d63b56956c022aeb0af7942def2029dac703a67a57d2f39f2e4':(6483,'2023-11-09','Settembre 2023',36,2023),
'fc3b0fe11ac19b155b8b94893bd00bddce60f412b0a011522393f8ce9afc1ed1':(6758,'2024-06-17','Giugno 2024',41,2024),
'190684e2f6d00819acca3dd604ac17331be040ac8c1ac7258cb968d20f9d550c':(6956,'2024-12-03','Novembre 2024',41,2024),
'576a88a792dccb74f533f988e90e78b5be94669cdc4bad14fd02c1a42e4025de':(7253,'2025-07-21','Luglio 2025',41,2025),
'99b7bf0eb91a9d5a329d092a1dfae7e84458df8ea8442c3c33b6ddc576f0e9b1':(7771,'2026-09-03','Settembre 2026',41,2026)}
DUR=['fino a 2 anni','> 2 - 3 anni','> 3 - 4 anni','> 4 - 5 anni','> 5 anni']
FUEL=['Benzina','Diesel','Gpl','Metano','Ibride elettriche (HEV)','Ibride elettriche plug-in (PHEV+Rex)','Elettriche (BEV)','Totale ECV (BEV+PHEV+Rex)']
REG="ABRUZZO|BASILICATA|CALABRIA|CAMPANIA|EMILIA ROMAGNA|FRIULI VENEZIA GIULIA|LAZIO|LIGURIA|LOMBARDIA|MARCHE|MOLISE|PIEMONTE|PUGLIA|SARDEGNA|SICILIA|TOSCANA|TRENTINO ALTO ADIGE|UMBRIA|VALLE D'AOSTA|VENETO".split('|')
# Frozen printed tokens grouped by chart row, not reconstructed from bar heights.
# First two columns in printed series order (used duration reverses after 2023).
# Native token series order verified visually on the original pages.
RAW={
'ad5e47f8':[
(11,'new_duration',9,0,'2,3 4,5 +26,1;20,5 18,8 +4,4;40,5 38,9 +9,2;15,2 15,3 +14,0;21,6 22,4 +17,8'),
(15,'new_fuel',9,0,'27,8 28,2 +22,7;20,3 18,7 +11,2;8,6 8,9 +25,1;0,9 0,1 -85,8;33,8 35,7 +27,6;5,0 4,5 +8,9;3,7 3,9 +27,6;8,7 8,4 +16,7'),
(22,'used_duration',9,0,'6,5 6,1 -6,2;16,0 15,0 -6,7;20,8 20,2 -3,6;23,3 22,3 -4,7;33,4 36,5 +8,7'),
(27,'used_fuel',9,0,'40,0 38,9 +2,5;49,1 48,1 +3,0;4,4 4,5 +7,6;2,2 2,4 +16,6;3,4 5,1 +57,6;0,4 0,5 +26,0;0,6 0,5 -13,9;1,0 1,0 +3,3'),
(33,'commercial_duration',9,0,'7,5 7,1 -10,8;16,3 17,1 -0,7;25,3 21,0 -21,4;34,6 36,0 -1,7;16,3 18,8 +8,8')],
'fc3b0fe1':[
(13,'new_duration',4,0,'6.2 8.5 42.8;33.6 38.1 17.9;33.9 33.2 2.0;12.4 9.8 -18.3;14.0 10.5 -22.2'),
(19,'new_fuel',4,0,'27.6 31.1 19.7;19.6 15.0 -18.7;9.0 9.1 7.5;0.1 0.2 26.7;35.5 38.6 15.4;4.5 3.2 -24.6;3.7 2.8 -18.7;8.1 6.0 -22.0'),
(26,'used_duration',3,1,'5.4 6.0 -1.9;14.3 15.3 3.5;19.9 20.5 6.8;21.5 22.5 5.1;38.9 35.7 19.9'),
(31,'used_fuel',3,0,'39.9 39.2 2.8;47.7 45.4 -0.5;4.4 4.9 16.7;2.4 2.2 -6.0;4.7 6.9 52.5;0.5 0.8 81.2;0.4 0.6 55.3;0.9 1.5 68.9;100.0 100.0 4.6'),
(38,'commercial_duration',3,0,'7.8 8.8 -0.9;17.2 17.1 -12.9;20.2 24.2 5.3;35.9 30.3 -25.7;18.9 19.7 -8.3')],
'190684e2':[
(13,'new_duration',9,0,'6.9 8.6 29.0;37.6 42.0 16.6;34.5 32.4 -1.9;11.7 9.9 -12.1;9.2 7.1 -19.2'),
(19,'new_fuel',9,0,'28.2 29.4 6.4;18.7 14.1 -22.8;8.9 9.4 7.5;0.1 0.1 -6.6;35.7 39.6 12.9;4.5 3.3 -24.8;3.9 4.0 5.3;8.4 7.3 -11.0'),
(26,'used_duration',9,1,'7.0 6.9 11.4;15.8 16.2 6.9;19.6 20.0 8.0;21.2 22.1 5.4;36.4 34.9 14.5'),
(31,'used_fuel',9,0,'38.9 38.6 5.7;48.1 45.3 0.5;4.5 4.8 15.6;2.4 2.2 -4.0;5.1 7.4 55.6;0.5 0.9 88.7;0.5 0.7 67.3;1.0 1.7 78.6;100.0 100.0 6.7'),
(38,'commercial_duration',9,0,'7.1 8.0 7.3;17.1 16.3 -10.2;21.0 22.3 -0.1;36.0 33.4 -12.5;18.8 20.0 0.2')],
'576a88a7':[
(13,'new_duration',4,0,'7.2 6.7 -15.9;35.8 34.5 -12.8;34.5 36.8 -3.2;12.5 12.5 -9.3;10.1 9.6 -13.9'),
(19,'new_fuel',4,0,'30.8 26.7 -14.3;15.0 9.8 -35.4;9.4 8.9 -6.0;0.2 0.0 -99.9;38.6 44.9 14.8;3.2 4.6 41.4;2.8 5.1 79.2;6.0 9.7 59.0'),
(26,'used_duration',4,1,'5.8 6.1 0.6;15.2 15.1 5.8;19.2 19.2 4.7;20.4 21.0 1.7;39.4 38.6 6.7'),
(31,'used_fuel',4,0,'38.9 38.6 1.8;45.6 42.8 -3.6;4.9 5.1 7.1;2.2 2.0 -5.7;6.9 9.4 39.3;0.9 1.2 43.6;0.7 1.0 51.3;1.5 2.2 46.9'),
(38,'commercial_duration',4,0,'8.6 8.8 7.2;16.0 21.2 40.0;24.8 22.3 -5.1;31.9 30.7 1.8;18.8 17.1 -3.7')],
'99b7bf0e':[
(13,'new_duration',6,0,'6.8 7.0 7.8;32.6 29.5 -6.0;34.2 35.3 7.5;13.6 14.6 11.6;12.9 13.7 10.3'),
(19,'new_fuel',6,0,'26.0 19.7 -17.0;10.0 6.8 -25.5;9.1 6.4 -22.7;0.0 0.0 -50.0;44.4 49.7 23.1;5.3 9.0 85.1;5.2 8.4 77.5;10.5 17.4 81.4'),
(26,'used_duration',6,1,'6.0 5.8 1.7;13.5 14.8 -10.4;18.0 18.9 -6.5;19.8 20.5 -5.1;42.7 40.0 5.0'),
(31,'used_fuel',5,0,'38.5 39.0 -0.6;42.7 38.2 -12.0;5.1 5.6 7.7;2.0 2.0 -2.4;9.5 12.2 26.5;1.2 1.6 32.5;1.0 1.4 37.1;2.2 3.0 34.6'),
(38,'commercial_duration',6,0,'8.3 6.9 -5.1;21.1 16.8 -9.3;23.1 22.7 11.4;30.1 32.2 21.3;17.4 21.3 39.0')]
}
# February report: regional figures not covered by R13; literal row order preserved.
# '?' = unreadable overlapping label, never estimated.
REGIONAL=[
(16,'new_regional_growth',REG,12,'-12.1 -5.5;-15.9 -11.2;-7.1 -8.8;-15.3 -8.6;-11.0 -3.6;-9.4 -7.7;25.9 -6.7;-4.0 -2.2;-4.8 -4.0;-6.7 -10.9;-21.8 -22.4;10.3 -6.6;-7.6 -2.9;-6.8 4.6;-3.3 -3.4;-6.2 -5.6;-10.1 -0.6;-6.6 -11.0;-15.4 -0.7;-3.3 -8.0','registration_regional_reported_change_pct requests_regional_reported_change_pct','VAR. % Regionale 12 mesi 2025 vs PY',''),
(28,'used_regional_growth',REG,12,'2.7 3.4;1.2 1.6;2.7 0.7;0.1 1.1;1.3 4.9;2.3 6.4;2.5 ?;0.5 13.3;1.9 11.4;2.5 6.6;-2.3 -0.1;1.9 21.6;0.7 0.6;4.3 5.9;4.4 0.4;0.3 4.2;1.1 4.1;2.6 2.0;0.6 -4.5;1.4 7.2','transfer_regional_reported_change_pct requests_regional_reported_change_pct','var. % Regionale 2025 vs PY','year_label_only'),
(34,'commercial_registration_region',"PIEMONTE|LOMBARDIA|LAZIO|TOSCANA|TRENTINO ALTO ADIGE|EMILIA ROMAGNA|VENETO|CAMPANIA|SICILIA|PUGLIA|SARDEGNA|FRIULI VENEZIA GIULIA|LIGURIA|MARCHE|ABRUZZO|UMBRIA|CALABRIA|VALLE D'AOSTA|BASILICATA|MOLISE".split('|'),12,'20.9 41.7;14.2 -3.9;13.3 48.6;10.2 ?;9.6 -38.0;7.4 -30.8;6.4 -6.1;3.4 -0.6;2.4 3.2;2.2 5.0;1.6 15.1;1.5 -4.4;1.5 -7.2;1.4 1.5;1.3 -16.3;1.0 4.0;0.8 -4.6;0.4 -7.3;0.4 -5.3;0.2 -21.7','registration_regional_share_pct registration_regional_reported_change_pct','Andamento e variazione vs PY nuove immatricolazioni','provisional'),
(35,'commercial_transfer_region',"LOMBARDIA|VENETO|PIEMONTE|EMILIA ROMAGNA|LAZIO|SICILIA|CAMPANIA|TOSCANA|PUGLIA|SARDEGNA|TRENTINO ALTO ADIGE|CALABRIA|MARCHE|ABRUZZO|LIGURIA|FRIULI VENEZIA GIULIA|UMBRIA|BASILICATA|MOLISE|VALLE D'AOSTA".split('|'),11,'16.4 -0.4;9.3 1.5;8.9 5.5;8.5 3.0;8.3 1.2;7.2 5.4;6.6 0.8;6.4 -1.1;5.8 4.0;3.6 3.6;3.0 -1.2;2.8 3.7;2.5 -0.1;2.5 4.6;2.3 0.9;2.2 0.2;1.6 -0.6;1.0 -0.3;0.7 -2.2;0.4 1.3','transfer_regional_share_pct transfer_regional_reported_change_pct','Andamento e variazione vs PY trasferimenti proprietà','jan_nov'),
(36,'commercial_request_region',"Abruzzo|Basilicata|Calabria|Campania|Emilia Romagna|Friuli|Lazio|Liguria|Lombardia|Marche|Molise|Piemonte|Puglia|Sardegna|Sicilia|Toscana|Trentino|Umbria|Valle D'aosta|Veneto".split('|'),12,'1.9 37.4;1.6 1.2;3.3 27.0;10.3 4.2;5.2 15.7;2.2 52.7;6.9 23.8;1.5 21.5;14.2 -7.9;3.6 10.5;1.0 92.3;3.7 41.0;12.8 39.0;5.2 16.7;13.8 16.0;5.0 1.6;0.6 24.0;1.2 33.3;0.1 ?;6.1 21.5','requests_regional_share_pct requests_regional_reported_change_pct','Andamento e variazione vs PY Richieste finanziamento','year_label_only')]
NATIVE={'ad5e47f8':{11,15,22,27,33},'fc3b0fe1':{19,26,31,38}}
def val(t):return D(t.replace(',','.').removesuffix('%'))
def chart_info(page,native):
 if native:
  words=[w for w in page.get_text('words') if re.fullmatch(r'[+-]?\d+[.,]\d+%',w[4])]
  return {'method':'native','tokens':[{'token':w[4],'bbox':[round(v,3) for v in w[:4]],'locator':list(w[5:])} for w in words]}
 images=[x for x in page.get_image_info(xrefs=True) if x['xref']!=17];req(len(images)==1,'single chart image');im=images[0];return {'method':'visual','xref':im['xref'],'decoded_md5':im['digest'].hex(),'width':im['width'],'height':im['height'],'bbox':[round(v,3) for v in im['bbox']]}
def add_row(rows,doc,p,key,i,j,heading,scope,label,role,parent,metric,y,m,reportyear,comp,token,box,flag):
 cid=sha(json.dumps([doc,p,'r14_'+key,i,j],separators=(',',':')).encode());rows.append(dict(zip(FIELDS,(SID,doc,cid,'annual',p,'r14_'+key,i,j,'IT',scope,heading,label,role,parent,'r14_'+metric,f'{y}-01-01',f'{y}-{m:02d}-{calendar.monthrange(y,m)[1]}',None,reportyear,comp,token,'numeric',str(val(token)),json.dumps(box,separators=(',',':')),flag))))
def make_rows(charts):
 rows=[];omitted=[]
 for doc,(_,_,_,_,y) in DOCS.items():
  pref=doc[:8]
  for p,key,m,rev,raw in RAW[pref]:
   info=charts[doc][str(p)];grid=[s.split() for s in raw.split(';')];isfuel=key.endswith('fuel');labels=(FUEL+(['Totale mercato'] if len(grid)==9 else [])) if isfuel else DUR;req(len(grid)==len(labels) and all(len(g)==3 for g in grid),'grid census')
   # Keep literal 2023 labels; 2025/26 editions omit the word elettriche in HEV and PHEV.
   if isfuel and y>=2025:labels=[x.replace('Ibride elettriche','Ibride') for x in labels]
   head=('ALIMENTAZIONE' if pref=='ad5e47f8' else 'ALIMENTAZIONI')+(' IMMATRICOLAZIONI' if key.startswith('new') else " TRASFERIMENTI DI PROPRIETÀ") if isfuel else 'Durata richieste di finanziamento'+(' per auto nuova' if key.startswith('new') else '')
   scope='credit_full_'+key.split('_')[0];metric='registration_fuel' if key=='new_fuel' else 'transfer_fuel' if key=='used_fuel' else 'requests_duration'
   native=info['method']=='native';flat=[g[j]+'%' for j in range(3) for g in grid];req(not native or [w['token'] for w in info['tokens']]==flat,'native exact series readback '+pref+' '+str(p))
   for i,(label,g) in enumerate(zip(labels,grid),1):
    for j,t in enumerate(g,1):
     yy=([y,y-1,y] if rev else [y-1,y,y])[j-1];comp=y-1 if j==3 else None;role='subtotal' if label.startswith('Totale ECV') else 'market_total' if label=='Totale mercato' else 'category';parent=labels[7] if isfuel and i in (6,7) else None
     flag='native_printed_label;native_word_bbox' if native else 'manual_visual_printed_label;chart_region_bbox'
     if j==3:flag+=';printed_growth_basis_uncertain'
     if m!=12:flag+=';jan_to_month'
     box=info['tokens'][(j-1)*len(grid)+i-1]['bbox'] if native else info['bbox']
     add_row(rows,doc,p,key,i,j,head,scope,label,role,parent,metric+('_share_pct' if j<3 else '_reported_change_pct'),yy,m,y,comp,t+'%',box,flag)
 for p,key,labels,m,raw,metrics,h,extra in REGIONAL:
  grid=[s.split() for s in raw.split(';')];req(len(grid)==len(labels)==20,'regions');info=charts[FEB][str(p)];scope='credit_full_'+key.split('_')[0];metrics=metrics.split()
  for i,(label,g) in enumerate(zip(labels,grid),1):
   for j,t in enumerate(g,1):
    if t=='?':omitted.append(dict(document=FEB,page=p,label=label,series=metrics[j-1],reason='overlapping label not sufficiently readable'));continue
    comp=2024 if metrics[j-1].endswith('change_pct') else None
    add_row(rows,FEB,p,key,i,j,h,scope,label,'category',None,metrics[j-1],2025,m,2025,comp,t+'%',info['bbox'],'manual_visual_printed_label;chart_region_bbox'+(';' +extra if extra else ''))
 _,rev=checks(rows);keys={tuple(x['key']) for x in rev}
 for r in rows:
  if (r['market_scope'],r['metric'],r['label'].replace('Ibride elettriche','Ibride'),r['period_start'],r['period_end']) in keys:r['quality_flag']+=';cross_vintage_difference'
 return rows,omitted

def checks(rows):
 groups=collections.defaultdict(list);out=[]
 for r in rows:
  if r['metric'].endswith('_share_pct'):groups[(r['source_snapshot_sha256'],r['table_key'],r['metric'],r['period_start'],r['period_end'])].append(r)
 for k,g in sorted(groups.items()):
  cats=[r for r in g if r['role']=='category'];total=sum(val(r['value']) for r in cats);tol=D('.05')*len(cats);out.append(dict(group=list(k),check='distribution',actual=str(total),expected='100',tolerance=str(tol),passed=abs(total-D(100))<=tol))
  sub=[r for r in g if r['role']=='subtotal'];market=[r for r in g if r['role']=='market_total']
  if sub:
   actual=sum(val(r['value']) for r in cats if r['parent_label']);out.append(dict(group=list(k),check='ECV subtotal',actual=str(actual),expected=sub[0]['value'],tolerance='.15',passed=abs(actual-val(sub[0]['value']))<=D('.15')))
  if market:out.append(dict(group=list(k),check='printed market total',actual=market[0]['value'],expected='100',tolerance='0',passed=val(market[0]['value'])==100))
 # Comparisons must share exact observation window, scope, label and metric. Different vintage not independent sample.
 groups=collections.defaultdict(list)
 for r in rows:
  if r['metric'].endswith('_share_pct'):groups[(r['market_scope'],r['metric'],r['label'].replace('Ibride elettriche','Ibride'),r['period_start'],r['period_end'])].append(r)
 revisions=[dict(key=list(k),versions=[dict(snapshot=r['source_snapshot_sha256'],value=r['value'],page=r['page']) for r in g]) for k,g in sorted(groups.items()) if len({r['source_snapshot_sha256'] for r in g})>1 and len({val(r['value']) for r in g})>1]
 return out,revisions

def build(archives):
 req(fitz.VersionBind=='1.26.7','PyMuPDF pin');source={};meta=[];inventory={};charts={};archive_inventory=[]
 for ap in archives:
  pin=ARCHIVES.get(ap.name);req(pin and digest(ap)==pin,'archive pin '+ap.name)
  with zipfile.ZipFile(ap) as z:
   req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'archive CRC/inventory');a=json.loads(z.read('acquisition_manifest.json'));records=[a] if ap.name==FEB_NAME else a['records'];archive_inventory.append(dict(name=ap.name,sha256=pin,bytes=ap.stat().st_size,members=len(z.namelist()),records=len(records)))
   for r in records:
    h=r['sha256'];b=z.read(r['member_path']);req(sha(b)==h and len(b)==r['bytes'],'original pin');cover=r.get('cover_path','cover.png');req(sha(z.read(cover))==r.get('cover_sha256',r.get('cover_png_sha256')),'cover pin')
    if h in source:req(source[h]==b,'duplicate original differs');continue
    source[h]=b
    if h!=FEB:
     aid,date,title,pages,y=DOCS[h];req(r['article_id']==aid and r['pages']==pages and '/'+str(aid)+'/' in r['article_url'],'article/manifest identity');meta.append(dict(zip(META,(SID,h,pin,ap.name,r['member_path'],r['final_url'],date,r['retrieved_at'],'official_article_unique'))))
 req(set(source)==set(DOCS)|{FEB} and len(meta)==5,'complete source set')
 for h,b in sorted(source.items()):
  with fitz.open(stream=b,filetype='pdf') as doc:
   count,title=(41,'Febbraio 2026') if h==FEB else (DOCS[h][3],DOCS[h][2]);req(len(doc)==count and title in doc[1].get_text(),'source title/page count');sel={x[0] for x in (REGIONAL if h==FEB else RAW[h[:8]])};req(h!=FEB or not sel.intersection(R13_PAGES),'R13 page overlap');charts[h]={str(i):chart_info(doc[i-1],i in NATIVE.get(h[:8],set())) for i in sorted(sel)};inventory[h]=[dict(page=i,native_text_chars=len(p.get_text()),status='selected_r14' if i in sel else 'certified_r13' if h==FEB and i in R13_PAGES else 'context' if i in (1,2,5,21 if count==41 else 17,33 if count==41 else 28,count-1,count) else 'pending_review') for i,p in enumerate(doc,1)]
 rows,omitted=make_rows(charts);cc,rev=checks(rows);qa=dict(scope='native printed tokens or frozen visual labels; not exhaustive content or independent pixel reading',positions=len(rows),new_snapshots=len(meta),charts=charts,page_inventory=inventory,archives=archive_inventory,source_pdf_sha256=sorted(source),checks=cc,failed_checks=[x for x in cc if not x['passed']],revision_groups=rev,omitted_grid_positions=omitted,grouped_checksums=len({(r['source_snapshot_sha256'],r['table_key'],r['metric']) for r in rows}),metric_counts=dict(collections.Counter(r['metric'] for r in rows)),scope_counts=dict(collections.Counter(r['market_scope'] for r in rows)),flag_counts=dict(collections.Counter(f for r in rows for f in r['quality_flag'].split(';'))))
 return rows,sorted(meta,key=lambda r:r['snapshot_sha256']),qa

def main():
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=3,type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();rows,meta,qa=build(a.archives);a.out.mkdir(parents=True,exist_ok=False);save(a.out/'unrae_r14_cells.csv',FIELDS,rows);save(a.out/'unrae_r14_snapshots.csv',META,meta);jwrite(a.out/'unrae_r14_qa.json',qa);print('UNRAE_R14_NORMALIZATION_PASS',len(rows),len(meta),len(qa['checks']),len(qa['failed_checks']),qa['grouped_checksums']);print({f.name:digest(f) for f in sorted(a.out.iterdir())})
if __name__=='__main__':main()
