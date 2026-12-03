#!/usr/bin/env python3
"""Deterministic selected final supplement. No inferred source values or overwritten vintages."""
import argparse,calendar,collections,csv,datetime as dt,hashlib,io,json,re,zipfile
from decimal import Decimal as D
from pathlib import Path
from urllib.parse import urlsplit
from html.parser import HTMLParser
import fitz,openpyxl
PIN='764c4235446d0f4b37d2848957a0e475df4a1f60d9629dd5a764aa7c8c5253a0'
BASE='7a5d4552c67e5bf2ea41e04b7364cb743d952e56'
SIDS={'ember':'ELECTRIC_MOBILITY__EV_REGISTRATIONS','eafo':'ELECTRIC_MOBILITY__CHARGING_INFRASTRUCTURE','unrae':'ELECTRIC_MOBILITY__ITALY_REGISTRATIONS'}
EPINS={'monthly_ev_sales.csv':'3b118fc2f7c5c9016057d7a7d8b80378c2fc43cbf4ef13a87a4e1b77bf0dcad2','monthly_ev_fleet_impact.csv':'1c790f2b3330643666e91ca981a38d15e3151149a79e8d1a8d027bbabb686ac5','ember_ev_sales_methodology.pdf':'529973b02b488b19812f16c8942d25713fdedb6fe3ab804e99e2156610433827'}
SC='source_id source_snapshot_sha256 source_row area iso3 area_type source_date frequency drivetrain is_aggregate registrations yoy_change yoy_pct share_pct ytd_registrations ytd_share_pct rolling3_registrations rolling3_share_pct rolling12_registrations rolling12_share_pct continent ember_region eu_member oecd_member g20_member g7_member asean_member period_start'.split()
FC='source_id source_snapshot_sha256 source_row area iso3 area_type latest_date fleet_vehicles electricity_gwh_year oil_kboe_year oil_value_musd_year brent_usd_bbl'.split()
DC='source_id document_id snapshot_sha256 archive_sha256 archive_name object_path source_url page_key page_sha256 page_url retrieved_utc family file_geography header_present data_rows columns'.split()
EC='source_id document_id source_snapshot_sha256 row_no column_no geography original_row_label period_label frequency metric unit regime original_header series_label original_value cell_state value quality_flag'.split()
UC='source_id source_snapshot_sha256 cell_id family page table_key row_no column_no geo market_scope source_heading label role parent_label metric period_start period_end report_month report_year comparison_year original_token cell_state value bbox quality_flag'.split()
UM='source_id snapshot_sha256 archive_sha256 archive_name member_path url published_date retrieved_at publication_date_status'.split()
NC='source_id source_snapshot_sha256 page line_no token_no family original_token row_text bbox'.split()
SF='source_id snapshot_sha256 raw_file_path retrieved_at published_at'.split()
OLD_EAFO={
'european-union-eu27/ac_public_recharging_points_afir':'61eccd2083ea5af2596989e021338997b55e072a863a0d79240b3a08d7719707',
'european-union-eu27/dc_public_recharging_points_afir':'b9689edc61eab3c23d53cd4d4006b6f9d1d7a96f9a2bc3919391b92b934a42ab',
'european-union-eu27/eu_27_hdv':'8afa282af67fed7bdd3dabc5ba89e8705619040db8f9c8be419a4d01b74f5f17',
'european-union-eu27/growth_recharging_points_afir':'5ea2ad7c353e622c839ccec9fcfbbeb25607e24ccc9d2ff228baacfc851c9359',
'european-union-eu27/growth_recharging_points_old':'3238102ae188256f52d4dd104215e662ec722b44866c65bc6e9b8cdaf432f5f3',
'european-union-eu27/recharging_points_afir':'43170ca2bd288183aa533095f0267d1a79b2e42677d2e7127c2acc0f3b1c48ab',
'european-union-eu27/recharging_points_old':'e6f1c7dbb051ff9b16953f73bc92e094158fe618808d2abefab3932f58479132',
'france/ac_public_recharging_points_afir':'569db38f22c2715f1842babe84984752de7244a0141659b7936a0842e10ba485',
'france/eu_27_hdv':'82407ab92c788bdbb55b647710f000c0734b8bb08d32b94ef288666130bdfa06',
'germany/eu_27_hdv':'f62dfd47713c21a2b7b4a4118cb4b1e5461f55b1399e04bd25a6d01f4ed0e06f',
'italy/eu_27_hdv':'1fd5a325b71c81079269e385d19d05d8bf9eac240b64e538bf8bb01aac6eb86a',
'spain/eu_27_hdv':'0174269d39a195a98540121680cb60d998e67fb186eb3c3b45d15c8dcb125d60'}
AGG=('Electric vehicle (BEV+PHEV)','All drivetrains')
NUM=re.compile(r'^[+-]?(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?$')
DASH={'-','–','—','--'}
def req(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def jb(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
def rows(b):return list(csv.reader(io.StringIO(b.decode('utf-8-sig'),newline=''),strict=True))
def write(out,name,cols,rr):
 with (out/name).open('w',encoding='utf8',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(cols);w.writerows(rr)
 return {'rows':len(rr),'sha256':sha((out/name).read_bytes())}
def snapshot(sid,r,archive,provider,pub=None):return [sid,r['sha256'],archive+'!'+provider+'/'+r['path'],dt.datetime.fromisoformat(r['retrieved_utc']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat(),pub]
def norm_num(s,scale=2):
 if s=='':return None
 req(re.fullmatch(r'-?\d+(?:\.\d+)?',s) is not None,'decimal syntax '+s);v=D(s);req(v==v.quantize(D(1).scaleb(-scale)),'precision '+s);return format(v,'f')
def integer(s):
 if s=='':return None
 req(re.fullmatch(r'-?\d+',s) is not None,'integer syntax');return int(s)
def boolean(s):
 req(s in ('True','False',''),'boolean syntax');return None if s=='' else int(s=='True')
def ember(z,m,archive):
 sid=SIDS['ember'];rec={r['label']:r for r in m['records'] if 'path' in r};data={n:z.read('ember/'+rec[n]['path']) for n in EPINS};old={n:z.read('ember/transfer/'+n) for n in EPINS};req(all(sha(old[n])==h for n,h in EPINS.items()),'Ember old pins')
 s0,s1=rows(old['monthly_ev_sales.csv']),rows(data['monthly_ev_sales.csv']);f0,f1=rows(old['monthly_ev_fleet_impact.csv']),rows(data['monthly_ev_fleet_impact.csv']);req(s0[0]==s1[0] and f0[0]==f1[0] and len(s0[0])==24 and len(f0[0])==9,'header')
 key=lambda r:(r[0],r[3],r[4],r[5]);a={key(r):r for r in s0[1:]};b={key(r):r for r in s1[1:]};req(len(a)==47014 and len(b)==46489 and len(b)==len(s1)-1,'Ember keys')
 diff={'added':len(b.keys()-a.keys()),'removed':len(a.keys()-b.keys()),'changed':sum(a[k]!=b[k] for k in a.keys()&b.keys()),'removed_areas':dict(collections.Counter(k[0] for k in a.keys()-b.keys())),'changed_areas':dict(collections.Counter(k[0] for k in a.keys()&b.keys() if a[k]!=b[k]))};req((diff['added'],diff['removed'],diff['changed'])==(130,655,1617),'revision census')
 ss=[];ff=[];latest={};groups=collections.defaultdict(dict);areas={}
 for i,r in enumerate(s1[1:],2):
  area,iso,typ,date,freq,drive=r[:6];d=dt.date.fromisoformat(date);req(d.day==1 and freq in ('Monthly','Quarterly'),'period');req((typ=='Region' and area in ('EU','World') and not iso) or (typ=='Country or economy' and re.fullmatch('[A-Z]{3}',iso)),'geo');req(areas.setdefault(area,(iso,typ))==(iso,typ),'area mapping');req(boolean(r[6])==int(drive in AGG),'aggregate');v=list(r)
  for j in (7,8,11,13,15):v[j]=integer(r[j])
  for j in (9,10,12,14,16):v[j]=norm_num(r[j])
  for j in (6,19,20,21,22,23):v[j]=boolean(r[j])
  req(all(v[j] is None or v[j]>=0 for j in (7,11,13,15)) and all(v[j] is None or 0<=D(v[j])<=100 for j in (10,12,14,16)),'count/share')
  req(freq!='Quarterly' or d.month in (3,6,9,12) and all(v[j] is None for j in (7,8,9,10)),'quarter')
  groups[(area,date)][drive]=v;latest[area]=max(date,latest.get(area,date));ss.append([sid,rec['monthly_ev_sales.csv']['sha256'],i,*v,d.replace(month=d.month-2).isoformat() if freq=='Quarterly' else date])
 checks=collections.Counter();issues=[]
 for (area,date),g in groups.items():
  req(all(k in g for k in AGG) and 'Battery electric' in g,'aggregate rows')
  for j,k in ((7,10),(11,12),(13,14),(15,16)):
   t,e=g[AGG[1]][j],g[AGG[0]][j];parts=[v[j] for v in g.values() if not v[6]];bev=g['Battery electric'][j];phev=g.get('Plug-in hybrid',[None]*24)[j] if 'Plug-in hybrid' in g else 0
   for name,actual,expected in [('total',t,sum(parts) if all(x is not None for x in parts) else None),('ev',e,bev+phev if bev is not None and phev is not None else None)]:
    if actual is not None and expected is not None:
     checks[name]+=1
     if actual!=expected:issues.append([area,date,j,name,str(actual),str(expected)])
   for v in g.values():
    if t and v[j] is not None and v[k] is not None:
     checks['share']+=1
     if abs(D(v[k])-D(v[j])*100/D(t))>D('.0050000001'):issues.append([area,date,j,'share',v[5],v[k]])
 def previous(date,n):
  d=dt.date.fromisoformat(date);k=d.year*12+d.month-1-n;return dt.date(k//12,k%12+1,1).isoformat()
 for (area,date),g in groups.items():
  for drive,v in g.items():
   if v[4]!='Monthly':continue
   oldrow=groups.get((area,previous(date,12)),{}).get(drive)
   if oldrow and oldrow[7] is not None and v[7] is not None and v[8] is not None:
    checks['yoy_count']+=1
    if v[7]-oldrow[7]!=v[8]:issues.append([area,date,drive,'yoy_count',v[8],v[7]-oldrow[7]])
    if oldrow[7] and v[9] is not None:
     checks['yoy_pct']+=1
     if abs(D(v[9])-D(v[7]-oldrow[7])*100/D(oldrow[7]))>D('.0050000001'):issues.append([area,date,drive,'yoy_pct',v[9]])
   for j,w in ((11,dt.date.fromisoformat(date).month),(13,3),(15,12)):
    window=[groups.get((area,previous(date,i)),{}).get(drive) for i in range(w)]
    if v[j] is not None and all(x is not None and x[7] is not None for x in window):
     checks['complete_month_window_'+str(j)]+=1
     expected=sum(x[7] for x in window)
     if v[j]!=expected:issues.append([area,date,drive,'window_'+str(j),v[j],expected])
 seen=set();money=[]
 for i,r in enumerate(f1[1:],2):
  area,iso,typ,date=r[:4];req(area not in seen and areas[area]==(iso,typ) and latest[area]==date,'fleet linkage');seen.add(area);v=[integer(r[4]),*[norm_num(x) for x in r[5:]]];req(all(x is not None and D(x)>=0 for x in v),'fleet count');ff.append([sid,rec['monthly_ev_fleet_impact.csv']['sha256'],i,*r[:4],*v]);delta=D(v[3])-D(v[2])*D(v[4])/1000;bound=D('.05')+D('.05')*D(v[4])/1000+D('.005')*(D(v[2])+D('.05'))/1000;req(abs(delta)<=bound,'fleet money rounding')
 req(seen==set(latest) and len(ff)==61,'fleet census');texts=[]
 for b0 in (old['ember_ev_sales_methodology.pdf'],data['ember_ev_sales_methodology.pdf']):
  with fitz.open(stream=b0,filetype='pdf') as p:texts.append('\n'.join(pg.get_text() for pg in p))
 req('Cars and light commercial vehicles. Flex-fuel' in texts[0] and 'Data represents car sales. Flex-fuel and ethanol' in texts[1],'methodology change')
 nov={k:[g[7],g[11]] for k,g in groups[('Italy','2026-11-01')].items()};report={'revisions':diff,'coverage_focus':{a:latest[a] for a in ('Italy','Germany','France','Spain','EU','World')},'italy_november':nov,'checks':dict(checks),'source_arithmetic_discrepancies':issues,'fleet_links':len(ff),'methodology_change':'Brazil cars and light commercial vehicles -> car sales. Both vintages retained.'}
 return ss,ff,[snapshot(sid,rec[n],archive,'ember') for n in EPINS],report

def eafo(z,m,archive):
 sid=SIDS['eafo'];ds=[];fs=[];sn=[];refs=[]
 def adddoc(r,group,geo,header,body,metric,unit,period_fn,regime,flag,sheet=None):
  did=sha((r['url']+'\n'+(sheet+'\n' if sheet else '')+r['sha256']).encode());ds.append([sid,did,r['sha256'],PIN,archive,'eafo/'+r['path'],r['url'],sheet or 'fresh_config','','',r['retrieved_utc'],group,geo,1,len(body),len(header)])
  for i,row in enumerate(body,2):
   req(len(row)==len(header),'EAFO shape')
   for j,val in enumerate(row[1:],2):
    raw='' if val is None else str(val);v=norm_num(raw,4);req(v is None or D(v)>=0,'EAFO sign');period,freq=period_fn(row);g=geo if not sheet else str(row[0]).lower().replace(' ','-');fs.append([sid,did,r['sha256'],i,j,g,str(row[0]),period,freq,metric,unit,regime,header[j-1],header[j-1],raw,'blank' if v is None else 'numeric',v,flag+(';2026_partial_or_unverified_cutoff' if period.startswith('2026') else '')+(';published_aggregate_not_additive' if str(row[0])=='Total' else '')])
 for r in m['records']:
  if 'path' not in r:continue
  b=z.read('eafo/'+r['path'])
  if r['kind']=='csv':
   geo,family=urlsplit(r['url']).path.split('/')[-2:];family=family.removesuffix('.csv');key=geo+'/'+family;req(key in OLD_EAFO,'unreviewed family');same=r['sha256']==OLD_EAFO[key];refs.append({'key':key,'previous_sha256':OLD_EAFO[key],'current_sha256':r['sha256'],'identical':same,'positions':r['rows']*(len(r['header'])-1)})
   if same:continue
   req(key=='france/ac_public_recharging_points_afir','unexpected changed family');rr=rows(b);adddoc(r,family,geo,rr[0],rr[1:],'recharging_points_power_class','points',lambda x:(x[0],'year'),'AFIR','new_source_vintage');sn.append(snapshot(sid,r,archive,'eafo'))
  elif r['kind']=='xlsx':
   w=openpyxl.load_workbook(io.BytesIO(b),data_only=True);req(w.sheetnames==['Locations','Stations','Station Types'],'workbook sheets');
   for s in w:
    rr=list(s.values);req(len(rr)==27 and len(rr[0])==3 and len({x[0] for x in rr[1:]})==26,'HDV workbook shape');met='hdv_recharging_locations' if s.title=='Locations' else 'hdv_recharging_stations';adddoc(r,'hdv_nov2025_'+s.title.lower().replace(' ','_'),'multi-country',list(rr[0]),rr[1:],met,'locations' if s.title=='Locations' else 'stations',lambda x:('2025-11','month'),('HDV station-use types' if s.title=='Station Types' else 'HDV 350kW threshold breakdown'),'filename_month;locations_stations_not_points;distinct_hdv_publication_scope',s.title)
   sn.append(snapshot(sid,r,archive,'eafo'))
 req(len(refs)==12 and sum(x['identical'] for x in refs)==11 and len(ds)==4 and len(fs)==177,'EAFO selected census');return ds,fs,sn,{'refresh':refs,'unchanged_positions_referenced':sum(x['positions'] for x in refs if x['identical']),'documents':len(ds),'positions':len(fs),'numeric':sum(x[-2] is not None for x in fs),'blank':sum(x[-2] is None for x in fs),'remaining_404':11,'deferred':38,'map_references':87,'hdv_country_labels':25,'hdv_aggregate_rows_per_sheet':1}

def group_lines(pg,tol=1.2):
 out=[]
 for w in sorted(pg.get_text('words'),key=lambda w:((w[1]+w[3])/2,w[0])):
  y=(w[1]+w[3])/2
  if not out or y-out[-1][0]>tol:out.append((y,[w]))
  else:out[-1][1].append(w)
 return [(y,sorted(ws,key=lambda w:w[0])) for y,ws in out]
def bbox(w):return json.dumps([round(float(v),3) for v in w[:4]],separators=(',',':'))
def itval(t):
 if t in DASH:return None
 req(NUM.fullmatch(t),'Italian numeric '+t);return format(D(t.replace('.','').replace(',','.')),'f')
def labelrole(label,section,parent):
 low=label.lower()
 if low in ('totale','totale mercato'):return 'market_total',None,None
 if section=='powertrain':
  if low.startswith('ibride elettriche plug-in'):return 'category',None,'PHEV_REX'
  if low.startswith('ibride elettriche (hev)'):return 'category',None,'HEV'
  if 'benzina+elettrica' in low or 'diesel+elettrica' in low or 'benzina/gpl+elettrica' in low:return 'fuel_subcategory',parent,parent
  if '"full" hybrid' in low or '"mild" hybrid' in low:return 'technology_subcategory',parent,parent
  if low.startswith('totale ecv'):return 'overlap_aggregate',None,None
 if section=='user':
  if low.startswith('di cui'):return 'overlap_aggregate',None,None
  if low in ('uso privato','uso noleggio'):return 'subcategory','Autoimmatricolazioni',parent
  if low.startswith(('top','captive','altre')):return 'subcategory',parent,parent
  if low.startswith(('autoimmatricolazioni','noleggio')):return 'category',None,label
 return 'category',None,None
class Txt(HTMLParser):
 def __init__(self):super().__init__();self.t=[]
 def handle_data(self,d):self.t.append(d)
def pubdate(b):
 p=Txt();p.feed(b.decode('utf8','replace'));t=' '.join(' '.join(p.t).split());return '2026-12-01' if re.search(r'Periodo di pubblicazione\s*:\s*0?1 dicembre 2026',t,re.I) else None

def unrae(z,m,archive):
 sid=SIDS['unrae'];meta=[];sn=[];cells=[];native=[];review=[];focus={};seen=set();docs=[r for r in m['records'] if r.get('path') and r['kind']=='pdf'];req(len(docs)==12,'UNRAE docs');article_dates={}
 for r in m['records']:
  if r.get('path') and r['kind']=='html':
   b=z.read('unrae/'+r['path']);day=pubdate(b)
   if day:
    # exact provider attachment path in article HTML; URL encode spaces equivalently.
    from urllib.parse import unquote
    for p in docs:
     if unquote(urlsplit(p['url']).path) in unquote(b.decode('utf8','replace')):article_dates.setdefault(p['sha256'],set()).add(day)
 def mk(r,page,table,ri,j,label,role,parent,metric,year,token,box,scope,heading,flag):
  v=itval(token);state='dash' if v is None else 'numeric';month=11;st=f'{year}-'+('01-01' if metric.startswith('ytd_') else '11-01');end=f'{year}-11-30';key=[r['sha256'],page,table,ri,j];comp=2025 if 'change_pct' in metric else None
  req(not metric.endswith('_count') or v is None or D(v)>=0 and D(v)==D(v).to_integral_value(),'count value')
  return [sid,r['sha256'],sha(json.dumps(key,separators=(',',':')).encode()),'indexed',page,table,ri,j,'IT',scope,heading,label,role,parent,metric,st,end,'2026-11-01',2026,comp,token,state,v,box,flag]
 for r in docs:
  b=z.read('unrae/'+r['path']);num=int(re.match(r'/files/(\d+)',urlsplit(r['url']).path).group(1));req(num not in seen,'duplicate report number');seen.add(num);pub='2026-12-01' if article_dates.get(r['sha256'])=={'2026-12-01'} else None
  # Report snapshots only for documents contributing selected structured cells or native table tokens.
  with fitz.open(stream=b,filetype='pdf') as d:
   startn=len(native);startc=len(cells)
   for pg in d:
    pn=pg.number+1;ls=group_lines(pg);heading='November 2026 | '+str(num)
    if num==4:
     bounds=([(175,441,'user'),(514,818,'powertrain'),(902,1149,'segment'),(1235,1330,'geography')] if pn==1 else [(169,472,'powertrain'),(562,810,'segment'),(900,996,'geography')]);scope='whole_market_as_reported' if pn==1 else 'ex_rental';heading=('LA STRUTTURA DEL MERCATO ITALIANO DELL\'AUTOMOBILE'+(' AL NETTO DEL NOLEGGIO' if pn==2 else '')+' | IMMATRICOLAZIONI - Novembre 2026')
     for lo,hi,sec in bounds:
      selected=[(y,ws) for y,ws in ls if lo-.3<=y<=hi+.3];parent=None
      for ri,(y,ws) in enumerate(selected,1):
       v=[w for w in ws if w[0]>300];lab=' '.join(w[4] for w in ws if w[0]<300);req(len(v)==10 and lab and all(NUM.fullmatch(w[4]) or w[4] in DASH for w in v),'structure row '+str((pn,sec,y,lab,len(v))))
       role,par,parent=labelrole(lab,sec,parent);metrics=['monthly_count','monthly_count','monthly_change_pct','ytd_count','ytd_count','ytd_change_pct','monthly_share_pct','monthly_share_pct','ytd_share_pct','ytd_share_pct'];years=[2026,2025,2026,2026,2025,2026,2026,2025,2026,2025]
       for j,(w,met,yr) in enumerate(zip(v,metrics,years),1):
        if sec!='powertrain':met=met.replace('monthly_','monthly_'+sec+'_',1) if met.startswith('monthly_') else met.replace('ytd_','ytd_'+sec+'_',1)
        cells.append(mk(r,pn,sec,ri,j,lab,role,par,met,yr,w[4],bbox(w),scope,heading,'distinct_unrae_method_market'))
       if sec=='powertrain' and pn==1 and lab in ('Elettriche (BEV)','Ibride elettriche plug-in (PHEV+REx)','Totale ECV (BEV+PHEV+REx)','Totale mercato'):focus[lab]=[itval(v[0][4]),itval(v[3][4])]
     if pn==1:
      y,ws=next((y,ws) for y,ws in ls if 'Media ponderata' in ' '.join(w[4] for w in ws));v=[w for w in ws if w[0]>300];req(len(v)==6,'CO2 mean');
      for j,(w,met,yr) in enumerate(zip(v,['monthly_co2_unspecified_g_km','monthly_co2_unspecified_g_km','monthly_change_pct','ytd_co2_unspecified_g_km','ytd_co2_unspecified_g_km','ytd_change_pct'],[2026,2025,2026,2026,2025,2026]),1):cells.append(mk(r,pn,'co2_weighted_mean',1,j,'Media ponderata','weighted_mean',None,met,yr,w[4],bbox(w),scope,heading,'protocol_unspecified'))
    elif num==5:
     for lo,hi,sec in [(106,217,'count'),(261,372,'share_pct'),(416,527,'change_pct')]:
      for ri,(y,ws) in enumerate([(y,ws) for y,ws in ls if lo<=y<=hi],1):
       req(len(ws)>=13,'CO2 row');v=ws[-12:];lab=' '.join(w[4] for w in ws[:-12]);req(lab and all(NUM.fullmatch(w[4]) or w[4] in DASH for w in v),'CO2 values');role='market_total' if lab=='Totale' else 'overlap_aggregate' if lab.startswith('tot.') else 'category'
       for j,w in enumerate(v,1):
        channel=['Privati','Autoimm.','NLT','NBT','Società','Totale'][(j-1)%6];metric=('monthly_' if j<=6 else 'ytd_')+'co2_band_'+sec;cells.append(mk(r,pn,'co2_by_channel_'+sec,ri,j,lab,role,channel,metric,2026,w[4],bbox(w),'whole_market_as_reported','Fasce CO2 (g/km) | '+sec,'n.d. WLTP unavailable' if lab.startswith('n.d.') else 'overlapping_subtotal' if role=='overlap_aggregate' else ''))
    elif num==1:
     # Only four distinct press total claims, not contact details, scenario/policy quotes or duplicate prose.
     if pn==1:
      text=pg.get_text();req('130.661 nuove immatricolazioni rispetto alle 124.248' in text and '1.531.678 unità (+8,0% sulle 1.417.654' in text,'press anchor')
      for j,(token,met,yr) in enumerate([('130.661','monthly_count',2026),('124.248','monthly_count',2025),('1.531.678','ytd_count',2026),('1.417.654','ytd_count',2025)],1):
       matches=[w for w in pg.get_text('words') if w[4].strip(',.()')==token];req(matches,'press token');w=matches[-1];cells.append(mk(r,pn,'press_market_totals',1,j,'Totale mercato stampa','reported_total',None,met,yr,token,bbox(w),'press_market_as_reported','VETTURE ITALIA, MERCATO NOVEMBRE A +5,2%','distinct_press_scope_not_method_unrae'))
    else:
     # Preserve source-native row tokens for supplementary brand/group/model/ranking/province tables.
     # Deliberately NOT interpreted as observations: numeric model labels and header years remain tokens.
     for li,(y,ws) in enumerate(ls,1):
      text=' '.join(w[4] for w in ws)
      if not any(NUM.fullmatch(w[4]) or w[4] in DASH for w in ws):continue
      for j,w in enumerate(ws,1):
       if NUM.fullmatch(w[4]) or w[4] in DASH:native.append([sid,r['sha256'],pn,li,j,'november_table_tokens_'+str(num),w[4],text,bbox(w)])
   req(len(cells)>startc or len(native)>startn,'unused document');meta.append([sid,r['sha256'],PIN,archive,'unrae/'+r['path'],r['url'],pub,r['retrieved_utc'],'official_article_unique' if pub else 'not_verified']);sn.append(snapshot(sid,r,archive,'unrae',pub));review.append({'file_number':num,'pages':len(d),'structured_cells':len(cells)-startc,'native_tokens':len(native)-startn,'publication_date':pub})
 req(len(seen)==12 and len(focus)==4,'UNRAE focus census')
 # Mark printed shares outside ordinary one-decimal rounding in the source itself.
 tab=collections.defaultdict(dict)
 for r in cells:
  if r[5] in ('powertrain','user','segment','geography'):tab[(r[1],r[4],r[5])].setdefault(r[6],{})[r[7]]=r
 for rr in tab.values():
  tot=next(v for v in rr.values() if v[1][12]=='market_total')
  for x in rr.values():
   for a,b in ((1,7),(2,8),(4,9),(5,10)):
    if tot[a][22] and D(tot[a][22]) and x[a][22] is not None and x[b][22] is not None:
     if abs(D(x[a][22])*100/D(tot[a][22])-D(x[b][22]))>D('.0500000001'):x[b][24]+=';share_pct_mismatch'
 credit_index={}
 for e in m['credit_transfers']:
  bb=z.read('unrae/'+e['path']);req(sha(bb)==e['sha256'],'credit archive')
  with zipfile.ZipFile(io.BytesIO(bb)) as q:
   for name in q.namelist():
    if name.startswith('pdf/') and name.endswith('.pdf'):
     raw=q.read(name);h=sha(raw);req(name=='pdf/'+h+'.pdf','credit identity');credit_index[h]=raw
 for entry in m['credit_review_queue']['documents']:
  h=entry['source_sha256'];req(h in credit_index,'credit source missing')
  with fitz.open(stream=credit_index[h],filetype='pdf') as d:
   for p in entry['pending_pages']:
    text=d[p-1].get_text().strip();review.append({'credit_sha256':h,'page':p,'native_text_chars':len(text),'disposition':'summary_context_or_raster_chart_retained; no additional semantic mapping in selected final scope'})
 return cells,meta,native,sn,{'documents':12,'structured_cells':len(cells),'native_table_tokens':len(native),'focus':focus,'review':review,'credit_pages_screened':72,'legacy_missing_months':m['legacy_missing_months'],'unknown_baseline_publication_dates':len(m['unknown_publication_date_hashes'])}

def normalize(archive,out):
 req(fitz.VersionBind=='1.26.7' and openpyxl.__version__=='3.1.5','dependency versions');req(sha(archive.read_bytes())==PIN,'archive pin');out.mkdir(parents=True,exist_ok=False)
 with zipfile.ZipFile(archive) as z:
  req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'ZIP integrity');m={n:json.loads(z.read(n+'/manifest.json')) for n in SIDS}
  for n,a in m.items():
   for r in a['records']:
    if 'path' in r:
     b=z.read(n+'/'+r['path']);req(len(b)==r['bytes'] and sha(b)==r['sha256'],'object identity')
  ss,ff,es,eq=ember(z,m['ember'],archive.name);ed,ef,ets,aq=eafo(z,m['eafo'],archive.name);uc,um,nt,us,uq=unrae(z,m['unrae'],archive.name)
  labels={'Elettriche (BEV)':'Battery electric','Ibride elettriche plug-in (PHEV+REx)':'Plug-in hybrid','Totale ECV (BEV+PHEV+REx)':'Electric vehicle (BEV+PHEV)','Totale mercato':'All drivetrains'};comp={}
  for label,drive in labels.items():
   v=uq['focus'][label];e=eq['italy_november'][drive];req(D(v[0])==D(e[0]),'November monthly cross-source mismatch');comp[drive]={'monthly':e[0],'ember_ytd':e[1],'unrae_ytd':int(v[1]),'ytd_delta_ember_minus_unrae':e[1]-int(v[1])}
  qa={'ember':eq,'eafo':aq,'unrae':uq,'november_cross_source':comp,'scope':'selected structured cells + separate native table tokens, not exhaustive historical recovery'}
  exports={}
  for name,fields,r in [('ember_sales.csv',SC,ss),('ember_impact.csv',FC,ff),('eafo_documents.csv',DC,ed),('eafo_cells.csv',EC,ef),('unrae_cells.csv',UC,uc),('unrae_snapshots.csv',UM,um),('unrae_native_tokens.csv',NC,nt),('snapshots.csv',SF,es+ets+us)]:
   req(all(len(row)==len(fields) for row in r),'row width '+name);exports[name]=write(out,name,fields,r)
  (out/'qa.json').write_bytes(jb(qa));exports['qa.json']={'sha256':sha((out/'qa.json').read_bytes())};(out/'candidate_manifest.json').write_bytes(jb({'baseline':BASE,'archive_sha256':PIN,'exports':exports}));print('C3_NORMALIZATION_PASS',js({n:e.get('rows') for n,e in exports.items()}),flush=True);return qa
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();normalize(a.archive,a.out)
