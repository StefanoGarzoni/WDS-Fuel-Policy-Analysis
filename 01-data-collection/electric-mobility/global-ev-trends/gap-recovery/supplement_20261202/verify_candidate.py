#!/usr/bin/env python3
"""Independent physical-coordinate audit of frozen exports and source bytes."""
import argparse,csv,hashlib,io,json,re,zipfile,xml.etree.ElementTree as ET
from collections import Counter,defaultdict
from decimal import Decimal as D
from pathlib import Path
from html.parser import HTMLParser
from normalize_supplement import archive,ARCHIVE,RESIDUAL,req,digest,js
class Attr(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.attrs=[]
 def handle_starttag(self,t,a):
  a=dict(a)
  if a.get('data-chart-listing')=='0' and 'm-chart-block' in a.get('class','').split():self.attrs.append(a)
def check(first,residual,out):
 _,a=archive(first,ARCHIVE);_,b=archive(residual,RESIDUAL);allr={**a,**b};data={r['sha256']:raw for r,raw,_ in allr.values() if raw is not None};csv.field_size_limit(20_000_000)
 def rows(name):
  with (out/name).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
 doc={r['source_snapshot_sha256']:r for r in rows('supplement_documents.csv')};snaps=rows('supplement_snapshots.csv');facts=rows('supplement_cells.csv');req(set(doc)=={x['snapshot_sha256'] for x in snaps} and len(doc)==176,'snapshot/document lineage')
 by=defaultdict(dict)
 for r in facts:
  h,loc=r['source_snapshot_sha256'],r['locator'];req(h in doc and loc not in by[h],'physical key');by[h][loc]=r
  req((r['cell_state']=='numeric')==bool(r['value']),'numeric state');req(not r['value'] or D(r['value']).is_finite(),'numeric finite')
 chart_checks=0;wb_checks=0;legacy_checks=0;other_checks=0
 # Verify by reconstructing source coordinates independently of the normalizer's writer.
 for h,d in doc.items():
  req(h in data,'missing original');meta=json.loads(d['metadata_json']);f=by[h];raw=data[h]
  if d['document_kind']=='chart':
   p=Attr();p.feed(raw.decode('utf8'));req(len(p.attrs)==1 and p.attrs[0]==meta['attributes'],'exact chart attrs')
   mat=meta['raw_csv'];opts=meta['raw_options'];req(mat==p.attrs[0].get('data-chart-csv','') and opts==p.attrs[0].get('data-chart-chartoptions',''),'chart originals')
   matrix=list(csv.reader(io.StringIO(mat),delimiter=';' if ';' in mat else ','));expected=set()
   if len(matrix)>1 and len(matrix[0])>1:
    width=max(map(len,matrix));header=matrix[0]
    for i,row in enumerate(matrix[1:],2):
     for col in range(2,width+1):
      k=f'csv/row:{i}/col:{col}';expected.add(k);x=f[k];req(x['row_label']==row[0] and x['series_label']==(header[col-1] if col<=len(header) else ''),'CSV labels');req(x['original_token']==(row[col-1] if col<=len(row) else '') and (x['cell_state']=='ragged_absent')==(col>len(row)),'CSV token/state');ctx=json.loads(x['context_json']);req(ctx['native_row']==row and ctx['native_header']==header,'CSV native context');chart_checks+=1
   obj=json.loads(opts.replace('\\"','"') or '{}',parse_float=str,parse_int=str)
   for si,s in enumerate(obj.get('series',[]),1):
    for pi,pt in enumerate(s.get('data',[]),1):
     k=f'options/series:{si}/point:{pi}/y';expected.add(k);v=pt['y'] if isinstance(pt,dict) else pt[1];x=f[k];req(x['original_token']==('null' if v is None else str(v)) and json.loads(x['context_json'])['point']==pt,'options exact point');chart_checks+=1
   req(set(f)==expected,'chart coordinate completeness')
  elif d['document_kind']=='workbook':
   ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
   with zipfile.ZipFile(io.BytesIO(raw)) as z:
    strings=[''.join(t.text or '' for t in s.findall('.//m:t',ns)) for s in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',ns)]
    for row in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('.//m:row',ns)[1:]:
     i=int(row.get('r'));x=f[f'sheet:GEVO_EV_2025/row:{i}/col:H'];fields={}
     for cell in row.findall('m:c',ns):
      val=cell.findtext('m:v',None,ns);fields[cell.get('r').rstrip('0123456789')]=strings[int(val)] if cell.get('t')=='s' else val
     req([x[k] for k in ('region','category','parameter','mode','powertrain','observation_year','unit','original_token')]==[fields[c] for c in 'ABCDEFGH'],'workbook exact native values');req(D(x['value'])==D(fields['H']),'workbook numeric');req(json.loads(x['context_json'])['aggregate_group']==fields['I'],'workbook aggregate');wb_checks+=1
  else:
   for loc,x in f.items():
    ctx=json.loads(x['context_json']);req(str(ctx['page'])==re.search(r'page:(\d+)',loc).group(1),'PDF page locator')
    if x['representation']=='pdf_annex':req(x['original_token']==ctx['token'] and x['region']==ctx['region'] and int(x['observation_year'])==ctx['year'] and (D(x['value'])==D(ctx['value']) if ctx['value'] else x['value']==''),'PDF native coordinate');legacy_checks+=1
    else:other_checks+=1
 req((chart_checks,wb_checks,legacy_checks,other_checks)==(8666,16436,9835,114),'full coordinate census')
 q={'status':'PASS','snapshots':len(snaps),'documents':len(doc),'physical_positions_and_explicit_ragged':len(facts),'workbook_coordinates':wb_checks,'chart_coordinates':chart_checks,'annex_coordinates':legacy_checks,'selected_other_pdf_coordinates':other_checks,'limits':'PDF annex cross-check uses already independently verified text-sequence/geometry and retained context; selected other PDF facts checked by pinned extraction patterns and page coordinates. This is not a second SQL execution.'}
 print('IEA_INDEPENDENT_COORDINATE_PASS',json.dumps(q,sort_keys=True));return q
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--first',type=Path,required=True);p.add_argument('--residual',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--evidence',type=Path);a=p.parse_args();q=check(a.first,a.residual,a.candidate)
 if a.evidence:js(a.evidence,q)
