#!/usr/bin/env python3
"""Replay the four frozen archives and normalize the explicitly reviewed registration tables.
Research copies/derived rows are local-only pending redistribution review.
"""
import argparse, calendar, collections, csv, datetime as dt, decimal, gzip, hashlib, io, json, re, subprocess, sys, zipfile
from pathlib import Path
from html.parser import HTMLParser
import fitz
from profile_unrae import file_hash, HASHES, grouped_lines, text_line
from legacy_profile import SHA as LEGACY_SHA
from unrae_cells import require, D
from unrae_annual import MONTHS
HERE=Path(__file__).resolve().parent
SID='ELECTRIC_MOBILITY__ITALY_REGISTRATIONS'
URL='https://www.unrae.it/dati-statistici/immatricolazioni'
ARCHIVE_HASHES=(*HASHES,LEGACY_SHA)
FIELDS=('source_id','source_snapshot_sha256','cell_id','family','page','table_key','row_no','column_no','geo','market_scope','source_heading','label','role','parent_label','metric','period_start','period_end','report_month','report_year','comparison_year','original_token','cell_state','value','bbox','quality_flag')
META_FIELDS=('source_id','snapshot_sha256','archive_sha256','archive_name','member_path','url','published_date','retrieved_at','publication_date_status')

def sha(b):return hashlib.sha256(b).hexdigest()
def ymd(year,month=1,day=1):return dt.date(year,month,day).isoformat()
def endmonth(y,m):return ymd(y,m,calendar.monthrange(y,m)[1])
def load(path):return [json.loads(x) for x in path.read_text(encoding='utf8').splitlines()]
def write_csv(path,fields,rows):
 buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);b=buf.getvalue().encode('utf8');path.write_bytes(b);return {'rows':len(rows),'sha256':sha(b)}
