#!/usr/bin/env python3
"""Frozen manual transcription of nine previously textless 2013 panels; two identical image variants. No pixel inference."""
import argparse,collections,json,zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
from normalize_unrae_r9 import PIN,SID,FIELDS,META,req,sha,digest,save,jwrite
DOCS=('06fe8d535622ddf361a1615a7e3cc38b775a6e444d833391ca9ffdf3139c0992','1c68bb732098cf52981f445c0e0968e39cd841b2f1a162d6369c07b4b0ee6b87')
PAGES=(17,21,22,23,28,35,38,40,41)
FLAG='manual_visual_printed_label;panel_region_bbox;identical_panel_variant'
# Each cell spec: page, row, col, heading, scope, label, parent, metric, year, end month, comparison, role, literal token, additional flag.
def specs():
 s=[]
 def add(p,r,c,h,scope,lab,par,metric,y,t,month=12,comp=None,role='category',flag=''):
  s.append((p,r,c,h,scope,lab,par,'r12_'+metric,y,month,comp,role,t,flag))
 h='Le immatricolazioni per sesso acquirente (quote %)'
 for i,(y,a,b) in enumerate([(2005,'36,6','63,4'),(2012,'40,4','59,6'),(2013,'40,2','59,8')],1):
  for j,(lab,t) in enumerate([('DONNE',a),('UOMINI',b)],1):add(17,i,j,h,'r12_buyer_sex',lab,None,'buyer_sex_share_pct',y,t)
 for p,h,scope,rr in [(21,'Regioni','r12_region_rank',[('TOSCANA','1','12,3'),('PIEMONTE','2','9,2'),('EMILIA ROMAGNA','3','-1,1'),('BASILICATA','4','-3,4'),('PUGLIA','5','-4,0'),('CAMPANIA','16','-11,1'),('TRENTINO ALTO ADIGE','17','-11,8'),('SICILIA','18','-14,0'),('LAZIO','19','-15,9'),("VALLE D'AOSTA",'20','-77,5')]),(22,'Province','r12_province_rank',[('FIRENZE','1','53,7'),('TORINO','2','18,2'),('REGGIO EMILIA','3','17,1'),('BOLZANO','4','13,7'),('MATERA','5','6,1'),('SONDRIO','106','-19,1'),('TRAPANI','107','-21,1'),('TERNI','108','-21,2'),('TRENTO','109','-38,1'),('AOSTA','110','-77,5')])]:
  for i,(lab,rank,v) in enumerate(rr,1):
   par='Top 5' if i<=5 else 'Bottom 5';add(p,i,1,h,scope,lab,par,'geographic_rank',2013,rank,comp=2012,flag='extreme_rank_only');add(p,i,2,h,scope,lab,par,'geographic_change_pct',2013,v,comp=2012,flag='extreme_rank_only')
 h='Immatricolazioni di autovetture a privati per sesso/area geografica (quote %)'
 for i,(lab,ts) in enumerate([('Nord Ovest','35,9 64,1 38,5 61,5'),('Nord Est','38,1 61,9 41,3 58,7'),('Centro','38,7 61,3 42,3 57,7'),('Sud','33,7 66,3 38,0 62,0'),('Isole','35,2 64,8 41,5 58,5'),('Totale','36,6 63,4 40,2 59,8')],1):
  for j,t in enumerate(ts.split(),1):add(23,i,j,h,'r12_private_buyer_area','donne' if j%2 else 'uomini',lab,'private_buyer_area_sex_share_pct',2005 if j<=2 else 2013,t,role='total' if lab=='Totale' else 'category')
 h='Carrozzerie'
 for i,(lab,ts) in enumerate([('Berlina','1.261.062 1.044.952 840.513 773.828'),('Crossover','80.779 122.489 119.609 141.442'),('Fuoristrada','160.697 159.238 126.003 100.774'),('Monovolume piccolo','93.263 85.872 73.530 94.567'),('Station wagon','154.169 152.349 107.353 88.573'),('Monovolumen compatto','106.161 97.372 78.684 59.290'),('Multispazio','38.072 30.530 23.583 20.668'),('Coupè','49.233 39.681 22.250 15.387'),('Cabrio e Spider','20.220 15.717 11.541 10.146'),('Monovolume grande','11.070 11.469 8.684 6.034'),('Totale','1.974.726 1.759.669 1.411.750 1.310.709')],1):
  for j,t in enumerate(ts.split(),1):add(28,i,j,h,'r12_body_unrae_method',lab,None,'body_registration_count',2009+j,t,role='total' if lab=='Totale' else 'category',flag='unrae_commercial_body_method')
 for i,(lab,ts) in enumerate([('da privato a privato','56,5 57,4'),('da società a privato','38,6 38,4'),('da società a società','3,1 2,8'),('altri','1,8 1,4')],1):
  for j,t in enumerate(ts.split(),1):add(35,i,j,'Il mercato dell’usato per contraente','r12_used_counterparty',lab,None,'used_counterparty_share_pct',2011+j,t,flag='provisional' if j==2 else '')
 for i,(lab,ts) in enumerate([('0-1 anno','7,2 8,7 7,0'),('2-5 anni','13,9 16,6 14,6'),('6-10 anni','42,7 37,6 35,6'),('oltre 10 anni','36,2 37,1 42,8')],1):
  for j,t in enumerate(ts.split(),1):add(38,i,j,'Esportazioni di autovetture: anzianità','r12_export_age',lab,None,'export_age_share_pct',2010+j,t,month=9 if j==3 else 12,flag='provisional;jan_sep' if j==3 else '')
 for i,(lab,ts,chg) in enumerate([('privati','20,77 15,96 15,03','-27,6%'),('società','7,13 5,6 5,07','-28,9%'),('noleggio','5,41 5,05 4,45','-17,7%')],1):
  for j,t in enumerate(ts.split(),1):add(40,i,j,'Giro d’affari per canale di vendita','r12_turnover_channel',lab,None,'turnover_eur_billion',2010+j,t,flag='actual_customer_price')
  add(40,i,4,'Giro d’affari per canale di vendita','r12_turnover_channel',lab,None,'turnover_change_pct',2013,chg,comp=2011,flag='actual_customer_price')
 for i,(lab,a,b,c) in enumerate([('Prestiti personali','11.80','34,5','- 10,3%'),('Finanziamenti finalizzati per Autoveicoli e motocicli','7.03','20,5','- 6,5%'),('di cui auto nuove','4.36','12,8','- 6,9%'),('Carte rateali/opzione','9.46','27,7','- 1,6%'),('Cessione del quinto','3.23','9,4','+ 2,4%'),('Altri prestiti finalizzati','2.67','7,8','- 4,0%'),('Totale','34.19','100,0','- 5,6%')],1):
  for j,(metric,t) in enumerate([('consumer_credit_funded_eur_billion',a),('consumer_credit_funded_share_pct',b),('consumer_credit_funded_yoy_pct',c)],1):add(41,i,j,'Credito al consumo – flussi finanziati (9 mesi 2013); Fonte: Osservatorio Assofin','r12_assofin_credit',lab,'Finanziamenti finalizzati per Autoveicoli e motocicli' if i==3 else None,metric,2013,t,month=9,comp=2012 if j==3 else None,role='subset' if i==3 else 'total' if i==7 else 'category',flag='jan_sep;assofin_funded_flows')
 return s

