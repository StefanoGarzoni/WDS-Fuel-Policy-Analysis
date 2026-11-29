#!/usr/bin/env python3
"""Profile frozen Motus-E XLSX originals (raw OOXML tokens, no formula recalculation)."""
import argparse, collections, csv, hashlib, io, json, posixpath, re, zipfile
from decimal import Decimal as D
from pathlib import Path
from xml.etree import ElementTree as ET
BASE='a047561053e94895a1ae8ac75fe2e363351103a03bfe46676c8befbf19229e76'
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
REL='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
def require(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def read_archive(p):
 with p.open('rb') as f:require(hashlib.file_digest(f,'sha256').hexdigest()==BASE,'archive SHA mismatch')
 z=zipfile.ZipFile(p);require(z.testzip() is None,'CRC');m=json.loads(z.read('manifest.json'))
 for r in m['references']:
  b=z.read(r['path']);require(len(b)==r['bytes'] and sha(b)==r['sha256'],'object hash/size')
 return z,m

def sheets(b):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  require(z.testzip() is None,'workbook CRC');w=ET.fromstring(z.read('xl/workbook.xml'));rel={r.attrib['Id']:r.attrib['Target'] for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))};strings=[]
  if 'xl/sharedStrings.xml' in z.namelist():strings=[''.join(t.text or '' for t in r.findall('.//x:t',NS)) for r in ET.fromstring(z.read('xl/sharedStrings.xml'))]
  for sheet in w.findall('x:sheets/x:sheet',NS):
   target=rel[sheet.attrib[REL]];path=target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join('xl',target));root=ET.fromstring(z.read(path));cells={}
   for c in root.findall('x:sheetData/x:row/x:c',NS):
    addr=c.attrib['r'];v=c.findtext('x:v',None,NS);t=c.attrib.get('t','n');f=c.find('x:f',NS);decoded=strings[int(v)] if t=='s' and v is not None else ''.join(x.text or '' for x in c.findall('.//x:t',NS)) if t=='inlineStr' else v
    if decoded is None and f is None:continue
    require(addr not in cells,'duplicate coordinate');cells[addr]=dict(address=addr,source_type=t,style=c.attrib.get('s',''),raw_v=v,decoded=decoded,formula=None if f is None else f.text or '',formula_attributes={} if f is None else f.attrib)
   yield sheet.attrib['name'],path,cells

