#!/usr/bin/env python3
"""Profile explicit Motus-E national charging summary blocks (not article-title dating)."""
import argparse, collections, csv, json, re
from pathlib import Path
from bs4 import BeautifulSoup
from profile_motus_workbooks import read_archive,sha,require
MONTHS=dict(zip('gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split(),range(1,13)))
METRICS={'punti di ricarica':'installed_public_points','infrastrutture':'installed_public_stations','infrastrutture di ricarica':'installed_public_stations','stazioni di ricarica':'installed_public_stations','location':'public_locations','pool di ricarica':'public_pools'}
def clean(e):return e.get_text(' ',strip=True)
def period(s):
 m=re.search(r'\b('+'|'.join(MONTHS)+r')\s+(20\d\d)\b',s.lower());return f'{m[2]}-{MONTHS[m[1]]:02d}' if m else ''
def dates(s):
 values=set()
 for e in s.select('script[type="application/ld+json"]'):
  try:d=json.loads(e.string or e.get_text())
  except (ValueError,TypeError):continue
  for v in d.get('@graph',[d]) if isinstance(d,dict) else []:
   if isinstance(v,dict) and isinstance(v.get('datePublished'),str):values.add(v['datePublished'])
 return sorted(values)
def run(archive,out):
 z,m=read_archive(archive);out.mkdir(parents=True,exist_ok=False);facts=[];page_info=[];skipped=[]
 with z:
  for r in m['references']:
   if r['kind']!='article':continue
   b=z.read(r['path']);s=BeautifulSoup(b,'html.parser');main=s.select_one('.elementor-widget-theme-post-content') or s.select_one('article') or s.select_one('main');published=dates(s);blocks=0
   if main:
    for index,h in enumerate(main.find_all(['h3','h4']),1):
     heading=clean(h)
     if not re.match(r'Punti di ricarica e(?:d)? infrastrutture\b',heading,re.I):continue
     blocks+=1;rows=[];p=period(heading)
     if h.name=='h3':
      for el in h.parent.select('.container-single-number'):
       l=el.select_one('.title-number');v=el.select_one('.content-numbers .number, .content-numbers .number-small');
       if l and v:rows.append((clean(l),clean(v)))
     else:
      for el in h.parent.parent.select('p.text'):
       v=el.find_next_sibling('p',class_='dato')
       if v:rows.append((clean(el),clean(v)))
     for j,(l,v) in enumerate(rows,1):
      metric=METRICS.get(l.lower().removeprefix('totale ').strip())
      if not metric or not re.fullmatch(r'\d{1,3}(?:\.\d{3})+|\d+',v):skipped.append(dict(url=r['url'],heading=heading,label=l,value=v));continue
      facts.append(dict(snapshot_sha256=r['sha256'],url=r['url'],heading_index=index,measure_index=j,heading=heading,period_label=p,published_jsonld='|'.join(published),original_label=l,original_value=v,value=int(v.replace('.','')),metric=metric,quality_flag='' if p else 'reference_period_unresolved'))
   page_info.append(dict(url=r['url'],snapshot_sha256=r['sha256'],main_found=bool(main),published_jsonld=published,charging_blocks=blocks))
 require(len({(x['snapshot_sha256'],x['heading_index'],x['measure_index']) for x in facts})==len(facts),'duplicate physical key')
 with (out/'html_summary_positions.csv').open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(facts[0]),lineterminator='\n');w.writeheader();w.writerows(facts)
 by=collections.defaultdict(set)
 for x in facts:
  if x['period_label']:by[x['period_label'],x['metric']].add(x['value'])
 summary=dict(articles=len(page_info),main_found=sum(x['main_found'] for x in page_info),article_publication_candidates=sum(bool(x['published_jsonld']) for x in page_info),charging_blocks=sum(x['charging_blocks'] for x in page_info),articles_with_charging_blocks=sum(x['charging_blocks']>0 for x in page_info),positions=len(facts),explicit_period_positions=sum(bool(x['period_label']) for x in facts),undated_positions=sum(not x['period_label'] for x in facts),distinct_periods=sorted({x['period_label'] for x in facts if x['period_label']}),conflicting_dated_values=[dict(period=p,metric=m,values=sorted(v)) for (p,m),v in sorted(by.items()) if len(v)>1],skipped=skipped,hashes={'html_summary_positions.csv':sha((out/'html_summary_positions.csv').read_bytes())})
 (out/'html_profile.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.archive,a.out)
