"""Frozen Ember originals; deterministic normalization, source conservation and QA."""
import collections as C,csv,datetime as dt,decimal as dec,gzip,hashlib,io,json,re
from pathlib import Path
D=dec.Decimal; HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]
SID='ELECTRIC_MOBILITY__EV_REGISTRATIONS'; URL='https://ember-energy.org/data/monthly-ev-sales-data/'
PINS={'monthly_ev_sales.csv':'3b118fc2f7c5c9016057d7a7d8b80378c2fc43cbf4ef13a87a4e1b77bf0dcad2','monthly_ev_fleet_impact.csv':'1c790f2b3330643666e91ca981a38d15e3151149a79e8d1a8d027bbabb686ac5','ember_ev_sales_methodology.pdf':'529973b02b488b19812f16c8942d25713fdedb6fe3ab804e99e2156610433827'}
SH=('Area','ISO 3 code','Area type','Date','Data frequency','Drivetrain','Is aggregate drivetrain','Registrations','Registrations YoY change','Registrations YoY change (%)','Share of registrations (%)','Year-to-date registrations','Year-to-date share of registrations (%)','Rolling 3-month registrations','Rolling 3-month share of registrations (%)','Rolling 12-month registrations','Rolling 12-month share of registrations (%)','Continent','Ember region','EU member','OECD member','G20 member','G7 member','ASEAN member')
FH=('Area','ISO 3 code','Area type','Latest available date','EV fleet (vehicles)','EV fleet electricity demand (GWh per year)','Oil displaced (thousand barrels of oil equivalent per year)','Value of oil displaced (USD million per year)','Brent price 6-month average (USD/bbl)')
# Each source field mapped exactly once; derived period_start and provenance added.
SC=('source_id','source_snapshot_sha256','source_row','area','iso3','area_type','source_date','frequency','drivetrain','is_aggregate','registrations','yoy_change','yoy_pct','share_pct','ytd_registrations','ytd_share_pct','rolling3_registrations','rolling3_share_pct','rolling12_registrations','rolling12_share_pct','continent','ember_region','eu_member','oecd_member','g20_member','g7_member','asean_member','period_start')
FC=('source_id','source_snapshot_sha256','source_row','area','iso3','area_type','latest_date','fleet_vehicles','electricity_gwh_year','oil_kboe_year','oil_value_musd_year','brent_usd_bbl')
AGG=('Electric vehicle (BEV+PHEV)','All drivetrains'); INT=(7,8,11,13,15); NUM=(9,10,12,14,16); BOOL=(6,19,20,21,22,23)
def require(x,msg):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def date(s):
 d=dt.date.fromisoformat(s);require(d.day==1 and d.isoformat()==s,'source date');return d
def integer(s):
 if s=='':return None
 require(re.fullmatch(r'-?\d+',s) is not None,'integer syntax');return int(s)
def number(s):
 if s=='':return None
 require(re.fullmatch(r'-?\d+(?:\.\d{1,2})?',s) is not None,'decimal syntax');return D(s)
def boolean(s):
 require(s in ('True','False',''),'boolean syntax');return None if s=='' else s=='True'
def source(name,header):
 b=(HERE/'raw'/name).read_bytes();require(sha(b)==PINS[name],'source hash '+name)
 r=csv.reader(io.StringIO(b.decode('utf-8-sig'),newline=''));require(tuple(next(r))==header,'header '+name);rows=list(r);require(all(len(x)==len(header) for x in rows),'row widths');return rows

