#!/usr/bin/env python3
"""Prepare count facts and source-coordinate matrix rows. Keep heterogeneous grains separate."""
import argparse,collections,csv,gzip,hashlib,io,json,re,decimal,itertools
from pathlib import Path
from profile_recovered import file_sha,require,sha
from prepare_aci_full import js,key
from read_core import norm
SID='ELECTRIC_MOBILITY__ACI_FLEET';ISTAT=SID+'_ISTAT_COMPARISON'
TOTAL={'TOTALE','TOTALE VEICOLI','TOTALE COMPLESSIVO','TOTALE NAZIONALE'}
FACT_FIELDS=['source_id','source_snapshot_sha256','fact_id','source_sheet_id','source_row_no','source_column_no','period_start_year','period_end_year','geography_level','geography_code','geography_label','vehicle_category','fuel_label','stock_basis','metric','unit','cell_state','original_value','value','quality_flag']
MATRIX_FIELDS=['sheet_id','row_no','header_row','matrix_family','raw_context_json','measures_json','measure_count','numeric_count','residual','partial_check','row_sha256']
def readcsv(path):
 with path.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def gzwrite(path,fields):
 return gzip.open(path,'wt',encoding='utf8',newline='',compresslevel=3)
def raw_sha(s):return sha(s.encode('utf-16le'))
def num(v):
 if v is None or v=='':return None,'blank'
 if isinstance(v,str) and v.strip()=='-':return None,'dash'
 if isinstance(v,str) and not v.strip():return None,'whitespace'
 try:d=decimal.Decimal(str(v))
 except decimal.InvalidOperation:return None,'other'
 if d.is_finite() and d==d.to_integral_value():return int(d),'numeric' if d>=0 else 'negative_count'
 return None,'other'
def source_value(cell):
 t,v=cell[1:3]
 if t in ('2','n','float','currency','percentage') and v is not None:
  try:return decimal.Decimal(str(v))
  except decimal.InvalidOperation:return v
 return v
