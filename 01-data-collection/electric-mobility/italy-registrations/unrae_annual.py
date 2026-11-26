import fitz,zipfile,pathlib,json,collections,re,sys,hashlib,decimal
from profile_unrae import grouped_lines,text_line
from unrae_cells import parse_num,NUM,DASH,require
D=decimal.Decimal
PAGES={'814d97e1':23,'8bda8803':33,'9be6eb92':33,'c4e538fb':32,'7e37c30b':32,'a87cceb3':32,'ba984017':33,'6ebf0fb2':32,'288753c4':32,'83406d2b':33,'81c153ba':34,'65324173':28,'000128c1':23,'677b2852':19,'3072c783':20,'208f454d':19,'dcbeda8b':23,'78b0c96a':33}
HEAD={'IMMATRICOLAZIONI IN ITALIA DI AUTOVETTURE per mese':'monthly_count','QUOTE DI MERCATO IN ITALIA DI AUTOVETTURE per mese':'monthly_share_of_annual_pct','IMMATRICOLAZIONI IN ITALIA DI AUTOVETTURE per alimentazione':'annual_count','QUOTE DI MERCATO IN ITALIA DI AUTOVETTURE per alimentazione':'annual_share_pct'}
MONTHS='gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split()
def run():
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--archives',nargs=3,type=pathlib.Path,required=True);ap.add_argument('--profile-dir',type=pathlib.Path,required=True);args=ap.parse_args();pdfs={}
 for p in args.archives:
  z=zipfile.ZipFile(p);m=json.loads(z.read('manifest.json'))
  for a in m['attachments']:
   sh=a.get('sha256');
   if sh and sh not in pdfs:pdfs[sh]=(z,a['path'])
 cells=[];reports=[];checks=collections.Counter();exceptions=[];stats=collections.Counter()
 for pre,page in PAGES.items():
  sh=next(x for x in pdfs if x.startswith(pre));z,member=pdfs[sh];d=fitz.open(stream=z.read(member),filetype='pdf');pg=d[page-1];lines=grouped_lines(pg);ls=[text_line(l) for l in lines];titles=[(i,HEAD[t]) for i,t in enumerate(ls) if t in HEAD];require(len(titles) in (3,4),'titles '+pre+str(titles));report={'sha256':sh,'page':page,'tables':[],'date_note':[t for t in ls if 'Elaborazioni UNRAE' in t]};tables={}
  for start,metric in titles:
   header=lines[start+1];ys=[int(w['text']) for w in header if re.fullmatch(r'20\d\d',w['text'])];require(len(ys)==10 and ys==list(range(ys[0],ys[0]+10)),'years '+pre+str(ys));end=next(i for i in range(start+2,len(ls)) if re.match(r'^TOTALE MERCATO\s',ls[i],re.I));rows=lines[start+2:end+1];anchor=[w['bbox'][2] for w in rows[0][-10:]];mind=min(y-x for x,y in zip(anchor,anchor[1:]));cut=anchor[0]-mind*.7;report['tables'].append({'metric':metric,'years':ys,'rows':len(rows)});table=[]
   for ri,l in enumerate(rows,1):
    label=' '.join(w['text'] for w in l if w['bbox'][2]<cut);tokens=[w for w in l if w['bbox'][2]>=cut];require(label and all(NUM.fullmatch(w['text']) for w in tokens),'row '+str((pre,metric,label,tokens)));v=[None]*10;boxes=[None]*10
    for w in tokens:
     x=w['bbox'][2];j=min(range(10),key=lambda k:abs(x-anchor[k]));require(abs(x-anchor[j])<mind*.49 and v[j] is None,'annual geometry '+str((pre,metric,label,w,anchor)));v[j]=w['text'];boxes[j]=w['bbox']
    nums=[parse_num(t) for t in v];table.append((label,nums));stats['rows']+=1
    for j,t in enumerate(v):
     kind='blank' if t is None else 'dash' if t in DASH else 'source_error' if t=='#DIV/0!' else 'numeric';stats[kind]+=1;val=nums[j];require(val is None or not metric.endswith('_count') or val==val.to_integral_value() and val>=0,'count')
     cells.append({'cell_id':hashlib.sha256(json.dumps([sh,page,metric,ri,j+1],separators=(',',':')).encode()).hexdigest(),'pdf_sha256':sh,'page':page,'table':metric,'row':ri,'column':j+1,'label':label,'year':ys[j],'original_token':t,'value':str(val) if val is not None else None,'cell_state':kind,'bbox':boxes[j]})
   tables[metric]=table
  report['years']=ys;reports.append(report)
  for j,y in enumerate(ys):
   month=tables['monthly_count'];annual=tables['annual_count'];require([x[0].lower() for x in month[:-1]]==MONTHS,'month rows')
   checks['monthly_to_annual']+=1;v=sum(r[1][j] for r in month[:-1]);t=month[-1][1][j];diff=v-t
   if diff:exceptions.append({'type':'monthly_to_annual','sha256':sh,'year':y,'delta':str(diff)})
   checks['annual_cross_table_total']+=1
   if annual[-1][1][j]!=t:exceptions.append({'type':'annual_cross_table_total','sha256':sh,'year':y,'delta':str(annual[-1][1][j]-t)})
   components=[r[1][j] for r in annual[:-1] if not re.match(r'(?:di cui|totale ecv|ibride elettriche totali|[-–] ")',r[0],re.I)];checks['annual_components']+=1;diff=sum(x for x in components if x is not None)-t
   if diff:exceptions.append({'type':'annual_components','sha256':sh,'year':y,'delta':str(diff)})
  print(pre,ys,[(x['metric'],x['rows']) for x in report['tables']],report['date_note'])
 require(len(cells)==len({c['cell_id'] for c in cells}),'duplicate annual cell')
 qa={'reports':reports,'stats':dict(stats),'checks':dict(checks),'exception_counts':dict(collections.Counter(e['type'] for e in exceptions)),'exceptions':exceptions};out=args.profile_dir;(out/'annual_cells_qa.json').write_text(json.dumps(qa,indent=2));
 with (out/'annual_cells_candidate.jsonl').open('w',encoding='utf8') as f:
  for c in cells:f.write(json.dumps(c,ensure_ascii=False)+'\n')
 print('ANNUAL QA',len(cells),stats,checks,qa['exception_counts']);print(exceptions[:30])
if __name__=='__main__':run()
