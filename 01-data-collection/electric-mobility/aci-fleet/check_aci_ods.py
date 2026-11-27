#!/usr/bin/env python3
"""Cross-format national category/fuel matrix comparison using exact source labels."""
import argparse,csv,collections,json,decimal,zipfile
from pathlib import Path
from profile_recovered import BASE,archive,require
from prepare_aci_full import select_books,workbook
from read_core import norm
from build_aci_sql_exports import source_value,num

def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();groups={};summary=[]
 with archive(a.base,BASE)[0] as z:
  m=json.loads(z.read('manifest.json'))
  for rec,mode,year,member,b,e in select_books(z,m):
   if year<2019 or mode not in ('owner','owner_ods') or not ('parco' in member.split('/')[-1].lower() and 'copert' not in member.lower() and 'fts' not in member.lower()):continue
   for name,it in workbook(b,e):
    if norm(name.replace('_',' ')) not in ('categoria alimentazione','alimentazione categoria'):continue
    header=None;cells={}
    for i,row in it:
     r={c[0]:source_value(c) for c in row}
     if any(isinstance(v,str) and v.strip().upper()=='BENZINA' for v in r.values()) and any(isinstance(v,str) and v.strip().upper()=='TOTALE' for v in r.values()) and header is None:
      header={c:str(v).strip() for c,v in r.items() if c>1 and isinstance(v,str) and v.strip()};continue
     if header is None:continue
     label=r.get(1)
     if not isinstance(label,str) or not label.strip():continue
     vals=[num(r.get(c)) for c in header]
     if all(n is None for n,st in vals):continue
     for (c,fuel),(n,st) in zip(header.items(),vals):cells[label.strip(),fuel]=(n,st)
     if label.strip().upper()=='TOTALE':break
    require(cells,'national ODS comparison empty');groups[year,mode]=(member,cells)
 for y in range(2019,2026):
  if (y,'owner') not in groups or (y,'owner_ods') not in groups:summary.append({'year':y,'status':'not located'});continue
  m,x=groups[y,'owner'];n,z=groups[y,'owner_ods'];common=set(x)&set(z);diff=[{'key':k,'owner':x[k],'ods':z[k]} for k in sorted(common) if x[k]!=z[k]];summary.append({'year':y,'owner':m,'ods':n,'common':len(common),'exact':len(common)-len(diff),'only_owner':sorted(set(x)-set(z)),'only_ods':sorted(set(z)-set(x)),'differences':diff})
 a.out.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':main()
