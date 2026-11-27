#!/usr/bin/env python3
"""Extract five pre-2005 passenger-car COPERT sheets without harmonizing ECE classes."""
import argparse,collections,gzip,io,json
from pathlib import Path
from profile_recovered import BASE,archive,require,sha,file_sha
from read_core import core,members,xls,norm

def run(base,out):
 out.mkdir(parents=True,exist_ok=True);stats=collections.Counter();sheets=[];issues=[];target=out/'legacy_copert_rows.jsonl.gz'
 with archive(base,BASE)[0] as z,target.open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0) as gz,io.TextIOWrapper(gz,encoding='utf8',newline='\n') as f:
  for y,basis,a,_,_,_ in core(z):
   if y>2004:continue
   for m,b in members(z.read(a['path']),Path(a['path']).suffix):
    if 'copert' not in m.lower() or not m.lower().endswith('.xls'):continue
    bh=sha(b)
    for sh,rs in xls(b,lambda n:norm(n).startswith(('av per','av_copert'))):
     header=None;context=[];active_context=[];st=collections.Counter();header_row=None
     for i,r in sorted(rs.items()):
      if not r:continue
      if y==2002 and len(r)==1 and isinstance(r.get(0),str):context.append([i,r[0]]);continue
      if y==2002:
       is_header=isinstance(r.get(0),str) and any(c>0 and isinstance(v,str) and v.strip().upper()=='TOTALE' for c,v in r.items())
      else:is_header=any(isinstance(v,str) and '91/441 EURO I' in v.upper() for v in r.values())
      if is_header:
       header_row=i;header=dict(r)
       if y==2002:
        if context:active_context=context;context=[]
        start=1
       else:start=min(c for c,v in r.items() if isinstance(v,str) and '91/441 EURO I' in v.upper())
       cols=[c for c,v in sorted(header.items()) if c>=start and isinstance(v,str) and v.strip()];require(str(header[cols[-1]]).strip().upper() in ('TOTALE','TOTALE COMPLESSIVO'),'unexpected header')
       st['headers']+=1;continue
      if header is None:continue
      vals=[r.get(c) for c in cols];nums=[int(v) if isinstance(v,(float,int)) and int(v)==v else None for v in vals]
      if not any(v is not None for v in nums):continue
      require(nums[-1] is not None,'missing total '+str((y,sh,i)))
      st['rows']+=1;st['row_sum_checks']+=1;st['partial_checks']+=int(any(v is None for v in nums[:-1]));delta=nums[-1]-sum(v for v in nums[:-1] if v is not None)
      if delta:issues.append({'year':y,'sheet':sh,'row':i,'delta':delta});st['row_residuals']+=1
      for v,n in zip(vals,nums):st['numeric' if n is not None and n>=0 else 'negative_count' if n is not None else 'blank' if v is None or v=='' else 'dash' if isinstance(v,str) and v.strip()=='-' else 'other']+=1
      f.write(json.dumps({'year':y,'basis':basis,'archive_sha256':a['sha256'],'member':m,'member_sha256':bh,'sheet':sh,'row':i,'header_row':header_row,'header_context':header.get(0) if y==2002 else None,'preceding_labels':active_context if y==2002 else [],'raw_labels':{str(c+1):v for c,v in sorted(r.items()) if c<start},'columns':[[c+1,header[c],v] for c,v in zip(cols,vals)]},ensure_ascii=False,separators=(',',':'))+'\n')
     require(st['rows']>0,'no observations');sheets.append({'year':y,'sheet':sh,'member_sha256':bh,'stats':dict(st)});stats.update(st)
 require(len(sheets)==5,'legacy sheet census');report={'archive_sha256':BASE,'stage':'S04 intermediate, geography and ECE classes as printed','sheets':sheets,'stats':dict(stats),'residuals':issues,'output_sha256':file_sha(target)};(out/'legacy_copert_profile.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.base,a.out)
