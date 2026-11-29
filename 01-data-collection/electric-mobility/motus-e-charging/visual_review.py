#!/usr/bin/env python3
"""Selected quantitative source review: exact printed cells, no map-color inference.
Image transcriptions are reviewer-entered; PDF table tokens independently checked
against the embedded text. All source objects resolved by immutable hash prefix.
"""
import argparse,collections,csv,io,json,re,zipfile
from pathlib import Path
from decimal import Decimal as D
from profile_r2 import REGIONS,write,sha,require,BASE,R2
# For compact reviewed fixtures, numbers are printed Italian count strings unless
# marked as decimals/percent. The source locator identifies the actual table/figure.
def run(archives,out):
 import fitz
 out.mkdir(parents=True,exist_ok=False);objs={};refs={}
 for archive,h in zip(archives,(BASE,R2)):
  import hashlib
  with archive.open('rb') as f:require(hashlib.file_digest(f,'sha256').hexdigest()==h,'archive hash')
  with zipfile.ZipFile(archive) as z:
   for r in json.loads(z.read('manifest.json'))['references']:
    if r['kind']=='asset':
     b=z.read(r['path']);require(sha(b)==r['sha256'],'object hash');objs[r['sha256']]=b;refs.setdefault(r['sha256'],r)
 def locate(prefix):
  a=[h for h in objs if h.startswith(prefix)];require(len(a)==1,'source prefix '+prefix);return a[0]
 def pdf(prefix,page):
  h=locate(prefix)
  with fitz.open(stream=objs[h],filetype='pdf') as doc:return doc[page-1].get_text()
 rows=[];checks=[]
 def add(pre,section,r,c,period,geo,metric,label,token,unit='points',flag='',method='manual_visual',freq='reference_month'):
  h=locate(pre);v=D(token.replace('.','').replace(',','.').replace('%','').replace('+','')) if unit!='percent_dot' else D(token.replace('%',''))
  rows.append(dict(snapshot_sha256=h,source_url=refs[h]['url'],section=section,row_no=r,column_no=c,period_label=period,frequency=freq,geography=geo,metric=metric,unit='percent' if unit=='percent_dot' else unit,series_label=label,original_value=token,value=str(v),quality_flag=flag,method=method))
 def fmt(n):return f'{n:,}'.replace(',','.')
 def counts(pre,page,period,values):
  text=pdf(pre,page);norm=re.sub(r'\s+',' ',text)
  for i,(metric,label,token,unit,flag) in enumerate(values,1):
   require(re.search(r'(?<![\d.])'+re.escape(token)+r'(?![\d.])',norm),'PDF token absent '+pre+':'+str(page)+':'+token)
   add(pre,f'pdf_page:{page}/selected_text',i,1,period,'Italia',metric,label,token,unit,flag,'pdf_text_verified')
 def regional_table(pre,page,period):
  text=pdf(pre,page);tokens=[x.strip() for x in text.splitlines() if x.strip()];start=tokens.index('Abruzzo');labels=REGIONS+["TOT"];colnames=['Installato AC','Attivato AC','Installato DC','Attivato DC'];data=[]
  for i,g in enumerate(labels):
   chunk=tokens[start+5*i:start+5*i+5];require(len(chunk)==5 and chunk[0].replace('’',"'").lower()==g.replace('’',"'").lower(),'regional row '+str(chunk));require(all(re.fullmatch(r'\d[\d.]*',x) for x in chunk[1:]),'regional numeric');data.append([int(x.replace('.','')) for x in chunk[1:]])
   for j,t in enumerate(chunk[1:],1):add(pre,f'pdf_page:{page}/regional_table',i+1,j,period,'Italia' if g=='TOT' else g,('installed_public_points_by_current' if j in (1,3) else 'active_public_points_by_current'),colnames[j-1],t,flag='published_total' if g=='TOT' else '',method='pdf_table_text_visual_verified')
  for j,n in enumerate(colnames):checks.append(dict(check='regional_column_sum',source=pre,period=period,label=n,reported=data[-1][j],calculated=sum(a[j] for a in data[:-1]),residual=data[-1][j]-sum(a[j] for a in data[:-1])))
  return data[-1]
 def city_table(pre,page,period,n):
  t=[x.strip() for x in pdf(pre,page).splitlines() if x.strip()];start=t.index('Roma',t.index('Città'));metrics=[('population_as_reported','people'),('active_public_points' if period=='2024-12' else 'public_points_as_reported','points'),('territory_area','km2'),('points_per_thousand_people','points_per_1000_people'),('points_per_km2','points_per_km2')];cities=['Roma','Milano','Napoli','Torino','Palermo','Genova','Bologna','Firenze','Bari','Catania'][:n]
  for i,g in enumerate(cities):
   chunk=t[start+i*6:start+i*6+6];require(len(chunk)==6 and chunk[0]==g,'city row '+str(chunk));require(all(re.fullmatch(r'\d[\d.,]*',x) for x in chunk[1:]),'city tokens')
   for j,(metric,unit) in enumerate(metrics,1):add(pre,f'pdf_page:{page}/city_table',i+1,j,period,g,metric,metric,chunk[j],unit,'city;activation_basis_unresolved' if period=='2025-12' and j==2 else 'city;as_reported','pdf_table_text_verified')
   pop,points,area,popratio,arearatio=[D(x.replace('.','').replace(',','.')) for x in chunk[1:]]
   for key,reported,calc in [('per_1000',popratio,points*1000/pop),('per_km2',arearatio,points/area)]:checks.append(dict(check='city_density_rounding',source=pre,period=period,label=g+' '+key,reported=str(reported),calculated=str(calc),within_display_rounding=abs(reported-calc)<=D('0.05001') if period=='2024-12' else abs(reported-calc)<=D('0.00501')))
 # Annual national counts printed in the report text; dates are not inferred from filenames.
 counts('7da39818511f',3,'2020-02', [('installed_public_points','punti di ricarica','13721','points','conflicting_reference_month_Jan_Feb'),('installed_public_stations','stazioni','7203','stations','conflicting_reference_month_Jan_Feb')])
 counts('7da39818511f',6,'2020-01', [('installed_public_points','punti di ricarica','13721','points','conflicting_reference_month_Jan_Feb'),('installed_public_stations','stazioni','7203','stations','conflicting_reference_month_Jan_Feb')])
 counts('7da39818511f',3,'2019-09', [('installed_public_points','punti di ricarica','10647','points',''),('installed_public_stations','infrastrutture','5246','stations','')]) if False else None
 # Separate section for historical 2019 cells on the same physical page.
 for j,(metric,t,unit) in enumerate([('installed_public_points','10647','points'),('installed_public_stations','5246','stations')],1):
  require(t in pdf('7da39818511f',3),'historical token');add('7da39818511f','pdf_page:3/historical_comparison',1,j,'2019-09','Italia',metric,metric,t,unit,method='pdf_text_verified')
 counts('43a31d34d2b1',7,'2020-12',[('installed_public_points','punti di ricarica','19.324','points',''),('installed_public_stations','stazioni','9.709','stations',''),('unusable_infrastructure_share','circa 21%','21%','percent','approximate;infrastructure_denominator')])
 counts('e8231848db4b',9,'2021-12',[('installed_public_points','punti di ricarica','26.024','points',''),('installed_public_stations','infrastrutture','13.233','stations','conflicts_13223'),('public_locations','location','10.503','locations','')])
 counts('906b2b90bca4',11,'2022-12',[('installed_public_points','punti di ricarica','36.772','points',''),('installed_public_stations','infrastrutture','19.334','stations',''),('public_locations','location','14.048','locations','')])
 counts('906b2b90bca4',15,'2022-12',[('motorway_installed_points','in autostrada','496','points','')])
 counts('49813af86da7',5,'2023-12',[('installed_public_points','punti di ricarica','50.678','points',''),('installed_public_stations','stazioni','26.997','stations',''),('public_pools','pool','17.537','pools',''),('pools_with_dc_high_power','pool DC','3.829','pools','')])
 counts('c6b20bed788d',5,'2024-12',[('installed_public_points','punti installati','64.391','points',''),('installed_public_stations','stazioni','33.414','stations',''),('public_locations','location','22.054','locations',''),('locations_with_fast_dc','location DC','6.071','locations',''),('active_public_points','punti attivi','54.093','points','')])
 counts('c6b20bed788d',9,'2024-12',[('motorway_active_points','attivi in aree di servizio','1.044','points',''),('motorway_pending_points','in corso di connessione','43','points',''),('motorway_service_areas_covered','aree di servizio','167','areas',''),('motorway_active_within_3km','punti attivi entro 3 km','3.447','points','')])
 counts('5aaba67c57a7',9,'2025-12',[('installed_public_points','punti installati','73.047','points',''),('installed_public_stations','stazioni','38.854','stations',''),('public_locations','location','24.187','locations',''),('locations_with_fast_dc','location DC','7.947','locations',''),('active_public_points','punti attivi','62.145','points','')])
 counts('5aaba67c57a7',12,'2025-12',[('motorway_points_as_reported','punti in stazioni di rifornimento','1.374','points','activation_basis_unresolved'),('motorway_pending_points','in attivazione','43','points',''),('motorway_active_within_3km','punti attivi entro 3 km','4.170','points','')])
 # 2022 Fig. 5: explicit numerals printed on map, visual transcription, not inferred from color.
 vals=[832,259,652,1184,3460,1292,3584,1078,5971,1046,175,3848,1332,1275,1618,2726,1351,712,537,3840]
 for i,(g,v) in enumerate(zip(REGIONS,vals),1):add('906b2b90bca4','pdf_page:18/figure_5',i,1,'2022-12',g,'installed_public_points','Figura 5',fmt(v))
 checks.append(dict(check='regional_map_sum',period='2022-12',reported=36772,calculated=sum(vals),residual=36772-sum(vals)))
 # Only five regional numerals are printed in the 2023 public summary; no color estimates.
 for i,(g,t) in enumerate([('Lombardia','9.395'),('Piemonte','5.169'),('Veneto','4.914'),('Lazio','4.659'),('Emilia-Romagna','4.253'),('Roma','3.588'),('Milano','2.883'),('Napoli','2.652')],1):
  require(t in pdf('49813af86da7',6),'PDF top value');add('49813af86da7','pdf_page:6/territorial_text',i,1,'2023-12',g,'installed_public_points','region' if i<=5 else 'city',t,flag='region' if i<=5 else 'city;as_reported',method='pdf_text_verified')
 counts('49813af86da7',6,'2023-12',[('motorway_installed_points','punti in aree di servizio','932','points','')])
 # Compare 2024/25 regional totals with headline, retaining source discrepancies.
 for pre,page,p,head,active in [('c6b20bed788d',14,'2024-12',64391,54093),('5aaba67c57a7',23,'2025-12',73047,62145)]:
  t=regional_table(pre,page,p)
  for label,c,expected in [('installed',t[0]+t[2],head),('active',t[1]+t[3],active)]:checks.append(dict(check='regional_printed_totals_vs_headline',period=p,label=label,reported=expected,calculated=c,residual=expected-c))
 # 2024 power table. Printed labels/bounds retained exactly at class level.
 power=[('Slow AC | P < 7,4 kW','4.945','4.909'),('Medium-speed AC | 7,4 kW ≤ P ≤ 22 kW','44.231','38.433'),('Fast AC | P > 22 kW','1.177','1.122'),('Slow DC | P < 50 kW','171','130'),('Fast DC | 50 kW ≤ P < 150 kW','9.991','6.316'),('Ultra-fast DC Level 1 | 150 kW ≤ P < 350 kW','3.437','2.814'),('Ultra-fast DC Level 2 | P ≥ 350 kW','439','369'),('Totale','64.391','54.093')]
 native=' '.join(pdf('c6b20bed788d',6).split())
 for i,(l,v,w) in enumerate(power,1):
  require(v+' '+w in native,'power table text pair '+v)
  for j,t in enumerate((v,w),1):add('c6b20bed788d','pdf_page:6/power_table',i,j,'2024-12','Italia','installed_points_power_class' if j==1 else 'active_points_power_class',l,t,method='pdf_table_text_visual_verified')
 for j in (1,2):checks.append(dict(check='power_class_sum',period='2024-12',label=['installed','active'][j-1],reported=int(power[-1][j].replace('.','')),calculated=sum(int(x[j].replace('.','')) for x in power[:-1]),residual=int(power[-1][j].replace('.',''))-sum(int(x[j].replace('.','')) for x in power[:-1])))
 city_table('c6b20bed788d',16,'2024-12',9);city_table('5aaba67c57a7',25,'2025-12',10)
 # Early original regional images. Reference month from matching contemporaneous national totals, not file name.
 old=[('fec558e6b749','2019-09',5246,10647,[136,55,195,114,492,49,524,274,746,98,49,496,276,192,263,640,171,148,38,290],[272,110,390,228,988,98,1011,537,1730,194,98,992,552,384,525,1231,355,296,76,580]),('6d5ba3b08a7d','2020-01/02',7203,13721,[167,55,198,141,702,104,625,228,1173,156,56,669,319,214,340,763,417,198,62,615],[314,109,396,274,1311,183,1179,425,2467,297,106,1330,617,413,650,1420,630,364,109,1130]),('de7e2682b836','2020-05',7462,14302,[167,55,199,149,730,117,639,229,1231,167,56,697,322,215,340,765,431,198,76,679],[314,109,399,285,1373,211,1229,428,2623,316,106,1395,620,414,650,1426,652,364,142,1246]),('fa91033c5c78','2021-03',10531,20757,[246,88,231,309,1039,208,1034,308,1653,261,58,1115,415,320,444,933,464,266,172,971],[482,166,457,593,2013,416,2005,598,3555,514,116,2216,810,638,873,1783,777,524,344,1877])]
 for pre,p,nst,npt,st,pt in old:
  for i,(g,x,y) in enumerate(zip(REGIONS,st,pt),1):
   for j,(metric,v,unit) in enumerate([('installed_public_stations',x,'stations'),('installed_public_points',y,'points')],1):add(pre,'image/regional_table',i,j,p,g,metric,'TOTALE INFRASTRUTTURE' if j==1 else 'TOTALE PUNTI DI RICARICA',fmt(v),unit,'reference_inferred_from_matching_national_total;not_filename',freq='reference_inferred')
  for l,reported,values in [('stations',nst,st),('points',npt,pt)]:checks.append(dict(check='early_visual_regional_sum',period=p,label=l,reported=reported,calculated=sum(values),residual=reported-sum(values)))
 # Main infographic blocks. The three early residuals exactly equal printed unknown-power footnotes.
 info=[('3f99c5acb217','2022-12',36772,32046,1774,2650,302,None,58,22,20),('7372be13d395','2023-06',45210,39759,2233,3045,173,657,None,None,None),('386643651aae','2023-09',47228,41144,2375,3396,313,851,56,21,23),('da9b0c9fec4a','2023-12',50678,43564,4579,2535,None,932,58,19,23),('b5fc2318f94e','2024-03',54164,45126,6017,3021,None,942,58,20,22),('b93fd2a89c95','2024-06',56992,46554,7154,3284,None,963,58,20,22),('1ba12905aa06','2024-09',60339,48237,8536,3566,None,1057,58,20,22),('35386a7f7a31','2024-12',64391,50524,9991,3876,None,1087,57,20,23),('563f120dbe54','2025-03',65992,50931,10831,4230,None,1108,57,20,23),('3b31c155611e','2025-03',65992,50931,10831,4230,None,1108,57,20,23),('807f6654671e','2025-06',67561,52106,11002,4453,None,1159,57,20,23),('b14273c2a3e6','2025-09',70272,53243,12171,4858,None,None,57,20,23),('bcdfe7040257','2025-12',73047,53756,13404,5887,None,1374,59,19,22),('f22a972540a4','2026-03',78253,55902,15408,6943,None,1461,59,19,22),('b5d1f880896e','2026-06',84564,60359,17432,6773,None,1516,60,19,21),('ff057f8f4126','2026-09',88368,63494,17967,6907,None,1569,60,19,21)]
 for pre,p,total,low,mid,high,unknown,motor,n,c,s in info:
  labels=['Potenza ≤ 43 kW (AC)','Potenza tra 44 e 99 kW (DC)','Potenza ≥ 100 kW (DC)'] if p<'2023-12' else ['Potenza < 50 kW','Potenza tra 50 kW e 149 kW','Potenza ≥ 150 kW']
  add(pre,'image/headline',1,1,p,'Italia','installed_public_points','punti di ricarica a uso pubblico',fmt(total))
  for j,(label,v) in enumerate(zip(labels,[low,mid,high]),1):add(pre,'image/power_classes',1,j,p,'Italia','installed_points_power_class',label,fmt(v))
  if unknown is not None:add(pre,'image/power_classes',1,4,p,'Italia','installed_points_power_class','potenza non specificata (footnote)',fmt(unknown))
  checks.append(dict(check='infographic_power_sum',period=p,source=pre,reported=total,calculated=low+mid+high+(unknown or 0),residual=total-low-mid-high-(unknown or 0)))
  if motor is not None:add(pre,'image/motorway',1,1,p,'Italia','motorway_points_as_reported','punti di ricarica in autostrada',fmt(motor),flag='activation_basis_as_reported')
  if n is not None:
   for i,(g,v) in enumerate(zip(['Nord Italia','Centro Italia','Sud Italia e Isole'],[n,c,s]),1):add(pre,'image/macroarea',i,1,p,g,'installed_public_points_share','dei punti totali',str(v)+'%','percent')
 require(len({(r['snapshot_sha256'],r['section'],r['row_no'],r['column_no']) for r in rows})==len(rows),'duplicate physical locator')
 write(out/'visual_observations.csv',rows);summary=dict(positions=len(rows),source_objects=len({r['snapshot_sha256'] for r in rows}),sections=len({(r['snapshot_sha256'],r['section']) for r in rows}),methods=dict(collections.Counter(r['method'] for r in rows)),checks=checks,hashes={'visual_observations.csv':sha((out/'visual_observations.csv').read_bytes())})
 (out/'visual_review.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in summary.items() if k!='checks'},ensure_ascii=False));print('CHECKS',len(checks),'RESIDUALS',[x for x in checks if x.get('residual',0)!=0 or x.get('within_display_rounding') is False])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=2,type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.archives,a.out)