def run(archive,out):
 z,m=read_archive(archive);out.mkdir(parents=True,exist_ok=False);by=collections.defaultdict(list);assets=collections.Counter();raw=[];facts=[];qa=[];vintages={};book_summary=[]
 with z:
  for r in m['references']:
   if r['kind']=='asset':
    ext=Path(r['url']).suffix.lower();assets[ext]+=1
    if ext=='.xlsx':by[r['sha256']].append(r)
  for h,refs in sorted(by.items()):
   name=refs[0]['url'].rsplit('/',1)[-1];period=next(p for s,p in [('maggio','2020-05'),('settembre-2020','2020-09'),('dicembre-2020','2020-12'),('marzo-2021','2021-03'),('giugno-2021','2021-06'),('settembre-2021','2021-09'),('dicembre-2021','2021-12'),('marzo-2022','2022-03'),('giugno-2022','2022-06')] if s in name.lower());n=0
   for sheet,path,cells in sheets(z.read(refs[0]['path'])):
    n+=1
    for c in cells.values():raw.append(dict(snapshot_sha256=h,sheet=sheet,member=path,**c))
    def val(a):return cells.get(a,{}).get('decoded')
    def fact(a,g,metric,period_label,series):
     c=cells.get(a);t=val(a);state='blank' if t is None else 'numeric';v=None if t is None else D(t);require(v is None or v.is_finite(),'nonfinite');facts.append(dict(snapshot_sha256=h,sheet=sheet,address=a,report_period=period,period_label=period_label,geography=g,metric=metric,series_label=series,original_value=t or '',cell_state=state,formula='' if not c else c['formula'] or ''))
    if val('A1')=='Regione' and (val('B1') or '').startswith('Totale'):
     total=next(i for i in range(22,25) if (val('A'+str(i)) or '').upper().startswith('TOTALE'));require(len({val('A'+str(i)) for i in range(2,22)})==20,'region census')
     for col in 'BCD':
      header=val(col+'1')
      if not header:continue
      metric={'Totale Punti di ricarica':'installed_public_points','Totale Infrastrutture':'installed_public_stations','Totale Location':'public_locations'}[header]
      for i in list(range(2,22))+[total]:fact(col+str(i),'Italia' if i==total else val('A'+str(i)),metric,period,header)
      v=D(val(col+str(total)));delta=v-sum(D(val(col+str(i))) for i in range(2,22));qa.append(dict(snapshot_sha256=h,sheet=sheet,period=period,metric=metric,reported=str(v),residual=str(delta),within_1e_8=abs(delta)<=D('0.00000001')))
     vintages[h]={a:c['decoded'] for a,c in cells.items() if re.fullmatch('[BCD](?:[2-9]|1[0-9]|2[0-3])',a)}
    elif sheet=='Storico':
     for col in 'BCDEFGHIJKL':
      label=val(col+'1')
      if label is None:continue
      for i,metric in [(2,'public_locations'),(3,'installed_public_stations'),(4,'installed_public_points')]:fact(col+str(i),'Italia',metric,label,val('A'+str(i)))
    elif sheet=='Potenze':
     for i in range(2,11):
      fact('C'+str(i),'Italia','installed_points_power_class',period,val('B'+str(i)))
      if i<=8:fact('D'+str(i),'Italia','share_excluding_unknown_fraction',period,val('B'+str(i)))
     delta=D(val('C10'))-sum(D(val('C'+str(i))) for i in range(2,10));qa.append(dict(snapshot_sha256=h,sheet=sheet,period=period,metric='power_total',reported=val('C10'),residual=str(delta),within_1e_8=abs(delta)<=D('0.00000001')))
    else:raise ValueError('unexpected sheet '+sheet)
   book_summary.append(dict(snapshot_sha256=h,period=period,urls=[r['url'] for r in refs],sheets=n))
 require(len(by)==10,'workbook census');require(len({(x['snapshot_sha256'],x['sheet'],x['address']) for x in raw})==len(raw),'raw duplicate');require(len({(x['snapshot_sha256'],x['sheet'],x['address']) for x in facts})==len(facts),'fact duplicate')
 with (out/'workbook_cells.jsonl').open('w',encoding='utf8',newline='\n') as f:
  for x in raw:f.write(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n')
 with (out/'workbook_observations.csv').open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(facts[0]),lineterminator='\n');w.writeheader();w.writerows(facts)
 summary=dict(archive_sha256=BASE,manifest_refs=len(m['references']),unique_objects=len({r['sha256'] for r in m['references']}),asset_extensions=dict(assets),xlsx_occurrences=sum(map(len,by.values())),xlsx_distinct=len(by),sheets=sum(x['sheets'] for x in book_summary),raw_cells=len(raw),formula_cells=sum(x['formula'] is not None for x in raw),external_formula_cells=sum('[' in (x['formula'] or '') for x in raw),mapped_positions=len(facts),blank_positions=sum(x['cell_state']=='blank' for x in facts),noninteger_count_positions=sum(x['metric']!='share_excluding_unknown_fraction' and x['cell_state']=='numeric' and D(x['original_value'])!=D(x['original_value']).to_integral_value() for x in facts),checks=len(qa),exact_residual_zero=sum(D(x['residual'])==0 for x in qa),tolerance_pass=sum(x['within_1e_8'] for x in qa),residuals=[x for x in qa if not x['within_1e_8']],books=book_summary,hashes={n:sha((out/n).read_bytes()) for n in ['workbook_cells.jsonl','workbook_observations.csv']})
 # Compare the two September 2021 regional vintages without silently selecting one.
 a,b=[x['snapshot_sha256'] for x in book_summary if x['period']=='2021-09'];summary['september_2021_regional_differences']=[dict(address=k,first=vintages[a].get(k),second=vintages[b].get(k)) for k in sorted(set(vintages[a])|set(vintages[b])) if vintages[a].get(k)!=vintages[b].get(k)]
 (out/'workbook_profile.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.archive,a.out)
