#!/usr/bin/env python3
"""Deterministic, source-native ISTAT mileage extraction; standard library only.
Preserves numeric OOXML lexical values, physical positions, explicit dash tokens,
header context and edition. Unlabelled cells held, no implicit zero or harmonization.
"""
import argparse, collections, hashlib, json, re, sqlite3, zipfile, xml.etree.ElementTree as ET
from decimal import Decimal, ROUND_HALF_UP, localcontext
from pathlib import Path
BASE='Allegato-statistico_Le-percorrenze-dei-veicoli-stradali-circolanti'
SOURCE='SOCIOECONOMIC_DEMAND__TRAFFIC_ACTIVITY_ISTAT_MILEAGE'
URL21='https://www.istat.it/comunicato-stampa/le-percorrenze-dei-veicoli-stradali-circolanti-anno-2021/'
URL23='https://www.istat.it/comunicato-stampa/le-percorrenze-dei-veicoli-stradali-circolanti-anno-2023/'
ED=[('2021_original',2021,'2025-06-05',BASE+'.xlsx',URL21,1422),('2021_revised',2021,'2026-09-04',BASE+'-2021.xlsx',URL23,1531),('2023',2023,'2026-09-04',BASE+'-2023.xlsx',URL23,1606)]
N={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def req(x,msg):
 if not x:raise ValueError(msg)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def fp(x):return sha(js(x).encode('utf-8'))
def digest(p):return sha(p.read_bytes())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def xy(addr):
 m=re.fullmatch(r'([A-Z]+)([1-9][0-9]*)',addr);req(m,'coordinate '+addr);return m[1],int(m[2])
def workbook(path):
 with zipfile.ZipFile(path) as z:
  req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'xlsx integrity')
  w=ET.fromstring(z.read('xl/workbook.xml'));ss=[]
  if 'xl/sharedStrings.xml' in z.namelist():ss=[''.join(t.text or '' for t in s.iter('{'+N['s']+'}t')) for s in ET.fromstring(z.read('xl/sharedStrings.xml'))]
  rel={x.attrib['Id']:x.attrib['Target'] for x in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
  for sh in w.find('s:sheets',N):
   t=rel[sh.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']];t=t.lstrip('/') if t.startswith('/') else 'xl/'+t
   root=ET.fromstring(z.read(t));cells={}
   for c in root.findall('.//s:sheetData/s:row/s:c',N):
    v=c.find('s:v',N);typ=c.get('t','n');val=v.text if v is not None else None
    if typ=='s' and val is not None:val=ss[int(val)]
    if typ=='inlineStr':val=''.join(t.text or '' for t in c.findall('.//s:t',N))
    req(c.find('s:f',N) is None,'unexpected formula')
    if val is not None:
     req(c.get('r') not in cells,'duplicate coordinate');cells[c.get('r')]=(typ,val)
   yield sh.get('name'),cells

def metric(edition,tav,col):
 if tav==1:
  return ({'C':('circulating_vehicle_estimate','vehicle'),'D':('vehicle_distance_total','thousand_vehicle_km'),'E':('distance_mean','km_per_vehicle')} if edition=='2021_original' else {'C':('circulating_vehicle_stock_dec31','vehicle'),'D':('circulating_vehicle_annual_mean','vehicle'),'E':('vehicle_distance_total','thousand_vehicle_km'),'F':('distance_mean','km_per_vehicle')}).get(col)
 if tav==2 and col==('I' if edition=='2021_original' else 'H'):return 'mean_vehicle_age','year'
 if tav in (2,3,4,5,6):return ('circulating_vehicle_estimate' if edition=='2021_original' else 'circulating_vehicle_annual_mean','vehicle')
 if edition=='2021_original':return ('vehicle_distance_total','thousand_vehicle_km') if tav in (7,9,11,13,15) else ('distance_mean','km_per_vehicle')
 return ('vehicle_distance_total','thousand_vehicle_km') if 7<=tav<=11 else ('distance_mean','km_per_vehicle')

def projected(raw):
 with localcontext() as c:
  c.prec=60;d=Decimal(raw);req(d.is_finite(),'nonfinite');q=d.quantize(Decimal('0.000000000001'),rounding=ROUND_HALF_UP);req(abs(q)<Decimal(10)**26,'SQL numeric overflow');return format(q,'f')
def extract(root):
 records=[];profiles=[];objects=[];snapshots=[];recon=[];all_sheets={}
 for edition,year,pub,name,url,expect in ED:
  path=root/'raw'/name;h=digest(path);sheets=dict(workbook(path));all_sheets[edition]=sheets
  req(set(sheets)=={'INDICE'}|{'Tav '+str(i) for i in range(1,17)},'sheet inventory')
  count=collections.Counter();snapshots.append({'source_id':SOURCE,'sha256':h,'filename':name,'publication_date':pub,'source_page':url,'bytes':path.stat().st_size})
  for sh,c in sheets.items():
   if sh=='INDICE':continue
   tav=int(sh.split()[1]);title=c['A1'][1];req(str(year) in title,'year title')
   headings={k:v[1] for k,v in c.items() if xy(k)[1] in (3,4,5)}
   # Row labels in A; numeric values elsewhere including unpublished helper cells.
   numeric=[(k,v) for k,v in c.items() if v[0]=='n'];last=13 if edition=='2021_original' and tav==1 else 14 if tav==1 else max(xy(k)[1] for k,v in numeric)
   notes={k:v[1] for k,v in c.items() if xy(k)[1]>last and v[0]!='n'}
   obj=fp([SOURCE,h,h,sh]);objects.append({'object_key':obj,'source_id':SOURCE,'parent_sha':h,'object_sha':h,'member':sh,'title':title,'headings':headings,'notes':notes,'edition':edition})
   for addr,(typ,raw) in c.items():
    col,row=xy(addr)
    if typ!='n' and raw.strip()!='-':continue
    req(row>=6,'numeric/marker in header '+sh+addr)
    label=c.get('A'+str(row),('', ''))[1];head=headings.get(col+'4') or headings.get(col+'3') or headings.get(col+'5')
    labelled=bool(label and head and col!='A' and not label.startswith(('Fonte:','(a)','(b)','(c)')))
    m=metric(edition,tav,col) if labelled else None
    if not m:measure,unit,role='unlabelled_physical_cell','unresolved','context_only_no_stock_duplication'
    else:
     measure,unit=m
     # Stock, repeated margins/totals and all non-primary breakdowns remain
     # source-native context. Only Tav 1 mileage/mean selected into generic view;
     # explicit sheet filtering exposes other dimensions without summing overlaps.
     role='native_candidate' if tav==1 and measure in ('vehicle_distance_total','distance_mean') else 'context_only_no_stock_duplication'
    state='numeric' if typ=='n' else 'published_nonnumeric';loc=[sh,addr]
    rec={'source_id':SOURCE,'parent_sha256':h,'object_key':obj,'cell_key':fp([obj,loc]),'edition':edition,'year':year,'publication_date':pub,'source_page':url,'filename':name,'sheet':sh,'coordinate':addr,'row_label':label,'column_label':head,'international_class':c.get('B'+str(row),('',None))[1] if tav==1 else None,'table_title':title,'measure':measure,'unit':unit,'raw_value':raw,'state':state,'projected':projected(raw) if typ=='n' and m else None,'analytical_role':role,'grouping_dimension':('national_vehicle_class' if tav==1 else 'source_sheet_specific'),'is_reported_total':label.lower() in ('totale','italia') or (head or '').lower()=='totale','scope_note':'vehicle localization, not road network; source-native edition; do not aggregate overlapping margins'}
    req(len(js(rec).encode('utf-16-le'))//2<=4000,'payload too wide');records.append(rec);count[state]+=1
    if not m:count['unlabelled']+=1
    if role=='native_candidate':count['generic_view_candidates']+=1
   # exact replay of all numeric coordinates, including helpers
   req({x['coordinate'] for x in records if x['object_key']==obj and x['state']=='numeric'}=={k for k,v in numeric},'numeric coverage '+sh)
  req(count['numeric']==expect,'numeric count '+edition)
  profiles.append({'edition':edition,'file':name,'sheets':16,**count})
 # PDF rounded original values, verified against original XLSX Tav 1 D6:D13
 expected=[340806,906,2355,44853,20484,10252,159,419815]
 for r,v in enumerate(expected,6):
  token=all_sheets['2021_original']['Tav 1']['D'+str(r)][1];actual=int((Decimal(token)/1000).quantize(Decimal(1),rounding=ROUND_HALF_UP));req(actual==v,'MIT/PDF original rounding '+str(r));recon.append({'coordinate':'D'+str(r),'xlsx_thousand_vehicle_km':token,'pdf_million_vehicle_km':v,'mit_printed_unit':'thousand_vehicle_km','status':'PRIMARY_XLSX_PDF_ROUNDING_MATCH_MIT_UNIT_HOLD_RETAINED'})
 for edition,row,col,pdf in [('2021_revised',14,'E',428961),('2023',14,'E',471661)]:
  token=all_sheets[edition]['Tav 1'][col+str(row)][1];req(int((Decimal(token)/1000).quantize(Decimal(1),rounding=ROUND_HALF_UP))==pdf,'headline reconciliation '+edition)
  recon.append({'edition':edition,'coordinate':col+str(row),'xlsx_thousand_vehicle_km':token,'pdf_million_vehicle_km':pdf})
 req(len({r['cell_key'] for r in records})==len(records),'cell key collision');req(len({x['object_key'] for x in objects})==48,'object count')
 return sorted(records,key=lambda x:x['cell_key']),sorted(objects,key=lambda x:x['object_key']),snapshots,profiles,recon

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--bundle',type=Path,default=Path(__file__).resolve().parent);a=ap.parse_args();root=a.bundle;out=root/'structured';out.mkdir(exist_ok=True)
 rows,objects,snapshots,profiles,recon=extract(root)
 # SQLite exact lexical payload roundtrip (NOT SQL Server certification).
 db=sqlite3.connect(':memory:');db.execute('CREATE TABLE cells (key TEXT PRIMARY KEY, payload TEXT NOT NULL)');pairs=[(x['cell_key'],js(x)) for x in rows];db.executemany('INSERT INTO cells VALUES (?,?)',pairs);req(db.execute('SELECT key,payload FROM cells ORDER BY key').fetchall()==pairs,'local exact readback');n=db.total_changes;db.executemany('INSERT OR IGNORE INTO cells VALUES (?,?)',pairs);req(db.total_changes==n,'local repeat zero');db.close()
 (out/'mileage_cells.jsonl').write_text(''.join(js(r)+'\n' for r in rows),encoding='utf-8');write(out/'mileage_objects.json',objects);write(out/'mileage_snapshots.json',snapshots);write(out/'mileage_reconciliation.json',recon)
 qa={'status':'OFFLINE_ORIGINAL_REPLAY_PASS_SQL_AND_PUBLICATION_PENDING','profiles':profiles,'counts':{'positions':len(rows),'numeric':sum(r['state']=='numeric' for r in rows),'markers':sum(r['state']!='numeric' for r in rows),'unlabelled':sum(r['measure']=='unlabelled_physical_cell' for r in rows),'generic_view_candidates':sum(r['analytical_role']=='native_candidate' for r in rows),'objects':len(objects),'workbooks':len(snapshots)},'source_id':SOURCE,'sqlite_exact_repeat_zero':True,'notes':['No assumed zero for dash, no synthetic blank cells. All published numeric OOXML values preserved as lexical strings; unlabelled projections NULL.','Only national Tav 1 distance totals/means generic candidates; all other source-native breakdowns and stock context preserved, excluded from generic view. Explicit selection by edition, table, dimensions, and total/component role required.','Revised 2021 and 2023 comparable under new methodology; first 2021 version separate. Publication after study cutoff makes data retrospective. ISTAT 2021 estimation uses fuel-sales correction, so avoid treating mileage as exogenous independent fuel-demand control.','No physical source identity duplication with ACI/MIT; one new companion source in existing traffic dataset, no new table.']}
 write(out/'mileage_qa.json',qa);print(json.dumps(qa,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
