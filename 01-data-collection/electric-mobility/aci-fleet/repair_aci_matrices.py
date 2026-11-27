#!/usr/bin/env python3
"""Review technical headers and legacy non-passenger COPERT; retain original source labels."""
import argparse,collections,csv,gzip,hashlib,io,json,re,zipfile
from pathlib import Path
from profile_recovered import BASE,archive,require,sha,file_sha
from prepare_aci_full import js
from build_aci_sql_exports import MATRIX_FIELDS,num,raw_sha,TOTAL
from read_core import core,members,xls,xlsx,norm
DIMENSIONS={'REGIONE','PROVINCIA','AREA','AREA GEOGRAFICA','REGIONE UTILIZZATORE','PROVINCIA UTILIZZATORE','COMUNE','FABBRICA','CATEGORIA','SPECIALITA\'','SPECIALITÀ'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--exports',type=Path,required=True);a=p.parse_args();out=a.exports
 with (a.source/'aci_sheets.csv').open(encoding='utf8') as f:sheets={r['sheet_id']:r for r in csv.DictReader(f)}
 lookup={(r['source_snapshot_sha256'],r['member_sha256'],r['sheet_name']):r['sheet_id'] for r in sheets.values()};stats=collections.Counter();residuals=[];mapped=set();repaired=set();unmapped=[];seen=set()
 target=out/'aci_matrix_rows_final.csv.gz'
 with target.open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0,compresslevel=3) as gz,io.TextIOWrapper(gz,encoding='utf8',newline='') as txt:
  w=csv.DictWriter(txt,fieldnames=MATRIX_FIELDS,lineterminator='\n');w.writeheader()
  def record(r,vals=None):
   w.writerow(r);sid=r['sheet_id'];mapped.add(sid);stats['rows']+=1;stats['family_'+r['matrix_family']]+=1;stats['positions']+=int(r['measure_count']);stats['numeric_positions']+=int(r['numeric_count'])
   if r['residual']!='' and r['residual'] is not None:
    stats['sum_checks']+=1;stats['partial_checks']+=int(r['partial_check']);delta=int(r['residual'])
    if delta:residuals.append({'sheet_id':sid,'row':int(r['row_no']),'delta':delta,'sheet':sheets[sid]['sheet_name'],'year':int(sheets[sid]['edition_or_stock_year'])});stats['residuals']+=1
  def emit(sid,row,hr,family,ctx,cols,h,rs,check=True):
   vals=[];ns=[]
   for c in cols:
    v=rs.get(c);n,state=num(v);require(state!='other','unexpected source count '+str((sheets[sid]['sheet_name'],row,c,v)));vals.append([c+1,str(h.get(c,'')),v,n,state]);ns.append(n)
   if not any(n is not None for n in ns):return
   residual=ns[-1]-sum(n for n in ns[:-1] if n is not None) if check and len(ns)>1 and ns[-1] is not None else None;partial=int(residual is not None and any(n is None for n in ns[:-1]));payload=js([hr,family,ctx,vals,len(vals),sum(n is not None for n in ns),residual,partial]);r=dict(zip(MATRIX_FIELDS,[sid,row,hr,family,js(ctx),js(vals),len(vals),sum(n is not None for n in ns),'' if residual is None else residual,partial,raw_sha(payload)]));record(r,vals);repaired.add(sid)
  # Existing physically verified rows plus modern COPERT and FTS. Rebuild every technical sheet.
  with gzip.open(out/'aci_matrix_rows.csv.gz','rt',encoding='utf8',newline='') as f:
   for r in csv.DictReader(f):
    if r['matrix_family']!='technical_matrix':record(r)
  with archive(a.base,BASE)[0] as z:
   for y,basis,a,m,b,e in sorted(core(z),key=lambda x:(x[0],x[1])):
    bh=sha(b)
    for name,rs in (xls if e=='.xls' else xlsx)(b,lambda n:True):
     sid=lookup[(a['sha256'],bh,name)]
     if sid in mapped or norm(name) in ('indice','index','glossary','note'):continue
     heading=str(rs.get(1,{}).get(0,''));header=None;missing=False
     for hr,h in list(rs.items())[:10]:
      ts=[c for c,v in h.items() if isinstance(v,str) and v.strip().upper() in TOTAL]
      if ts:header=(hr,h,min(ts));break
     if header is None and y==2003 and norm(name) in ('mc fabbrica anno immatr','ms fabbrica anno immatr'):
      hr=2;h=rs[hr];header=(hr,h,10);missing=True
     if header is None:unmapped.append({'year':y,'sheet':name,'reason':'no verified count header'});continue
     hr,h,last=header
     start=min(c for c in range(last+1) if c==last or (isinstance(h.get(c),str) and h[c].strip() and h[c].strip().upper() not in DIMENSIONS));cols=list(range(start,last+1));require(cols[-1]==last,'header bounds')
     if any('%' in str(h.get(c,'')) for c in cols):unmapped.append({'year':y,'sheet':name,'reason':'non-count header'});continue
     for i,r in sorted(rs.items()):
      if i<=hr:continue
      n,st=num(r.get(last))
      if n is None:continue
      if any(num(r.get(c))[1]=='other' for c in cols):continue
      ctx={'raw_labels':{str(c+1):v for c,v in r.items() if c<start},'header_labels':{str(c+1):v for c,v in h.items() if c<start},'source_heading':heading,'interpretation':'source_native_count_matrix','unlabelled_measure_columns':[c+1 for c in cols if not str(h.get(c,'')).strip()],'unlabelled_last_total_candidate':missing,'auxiliary_columns_excluded_from_matrix':any(c>last for c in h)}
      emit(sid,i,hr,'technical_matrix',ctx,cols,h,r)
    if y>2004:continue
    for m,b in members(z.read(a['path']),Path(a['path']).suffix):
     if 'copert' not in m.lower() or not m.lower().endswith('.xls'):continue
     bh=sha(b)
     for name,rs in xls(b,lambda n:True):
      sid=lookup[(a['sha256'],bh,name)]
      if sid in mapped:continue
      if 'euro4' in name.lower():unmapped.append({'year':y,'sheet':name,'reason':'first-registration flow, not stock'});continue
      header=None;context=[];active=[]
      for i,r in sorted(rs.items()):
       if not r:continue
       if y==2002 and len(r)==1 and isinstance(r.get(0),str):context.append([i,r[0]]);continue
       ts=[c for c,v in r.items() if isinstance(v,str) and v.strip().upper() in TOTAL];classes=[c for c,v in r.items() if isinstance(v,str) and (re.match(r'^\d{2}/\d+',v.strip()) or v.strip().upper() in ('PRE ECE','CONVENZIONALI'))]
       if ts and classes:
        hr=i;h=r;start=min(classes);last=min(ts);cols=list(range(start,last+1));header=(hr,h,start,last,cols)
        if context:active=context;context=[]
        continue
       if header is None:continue
       hr,h,start,last,cols=header
       if num(r.get(last))[0] is None:continue
       if any(num(r.get(c))[1]=='other' for c in cols):continue
       ctx={'raw_labels':{str(c+1):v for c,v in r.items() if c<start},'header_labels':{str(c+1):v for c,v in h.items() if c<start},'preceding_labels':active,'header_context':h.get(0),'interpretation':'legacy_source_native_count_matrix','national_pivot_2003':y==2003}
       emit(sid,i,hr,'legacy_copert_other',ctx,cols,h,r)
 report={'stage':'reviewed source-native matrix rows, not harmonized dimensions','rows':stats['rows'],'positions':stats['positions'],'numeric_positions':stats['numeric_positions'],'sheets':len(mapped),'repaired_or_added_sheets':len(repaired),'stats':dict(stats),'residuals':residuals,'unmapped_count_headers':unmapped,'sha256':file_sha(target)}
 (out/'matrix_final_qa.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('ACI_FINAL_MATRICES',json.dumps({k:v for k,v in report.items() if k not in ('residuals','unmapped_count_headers')}),flush=True)
if __name__=='__main__':main()
