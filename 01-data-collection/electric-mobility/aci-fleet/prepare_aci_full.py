#!/usr/bin/env python3
"""Source-native row staging for stock workbooks. No implicit blank-to-zero conversion."""
import argparse,collections,csv,gzip,hashlib,io,json,re,zipfile,posixpath
from pathlib import Path
from xml.etree import ElementTree as ET
import xlrd
from profile_recovered import archive,BASE,REC,require,sha,file_sha
from read_core import members,NS,colidx
SID='ELECTRIC_MOBILITY__ACI_FLEET'
T='{urn:oasis:names:tc:opendocument:xmlns:table:1.0}';O='{urn:oasis:names:tc:opendocument:xmlns:office:1.0}';P='{urn:oasis:names:tc:opendocument:xmlns:text:1.0}'
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def key(*x):return sha(js(x).encode('utf8'))
def xls_sheets(b):
 w=xlrd.open_workbook(file_contents=b,on_demand=True)
 try:
  for name in w.sheet_names():
   s=w.sheet_by_name(name)
   def rows():
    for i in range(s.nrows):
     cells=[[j+1,str(t),v] for j,(t,v) in enumerate(zip(s.row_types(i),s.row_values(i))) if t not in (xlrd.XL_CELL_EMPTY,xlrd.XL_CELL_BLANK)]
     if cells:yield i+1,cells
   yield name,rows();w.unload_sheet(name)
 finally:w.release_resources()