def num(p,c,t):
 t=t.replace(' ','').rstrip('%')
 return D(t if p==41 and c==1 else t.replace('.','').replace(',','.'))
def records(h,panels):
 rows=[]
 for p,r,c,heading,scope,lab,par,metric,y,month,comp,role,t,flag in specs():
  table=f'r12_panel_{p}';value=num(p,c,t);cid=sha(json.dumps([h,p,table,r,c],separators=(',',':')).encode());bbox=panels[p]['bbox'];rows.append(dict(zip(FIELDS,(SID,h,cid,'annual',p,table,r,c,'IT',scope,heading,lab,role,par,metric,f'{y}-01-01',f'{y}-09-30' if month==9 else f'{y}-12-31',None,2013,comp,t,'numeric',str(value),json.dumps(bbox,separators=(',',':')),FLAG+(';' +flag if flag else '')))))
 return rows

def check(rows):
 idx={(r['page'],r['row_no'],r['column_no']):D(r['value']) for r in rows};out=[]
 def v(p,r,c):return idx[p,r,c]
 def test(p,label,actual,expected,tol=D(0)):
  out.append(dict(page=p,check=label,actual=str(actual),expected=str(expected),tolerance=str(tol),passed=abs(actual-expected)<=tol))
 for r in range(1,4):test(17,f'share_{r}',v(17,r,1)+v(17,r,2),D(100),D('.1'))
 for r in range(1,7):
  for c in [1,3]:test(23,f'share_{r}_{c}',v(23,r,c)+v(23,r,c+1),D(100),D('.1'))
 for c in range(1,5):test(28,f'body_total_{c}',sum(v(28,r,c) for r in range(1,11)),v(28,11,c))
 for p,n in [(35,2),(38,3)]:
  for c in range(1,n+1):test(p,f'share_{c}',sum(v(p,r,c) for r in range(1,5)),D(100),D('.2'))
 for r in range(1,4):
  # Rounded turnover inputs and displayed change; interval, not exact implied ratio.
  a,b=v(40,r,1),v(40,r,3);t=v(40,r,4);lo=((b-D('.005'))/(a+D('.005'))-1)*100;hi=((b+D('.005'))/(a-D('.005'))-1)*100;out.append(dict(page=40,check=f'change_{r}',actual=str(t),expected_interval=[str(lo),str(hi)],passed=t+D('.05')>=lo and t-D('.05')<=hi))
 for c in [1,2]:test(41,f'total_{c}',sum(v(41,r,c) for r in (1,2,4,5,6)),v(41,7,c),D('.03') if c==1 else D('.3'))
 for p in [21,22]:
  for r in range(1,10):out.append(dict(page=p,check=f'rank_order_{r}',passed=v(p,r,1)<v(p,r+1,1) and v(p,r,2)>=v(p,r+1,2)))
 return out

