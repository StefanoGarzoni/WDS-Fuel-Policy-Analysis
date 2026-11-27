#!/usr/bin/env python3
"""Source-coordinate intermediate for geography/category and passenger-car COPERT matrices."""
import argparse,collections,gzip,io,json
from pathlib import Path
from profile_recovered import BASE,archive,require,sha,file_sha
from read_core import core,members,xls,xlsx,norm

def run(base,out):
 out.mkdir(parents=True,exist_ok=True);stats=collections.Counter();states=collections.Counter();issues=[];sheets=[];skipped=[];national={};target=out/'territorial_matrix_rows.jsonl.gz'
 with archive(base,BASE)[0] as z,target.open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0,compresslevel=3) as gz,io.TextIOWrapper(gz,encoding='utf8',newline='\n') as f:
  for year,basis,a,member,b,e in sorted(core(z),key=lambda x:(x[0],x[1])):
   books=[(member,b,e,'category')]+[(n,v,Path(n).suffix.lower(),'copert') for n,v in members(z.read(a['path']),Path(a['path']).suffix) if 'copert' in n.lower() and Path(n).suffix.lower() in ('.xls','.xlsx')]
   for member,b,e,family in books:
    bh=sha(b);select=(lambda n:norm(n) in ('provincia categoria','comune categoria')) if family=='category' else (lambda n:norm(n).startswith(('av per','av_copert')))
    for name,rows in (xls if e=='.xls' else xlsx)(b,select):
     key=[year,basis,family,name];marker='AUTOVETTURE' if family=='category' else 'EURO 0';hs=[(i,r) for i,r in list(rows.items())[:8] if any(isinstance(v,str) and v.strip().upper()==marker for v in r.values())]
     if len(hs)!=1:skipped.append({'key':key,'reason':'older block layout'});continue
     hr,h=hs[0];start=min(c for c,v in h.items() if isinstance(v,str) and v.strip().upper() in (('AUTOBUS','ALTRI VEICOLI') if family=='category' else ('EURO 0',)));cols=[c for c,v in sorted(h.items()) if c>=start and isinstance(v,str) and v.strip()];require(str(h[cols[-1]]).strip().upper() in ('TOTALE','TOTALE COMPLESSIVO','TOTALE VEICOLI'),'total header '+str(key)+str(h));st=collections.Counter();candidates=[]
     for i,r in sorted(rows.items()):
      if i<=hr:continue
      vals=[r.get(c) for c in cols];nums=[int(v) if isinstance(v,(int,float)) and int(v)==v else None for v in vals]
      if not any(v is not None for v in nums):continue
      labels={str(c+1):v for c,v in sorted(r.items()) if c<start};st['rows']+=1
      for v,n in zip(vals,nums):
       state='numeric' if n is not None and n>=0 else 'negative_count' if n is not None else 'blank' if v is None or v=='' else 'dash' if isinstance(v,str) and v.strip()=='-' else 'other';st[state]+=1;states[state]+=1
      if nums[-1] is not None:
       st['row_sum_checks']+=1;delta=nums[-1]-sum(n for n in nums[:-1] if n is not None);st['partial_checks']+=int(any(n is None for n in nums[:-1]))
       if delta:st['row_residuals']+=1;issues.append({'key':key,'row':i,'delta':delta,'labels':labels})
      else:st['missing_total']+=1
      if any(isinstance(v,str) and v.strip().upper() in ('TOTALE NAZIONALE','TOTALE COMPLESSIVO','TOTALE') for v in labels.values()):candidates.append((i,nums[-1],labels,vals))
      f.write(json.dumps({'year':year,'basis':basis,'family':family,'archive_sha256':a['sha256'],'member':member,'member_sha256':bh,'sheet':name,'row':i,'header_row':hr,'raw_labels':labels,'columns':[[c+1,h[c],v] for c,v in zip(cols,vals)]},ensure_ascii=False,separators=(',',':'))+'\n')
     if candidates:
      i,n,labels,vals=candidates[-1];j=next((j for j,c in enumerate(cols) if str(h[c]).strip().upper()=='AUTOVETTURE'),None);national['|'.join(map(str,key))]={'row':i,'label':labels,'passenger_cars':vals[j] if j is not None else n}
     sheets.append({'key':key,'member_sha256':bh,'header_row':hr,'columns':{str(c+1):h[c] for c in cols},'stats':dict(st)});stats.update(st)
   print('YEAR',year,basis,'sheets',len(sheets),'rows',stats['rows'],flush=True)
 report={'archive_sha256':BASE,'stage':'S04 intermediate; hierarchy not fully resolved','sheets':sheets,'skipped':skipped,'stats':dict(stats),'states':dict(states),'national_candidates':national,'residuals':issues,'output_sha256':file_sha(target)}
 (out/'territorial_matrix_profile.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('TERRITORIAL_PROFILE',json.dumps({k:v for k,v in report.items() if k not in ('sheets','national_candidates','residuals')},ensure_ascii=False),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.base,a.out)