def parse():
 for name,h in PINS.items():require(sha((HERE/'raw'/name).read_bytes())==h,'source hash '+name)
 sales=source('monthly_ev_sales.csv',SH);fleet=source('monthly_ev_fleet_impact.csv',FH);out=[];fo=[];keys=set();groups=C.defaultdict(dict);latest={};area_info={}
 for i,r in enumerate(sales,2):
  a,iso,typ,s,f,drive=r[:6];d=date(s);require(f in ('Monthly','Quarterly'),'frequency');require((f=='Quarterly')==(a in ('Canada','South Africa')),'quarter area');require(f!='Quarterly' or d.month in (3,6,9,12),'quarter date');require((typ=='Region' and a in ('EU','World') and not iso) or (typ=='Country or economy' and re.fullmatch('[A-Z]{3}',iso)),'geo code');require(boolean(r[6])==(drive in AGG),'aggregate flag');key=(a,d,f,drive);require(key not in keys,'duplicate');keys.add(key);latest[a]=max(d,latest.get(a,d));require(area_info.setdefault(a,(iso,typ))==(iso,typ),'area mapping');v=list(r);v[3]=d
  for j in INT:v[j]=integer(r[j])
  for j in NUM:v[j]=number(r[j])
  for j in BOOL:v[j]=boolean(r[j])
  require(all(v[j] is None or v[j]>=0 for j in (7,11,13,15)),'negative count');require(all(v[j] is None or 0<=v[j]<=100 for j in (10,12,14,16)),'share range');require(f!='Quarterly' or all(v[j] is None for j in (7,8,9,10)),'quarter monthly leakage')
  groups[(a,d)][drive]=v;out.append((SID,PINS['monthly_ev_sales.csv'],i,*v,d.replace(month=d.month-2) if f=='Quarterly' else d))
 require(len(out)==47014 and len(groups)==6407 and len(area_info)==61,'frozen census')
 counts={};issues=[]
 for j,k in ((7,10),(11,12),(13,14),(15,16)):
  c=C.Counter()
  for (a,d),g in groups.items():
   t=g[AGG[1]][j];e=g[AGG[0]][j];parts=[v[j] for v in g.values() if not v[6]]
   if t is not None and all(x is not None for x in parts):c['total_checks']+=1;require(t==sum(parts),'total mismatch')
   if e is not None and g['Battery electric'][j] is not None and ('Plug-in hybrid' not in g or g['Plug-in hybrid'][j] is not None):c['ev_checks']+=1;require(e==g['Battery electric'][j]+(g['Plug-in hybrid'][j] if 'Plug-in hybrid' in g else 0),'EV mismatch')
   for v in g.values():
    if t and v[j] is not None and v[k] is not None:c['share_checks']+=1;require(abs(v[k]-D(v[j])*100/D(t))<=D('.0050000001'),'share mismatch')
   if t==0:issues.append({'area':a,'date':str(d),'metric':SH[j],'issue':'zero denominator; preserve published blanks or values'})
  counts[SH[j]]=dict(c)
 # Independently compare published YoY where matching prior month is available.
 yoy=C.Counter();yoy_issues=[]
 for (a,d),g in groups.items():
  prior=groups.get((a,d.replace(year=d.year-1)),{})
  for drive,v in g.items():
   old=prior.get(drive)
   if old and v[7] is not None and old[7] is not None and v[8] is not None:
    yoy['count_checks']+=1
    if v[7]-old[7]!=v[8]:yoy['count_mismatch']+=1;yoy_issues.append([a,str(d),drive,'count',str(v[8]),str(v[7]-old[7])])
    if old[7] and v[9] is not None:
     yoy['pct_checks']+=1
     if abs(v[9]-D(v[7]-old[7])*100/D(old[7]))>D('.0050000001'):yoy['pct_mismatch']+=1;yoy_issues.append([a,str(d),drive,'pct',str(v[9]),str(D(v[7]-old[7])*100/D(old[7]))])
 # Compare rolling / YTD counts against complete consecutive monthly windows only.
 windows=C.Counter()
 def previous(d,n):
  k=d.year*12+d.month-1-n;return dt.date(k//12,k%12+1,1)
 for (a,d),g in groups.items():
  for drive,v in g.items():
   if v[4]!='Monthly':continue
   for j,w in ((11,d.month),(13,3),(15,12)):
    parts=[groups.get((a,previous(d,i)),{}).get(drive) for i in range(w)]
    if v[j] is not None and all(x is not None and x[7] is not None for x in parts):
     windows[SH[j]]+=1;require(v[j]==sum(x[7] for x in parts),'window count mismatch')
 seen=set();money=[]
 for i,r in enumerate(fleet,2):
  a,iso,typ,s=r[:4];d=date(s);require(a not in seen and area_info[a]==(iso,typ) and latest[a]==d,'fleet link');seen.add(a);v=[integer(r[4]),*[number(x) for x in r[5:]]];require(all(x is not None and x>=0 for x in v),'fleet value');fo.append((SID,PINS['monthly_ev_fleet_impact.csv'],i,a,iso,typ,d,*v));delta=v[3]-v[2]*v[4]/1000;bound=D('.05')+D('.05')*v[4]/1000+D('.005')*(v[2]+D('.05'))/1000;require(abs(delta)<=bound,'fleet rounded identity');money.append({'area':a,'delta_musd':str(delta),'rounding_bound_musd':str(bound)})
 require(seen==set(latest) and len(fo)==61,'fleet census')
 it=groups[('Italy',dt.date(2026,10,1))];official={'Battery electric':(8122,110379),'Plug-in hybrid':(17008,139511),AGG[0]:(25130,249890),AGG[1]:(133715,1416389)}
 compare={k:{'ember_month':it[k][7],'unrae_month':v[0],'ember_ytd':it[k][11],'unrae_ytd':v[1],'ytd_delta':it[k][11]-v[1]} for k,v in official.items()};require(all(v['ember_month']==v['unrae_month'] for v in compare.values()),'UNRAE snapshot comparison')
 report={'source_sha256':PINS,'source_received_date':'2026-11-26','source_url':URL,'license':'CC BY 4.0','sales_rows':len(out),'fleet_rows':len(fo),'area_period_groups':len(groups),'areas':len(area_info),'countries_economies':59,'regions':2,'frequency_counts':dict(C.Counter(r[4] for r in sales)),'coverage':{a:[min(x[1].isoformat() for x in groups if x[0]==a),str(latest[a])] for a in sorted(latest)},'numeric_columns':{SH[j]:{'nonmissing':sum(r[j]!='' for r in sales),'missing':sum(r[j]=='' for r in sales),'zero':sum(r[j]!='' and D(r[j])==0 for r in sales)} for j in (*INT,*NUM)},'arithmetic':counts,'monthly_window_checks':dict(windows),'blank_membership_rows':sum(r[19]=='' for r in sales),'zero_denominator_groups':issues,'yoy':dict(yoy),'yoy_discrepancies':yoy_issues,'fleet_money_rounding':money,'unrae_comparison':compare,'unrae_url':'https://www.unrae.it/files/mercatoit_6ae8c2c8ed6cf.pdf','corrections':0,'first_publication_times':'unknown'}
 return out,fo,report

def encode(cols,rows):
 s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\n');w.writerow(cols);w.writerows(rows);b=s.getvalue().encode();buf=io.BytesIO()
 with gzip.GzipFile(fileobj=buf,mode='wb',mtime=0,filename='') as z:z.write(b)
 return buf.getvalue(),sha(b)

def outputs():
 s,f,q=parse();files={}
 for name,cols,rows in [('ev_registrations_all.csv.gz',SC,s),('ev_fleet_impact_all.csv.gz',FC,f)]:
  b,h=encode(cols,rows);files[name]=b;q.setdefault('exports',{})[name]={'rows':len(rows),'csv_sha256':h,'gzip_sha256':sha(b)}
 return s,f,q,files

def main():
 s,f,q,files=outputs();s2,f2,q2,files2=outputs();require(q==q2 and files==files2 and s==s2 and f==f2,'determinism');p=HERE/'processed';p.mkdir(exist_ok=True)
 for n,b in files.items():(p/n).write_bytes(b)
 (p/'source_quality.json').write_text(json.dumps(q,indent=2,sort_keys=True)+'\n',encoding='utf8');print('SOURCE_QA_PASS',len(s),len(f),q['arithmetic'],q['yoy'])
if __name__=='__main__':main()