def build(archive):
 req(digest(archive)==PIN and fitz.VersionBind=='1.26.7','source pin/version');rows=[];allpanels={};checks=[]
 with zipfile.ZipFile(archive) as z:
  mf=json.loads(z.read('review_manifest.json'));req(z.testzip() is None and len(mf)==31 and set(z.namelist())=={x['path'] for x in mf}|{'review_manifest.json'},'archive inventory')
  for x in mf:
   b=z.read(x['path']);req(len(b)==x['bytes'] and sha(b)==x['sha256'],'archive member')
  for h in DOCS:
   b=z.read('supplementary_pdfs/'+h+'.pdf');req(sha(b)==h,'PDF identity');panels={}
   with fitz.open(stream=b,filetype='pdf') as doc:
    req(len(doc)==54,'page census')
    for p in PAGES:
     pg=doc[p-1];req(not pg.get_text().strip(),'expected textless');ii=sorted(pg.get_image_info(xrefs=True),key=lambda i:i['bbox'][1]);req(len(ii)==2 and all(i['xref']>0 for i in ii),'image parts');bbox=[round(min(i['bbox'][k] for i in ii) if k<2 else max(i['bbox'][k] for i in ii),3) for k in range(4)];panels[p]={'bbox':bbox,'parts':[{'decoded_md5':i['digest'].hex(),'width':i['width'],'height':i['height'],'bbox':[round(v,3) for v in i['bbox']]} for i in ii]}
   rr=records(h,panels);rows+=rr;checks.extend(dict(snapshot_sha256=h,**x) for x in check(rr));allpanels[h]=panels
 req(allpanels[DOCS[0]]==allpanels[DOCS[1]],'identical panel image variants');req(len(rows)==len({r['cell_id'] for r in rows})==334,'row census');qa=dict(scope='manual visual transcription of printed labels; no independent pixel interpretation',positions=len(rows),documents=2,panels=allpanels,checks=checks,failed_checks=[x for x in checks if not x['passed']],grouped_checksums=len({(r['source_snapshot_sha256'],r['table_key'],r['metric']) for r in rows}),metric_counts=dict(collections.Counter(r['metric'] for r in rows)),new_snapshots=0)
 return rows,[],qa

def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();rows,meta,qa=build(a.archive);a.out.mkdir(parents=True,exist_ok=False);save(a.out/'unrae_r12_cells.csv',FIELDS,rows);save(a.out/'unrae_r12_snapshots.csv',META,meta);jwrite(a.out/'unrae_r12_qa.json',qa);print('UNRAE_R12_NORMALIZATION_PASS',len(rows),len(meta),len(qa['checks']),len(qa['failed_checks']),qa['grouped_checksums']);print({f.name:digest(f) for f in sorted(a.out.iterdir())})
if __name__=='__main__':main()