class PageDate(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.parts=[]
 def handle_data(self,d):self.parts.append(d)
def parse_date(data):
 p=PageDate();p.feed(data.decode('utf8',errors='replace'));text=' '.join(' '.join(p.parts).split());matches=re.findall(r'Periodo di pubblicazione\s*:\s*(\d{1,2})\s+('+'|'.join(MONTHS)+r')\s+(20\d\d)',text,re.I)
 if len(set(matches))==1:
  d,m,y=matches[0];return ymd(int(y),MONTHS.index(m.lower())+1,int(d))
 return None

def source_inventory(archives):
 pdfs={};by_article=collections.defaultdict(set);dates=collections.defaultdict(set);zs=[]
 for path,h in zip(archives,ARCHIVE_HASHES):
  require(file_hash(path)==h,'archive SHA mismatch '+str(path));z=zipfile.ZipFile(path);zs.append(z);require(z.testzip() is None,'CRC');m=json.loads(z.read('manifest.json'))
  for a in m.get('articles',[]):
   if a.get('path') and a.get('sha256'):
    b=z.read(a['path']);require(sha(b)==a['sha256'] and len(b)==a['bytes'],'HTML mismatch');day=parse_date(b)
    if day and a.get('id'):
     # Only date claims from actual publication pages, not related-link lists.
     for url in a.get('attachment_urls',a.get('pdf_urls',[])):
      by_article[str(a['id'])].add(url);dates[(str(a['id']),url)].add(day)
  for a in m['attachments']:
   sh=a.get('sha256')
   if not sh:continue
   if a.get('storage')=='base':require(sh in pdfs,'missing base member');continue
   b=z.read(a['path']);require(sha(b)==sh and len(b)==a['bytes'],'PDF mismatch');entry=pdfs.setdefault(sh,{'z':z,'member_path':a['path'],'archive_sha256':h,'archive_name':path.name,'url':a.get('final_url',a.get('url')),'retrieved_at':a.get('retrieved_utc'),'refs':[]})
   entry['refs'].append(a)
 for sh,entry in pdfs.items():
  ds=set()
  for a in entry['refs']:
   for aid in a.get('article_ids',a.get('articles',[])):
    for u in {a.get('url'),a.get('original_url'),a.get('final_url')}:
     if u:ds.update(dates.get((str(aid),u),set()))
  entry['published_date']=next(iter(ds)) if len(ds)==1 else None
  entry['publication_date_status']='official_article_unique' if len(ds)==1 else 'conflicting_article_dates' if ds else 'not_verified'
 return pdfs,zs

def flags_for(monthly,annual,historical):
 flags=collections.defaultdict(set);checks=collections.Counter();examples=[]
 def test(c,expected,kind):
  if c['value'] is None:return
  checks[kind]+=1;v=D(c['value']);tol=D(5).scaleb(v.as_tuple().exponent-1) if 'pct' in kind else D(0)
  if abs(v-expected)>tol:
   flags[c['cell_id']].add(kind);examples.append({'cell_id':c['cell_id'],'kind':kind,'delta':str(v-expected),'tolerance':str(tol)})
 tables=collections.defaultdict(list)
 for c in monthly:tables[(c['pdf_sha256'],c['page'])].append(c)
 for key,cs in tables.items():
  rows=collections.defaultdict(dict)
  for c in cs:rows[c['row']][c['column']]=c
  total=rows[max(rows)];require(total[1]['role']=='market_total','total row');n=len(total);countcols=[1,2] if n==5 else [1,2,4,5]
  for j in countcols:
   comp=[r[j] for r in rows.values() if r[j]['role']=='category'];v=total[j]
   if v['value'] is not None:
    checks['market_total_partial' if any(c['value'] is None for c in comp) else 'market_total_complete']+=1
    expected=sum((D(c['value']) for c in comp if c['value'] is not None),D(0))
    if D(v['value'])!=expected:
     flags[v['cell_id']].add('market_total_residual');examples.append({'cell_id':v['cell_id'],'kind':'market_total_residual','delta':str(D(v['value'])-expected),'tolerance':'0'})
  for r in rows.values():
   for count,share in ([(1,4),(2,5)] if n==5 else [(1,7),(2,8),(4,9),(5,10)]):
    if r[count]['value'] is not None and total[count]['value'] is not None and D(total[count]['value']):test(r[share],D(r[count]['value'])*100/D(total[count]['value']),'share_pct_mismatch')
   for a,b,ch in ([(1,2,3)] if n==5 else [(1,2,3),(4,5,6)]):
    cur,prior=(a,b) if int(r[a]['year'])>int(r[b]['year']) else (b,a)
    if r[cur]['value'] is not None and r[prior]['value'] is not None and D(r[prior]['value']):test(r[ch],(D(r[cur]['value'])/D(r[prior]['value'])-1)*100,'change_pct_mismatch')
 idx={(c['pdf_sha256'],c['year'],c['table'],c['row']):c for c in annual};den={(c['pdf_sha256'],c['year'],c['table']):c for c in annual if c['label'].lower()=='totale mercato'}
 require(len(idx)==len(annual),'annual cell key duplicate')
 for c in annual:
  counterpart={'annual_share_pct':'annual_count','monthly_share_of_annual_pct':'monthly_count'}.get(c['table'])
  if not counterpart or c['value'] is None:continue
  key=(c['pdf_sha256'],c['year'],counterpart);num=idx[(*key,c['row'])];total=den[key];require(num['label'].lower()==c['label'].lower(),'annual share row mismatch')
  if num['value'] is None or total['value'] is None or not D(total['value']):checks['annual_share_no_counterpart']+=1;flags[c['cell_id']].add('share_denominator_or_numerator_missing');continue
  test(c,D(num['value'])*100/D(total['value']),'annual_share_pct_mismatch')
 histidx={(c['pdf_sha256'],c['year_start'],c['metric']):c for c in historical};require(len(histidx)==len(historical),'historical cell key duplicate')
 for c in historical:
  if not c['metric'].startswith('foreign_') or not c['metric'].endswith('_share_pct') or c['value'] is None:continue
  num=histidx[(c['pdf_sha256'],c['year_start'],c['metric'].replace('_share_pct','_count'))];total=histidx[(c['pdf_sha256'],c['year_start'],c['metric'].removeprefix('foreign_').replace('_share_pct','_count'))]
  if num['value'] is not None and total['value'] is not None and D(total['value']):test(c,D(num['value'])*100/D(total['value']),'historical_share_pct_mismatch')
 return flags,{'checks':dict(checks),'exception_counts':dict(collections.Counter(e['kind'] for e in examples)),'exceptions':examples}

def normalize(archives,profile_dir,out):
 indexed=load(profile_dir/'indexed/monthly_cells_candidate.jsonl');legacy=load(profile_dir/'legacy_cells_candidate.jsonl');annual=load(profile_dir/'indexed/annual_cells_candidate.jsonl');historical=load(profile_dir/'historical_cells_candidate.jsonl')
 physical=json.loads((profile_dir/'physical_cell_review.json').read_text());require(physical['cells']==50755 and physical['nonblank_token_matches']==50011,'physical proof mismatch')
 flags,qa=flags_for(indexed+legacy,annual,historical);pdfs,zs=source_inventory(archives);headings={};rows=[];annualparents={};used=set()
 # Explicit row order is necessary because 'di cui plug-in' and hybrid subtypes repeat.
 for c in annual:
  if c['column']!=1:continue
  key=(c['pdf_sha256'],c['table']);low=c['label'].lower();parent=annualparents.get((*key,'parent'))
  if c['table'] in ('monthly_count','monthly_share_of_annual_pct'):role='market_total' if low=='totale mercato' else 'calendar_month';parent=None
  elif low.startswith(('di cui','- "')):role='subcategory';require(parent is not None,'annual parent missing')
  elif low.startswith(('totale ecv','ibride elettriche totali')):role='overlap_aggregate';parent=None
  elif low=='totale mercato':role='market_total';parent=None
  else:role='category';parent=None;annualparents[(*key,'parent')]=c['label']
  annualparents[(*key,c['row'])]=(role,parent)
 historical_reports={x['sha256']:x['last_year'] for x in json.loads((profile_dir/'historical_cells_qa.json').read_text())['reports']}
 annual_reports={x['sha256']:max(x['years']) for x in json.loads((profile_dir/'indexed/annual_cells_qa.json').read_text())['reports']}
 for family,cs in [('indexed',indexed),('legacy',legacy),('annual',annual),('historical',historical)]:
  for c in cs:
   sh=c['pdf_sha256'];used.add(sh);key=(sh,c['page'],family)
   if key not in headings:
    p=pdfs[sh];d=fitz.open(stream=p['z'].read(p['member_path']),filetype='pdf');ls=list(map(text_line,grouped_lines(d[c['page']-1])));d.close()
    if family in ('indexed','legacy'):
     head=next(t for t in ls if 'STRUTTURA DEL MERCATO ITALIANO' in t.upper());sub=next(t for t in ls if t.upper().startswith('IMMATRICOLAZIONI'));headings[key]=head+' | '+sub
    elif family=='historical':headings[key]=next(t for t in ls if 'AUTOVEICOLI DAL 1928' in t.upper())
    else:headings[key]='Annual statistical summary: '+str(annual_reports[sh])
   heading=headings[key];metric=c.get('metric',c.get('table'));year=int(c.get('year',c.get('year_start')));comparison=c.get('comparison_year');report_month=None;label=c.get('label',c.get('source_year_label'));parent=c.get('parent');role=c.get('role');table_key='powertrain' if family in ('indexed','legacy') else c.get('table','historical_side_'+str(c.get('table_side')));f=flags.get(c['cell_id'],set()).copy()
   if family in ('indexed','legacy'):
    report_month=c['report_month_hint']+'-01';report_year=int(report_month[:4]);m=int(report_month[5:7]);start=ymd(year,1 if metric.startswith('ytd') else m);end=endmonth(year,m)
    if family=='legacy':scope='legacy_printed_market'
    elif 'AL NETTO DEL NOLEGGIO' in heading.upper():scope='ex_rental';require(c['scope_hint']=='ex_rental','scope conflict')
    else:scope='whole_market_as_reported';require(c['scope_hint']=='whole_or_unresolved','scope conflict')
   elif family=='annual':
    scope='annual_summary_as_reported';report_year=annual_reports[sh];role,parent=annualparents[(sh,c['table'],c['row'])];m=MONTHS.index(label.lower())+1 if role=='calendar_month' else None
    start=ymd(year,m or 1);end=endmonth(year,m or 12)
    if role=='market_total' and metric=='monthly_count':metric='annual_total_from_month_table_count'
    if role=='market_total' and metric=='monthly_share_of_annual_pct':metric='annual_total_from_month_table_share_pct'
   else:
    scope='historical_market_as_reported';report_year=historical_reports[sh];role='historical_period';start=ymd(year);end=ymd(c['year_end'],12,31)
    if c['provisional_printed']:f.add('source_provisional')
   if c['cell_state']=='source_error':f.add('source_error')
   rows.append(dict(zip(FIELDS,(SID,sh,c['cell_id'],family,c['page'],table_key,c['row'],c['column'],'IT',scope,heading,label,role,parent,metric,start,end,report_month,report_year,comparison,c['original_token'],c['cell_state'],c['value'],json.dumps(c['bbox'],separators=(',',':')) if c['bbox'] is not None else None,';'.join(sorted(f)) or None))))
 require(len(rows)==len({r['cell_id'] for r in rows})==50755,'cell census');require(len(used)==199,'snapshot census');require(len({(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']) for r in rows})==len(rows),'physical key duplicate')
 meta=[dict(zip(META_FIELDS,(SID,sh,pdfs[sh]['archive_sha256'],pdfs[sh]['archive_name'],pdfs[sh]['member_path'],pdfs[sh]['url'],pdfs[sh]['published_date'],pdfs[sh]['retrieved_at'],pdfs[sh]['publication_date_status']))) for sh in sorted(used)]
 rows.sort(key=lambda r:(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']))
 out.mkdir(exist_ok=True,parents=True);qa.update(exports={'unrae_cells.csv':write_csv(out/'unrae_cells.csv',FIELDS,rows),'unrae_snapshots.csv':write_csv(out/'unrae_snapshots.csv',META_FIELDS,meta)},state_counts=dict(collections.Counter(r['cell_state'] for r in rows)),scope_counts=dict(collections.Counter(r['market_scope'] for r in rows)),publication_date_status=dict(collections.Counter(r['publication_date_status'] for r in meta)),quality_flags=dict(collections.Counter(v for r in rows if r['quality_flag'] for v in r['quality_flag'].split(';'))),physical_review=physical,archives=dict(zip([p.name for p in archives],ARCHIVE_HASHES)),source_scope='frozen indexed monthly and bounded legacy reports, 18 annual summary and 18 historical tables; not exhaustive of all UNRAE publications',source_data_redistribution='not authorized; local research copy only',legacy_missing_publications=21,corrections=0)
 (out/'normalization_qa.json').write_text(json.dumps(qa,indent=2,sort_keys=True)+'\n',encoding='utf8');print('UNRAE_NORMALIZATION_PASS',json.dumps({k:v for k,v in qa.items() if k!='exceptions'},sort_keys=True));
 for z in zs:z.close()
 return qa

def main():
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=4,type=Path,required=True);p.add_argument('--ember',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--reuse-profile',type=Path);a=p.parse_args();require(fitz.VersionBind=='1.26.7','PyMuPDF version differs');out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);prof=a.reuse_profile or out/'profile'
 if not a.reuse_profile:
  prof.mkdir(parents=True,exist_ok=False)
  def run(name,*args):subprocess.run([sys.executable,str(HERE/name),*map(str,args)],check=True)
  run('profile_unrae.py','--base',a.archives[0],'--recovery',a.archives[1],'--final',a.archives[2],'--ember',a.ember,'--out',prof/'indexed')
  run('unrae_cells.py','--profile-dir',prof/'indexed');run('unrae_annual.py','--archives',*a.archives[:3],'--profile-dir',prof/'indexed');run('legacy_profile.py','--archive',a.archives[3],'--out',prof);run('historical_profile.py','--archives',*a.archives[:3],'--out',prof);run('check_source_cells.py','--archives',*a.archives,'--profile-dir',prof)
 normalize(a.archives,prof,out)
if __name__=='__main__':main()
