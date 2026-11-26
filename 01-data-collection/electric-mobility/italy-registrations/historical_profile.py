#!/usr/bin/env python3
"""Historical annual printed market tables: preserve physical cells, vintages and grouped war gap."""
import argparse,collections,hashlib,json,re,zipfile
from pathlib import Path
import fitz
from profile_unrae import grouped_lines,text_line,file_hash,HASHES
from unrae_cells import require,parse_num,NUM,DASH
PAGES={'677b2852':7,'3072c783':8,'208f454d':7,'dcbeda8b':8,'000128c1':8,'814d97e1':8,'65324173':13,'8bda8803':15,'9be6eb92':15,'c4e538fb':14,'7e37c30b':15,'a87cceb3':15,'ba984017':16,'6ebf0fb2':15,'288753c4':15,'78b0c96a':15,'83406d2b':15,'81c153ba':16}
OLD={'677b2852','3072c783','208f454d'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=3,type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();pdfs={};zs=[]
 for path,h in zip(a.archives,HASHES):
  require(file_hash(path)==h,'archive hash');z=zipfile.ZipFile(path);zs.append(z);m=json.loads(z.read('manifest.json'))
  for x in m['attachments']:
   if 'sha256' in x and x['sha256'] not in pdfs:pdfs[x['sha256']]=(z,x['path'])
 cells=[];reports=[];stats=collections.Counter();variants=collections.defaultdict(set)
 for prefix,pageno in PAGES.items():
  sh=next(x for x in pdfs if x.startswith(prefix));z,member=pdfs[sh];b=z.read(member);require(hashlib.sha256(b).hexdigest()==sh,'PDF hash');d=fitz.open(stream=b,filetype='pdf');pg=d[pageno-1];lines=grouped_lines(pg);title=next(t for t in map(text_line,lines) if re.search(r'IL MERCATO IN ITALIA DEGLI AUTOVEICOLI DAL 1928',t,re.I));last=int(re.search(r'AL (20\d\d)',title,re.I)[1]);width=pg.rect.width
  # left/right columns contain independent year series. 2011 has staggered baselines.
  split=width/2;metrics=['passenger_cars_count','foreign_passenger_cars_count','foreign_passenger_cars_share_pct','commercial_industrial_bus_count','foreign_commercial_industrial_bus_count','foreign_commercial_industrial_bus_share_pct'] if prefix in OLD else ['passenger_cars_count','commercial_industrial_bus_count'];n=len(metrics);periods=[]
  for side in range(2):
   fragments=[(i+1,[w for w in l if (w['bbox'][0]>=split)==bool(side)]) for i,l in enumerate(lines)]
   def is_year(w):return bool(re.fullmatch(r'(?:19\d\d|20\d\d)\*?',w['text']))
   sample=next(l for _,l in fragments if len(l)==n+1 and is_year(l[0]) and all(NUM.fullmatch(w['text']) for w in l[1:]) and all(w['text'] not in DASH for w in l[1:]))
   anchor=[w['bbox'][2] for w in sample[1:]];mind=min(y-x for x,y in zip(anchor,anchor[1:]));cut=anchor[0]-mind*.5
   for ri,l in fragments:
    if re.search(r"AUTOVEICOLI DAL",text_line(lines[ri-1]),re.I):continue
    # 2011's first right row can share the line with header words; only numeric year within that half counts.
    idx=next((j for j,w in enumerate(l) if is_year(w) or re.fullmatch(r'1943(?:,|/44/45)',w['text'])),None)
    if idx is None:continue
    l=l[idx:];token=l[0]['text'];war=token in ('1943,','1943/44/45');year=1943 if war else int(token.rstrip('*'))
    if not 1928<=year<=last:continue
    yend=1945 if war else year
    if war and token=='1943,':require([w['text'] for w in l[:3]]==['1943,','1944,','1945'],'war label');year_label='1943, 1944, 1945';l=l[3:]
    else:year_label=token;l=l[1:]
    provisional=year_label.endswith('*') or bool(l and l[0]['text']=='*')
    if l and l[0]['text']=='*':year_label+=' *';l=l[1:]
    if not l:continue # heading year is not a data row
    if not NUM.fullmatch(l[0]["text"]):continue # footer/header, not a numeric row
    vals=[None]*n;boxes=[None]*n
    for w in l:
     if not NUM.fullmatch(w['text']):
      # footnote after final value (2009/2010 table).
      require(all(v is not None for v in vals),'unexpected historical token '+str((prefix,side,year,w['text'])));break
     x=w['bbox'][2];j=min(range(n),key=lambda k:abs(x-anchor[k]));require(abs(x-anchor[j])<mind*.45 and vals[j] is None,'historical geometry '+str((prefix,side,year,w,anchor)));vals[j]=w['text'];boxes[j]=w['bbox']
    require(vals[0] is not None and vals[3 if n==6 else 1] is not None,'missing core total '+str((prefix,year,vals)))
    periods.append((year,yend));
    for j,t in enumerate(vals):
     v=parse_num(t);kind='blank' if t is None else 'dash' if t in DASH else 'numeric';stats[kind]+=1;require(v is None or not metrics[j].endswith('_count') or v==v.to_integral_value() and v>=0,'count');cells.append({'cell_id':hashlib.sha256(json.dumps([sh,pageno,side+1,ri,j+1],separators=(',',':')).encode()).hexdigest(),'pdf_sha256':sh,'page':pageno,'table_side':side+1,'row':ri,'column':j+1,'source_year_label':year_label,'year_start':year,'year_end':yend,'metric':metrics[j],'provisional_printed':provisional,'original_token':t,'value':str(v) if v is not None else None,'cell_state':kind,'bbox':boxes[j]});
     if v is not None and j in (0,3 if n==6 else 1):variants[(year,metrics[j])].add(str(v))
  expected={(y,1945 if y==1943 else y) for y in range(1928,last+1) if y not in (1944,1945)};require(len(periods)==len(set(periods)) and set(periods)==expected,'period census '+str((prefix,last,sorted(expected-set(periods)),sorted(set(periods)-expected))));reports.append({'sha256':sh,'page':pageno,'last_year':last,'printed_periods':len(periods),'metrics':metrics});print(prefix,last,len(periods),n)
 require(len(cells)==len({c['cell_id'] for c in cells}),'duplicate historical cells');qa={'reports':reports,'stats':dict(stats),'cells':len(cells),'core_year_metric_groups_with_revision':sum(len(v)>1 for v in variants.values()),'scope':'all 18 identified annual summary vintage tables; grouped 1943–1945 missing preserved as one source interval'};a.out.mkdir(exist_ok=True,parents=True);(a.out/'historical_cells_qa.json').write_text(json.dumps(qa,indent=2)+'\n');(a.out/'historical_cells_candidate.jsonl').write_text(''.join(json.dumps(c,ensure_ascii=False)+'\n' for c in cells),encoding='utf8');print('HISTORICAL_PROFILE',len(cells),stats,qa['core_year_metric_groups_with_revision'])
 for z in zs:z.close()
if __name__=='__main__':main()
