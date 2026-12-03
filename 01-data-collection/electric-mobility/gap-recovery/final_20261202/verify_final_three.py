#!/usr/bin/env python3
"""Independent physical readback and domain audit of combined candidate."""
import argparse,csv,io,json,zipfile,collections,re
from decimal import Decimal as D
from pathlib import Path
import fitz,openpyxl
from normalize_final_three import PIN,req,sha,bbox,group_lines,NUM,DASH,jb

def read(p):return list(csv.DictReader(p.open(encoding='utf8',newline='')))
def verify(archive,out):
 manifest=json.loads((out/'candidate_manifest.json').read_bytes());req(manifest['archive_sha256']==PIN and sha(archive.read_bytes())==PIN,'archive pin')
 for n,e in manifest['exports'].items():req(sha((out/n).read_bytes())==e['sha256'],'export pin '+n)
 E=read(out/'ember_sales.csv');F=read(out/'ember_impact.csv');A=read(out/'eafo_cells.csv');AD=read(out/'eafo_documents.csv');U=read(out/'unrae_cells.csv');N=read(out/'unrae_native_tokens.csv');S=read(out/'snapshots.csv');UM=read(out/'unrae_snapshots.csv')
 for r,keys in [(E,('source_snapshot_sha256','area','area_type','frequency','source_date','drivetrain')),(F,('source_snapshot_sha256','area','area_type','latest_date')),(A,('document_id','row_no','column_no')),(AD,('document_id',)),(U,('cell_id',)),(N,('source_snapshot_sha256','page','line_no','token_no')),(S,('source_id','snapshot_sha256')),(UM,('snapshot_sha256',))]:req(len(r)==len({tuple(x[k] for k in keys) for x in r}),'duplicate '+str(keys))
 req(len({(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']) for r in U})==len(U),'UNRAE duplicate physical cells')
 sr={(r['source_id'],r['snapshot_sha256']) for r in S};req(all((r['source_id'],r['source_snapshot_sha256']) in sr for r in E+F+A+U+N),'FK source');req(all((r['source_id'],r['snapshot_sha256']) in sr for r in AD+UM),'FK document')
 checks=collections.Counter();discrepancies=[]
 with zipfile.ZipFile(archive) as z:
  m={p:json.loads(z.read(p+'/manifest.json')) for p in ('ember','eafo','unrae')};lookup={(p,r['sha256']):r for p,a in m.items() for r in a['records'] if 'path' in r}
  # Reverse every Ember field, treating decimals numerically, not as rounded floats.
  for rr,p,name in [(E,'ember','monthly_ev_sales.csv'),(F,'ember','monthly_ev_fleet_impact.csv')]:
   h=rr[0]['source_snapshot_sha256'];raw=list(csv.reader(io.StringIO(z.read(p+'/'+lookup[p,h]['path']).decode('utf-8-sig'),newline='')));req(len(raw)==len(rr)+1,'Ember source count')
   for r in rr:
    original=raw[int(r['source_row'])-1];vals=list(r.values())[3:];vals=vals[:-1] if name.endswith('sales.csv') else vals
    req(len(vals)==len(original),'Ember reverse width')
    for i,(a,b) in enumerate(zip(vals,original)):
     if b in ('True','False'):req(a==str(int(b=='True')),'boolean reverse')
     elif a!=b:
      req(a!='' and b!='' and D(a)==D(b),'Ember reverse numeric')
    checks['ember_source_rows']+=1
  docs={r['document_id']:r for r in AD};books={};csvs={}
  for r in A:
   doc=docs[r['document_id']];h=r['source_snapshot_sha256'];rec=lookup['eafo',h];b=z.read('eafo/'+rec['path']);i,j=int(r['row_no']),int(r['column_no']);
   if rec['kind']=='xlsx':
    if h not in books:books[h]=openpyxl.load_workbook(io.BytesIO(b),data_only=True)
    s=books[h][doc['page_key']];v=s.cell(i,j).value;lab=s.cell(i,1).value;head=s.cell(1,j).value
   else:
    if h not in csvs:csvs[h]=list(csv.reader(io.StringIO(b.decode('utf-8-sig'),newline='')))
    rr=csvs[h];v=rr[i-1][j-1];lab=rr[i-1][0];head=rr[0][j-1]
   req(('' if v is None else str(v))==r['original_value'] and str(lab)==r['original_row_label'] and str(head)==r['original_header'],'EAFO coordinate');checks['eafo_coordinates']+=1
  opened={};words={};lines={}
  for r in U+N:
   h=r['source_snapshot_sha256'];p=int(r['page']);k=h,p
   if h not in opened:opened[h]=fitz.open(stream=z.read('unrae/'+lookup['unrae',h]['path']),filetype='pdf')
   if k not in words:words[k]={(bbox(w),w[4]) for w in opened[h][p-1].get_text('words')};lines[k]=group_lines(opened[h][p-1])
   token=r['original_token'];matched=(r['bbox'],token) in words[k]
   if r.get('table_key')=='press_market_totals':matched=any(box==r['bbox'] and t.strip(',.()')==token for box,t in words[k])
   req(matched,'UNRAE token coordinate '+str((h,p,token)))
   if 'line_no' in r:
    ws=lines[k][int(r['line_no'])-1][1];w=ws[int(r['token_no'])-1];req(w[4]==token and bbox(w)==r['bbox'] and ' '.join(x[4] for x in ws)==r['row_text'],'native line')
    checks['unrae_native_tokens']+=1
   else:
    v=None if token in DASH else D(token.replace('.','').replace(',','.'));req((v is None and r['value']=='') or (v is not None and v==D(r['value'])),'UNRAE numeric reverse');checks['unrae_structured_coordinates']+=1
  for d in opened.values():d.close()
 # Workbook totals reconcile with present values, not an assertion that blank cells are zero.
 hdv=collections.defaultdict(list)
 for r in A:
  if r['period_label']=='2025-11':hdv[r['document_id'],r['series_label']].append(r)
 req(len(hdv)==6,'HDV workbook column census')
 for rr in hdv.values():
  agg=[x for x in rr if x['geography']=='total'];req(len(rr)==26 and len(agg)==1 and 'published_aggregate_not_additive' in agg[0]['quality_flag'],'HDV aggregate scope')
  req(sum(D(x['value']) for x in rr if x['geography']!='total' and x['value'])==D(agg[0]['value']),'HDV printed total');checks['eafo_hdv_present_value_total']+=1
 # Source arithmetic, with explicit exceptions; never silently repair.
 structure=collections.defaultdict(dict)
 for r in U:
  if r['table_key'] in ('powertrain','user','segment','geography'):structure[(r['source_snapshot_sha256'],r['page'],r['table_key'])].setdefault(r['row_no'],{})[int(r['column_no'])]=r
 for k,rr in structure.items():
  total=next(x for x in rr.values() if x[1]['role']=='market_total');main=[x for x in rr.values() if x[1]['role']=='category']
  for j in (1,2,4,5):
   delta=sum(D(x[j]['value']) for x in main)-D(total[j]['value']);checks['unrae_structure_totals']+=1
   if delta:discrepancies.append({'table':k[2],'page':k[1],'column':j,'kind':'total','delta':str(delta)})
  for x in rr.values():
   for a,b in ((1,7),(2,8),(4,9),(5,10)):
    if not D(total[a]['value']) or not x[b]['value']:continue
    delta=abs(D(x[a]['value'])*100/D(total[a]['value'])-D(x[b]['value']));checks['unrae_structure_share']+=1
    if delta>D('.0500000001'):discrepancies.append({'table':k[2],'page':k[1],'label':x[1]['label'],'column':b,'kind':'share_rounding','delta':str(delta),'cell_id':x[b]['cell_id'],'row_no':x[b]['row_no']});req('share_pct_mismatch' in x[b]['quality_flag'],'unflagged source share')
   for a,b,c in ((1,2,3),(4,5,6)):
    if not D(x[b]['value']) or not x[c]['value']:continue
    delta=abs((D(x[a]['value'])/D(x[b]['value'])-1)*100-D(x[c]['value']));checks['unrae_structure_change']+=1
    if delta>D('.0500000001'):discrepancies.append({'table':k[2],'page':k[1],'label':x[1]['label'],'column':c,'kind':'change_rounding','delta':str(delta)})
 # CO2 channel totals and denominator shares independent of market structure.
 co={}
 for r in U:
  if r['table_key'].startswith('co2_by_channel_'):co[r['table_key'],r['label'],int(r['column_no'])]=r
 for sec in ('count','share_pct','change_pct'):
  labels={r['label'] for r in U if r['table_key']=='co2_by_channel_'+sec}
  for label in sorted(labels):
   if sec=='count':
    for j in (6,12):
     delta=sum(D(co['co2_by_channel_count',label,k]['value']) for k in range(j-5,j))-D(co['co2_by_channel_count',label,j]['value']);checks['co2_channel_totals']+=1
     if delta:discrepancies.append({'table':'co2','label':label,'column':j,'kind':'channel_total','delta':str(delta)})
   elif sec=='share_pct':
    for j in range(1,13):
     count=D(co['co2_by_channel_count',label,j]['value']);total=D(co['co2_by_channel_count','Totale',j]['value']);v=D(co['co2_by_channel_share_pct',label,j]['value']);delta=abs(count*100/total-v);checks['co2_shares']+=1
     if delta>D('.0500000001'):discrepancies.append({'table':'co2','label':label,'column':j,'kind':'share_rounding','delta':str(delta)})
 req(sum(1 for r in U if r['market_scope']=='whole_market_as_reported' and r['metric']=='monthly_count' and r['period_start']==r['report_month'] and (r['role']=='market_total' or r['label'] in ('Elettriche (BEV)','Ibride elettriche plug-in (PHEV+REx)','Totale ECV (BEV+PHEV+REx)')))==4,'legacy view regression shape')
 # Width, decimal and state gates for the newly added structured records.
 for r in U:
  for k,w in {'family':16,'table_key':64,'market_scope':40,'source_heading':255,'label':100,'role':32,'parent_label':100,'metric':64,'original_token':64,'bbox':128,'quality_flag':128}.items():req(len(r[k])<=w,'UNRAE width '+k)
  req((r['cell_state']=='numeric' and r['value']!='') or (r['cell_state']=='dash' and r['value']==''),'UNRAE state')
  if r['value']:v=D(r['value']);req(v==v.quantize(D('.0001')) and abs(v)<D('1e15'),'UNRAE decimal')
 for r in A:
  req((r['cell_state']=='numeric' and r['value']!='' and D(r['value'])>=0) or (r['cell_state']=='blank' and r['original_value']==r['value']==''),'EAFO state')
  for k,w in {'metric':96,'unit':64,'regime':128,'original_header':256,'series_label':256,'quality_flag':256,'geography':128}.items():req(len(r[k])<=w,'EAFO width '+k)
 for r in N:req(len(r['original_token'])<=128 and len(r['family'])<=64 and len(r['bbox'])<=128,'native token width')
 result={'status':'PASS','checks':dict(checks),'source_arithmetic_discrepancies':discrepancies,'physical_keys_unique':True,'source_fk_census':True,'native_tokens_not_analytic_facts':True,'limits':'Reverse native text coordinates, not independent full manual table transcription. Credit pages screened by native text; remaining raster labels deferred.'}
 print('C3_COORDINATE_QA_PASS',json.dumps({'checks':dict(checks),'source_arithmetic_discrepancies':len(discrepancies)},sort_keys=True));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args();a.evidence.write_bytes(jb(verify(a.archive,a.out)))
