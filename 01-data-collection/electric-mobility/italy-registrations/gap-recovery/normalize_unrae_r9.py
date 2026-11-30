#!/usr/bin/env python3
"""Frozen native cells: UNRAE press tables 2018/2020 and December 2024 infographic."""
import argparse,calendar,collections,csv,hashlib,json,re,zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
PIN='2bd443b0180fc80096513ed924c90604b1523b4fdf68ce94b1b37b03fa568f3b'
SID='ELECTRIC_MOBILITY__ITALY_REGISTRATIONS'
FIELDS='source_id source_snapshot_sha256 cell_id family page table_key row_no column_no geo market_scope source_heading label role parent_label metric period_start period_end report_month report_year comparison_year original_token cell_state value bbox quality_flag'.split()
META='source_id snapshot_sha256 archive_sha256 archive_name member_path url published_date retrieved_at publication_date_status'.split()
NUM=re.compile(r'[+-]?\d+(?:\.\d{3})*(?:,\d+)?%?')
def req(x,msg):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def cx(w):return (w[0]+w[2])/2
def cy(w):return (w[1]+w[3])/2
def val(w):return D(w[4].rstrip('%').replace('.','').replace(',','.'))
def save(p,fields,rows):
 with p.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def jwrite(p,x):p.write_bytes((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();req(digest(a.archive)==PIN and fitz.VersionBind=='1.26.7','source pin/version');a.out.mkdir(parents=True,exist_ok=False)
 facts=[];meta=[];checks=[];seen=set();matrix={};dedups=0
 def check(kind,context,actual,expected,tol=D(0)):
  checks.append(dict(kind=kind,context=context,actual=str(actual),expected=str(expected),tolerance=str(tol),passed=abs(actual-expected)<=tol))
 with zipfile.ZipFile(a.archive) as z:
  mf=json.loads(z.read('review_manifest.json'));req(z.testzip() is None and len(mf)==31 and set(z.namelist())=={x['path'] for x in mf}|{'review_manifest.json'},'archive inventory')
  for x in mf:
   b=z.read(x['path']);req(len(b)==x['bytes'] and sha(b)==x['sha256'],'archive member '+x['path'])
  inventory=json.loads(z.read('document_inventory.json'));req(len(inventory)==221,'document census')
  def open_doc(pref):
   matches=[m for m in inventory if m['sha256'].startswith(pref)];req(len(matches)==1,'prefix');m=matches[0];h=m['sha256'];b=z.read('supplementary_pdfs/'+h+'.pdf');req(sha(b)==h and len(b)==m['bytes'] and not m['used_in_s09'],'source identity');req(m['publication_date_status']=='official_article_unique' and m['published_date'],'date');meta.append(dict(zip(META,[SID,h,m['archive_sha256'],m['archive_name'],m['member_path'],m['url'],m['published_date'],m['retrieved_at'],m['publication_date_status']])));return h,fitz.open(stream=b,filetype='pdf')
  def select(pg,y,lo=0,hi=595,tol=1.5):
   return sorted([w for w in pg.get_text('words') if lo<cx(w)<hi and abs(cy(w)-y)<tol and NUM.fullmatch(w[4])],key=cx)
  def one(pg,x,y,token=None,tol=2):
   nonlocal dedups
   ww=[w for w in pg.get_text('words') if abs(cx(w)-x)<tol and abs(cy(w)-y)<tol and NUM.fullmatch(w[4]) and (token is None or w[4]==token)]
   req(ww and len({tuple(round(v,3) for v in w[:4])+(w[4],) for w in ww})==1,('token coordinate',pg.number+1,x,y,ww));dedups+=len(ww)-1;return ww[0]
  def add(h,pg,table,row,col,scope,heading,label,metric,w,start,end,year,month=None,comparison=None,role='category',parent=None,flag='printed_native_token'):
   req(tuple(w[:5]) in {tuple(v[:5]) for v in pg.get_text('words')},'token readback');bbox=tuple(round(q,3) for q in w[:4]);physical=(h,pg.number+1,bbox,w[4]);req(physical not in seen,'duplicate rendered token');seen.add(physical);v=val(w);req(v>=0 or metric.endswith('_change_pct'),'negative level');cid=sha(json.dumps([h,pg.number+1,table,row,col],separators=(',',':')).encode());facts.append(dict(zip(FIELDS,(SID,h,cid,'indexed' if month else 'annual',pg.number+1,table,row,col,'IT',scope,heading,label,role,parent,metric,start,end,month,year,comparison,w[4],'numeric',str(v),json.dumps(bbox,separators=(',',':')),flag))));return v
  # 2018: stock of self-registrations, not total circulating fleet.
  h,doc=open_doc('a3c53c4e');pg=doc[2];labels=['DIESEL','BENZINA','GPL','IBRIDA:','di cui Benzina+Elettrica','di cui Diesel+Elettrica','METANO','ELETTRICA','TOTALE'];vals=[]
  for i,(y,label) in enumerate(zip([417.2,439.6,462.3,486.3,512.8,539.1,562.5,584.8,607.3],labels),1):
   ww=select(pg,y,300,500);req(len(ww)==2,'2018 row');role='subcategory' if i in (5,6) else 'market_total' if i==9 else 'category';vs=[add(h,pg,'press_self_registration_stock',i,j,'press_self_registration_stock','Stock autoimmatricolazioni al 31/08/2018',label,metric,w,'2018-08-31','2018-08-31',2018,role=role,parent='IBRIDA:' if role=='subcategory' else None) for j,(metric,w) in enumerate(zip(['self_registration_stock_count','self_registration_stock_share_pct'],ww),1)];vals.append(vs)
  check('count_total','2018 stock',sum(vals[i][0] for i in [0,1,2,3,6,7]),vals[8][0]);check('count_subtotal','2018 hybrid',vals[4][0]+vals[5][0],vals[3][0]);
  for i in range(9):check('share_rounding','2018 '+labels[i],vals[i][1],vals[i][0]/vals[-1][0]*100,D('.05'))
  doc.close()
  # 2020: 4 tables of CO2 band x channel, count and printed YoY. Preserve all subtotals.
  bands=['fino a 20','21-60','61-90','91-110','tot. fino a 110','111-160','161-175','176-200','201-250','oltre 250','tot. > 160','Totale'];channels=['Privati','Noleggio','Società','Totale']
  for pref,m,ys in [('d4a72683',11,[[319.5,332.7,345.9,359.1,372.3,390.9,408.9,422.1,435.3,448.5,461.7,482.1],[534.5,547.7,560.9,574.1,587.3,605.9,622.7,635.9,649.1,662.4,675.6,694.2]]),('91cead0d',12,[[359.8,373,386.2,399.4,412.5,438.9,465.4,478.6,491.8,505,518.1,544.5],[607.3,620.5,633.7,646.9,659.9,686.3,712.8,726,739.2,752.4,765.5,791.9]])]:
   h,doc=open_doc(pref);pg=doc[1];month=f'2020-{m:02d}-01';end=f'2020-{m:02d}-{calendar.monthrange(2020,m)[1]}';
   for k,yy in enumerate(ys):
    start='2020-01-01' if k else month;table='press_co2_channel_ytd' if k else 'press_co2_channel_month';vs=[]
    for i,(y,band) in enumerate(zip(yy,bands),1):
     words=select(pg,y,120,590);req(len(words)==8,('2020 row',pref,k,i,words));row=[]
     for j,w in enumerate(words,1):
      channel=channels[(j-1)%4];role='overlap_aggregate' if i in (5,11) else 'market_total' if i==12 and channel=='Totale' else 'channel_total' if i==12 else 'category';metric='press_co2_channel_count' if j<=4 else 'press_co2_channel_change_pct';row.append(add(h,pg,table,i,j,'press_co2_channel_as_reported','IMMATRICOLAZIONI PER FASCE DI CO2 (g/km); protocol unspecified',band,metric,w,start,end,2020,month,2019 if j>4 else None,role,channel,'printed_table;protocol_unspecified'))
     vs.append(row);check('channel_total',f'{m}/{k}/{band}',sum(row[:3]),row[3])
    for j in range(4):
     check('band_subtotal',f'{m}/{k}/<=110/{j}',sum(vs[i][j] for i in range(4)),vs[4][j]);check('band_subtotal',f'{m}/{k}/>160/{j}',sum(vs[i][j] for i in range(6,10)),vs[10][j]);check('band_total',f'{m}/{k}/{j}',sum(vs[i][j] for i in [4,5,10]),vs[11][j])
    matrix[m,k]=vs
   doc.close()
  for i in range(12):
   for j in range(4):check('cross_vintage_cumulative',f'2020/{bands[i]}/{channels[j]}',matrix[11,1][i][j]+matrix[12,0][i][j],matrix[12,1][i][j])
  # Mark December cumulative cells whose cross-vintage arithmetic differs; never repair.
  for r in facts:
   if r['source_snapshot_sha256'].startswith('91cead0d') and r['table_key']=='press_co2_channel_ytd' and r['metric']=='press_co2_channel_count' and matrix[11,1][r['row_no']-1][r['column_no']-1]+matrix[12,0][r['row_no']-1][r['column_no']-1]!=matrix[12,1][r['row_no']-1][r['column_no']-1]:r['quality_flag']+=';cross_vintage_cumulative_difference'
  # 2024: exact printed values; raster-only waterfall labels and graph are intentionally not extracted.
  h,doc=open_doc('eac6f7b8');pg=doc[3];month='2024-12-01';end='2024-12-31';
  for i,(x,y,yr,k,metric,comp) in enumerate([(64.8,184.2,2024,0,'press_market_count',None),(167.2,184.2,2023,0,'press_market_count',None),(121.9,230.4,2024,0,'press_market_change_pct',2023),(227.8,263.7,2024,1,'press_market_count',None),(231.6,287.3,2023,1,'press_market_count',None),(121.9,315.2,2024,1,'press_market_change_pct',2023)],1):
   add(h,pg,'press_market_headline',i,1,'press_headline_market','MERCATO ITALIANO DELLE AUTOVETTURE','Totale',metric,one(pg,x,y),f'{yr}-01-01' if k else f'{yr}-12-01',f'{yr}-12-31',2024,month,comp,'market_total')
  headline=[D(r['value']) for r in facts if r['table_key']=='press_market_headline'];req(len(headline)==6,'headline census');
  for k in (0,3):check('headline_change_rounding',str(k),headline[k+2],(headline[k]/headline[k+1]-1)*100,D('.05'))
  def two_rows(pg,table,scope,heading,labels,y1,y2,metrics,flag):
   ww=[select(pg,y1,50,550),select(pg,y2,50,550)];req(all(len(w)==len(labels) for w in ww),('2024 row',table,ww));return [[add(h,pg,table,i,j,scope,heading,label,metric,w,month,end,2024,month,flag=flag) for j,(metric,w) in enumerate(zip(metrics,[ww[0][i-1],ww[1][i-1]]),1)] for i,label in enumerate(labels,1)]
  users=two_rows(pg,'press_users_dec24','press_unrae_method','UTILIZZATORI - metodo UNRAE',['Privati','Autoimm.','Noleggio a lungo termine','Noleggio a breve termine','Società ed Enti'],754.1,775.1,['press_user_count','press_user_share_pct'],'printed_native_token;label_visual')
  pg=doc[4];fuel=two_rows(pg,'press_fuels_dec24','press_unrae_method','ALIMENTAZIONI - metodo UNRAE',['Benzina','Diesel','GPL','Metano','Ibride (HEV)','Plug-in (PHEV)','Elettriche (BEV)','Idrogeno'],444.8,465.8,['press_fuel_count','press_fuel_share_pct'],'printed_native_token;label_visual');den=sum(v[0] for v in users);check('method_total','2024 users vs fuel',den,sum(v[0] for v in fuel));req(den==107645,'method denominator');
  for tag,arr in [('users',users),('fuels',fuel)]:
   for i,(count,share) in enumerate(arr):check('share_rounding',f'2024 {tag}/{i}',share,count/den*100,D('.05'))
  electric=[]
  for i,(y,label) in enumerate(zip([664.5,694.9,720,745.1,770.2],['HEV (FULL + MILD HYBRID)','FULL HYBRID','MILD HYBRID','PHEV','BEV']),1):
   ww=select(pg,y,150,340);req(len(ww)==3,'electric row');electric.append([add(h,pg,'press_electric_dec24',i,j,'press_unrae_method','MERCATO ELETTRICO - metodo UNRAE',label,metric,w,month,end,2024,month,2023 if j==2 else None,'subcategory' if i in (2,3) else 'category','HEV (FULL + MILD HYBRID)' if i in (2,3) else None) for j,(metric,w) in enumerate(zip(['press_electric_count','press_electric_change_pct','press_electric_share_pct'],ww),1)])
  check('count_subtotal','2024 HEV',electric[1][0]+electric[2][0],electric[0][0]);
  for i,j in [(0,4),(3,5),(4,6)]:
   check('same_report_count',str(i),electric[i][0],fuel[j][0]);check('same_report_share',str(i),electric[i][2],fuel[j][1]);
  for i,r in enumerate(electric):check('share_rounding',f'2024 electric/{i}',r[2],r[0]/den*100,D('.05'))
  pg=doc[5];
  for i,(x,y,metric,comp) in enumerate([(59.4,181,'press_co2_unspecified_g_km',None),(190.1,186.9,'press_co2_change_pct',2023)],1):add(h,pg,'press_co2_mean_2024',i,1,'press_unrae_method','EMISSIONI CO2 - metodo UNRAE','media',metric,one(pg,x,y),'2024-01-01',end,2024,month,comp,'market_total',flag='printed_native_token;protocol_unspecified')
  bandshares=[]
  for i,(y,label) in enumerate(zip([257.9,288.2,318.6,349,379.4,409.7],['FINO A 20','21 - 60','61 - 135','136 - 190','TOT. > 190','N.D.']),1):
   ww=select(pg,y,500,570);req(len(ww)==1,'band share');bandshares.append(add(h,pg,'press_co2_band_2024',i,1,'press_unrae_method','FASCE CO2 (g/km)',label,'press_co2_band_share_pct',ww[0],'2024-01-01',end,2024,month,flag='printed_native_token;protocol_unspecified'))
  check('share_sum','2024 CO2 bands',sum(bandshares),D(100),D('.3'))
  geos=[]
  for i,(y,label) in enumerate(zip([615,650.6,683.2,715.8,748.5],['NORD OCCIDENTALE','NORD ORIENTALE','CENTRALE','MERIDIONALE','INSULARE']),1):
   ww=select(pg,y,150,270);req(len(ww)==2,'area share');geos.append([add(h,pg,'press_area_share_2024',i,j,scope,'AREE GEOGRAFICHE IMMATRICOLAZIONI',label,'press_area_share_pct',w,'2024-01-01',end,2024,month) for j,(scope,w) in enumerate(zip(['press_unrae_method','press_ex_rental'],ww),1)])
  for j in range(2):check('share_sum',f'2024 area/{j}',sum(r[j] for r in geos),D(100),D('.25'))
  pg=doc[6];stock='2024-06-30';
  for table,metric,seq in [('press_fleet_euro','press_fleet_euro_share_pct',[(161.1,141.5,'EURO 0'),(199.9,156.5,'EURO 1'),(215.7,171.5,'EURO 2'),(226.8,188.7,'EURO 3'),(224.7,264.1,'EURO 4'),(114.2,304.6,'EURO 5'),(49.4,196.2,'EURO 6')]),('press_fleet_fuel','press_fleet_fuel_share_pct',[(536.7,209.3,'BENZINA'),(358.8,291.5,'DIESEL'),(345.2,201.5,'GPL'),(339.4,186.5,'METANO'),(337,171.5,'IBRIDE (HEV)'),(346.1,156.5,'PLUG-IN (PHEV)'),(386.6,141.5,'ELETTRICHE (BEV)')])]:
   ss=[]
   for i,(x,y,label) in enumerate(seq,1):ss.append(add(h,pg,table,i,1,'press_unrae_fleet_estimate','PARCO CIRCOLANTE AUTOVETTURE - stime UNRAE',label,metric,one(pg,x,y),stock,stock,2024,flag='printed_native_token;estimate;duplicate_text_layer_collapsed'))
   check('share_sum',table,sum(ss),D(100),D('.35'));x,y=(146.3,226.2) if table=='press_fleet_euro' else (442.5,233.3);add(h,pg,table,8,1,'press_unrae_fleet_estimate','PARCO CIRCOLANTE AUTOVETTURE - stime UNRAE','TOT.','press_fleet_count',one(pg,x,y),stock,stock,2024,role='market_total',flag='printed_native_token;estimate;rounded_source')
   if table=='press_fleet_euro':v=add(h,pg,table,9,1,'press_unrae_fleet_estimate','PARCO CIRCOLANTE AUTOVETTURE - stime UNRAE','ANTE EURO 4',metric,one(pg,139.1,332.6),stock,stock,2024,role='overlap_aggregate',flag='printed_native_token;estimate');check('share_subtotal','ante EURO 4',v,sum(ss[:4]),D('.25'))
  stock_totals=[D(r['value']) for r in facts if r['metric']=='press_fleet_count'];req(len(stock_totals)==2,'stock totals');check('same_report_stock_total','two pie totals',stock_totals[0],stock_totals[1]);doc.close()
 facts.sort(key=lambda r:(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']));meta.sort(key=lambda r:r['snapshot_sha256']);req(len(facts)==len(seen)==len({r['cell_id'] for r in facts})==484 and len(meta)==4,'census');req(dedups==14,'duplicate PDF layer census')
 req(len(checks)==190 and sum(not c['passed'] for c in checks)==43 and all(c['passed'] or c['kind']=='cross_vintage_cumulative' for c in checks),'QA reconciliation census');req(sum('cross_vintage_cumulative_difference' in r['quality_flag'] for r in facts)==43,'revision flag census')
 qa=dict(scope='selected native press cells only; no raster estimation; no narrative causal claims',archive_sha256=PIN,positions=len(facts),documents=len(meta),pages=len({(r['source_snapshot_sha256'],r['page']) for r in facts}),tables=len({(r['source_snapshot_sha256'],r['page'],r['table_key']) for r in facts}),metric_counts=dict(collections.Counter(r['metric'] for r in facts)),document_counts=dict(collections.Counter(r['source_snapshot_sha256'] for r in facts)),duplicate_text_layer_tokens_collapsed=dedups,method_denominator_derived=str(den),headline_month_count=105715,checks=checks,failed_checks=[r for r in checks if not r['passed']],native_token_matches=len(seen));save(a.out/'unrae_r9_cells.csv',FIELDS,facts);save(a.out/'unrae_r9_snapshots.csv',META,meta);jwrite(a.out/'unrae_r9_qa.json',qa);print('UNRAE_R9_NORMALIZATION_PASS',json.dumps({k:v for k,v in qa.items() if k not in ('checks','failed_checks')}));print('CHECKS',len(checks),len(qa['failed_checks']),qa['failed_checks']);print({f.name:digest(f) for f in sorted(a.out.iterdir())})
if __name__=='__main__':main()
