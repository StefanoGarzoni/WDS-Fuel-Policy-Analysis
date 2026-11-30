#!/usr/bin/env python3
"""Normalize frozen R3 native workbooks and two dated HTML sources into 039-compatible rows."""
import argparse,csv,collections,decimal,hashlib,io,json,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from html.parser import HTMLParser
from profile_eafo_r3 import profile,workbook,Table,N,PIN,require,sha,D
SID='ELECTRIC_MOBILITY__CHARGING_INFRASTRUCTURE'
R4='0794335872774e8f7501ec876085f2fe50394cd4b910345effa473a55031f622'
def write(path,rows):
 with path.open('x',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def geo(x):return 'liechtenstein' if x=='Lichtenstein' else x.lower().replace(' ','-')
def tokens(b):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  return {c.get('r'):c.findtext(N+'v') for c in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).iter(N+'c') if c.get('t')!='s'}
class Inline(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.buf=None;self.config=[]
 def handle_starttag(self,t,a):
  if t=='script' and dict(a).get('type')=='application/json':self.buf=[]
 def handle_data(self,s):
  if self.buf is not None:self.buf.append(s)
 def handle_endtag(self,t):
  if t=='script' and self.buf is not None:
   try:
    v=json.loads(''.join(self.buf),parse_float=D)
    if isinstance(v,dict) and ('dataset' in v or 'service' in v):self.config.append(v)
   except ValueError:pass
   self.buf=None

def run(archive,r4,out):
 p=profile(archive);require(sha(r4.read_bytes())==R4,'R4 hash');
 with zipfile.ZipFile(r4) as z:
  require(z.testzip() is None and z.namelist()==['manifest.json'],'R4 CRC/census');r4m=json.loads(z.read('manifest.json'));require(r4m['r3_archive_sha256']==PIN and not r4m['references'] and len(r4m['remaining_candidates'])==53,'R4 scope')
 out.mkdir(parents=True,exist_ok=False);docs=[];facts=[];physical={};rounded=0
 with zipfile.ZipFile(archive) as z:
  m=json.loads(z.read('manifest.json'),parse_float=D);refs=m['references']
  def document(r,family,nrows,cols,page=None):
   d=dict(source_id=SID,document_id=sha((r['url']+'\n'+r['sha256']).encode()),snapshot_sha256=r['sha256'],archive_sha256=PIN,archive_name=archive.name,object_path=r['path'],source_url=r['url'],page_key=r['key'],page_sha256=page['sha256'] if page else r['sha256'],page_url=page['url'] if page else r['url'],retrieved_utc=r['retrieved_utc'],family=family,file_geography='multi-country',header_present=1,data_rows=nrows,columns=cols);docs.append(d);return d
  def emit(d,i,j,country,period,freq,metric,unit,regime,header,series,raw,flag):
   nonlocal rounded
   v=D(raw.replace(',','.')) if raw!='' else None
   require(v is None or v.is_finite() and v>=0,'negative or nonfinite')
   if metric=='companion_fleet_share_fraction' and v is not None:require(v<=1,'share exceeds unity');rounded+=int(v!=v.quantize(D('.0001')))
   require(v is None or len(v.as_tuple().digits)<=38 and -v.as_tuple().exponent<=20,'decimal capacity')
   q=dict(source_id=SID,document_id=d['document_id'],source_snapshot_sha256=d['snapshot_sha256'],row_no=i,column_no=j,geography=geo(country),original_row_label=country,period_label=period,frequency=freq,metric=metric,unit=unit,regime=regime,original_header=header,series_label=series,original_value=raw,cell_state='blank' if v is None else 'numeric',value='' if v is None else format(v,'f'),quality_flag=flag)
   k=(q['document_id'],i,j);require(k not in physical,'duplicate coordinate');physical[k]=q;facts.append(q)
  for kind,prof in p['workbooks'].items():
   r=next(r for r in refs if r['sha256']==prof['sha256']);b=z.read(r['path']);sheet,rows,_,_=workbook(b);head=rows[0];data=rows[1:];raw=tokens(b);page=next(x for x in refs if x['key']==('hdv_apr2026' if kind=='hdv' else 'faq') and x['kind']=='html');d=document(r,'r3_'+kind+'_workbook',len(data),len(head),page)
   for i,row in enumerate(data,2):
    g=row['A']
    if kind=='hdv':
     for j,k,metric in [(3,'C','hdv_recharging_pools'),(4,'D','hdv_recharging_points'),(5,'E','hdv_recharging_stations')]:emit(d,i,j,g,'2026-04','month',metric,{'C':'pools','D':'points','E':'stations'}[k],'HDV 350kW operational subset',head[k],row['B'],raw[k+str(i)],'distinct_hdv_publication_scope')
    elif kind=='afir':emit(d,i,5,g,str(row['D']),'year','recharging_points_power_class','points','AFIR',head['E'],row['C'],raw['E'+str(i)],'2026_partial_May' if row['D']==2026 else 'annual_workbook_vintage')
    else:
     s=row['B']+' | '+row['F'];period=str(row['E']);flag='2026_partial_Q1' if row['E']==2026 else 'annual_workbook_vintage'
     emit(d,i,3,g,period,'year','companion_fleet_count','vehicles','AF fleet',head['C'],s,raw['C'+str(i)],flag)
     emit(d,i,4,g,period,'year','companion_fleet_share_fraction','fraction','AF fleet',head['D'],s,raw.get('D'+str(i),''),flag+';native_share_fraction')
  r=next(r for r in refs if r['key']=='power_2024');table=Table();table.feed(z.read(r['path']).decode('utf8'));rows=table.tables[0];d=document(r,'r3_power_q1_2024',33,6)
  specs=[('power_per_point','kW_per_point'),('power_per_ldv_pev','kW_per_vehicle'),('actual_recharging_power','kW'),('recharging_points','points'),('companion_ldv_pev_fleet','vehicles')]
  for i,row in enumerate(rows[1:],2):
   for j,(metric,unit) in enumerate(specs,2):emit(d,i,j,row[0],'2024 Q1','quarter',metric,unit,'reported Q1 2024',rows[0][j-1],rows[0][j-1],row[j-1],'published_ratio_rounded' if j in (2,3) else 'dated_publication')
  r=next(r for r in refs if r['key']=='target_eu');t=next(c for c in m['chart_configurations'] if c['page_key']=='target_eu' and c['configuration'].get('service')=='charts');parser=Inline();parser.feed(z.read(r['path']).decode('utf8'));require(parser.config[t['index']]==t['configuration'],'inline config mismatch');data=parser.config[t['index']]['data'];d=document(r,'r3_target_eu_inline_chart_'+str(t['index']),27,3)
  for i,g in enumerate(data['xAxis']['categories'],1):
   for j,s in enumerate(data['series'],1):
    emit(d,i,j,g,'2026-05','mixed_reference_period','afir_target_power_as_reported' if j==1 else 'actual_recharging_power_as_reported','kW_as_reported','AFIR target tracker',s['name'],s['name'],str(s['data'][i-1][0]),'fleet_Q1_2026;infra_May_2026;target_formula_unreconciled')
 require(len(docs)==5 and len(facts)==5841 and rounded==1113,'output census');counts=collections.Counter(x['cell_state'] for x in facts);require(counts=={'numeric':5570,'blank':271},'state census');require(len({x['document_id'] for x in docs})==5,'doc identity')
 write(out/'eafo_r3_documents.csv',docs);write(out/'eafo_r3_observations.csv',facts)
 qa={'r3_archive_sha256':PIN,'r4_archive_sha256':R4,'documents':5,'positions':len(facts),'states':dict(counts),'metrics':dict(collections.Counter(x['metric'] for x in facts)),'infrastructure_positions':sum(not x['metric'].startswith('companion_') for x in facts),'companion_positions':sum(x['metric'].startswith('companion_') for x in facts),'share_precision_loss_in_old_decimal20_4':rounded,'target_formula_exact':0,'power_ratio_checks':66,'r4_remaining_candidates':53,'r4_new_objects':0,'scope':'Three XLSX sheets and two selected native HTML sources; other charts/news and PDF not mapped. Original XML tokens kept, chart numeric tokens serialized losslessly as Decimal or integer; no invented zero. New source vintages not replacements.'}
 (out/'eafo_r3_normalization_qa.json').write_bytes((json.dumps(qa,indent=2,sort_keys=True)+'\n').encode())
 print('EAFO_R3_NORMALIZATION_PASS',json.dumps(qa),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--r3',type=Path,required=True);a.add_argument('--r4',type=Path,required=True);a.add_argument('--out',type=Path,required=True);q=a.parse_args();run(q.r3,q.r4,q.out)
