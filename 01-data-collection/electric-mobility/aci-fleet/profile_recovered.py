#!/usr/bin/env python3
"""Historical workbook validation and original cell extraction; no imputation."""
import argparse,collections,csv,hashlib,json,zipfile
from pathlib import Path
import xlrd
BASE='89ece425a56aa7e5d3bdc4b641189b099aefea51169502be7f0bd9e92753e26e'
REC='412b4606418ce49291f8619a75b287123589ec027913c828f33ba72dfafe61b1'
SID='ELECTRIC_MOBILITY__ACI_FLEET'
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def archive(path,digest):
 require(file_sha(path)==digest,'archive hash mismatch');z=zipfile.ZipFile(path);require(z.testzip() is None,'CRC');m=json.loads(z.read('manifest.json'))
 for r in m.get('indexes',[])+m['attachments']:
  b=z.read(r['path']);require(len(b)==r['bytes'] and sha(b)==r['sha256'],'manifest mismatch '+r['path'])
 return z,m
def run(base,recovery,out):
 out.mkdir(parents=True,exist_ok=True);counts=collections.Counter();checks=[];issues=[];rows=[];years_by_sheet={};opened=[]
 with archive(recovery,REC)[0] as z:
  m=json.loads(z.read('manifest.json'));r=next(r for r in m['attachments'] if r['name']=='Serie_Storica_Veicoli_1921-2011.xls');b=z.read(r['path']);w=xlrd.open_workbook(file_contents=b)
  for name in ('Parco Autovetture','Parco Veicolare'):
   s=w.sheet_by_name(name);years=[int(v) for v in s.row_values(0)[2:]];require(len(years)==len(set(years))==45,'year headers');years_by_sheet[name]=years
   labels=[s.row_values(i)[:2] for i in range(1,133)];require(len(labels)==132 and labels[-2]==['ND','Non Identificato'] and labels[-1][1].startswith('Totale'),'unexpected historical rows')
   for c,y in enumerate(years,2):
    components=[];regions=[];nd=0
    for i,(code,label) in enumerate(labels,1):
     v=s.cell_value(i,c);require(v=='' or (s.cell_type(i,c)==xlrd.XL_CELL_NUMBER and v>=0 and v.is_integer()),'unexpected cell type');level='unknown' if code=='ND' else 'province' if code else 'national' if i==132 else 'region';state='blank' if v=='' else 'numeric';counts[state]+=1
     key=[r['sha256'],name,i+1,c+1];rows.append(dict(source_id=SID,source_snapshot_sha256=r['sha256'],cell_id=sha(json.dumps(key,ensure_ascii=False,separators=(',',':')).encode()),sheet=name,row_no=i+1,column_no=c+1,observation_year=y,geography_level=level,geography_code=code,geography_label=label,vehicle_category='AUTOVETTURE' if name=='Parco Autovetture' else 'TOTALE VEICOLI',cell_state=state,vehicle_count=int(v) if state=='numeric' else '',stock_basis='historical_as_reported'))
     n=int(v) if state=='numeric' else None
     if level=='province':components.append(n)
     elif level=='unknown':nd=n
     else:
      vals=components if level=='region' else regions+[nd];require(n is not None,'missing total');delta=n-sum(x for x in vals if x is not None);check={'sheet':name,'year':y,'label':label,'delta':delta,'partial_components':any(x is None for x in vals)};checks.append(check)
      if delta:issues.append(check)
      if level=='region':regions.append(n);components=[]
  w.release_resources()
 with archive(base,BASE)[0] as z:
  m=json.loads(z.read('manifest.json'))
  for r in m['attachments']:
   if r['path'].endswith('.xls') and any(x['family']=='annuario' and x['kind']=='fleet' for x in r['references']):
    w=xlrd.open_workbook(file_contents=z.read(r['path']),on_demand=True);sheets=[]
    for s in w.sheets():sheets.append({'sheet':s.name,'rows':s.nrows,'cols':s.ncols})
    opened.append({'url':r['url'],'sha256':r['sha256'],'sheets':sheets});w.release_resources()
 require(len(rows)==len({r['cell_id'] for r in rows})==11880,'historical cell census');require(len(opened)==8,'historical Annuario census');require(len(checks)==1890 and len(issues)==6,'historical reconciliation');require(all(i['year'] in (1927,1933,1938) and 'Friuli' in i['label'] for i in issues),'unexplained historical discrepancy')
 with (out/'aci_historical_cells.csv').open('w',encoding='utf8',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');wr.writeheader();wr.writerows(rows)
 report={'archives':{'base':BASE,'historical':REC},'historical':{'source_sha256':rows[0]['source_snapshot_sha256'],'years_by_sheet':years_by_sheet,'missing_1970_2011':sorted(set(range(1970,2012))-set(years_by_sheet['Parco Autovetture'])),'cells':len(rows),'states':dict(counts),'territorial_checks':len(checks),'complete_component_checks':sum(not c['partial_components'] for c in checks),'partial_component_checks':sum(c['partial_components'] for c in checks),'exceptions':issues,'csv_sha256':file_sha(out/'aci_historical_cells.csv')},'annuario_xls':opened,'annuario_xls_sheets':sum(len(x['sheets']) for x in opened),'sql_verified':False}
 (out/'historical_profile.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k!='annuario_xls'},ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--recovery',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.base,a.recovery,a.out)