def same_value(a,b):
 if a is None or a=='':return b is None or b==''
 if isinstance(b,decimal.Decimal):
  try:return decimal.Decimal(str(a))==b
  except decimal.InvalidOperation:return False
 return str(a)==str(b)
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--verified',type=Path,required=True);p.add_argument('--territorial',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=True)
 sh=readcsv(a.source/'aci_sheets.csv');sheets={r['sheet_id']:r for r in sh};lookup={(r['source_snapshot_sha256'],r['member_sha256'],r['sheet_name']):r['sheet_id'] for r in sh};require(len(lookup)==len(sh),'sheet lookup duplicate')
 # Physical coordinate verification against the independently emitted complete source rows.
 facts=[];fact_checks=collections.defaultdict(dict);matrix_checks=collections.defaultdict(dict);mapped_sheets=set();counts=collections.Counter();matrix_stats=collections.Counter();matrix_issues=[];unmapped=[]
 def fact(r,history=False):
  sid=lookup[(r['source_snapshot_sha256'],r['source_snapshot_sha256'] if history else r['member_sha256'],r['sheet'])];n=r['vehicle_count'];state=r['cell_state'];original=n if history and state=='numeric' else '' if history else r['original_value'];row=int(r['row_no']);col=int(r['column_no']);f=[SID,r['source_snapshot_sha256'],r['cell_id'],sid,row,col,int(r['observation_year']),int(r['observation_year']),r['geography_level'] if history else r['geo_level'],r.get('geography_code',''),r['geography_label'] if history else r['geo_label'],r['vehicle_category'],'TOTALE' if history else r['fuel_label'],r['stock_basis'],'vehicle_stock','vehicles',state,original,n,'negative_source_count' if state=='negative_count' else '']
  facts.append(f);fact_checks[sid,row][col]=original if state!='numeric' else n
 for r in readcsv(a.verified/'aci_historical_cells.csv'):fact(r,True)
 for r in readcsv(a.verified/'aci_core_fuel_cells.csv'):fact(r)
 require(len(facts)==29787,'core fact census')
 for r in readcsv(a.verified/'istat_tax_paid_cells.csv'):
  facts.append([ISTAT,r['pdf_sha256'],key(r['pdf_sha256'],r['table'],r['row_no'],r['column_no']),'',int(r['row_no']),int(r['column_no']),int(r['period_start_year']),int(r['period_end_year']),'national','','ITALIA',r['metric'],'',r['population'],'tax_paid_vehicle_rate' if r['unit']!='vehicles' else 'tax_paid_vehicle_count',r['unit'],r['state'],r['original_token'],r['value'],'historical_comparison_not_PRA'])
 require(len(facts)==30345 and len({(r[0],r[2]) for r in facts})==len(facts),'fact IDs')
 # Retain each selected matrix cell including missing positions. Extra matrices derived below.
 with (out/'aci_vehicle_fleet.csv').open('w',encoding='utf8',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(FACT_FIELDS);w.writerows(facts)
 with (out/'aci_matrix_rows.csv.gz').open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0,compresslevel=3) as gz,io.TextIOWrapper(gz,encoding='utf8',newline='') as txt:
  w=csv.writer(txt,lineterminator='\n');w.writerow(MATRIX_FIELDS)
  def emit(sid,row,hr,family,ctx,columns,check=True):
   vals=[];ns=[]
   for c,label,v in columns:
    n,state=num(v);vals.append([c,str(label),v,n,state]);ns.append(n);matrix_stats[state]+=1
   residual=None;partial=0
   if check and len(ns)>1 and ns[-1] is not None:
    residual=ns[-1]-sum(v for v in ns[:-1] if v is not None);partial=int(any(v is None for v in ns[:-1]));matrix_stats['sum_checks']+=1;matrix_stats['partial_checks']+=partial
    if residual:matrix_stats['residuals']+=1;matrix_issues.append([sid,row,residual])
   cjs=js(ctx);mjs=js(vals);payload=js([hr,family,ctx,vals,len(vals),sum(n is not None for n in ns),residual,partial]);w.writerow([sid,row,hr,family,cjs,mjs,len(vals),sum(n is not None for n in ns),'' if residual is None else residual,partial,raw_sha(payload)])
   matrix_stats['rows']+=1;matrix_stats['positions']+=len(vals);matrix_stats['family_'+family]+=1
  for filename,family in [('territorial_matrix_rows.jsonl.gz','territorial'),('legacy_copert_rows.jsonl.gz','legacy_copert')]:
   with gzip.open(a.territorial/filename,'rt',encoding='utf8') as f:
    for l in f:
     r=json.loads(l);sid=lookup[(r['archive_sha256'],r['member_sha256'],r['sheet'])];mapped_sheets.add(sid);row=r['row'];ctx={k:r[k] for k in ('raw_labels','header_context','preceding_labels','family') if k in r};emit(sid,row,r['header_row'],family,ctx,r['columns']);matrix_checks[sid,row]={c:v for c,_,v in r['columns']}
  initial=dict(matrix_stats);require(initial['positions']==5342085 and initial['rows']==476242,'territorial census')
  # Stream one source sheet at a time. Exact cell comparisons use original row/column; no inferred zero.
  seen_sheets=set();source_counts=collections.Counter();readback=collections.Counter();sheet_chains={};extra_sheets=[]
  with gzip.open(a.source/'aci_source_rows.csv.gz','rt',encoding='utf8',newline='') as f:
   rr=csv.DictReader(f)
   for sid,group in itertools.groupby(rr,key=lambda r:r['sheet_id']):
    require(sid in sheets and sid not in seen_sheets,'source sheet order/identity');seen_sheets.add(sid);s=sheets[sid];chain=hashlib.sha256();nr=nc=0;extra=None;pending=[];head=None;heading=None;emitted=0;can_extra=s['family'] in ('owner','user') and sid not in mapped_sheets;mem=s['member_path'].lower();fts='fts' in mem;copert='copert' in mem
    for r in group:
     i=int(r['row_no']);payload=r['cells_json'];require(raw_sha(payload)==r['payload_sha256'],'source row hash');cells=json.loads(payload);values={c[0]:source_value(c) for c in cells};nr+=1;nc+=len(cells);chain.update(f"{i}:{r['payload_sha256']}\n".encode('ascii'));source_counts.update(rows=1,cells=len(cells))
     for dic,label in [(fact_checks,'fact'),(matrix_checks,'matrix')]:
      if (sid,i) in dic:
       for c,v in dic.pop((sid,i)).items():
        require(same_value(v,values.get(c)),f'{label} mismatch {sid} {i} {c} {v!r} {values.get(c)!r}');readback[label]+=1
     if not can_extra:continue
     # Modern tables: identify a printed total header, then exact column bounds from first row.
     # Preserve raw label hierarchy; do not infer geographic keys or combine overlapping pivots.
     if head is None and i<=10:
      if heading is None:heading=next((v for v in values.values() if isinstance(v,str)),None)
      ts=[c for c,v in values.items() if isinstance(v,str) and v.strip().upper() in TOTAL]
      if len(ts)==1 and all(not isinstance(v,decimal.Decimal) for v in values.values()):head=(i,values,ts[0]);continue
     if head is None:continue
     hr,h,last=head
     if i<=hr:continue
     n,state=num(values.get(last));
     if n is None:continue
     if extra is None:
      if fts:
       if not {'FABBRICA','TIPO','SERIE'}<={str(v).strip().upper() for v in h.values()}:can_extra=False;continue
       start=last;family='fts_model'
      elif copert:
       starts=[c for c,v in h.items() if isinstance(v,str) and v.strip().upper()=='EURO 0']
       if len(starts)!=1:can_extra=False;continue
       start=starts[0];family='copert_other'
      else:
       starts=[c for c,v in values.items() if c<last and isinstance(v,decimal.Decimal) and num(v)[0] is not None and c in h]
       if not starts:continue
       start=min(starts);family='technical_matrix'
      cols=[c for c in sorted(h) if start<=c<=last and isinstance(h[c],str) and h[c].strip()]
      if not cols or cols[-1]!=last:can_extra=False;continue
      # Avoid claiming count semantics for percent/index tables or inconsistent headers.
      if any('%' in str(h[c]) for c in cols) or (heading and any(t in str(heading).lower() for t in ('percentual','numeri indice','tasso'))):can_extra=False;continue
      extra=(cols,family)
     cols,family=extra
     rawvalues=[values.get(c) for c in cols];converted=[num(v) for v in rawvalues]
     if any(st=='other' or st=='negative_count' for _,st in converted):continue
     ctx={'raw_labels':{str(c):str(v) if isinstance(v,decimal.Decimal) else v for c,v in values.items() if c<cols[0]},'header_labels':{str(c):v for c,v in h.items() if c<cols[0]},'source_heading':heading,'interpretation':'source_native_count_candidate'}
     emit(sid,i,hr,family,ctx,[(c,h[c],str(v) if isinstance(v,decimal.Decimal) else v) for c,v in zip(cols,rawvalues)],check=family!='fts_model');emitted+=1
    require(nr==int(s['row_count']) and nc==int(s['cell_count']) and chain.hexdigest()==s['row_hash_chain'],'source sheet hash-chain mismatch '+sid)
    if emitted:extra_sheets.append({'sheet_id':sid,'family':extra[1],'rows':emitted})
    elif s['family'] in ('owner','user') and sid not in mapped_sheets:unmapped.append({'sheet_id':sid,'sheet_name':s['sheet_name'],'member_path':s['member_path'],'year':s['edition_or_stock_year']})
  # A source row consisting solely of blanks can be omitted in source row staging; verify remaining blank-only probes.
  for dic,label in [(fact_checks,'fact'),(matrix_checks,'matrix')]:
   for k,cs in dic.items():
    require(all(v is None or v=='' for v in cs.values()),'unmatched nonblank physical '+str(k));readback[label]+=len(cs)
  require(readback['fact']==29787 and readback['matrix']==5342085,'physical verification totals')
 # Source-native stage also includes labels, headers, and all sheets not parsed into matrices.
 report={'source_counts':dict(source_counts),'source_sheets_seen':len(seen_sheets),'source_sheets_total':len(sheets),'source_sheet_hash_chains_verified':len(seen_sheets),'source_row_count_total':sum(int(s['row_count']) for s in sh),'fact_rows':len(facts),'fact_states':dict(collections.Counter(r[16] for r in facts)),'physical_readback':dict(readback),'initial_matrices':initial,'all_matrices':dict(matrix_stats),'extra_mapped_sheets':len(extra_sheets),'extra_mapped_sheet_inventory':extra_sheets,'non_matrix_sheet_inventory':unmapped,'matrix_residuals':matrix_issues,'scope':'typed historical/national/regional core facts plus source-native matrix counts and every populated source cell; extra matrix mapping candidates require table-grain review; no silent harmonization','hashes':{n:file_sha(out/n) for n in ['aci_vehicle_fleet.csv','aci_matrix_rows.csv.gz']}}
 (out/'aci_export_qa.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('ACI_EXPORT_PASS',json.dumps({k:v for k,v in report.items() if k not in ('extra_mapped_sheet_inventory','non_matrix_sheet_inventory','matrix_residuals')}),flush=True)
if __name__=='__main__':main()
