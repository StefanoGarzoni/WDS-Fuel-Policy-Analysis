#!/usr/bin/env python3
"""Forensic inventory of the frozen R3 ZIP; stdlib, native XLSX XML tokens, no SQL."""
import argparse, collections, decimal, hashlib, io, json, zipfile, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
D=decimal.Decimal
PIN='2c92042ede36ccd08e376af18d9f3ab13271b77bfd768e3ec6bfb6750f960ee3'
N='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def workbook(b):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  require(z.testzip() is None,'XLSX CRC')
  sheets=list(ET.fromstring(z.read('xl/workbook.xml')).iter(N+'sheet'));require(len(sheets)==1,'unexpected sheet count')
  ss=[''.join(t.text or '' for t in si.iter(N+'t')) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).iter(N+'si')]
  rows=[];cells=0;styles=collections.Counter()
  for i,row in enumerate(ET.fromstring(z.read('xl/worksheets/sheet1.xml')).iter(N+'row'),1):
   require(row.get('r')==str(i),'noncontiguous source row');a={}
   for c in row.iter(N+'c'):
    require(c.find(N+'f') is None,'unexpected formula');v=c.findtext(N+'v');require(v is not None,'unexpected empty physical cell');k=c.get('r').rstrip('0123456789');require(k not in a,'duplicate column');a[k]=ss[int(v)] if c.get('t')=='s' else D(v);cells+=1;styles[c.get('s','default')]+=1
   rows.append(a)
  return sheets[0].get('name'),rows,cells,dict(styles)