def xlsx_sheets(b):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  ss=[]
  if 'xl/sharedStrings.xml' in z.namelist():ss=[''.join(t.text or '' for t in si.iter(NS+'t')) for si in ET.fromstring(z.read('xl/sharedStrings.xml'))]
  rel={e.attrib['Id']:e.attrib['Target'] for e in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
  for s in ET.fromstring(z.read('xl/workbook.xml')).find(NS+'sheets'):
   name=s.attrib['name'];target=rel[s.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']];path=target.lstrip('/') if target.startswith('/') else posixpath.normpath('xl/'+target)
   if '/worksheets/' not in '/'+path:continue
   def rows():
    with z.open(path) as f:
     for _,r in ET.iterparse(f,events=('end',)):
      if r.tag!=NS+'row':continue
      cs=[]
      for c in r.findall(NS+'c'):
       v=c.find(NS+'v');formula=c.find(NS+'f');t=c.attrib.get('t','n');val=v.text if v is not None else None
       if t=='s' and val is not None:val=ss[int(val)]
       if t=='inlineStr':val=''.join(t.text or '' for t in c.iter(NS+'t'));t='s'
       if val is not None or formula is not None:
        item=[colidx(re.match('[A-Z]+',c.attrib['r']).group())+1,t,val]
        if formula is not None:item.append([formula.text,formula.attrib])
        cs.append(item)
      if cs:yield int(r.attrib['r']),cs
      r.clear()
   yield name,rows()
def ods_sheets(b):
 with zipfile.ZipFile(io.BytesIO(b)) as z,z.open('content.xml') as f:
  root=ET.parse(f).getroot();spread=root.find('.//'+O+'spreadsheet');require(spread is not None,'ODS spreadsheet missing')
  for table in spread.findall(T+'table'):
   def rows():
    r=1
    for el in table.iter(T+'table-row'):
     repeat=int(el.attrib.get(T+'number-rows-repeated','1'));c=1;cells=[]
     for ce in el:
      if ce.tag not in (T+'table-cell',T+'covered-table-cell'):continue
      n=int(ce.attrib.get(T+'number-columns-repeated','1'));t=ce.attrib.get(O+'value-type');formula=ce.attrib.get(T+'formula');text='\n'.join(''.join(p.itertext()) for p in ce.findall(P+'p'))
      v=next((ce.attrib[k] for k in (O+'value',O+'date-value',O+'time-value',O+'boolean-value',O+'string-value') if k in ce.attrib),None)
      if t=='string' and v is None:v=text
      if v is not None or formula is not None or text:
       require(n<=16384 and c+n<=16385,'ODS cell repeat exceeds worksheet limit')
       for col in range(c,c+n):cells.append([col,t or 'text',v if v is not None else text,formula,text])
      c+=n
     if cells:
      require(r+repeat<=1048577,'ODS populated row repeat exceeds worksheet limit')
      for i in range(r,r+repeat):yield i,cells
     r+=repeat
   yield table.attrib[T+'name'],rows()
def workbook(b,e):return {'.xls':xls_sheets,'.xlsx':xlsx_sheets,'.ods':ods_sheets}[e](b)
def select_books(z,m):
 for a in m['attachments']:
  refs=a['references'];k={x['kind'] for x in refs};filename=a['url'].split('/')[-1];yr=re.search(r'20\d\d',filename);year=int(yr.group()) if yr else None
  if not k&{'fleet','user_fleet','autoritratto_bundle','annuario_bundle'}:continue
  mode='annuario' if any(x['family']=='annuario' and x['kind']=='fleet' for x in refs) else 'annuario_ods' if 'annuario_bundle' in k else 'owner_ods' if 'autoritratto_bundle' in k else 'user' if 'user_fleet' in k else 'owner'
  def walk(b,e,chain):
   if e in ('.zip','.rar'):
    for n,v in members(b,e):yield from walk(v,Path(n).suffix.lower(),chain+[n])
   elif e in ('.xls','.xlsx','.ods'):
    name=chain[-1].lower() if chain else filename.lower()
    if mode=='annuario_ods' and not re.search(r'capitolo[ _-]*3\b',name):return
    if mode=='owner_ods' and not (('parco' in name or 'circolante' in name) and not any(x in name for x in ('vendite','usato','immatricolato'))):return
    if mode in ('owner','user') and ('vendite' in name or 'anfia' in name):return
    yield a,mode,year,'!/'.join(chain) if chain else filename,b,e
  yield from walk(z.read(a['path']),Path(a['path']).suffix.lower(),[])
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--recovery',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=True)
 counts=collections.Counter();books=[];sheets=[];snapshots={};sheetids=set()
 with (out/'aci_source_rows.csv.gz').open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0,compresslevel=3) as gz,io.TextIOWrapper(gz,encoding='utf8',newline='') as txt:
  w=csv.writer(txt,lineterminator='\n');w.writerow(['sheet_id','row_no','cells_json','payload_sha256'])
  def emit(rec,mode,year,path,b,e,archive_hash,archive_name):
   sh=rec['sha256'];bh=sha(b);before=counts.copy();bs=0
   snapshots[sh]={'source_id':SID,'snapshot_sha256':sh,'archive_sha256':archive_hash,'archive_name':archive_name,'raw_file_path':rec['path'],'url':rec.get('final_url',rec['url']),'retrieved_utc':rec.get('retrieved_utc')}
   for name,it in workbook(b,e):
    sid=key(sh,path,bh,name);require(sid not in sheetids,'duplicate sheet ID');sheetids.add(sid);n=nc=mx=0;dig=hashlib.sha256()
    for ri,cells in it:
     require(ri>mx and len({c[0] for c in cells})==len(cells),'row or column identity');mx=ri
     payload=js(cells);h=sha(payload.encode('utf-16le'));w.writerow([sid,ri,payload,h]);dig.update(f'{ri}:{h}\n'.encode('ascii'));n+=1;nc+=len(cells)
    sheets.append({'sheet_id':sid,'source_snapshot_sha256':sh,'member_path':path,'member_sha256':bh,'sheet_name':name,'family':mode,'edition_or_stock_year':year,'format':e[1:],'row_count':n,'cell_count':nc,'row_hash_chain':dig.hexdigest()});counts.update(rows=n,cells=nc,sheets=1);bs+=1
   books.append({'source_snapshot_sha256':sh,'member_path':path,'member_sha256':bh,'family':mode,'year':year,'format':e[1:],'sheets':bs,'rows':counts['rows']-before['rows'],'cells':counts['cells']-before['cells']});print('BOOK',mode,year,path,bs,counts['rows'],counts['cells'],flush=True)
  with archive(a.base,BASE)[0] as z:
   m=json.loads(z.read('manifest.json'))
   for rec,mode,year,path,b,e in select_books(z,m):emit(rec,mode,year,path,b,e,BASE,a.base.name)
  with archive(a.recovery,REC)[0] as z:
   m=json.loads(z.read('manifest.json'));rec=next(r for r in m['attachments'] if r['name']=='Serie_Storica_Veicoli_1921-2011.xls');emit(rec,'historical',2011,rec['name'],z.read(rec['path']),'.xls',REC,a.recovery.name)
 for name,rows in [('aci_sheets.csv',sheets),('aci_snapshots.csv',list(snapshots.values()))]:
  with (out/name).open('w',encoding='utf8',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 report={'scope':'all worksheets of selected Italian stock workbooks, COPERT, FTS, Annuario chapter 3 and historical workbook, plus open-data alternative stock editions; no semantic assertion for arbitrary source cells','counts':dict(counts),'books':books,'snapshots':len(snapshots),'families':dict(collections.Counter(b['family'] for b in books)),'hashes':{n:file_sha(out/n) for n in ['aci_source_rows.csv.gz','aci_sheets.csv','aci_snapshots.csv']},'limitations':['explicit populated physical cells; omitted blanks are not zeros','XLS cached values and types only, formula text not exposed; originals retained','XLSX and ODS formula/cached values retained as provided; no recalculation','Open-data alternate formats are distinct source snapshots, not additive facts','Flow support, worldwide ANFIA and other Annuario chapters excluded from stock staging; acquired originals retained']}
 (out/'source_row_summary.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8');print('SOURCE_ROWS_PASS',json.dumps({k:v for k,v in report.items() if k!='books'}),flush=True)
if __name__=='__main__':main()