class Table(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.tables=[];self.table=None;self.row=None;self.cell=None
 def handle_starttag(self,t,a):
  if t=='table':self.table=[]
  elif t=='tr' and self.table is not None:self.row=[]
  elif t in ('td','th') and self.row is not None:self.cell=[]
 def handle_data(self,s):
  if self.cell is not None:self.cell.append(s)
 def handle_endtag(self,t):
  if t in ('td','th') and self.cell is not None:self.row.append(' '.join(''.join(self.cell).split()));self.cell=None
  elif t=='tr' and self.row is not None:self.table.append(self.row);self.row=None
  elif t=='table' and self.table is not None:self.tables.append(self.table);self.table=None

def profile(path):
 b=path.read_bytes();require(sha(b)==PIN,'R3 archive SHA')
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  require(z.testzip() is None,'ZIP CRC');m=json.loads(z.read('manifest.json'),parse_float=D);refs=m['references'];require(len(refs)==32 and len({r['path'] for r in refs})==32,'reference census');require(set(z.namelist())=={'manifest.json'}|{r['path'] for r in refs},'member census')
  objs={}
  for r in refs:
   raw=z.read(r['path']);require(len(raw)==r['bytes'] and sha(raw)==r['sha256'],'reference mismatch');objs[(r['key'],r['kind'],r['url'])]=raw
  profiles={};datasets={}
  for r in refs:
   if r['kind']!='xlsx':continue
   name,rows,n,styles=workbook(z.read(r['path']));head=rows[0];data=rows[1:];kind={'Member State':'hdv','Country':'afir' if head.get('B')=='AC/DC' else 'fleet'}[head['A']];keys={'hdv':'AB','afir':'ABCD','fleet':'ABEF'}[kind]
   require(len({tuple(row[k] for k in keys) for row in data})==len(data),'duplicate workbook key');require(all(set(row)<=set(head) for row in data),'unknown column');datasets[kind]=data
   profiles[kind]={'url':r['url'],'sha256':r['sha256'],'sheet':name,'headers':head,'rows':len(data),'countries':sorted({row['A'] for row in data}),'physical_cells_including_header':n,'styles':styles,'missing_positions':sum(len(head)-len(row) for row in data),'duplicate_keys':0}
  h=datasets['hdv'];a=datasets['afir'];f=datasets['fleet'];require([len(h),len(a),len(f)]==[33,1229,2147],'row census')
  profiles['hdv']['totals']={k:str(sum(r[k] for r in h)) for k in 'CDE'};profiles['hdv']['italy']={k:str(sum(r[k] for r in h if r['A']=='Italy')) for k in 'CDE'};require(list(profiles['hdv']['totals'].values())==['373','2405','1225'],'HDV headline reconciliation')
  profiles['afir']['year_rows']=dict(collections.Counter(str(r['D']) for r in a));profiles['afir']['italy_class_sum']={str(y):str(sum(r['E'] for r in a if r['A']=='Italy' and r['D']==y)) for y in range(2020,2027)};profiles['afir']['numeric_zero']=sum(r['E']==0 for r in a);profiles['afir']['power_classes']=sorted({r['C'] for r in a})
  profiles['fleet']['year_rows']=dict(collections.Counter(str(r['E']) for r in f));profiles['fleet']['share_missing']=sum('D' not in r for r in f);profiles['fleet']['share_zero']=sum(r.get('D')==0 for r in f);profiles['fleet']['classes']=sorted({r['B'] for r in f});profiles['fleet']['drivetrains']=sorted({r['F'] for r in f});profiles['fleet']['share_native_representation']='fraction; style 1; preserve original numeric token, no imputation'
  t=next(c for c in m['chart_configurations'] if c['page_key']=='target_eu' and c['configuration'].get('service')=='charts');data=t['configuration']['data'];cat=data['xAxis']['categories'];s=data['series'];require(len(cat)==27 and [x['name'] for x in s]==['Target kW','Total power (kW) output'] and all(len(x['data'])==27 for x in s),'target axes')
  groups=collections.defaultdict(dict)
  for row in f:
   if row['E']==2026 and row['B'] in ('M1','N1'):groups[row['A']][row['B'],row['F']]=row['C']
  pairs=[]
  for country,target,actual in zip(cat,s[0]['data'],s[1]['data']):
   g=groups[country];require(len(g)==4 and len(target)==len(actual)==1,'target comparison shape');computed=sum(v*(D('1.3') if k[1]=='BEV' else D('.8')) for k,v in g.items());pairs.append({'country':country,'target_kw_as_reported':str(target[0]),'actual_kw_as_reported':str(actual[0]),'fleet_formula_kw':str(computed),'formula_minus_reported_kw':str(computed-D(target[0]))})
  require(sum(D(p['formula_minus_reported_kw'])==0 for p in pairs)==0,'target comparison changed')
  target_ref=next(r for r in refs if r['key']=='target_eu');target_html=z.read(target_ref['path']).decode('utf8');require('Q1 2026' in target_html and 'May 2026' in target_html,'reference dates absent')
  power=next(r for r in refs if r['key']=='power_2024');parser=Table();parser.feed(z.read(power['path']).decode('utf8'));require(len(parser.tables)==1,'power table census');rows=parser.tables[0];require(len(rows)==34 and all(len(r)==6 for r in rows),'power rows');require(rows[0][3]=='Total Recharging Power Output (kW)','power header');checks=[]
  for row in rows[1:]:
   v=[D(x.replace(',','.')) for x in row[1:]];require(v[3]>0 and v[4]>0,'zero denominator');checks.append({'country':row[0],'point_ratio_residual':str(v[0]-v[2]/v[3]),'fleet_ratio_residual':str(v[1]-v[2]/v[4])})
  oldpaths={x.split('?')[0] for x in m['baseline_missing_urls']};same=sorted(u for u in m['csv_candidates'] if u.split('?')[0] in oldpaths);other=sorted(set(m['csv_candidates'])-set(same));pages=sorted(set(m['seed_pages'])-{r['key'] for r in refs if r['kind']=='html'});require((len(same),len(other),len(pages))==(20,22,13),'continuation census')
  return {'archive_sha256':PIN,'manifest_sha256':sha(z.read('manifest.json')),'verified_objects':len(refs),'kinds':dict(collections.Counter(r['kind'] for r in refs)),'stop':m['errors'],'workbooks':profiles,'target_inline':{'page_sha256':t['page_sha256'],'chart_index':t['index'],'reference_fleet':'Q1 2026','reference_infrastructure':'May 2026','countries':len(pairs),'formula_complete_pairs':len(pairs),'formula_exact_matches':0,'comparison':pairs,'interpretation':'reported target and actual values are distinct; discrepancy in fleet-based formula unresolved'},'power_q1_2024':{'page_sha256':power['sha256'],'header':rows[0],'rows':rows[1:],'ratio_checks':checks,'ratio_within_0_005':sum(abs(D(r[k]))<=D('.005') for r in checks for k in ('point_ratio_residual','fleet_ratio_residual')),'ratio_checks_count':66},'continuation':{'same_path_new_tokens':same,'alternate_routes':other,'remaining_pages':pages,'csv_attempted':0,'old_exact_url_recovered':0},'scope':'Source inventory and comparisons only; no new S09, PDF not profiled, HTML prose and other chart configurations not fully mapped.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();v=profile(a.archive);a.out.parent.mkdir(parents=True,exist_ok=True)
 with a.out.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,indent=2,ensure_ascii=False,sort_keys=True);f.write('\n')
 print('R3_PROFILE_PASS',json.dumps({'objects':v['verified_objects'],'workbook_rows':{k:x['rows'] for k,x in v['workbooks'].items()},'target_pairs':v['target_inline']['countries'],'target_formula_exact':v['target_inline']['formula_exact_matches'],'power_ratio_checks':v['power_q1_2024']['ratio_within_0_005'],'power_ratio_total':66}))
