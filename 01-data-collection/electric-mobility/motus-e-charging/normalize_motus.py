#!/usr/bin/env python3
"""Consolidate verified Motus-E profiles into shared infrastructure facts and native workbook cells."""
import argparse,collections,csv,datetime as dt,hashlib,json,re,subprocess,sys,unicodedata,zipfile
from decimal import Decimal as D,ROUND_HALF_UP
from pathlib import Path
from profile_r2 import BASE,R2,REGIONS,period,require,sha,write
HERE=Path(__file__).resolve().parent
SID='ELECTRIC_MOBILITY__MOTUS_E_CHARGING'
def read(p):
 with p.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def addr(a):
 m=re.fullmatch(r'([A-Z]+)(\d+)',a);require(m,'address');c=0
 for s in m[1]:c=c*26+ord(s)-64
 return int(m[2]),c
def slug(s):return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s.replace('’',"'")).encode('ascii','ignore').decode().lower()).strip('-')
def geo(g,flag=''):
 if g=='Italia':return 'italy'
 if 'city' in flag:return 'italy/municipality/'+slug(g)
 if g in ('Nord Italia','Centro Italia','Sud Italia e Isole'):return 'italy/macro/'+slug(g)
 require(slug(g) in {slug(r) for r in REGIONS},'unknown region '+g);return 'italy/region/'+slug(g)
def run(archives,out):
 out.mkdir(parents=True,exist_ok=False);w=out/'profiles';w.mkdir()
 for script,args in [('profile_motus_workbooks.py',['--archive',str(archives[0]),'--out',str(w/'wb')]),('profile_motus_html.py',['--archive',str(archives[0]),'--out',str(w/'html')]),('profile_r2.py',['--archives',*map(str,archives),'--out',str(w/'r2')]),('visual_review.py',['--archives',*map(str,archives),'--out',str(w/'visual')])]:
  p=subprocess.run([sys.executable,str(HERE/script),*args],capture_output=True,text=True,encoding='utf8');require(p.returncode==0,script+' failed: '+p.stderr);print('PROFILE_PASS',script,flush=True)
 refs=collections.defaultdict(list);snapshots=[];docs={};facts=[];raw={};exact={};rounded=0
 for path,h in zip(archives,(BASE,R2)):
  require(digest(path)==h,'archive hash')
  with zipfile.ZipFile(path) as z:
   for r in json.loads(z.read('manifest.json'))['references']:refs[r['sha256']].append(dict(archive=path.name,archive_sha256=h,**r))
 require(len(refs)==326 and sum(map(len,refs.values()))==359,'archive census')
 for h,rr in sorted(refs.items()):
  r=rr[0];t=dt.datetime.fromisoformat(r['retrieved_utc']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat();snapshots.append(dict(source_id=SID,snapshot_sha256=h,raw_file_path=r['archive']+'!'+r['path'],retrieved_at=t,published_at=''))
 def doc(h,section,family,r,c):
  d=sha((SID+'\n'+h+'\n'+section).encode());a=refs[h][0]
  if d not in docs:docs[d]=dict(source_id=SID,document_id=d,snapshot_sha256=h,archive_sha256=a['archive_sha256'],archive_name=a['archive'],object_path=a['path'],source_url=a['url'],page_key=section,page_sha256='',page_url=a.get('parent') or (a.get('parent_urls') or [''])[0],retrieved_utc=a['retrieved_utc'],family=family,file_geography='italy',header_present=int(family!='motus_html'),data_rows=0,columns=0)
  v=docs[d];v['data_rows']=max(v['data_rows'],r);v['columns']=max(v['columns'],c);return d
 def add(h,section,family,r,c,g,label,p,freq,metric,unit,series,token,value,flag):
  nonlocal rounded
  d=doc(h,section,family,r,c);key=(d,r,c);state='blank' if value is None else 'numeric';val=''
  if value is not None:
   require(value.is_finite() and value>=0,'nonfinite/negative');q=value.quantize(D('0.0001'),rounding=ROUND_HALF_UP);val=format(q,'f')
   if q!=value:require(family=='motus_workbook','unexpected precision');flag+=';shared_decimal4_projection';rounded+=1
  facts.append(dict(source_id=SID,document_id=d,source_snapshot_sha256=h,row_no=r,column_no=c,geography=g,original_row_label=label,period_label=p,frequency=freq,metric=metric,unit=unit,regime='Motus-E as reported',original_header=series,series_label=series,original_value=token,cell_state=state,value=val,quality_flag=flag.strip(';')))
  if family=='motus_workbook':
   if value is not None:require(key in raw and raw[key]['decoded']==token,'physical workbook readback');require(-value.as_tuple().exponent<=20,'exact decimal scale');exact[key]=format(value,'f')
   else:require(key not in raw or raw[key]['decoded'] is None,'blank readback')
 for path in [w/'wb/workbook_cells.jsonl',w/'r2/recovery_workbook_cells.jsonl']:
  for line in path.read_text(encoding='utf8').splitlines():
   x=json.loads(line);r,c=addr(x['address']);d=doc(x['snapshot_sha256'],'xlsx/'+x['sheet'],'motus_workbook',r,c);k=(d,r,c);require(k not in raw,'raw duplicate');raw[k]=x
 units={'installed_public_points':'points','installed_public_stations':'stations','public_locations':'locations','installed_points_power_class':'points','share_excluding_unknown_fraction':'fraction','reported_cagr_fraction':'fraction','reported_growth_from_sep2019_fraction':'fraction','public_pools':'pools'}
 for path in [w/'wb/workbook_observations.csv',w/'r2/recovery_workbook_observations.csv']:
  for x in read(path):
   r,c=addr(x['address']);p=period(x['period_label']);token=x['original_value'];v=D(token) if token else None;m=x['metric'];flag=''
   if v is not None and units[m] in ('points','stations','locations') and v!=v.to_integral_value():flag+=';source_fractional_count'
   if x.get('formula'):flag+=';cached_formula_no_recalculation'
   if p=='2020-02':flag+=';conflicting_Jan_Feb_reference_in_report'
   if m in ('reported_cagr_fraction','reported_growth_from_sep2019_fraction'):flag+=';reported_growth_definition_as_printed'
   label=x.get('series_label') or x['original_label'];add(x['snapshot_sha256'],'xlsx/'+x['sheet'],'motus_workbook',r,c,geo(x['geography']),x['geography']+' | '+x.get('original_period',x['period_label']),p,'reference_month',m,units[m],label,token,v,flag)
 native=[dict(source_id=SID,document_id=d,source_snapshot_sha256=x['snapshot_sha256'],row_no=r,column_no=c,cell_json=json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')),exact_numeric_value=exact.get((d,r,c),'')) for (d,r,c),x in sorted(raw.items())]
 hp=json.loads((w/'html/html_profile.json').read_text());conflicts={(x['period'],x['metric']) for x in hp['conflicting_dated_values']}
 for x in read(w/'html/html_summary_positions.csv'):
  p=x['period_label'];m=x['metric'];flag=x['quality_flag']+(';conflicting_dated_html_values' if (p,m) in conflicts else '');add(x['snapshot_sha256'],'html/charging_summary','motus_html',int(x['heading_index']),int(x['measure_index']),'italy',x['heading'],p,'reference_month' if p else 'undated',m,units[m],x['original_label'],x['original_value'],D(x['value']),flag)
 for x in read(w/'visual/visual_observations.csv'):
  family='motus_pdf' if x['section'].startswith('pdf_page:') else 'motus_image';flag=x['quality_flag']+';'+x['method'];add(x['snapshot_sha256'],x['section'],family,int(x['row_no']),int(x['column_no']),geo(x['geography'],flag),x['geography'],x['period_label'],x['frequency'],x['metric'],x['unit'],x['series_label'],x['original_value'],D(x['value']),flag)
 require(len(facts)==1657 and len(native)==1207 and len(exact)==762,'final census');require(len({(x['document_id'],x['row_no'],x['column_no']) for x in facts})==len(facts),'fact duplicate')
 chosen=[]
 for p,n in {'2019-09':10647,'2020-12':19324,'2021-12':26024,'2022-12':36772,'2023-12':50678,'2024-12':64391,'2025-12':73047}.items():
  a=[f for f in facts if f['period_label']==p and f['geography']=='italy' and f['metric']=='installed_public_points' and f['value'] and D(f['value'])==n and docs[f['document_id']]['family']=='motus_pdf' and ('selected_text' in docs[f['document_id']]['page_key'] or 'historical_comparison' in docs[f['document_id']]['page_key'])];require(len(a)==1,'headline selection '+p);f=a[0];chosen.append(dict(period=p,value=n,document_id=f['document_id'],row_no=f['row_no'],column_no=f['column_no']))
 for name,x in [('motus_snapshots.csv',snapshots),('motus_documents.csv',sorted(docs.values(),key=lambda x:x['document_id'])),('motus_observations.csv',sorted(facts,key=lambda x:(x['document_id'],x['row_no'],x['column_no']))),('motus_workbook_cells.csv',native),('motus_annual_headlines.csv',chosen)]:write(out/name,x)
 summary=dict(stage='S06 candidate; real SQL pending',archives={p.name:h for p,h in zip(archives,(BASE,R2))},references=359,snapshots=len(snapshots),documents=len(docs),facts=len(facts),by_family=dict(collections.Counter(docs[f['document_id']]['family'] for f in facts)),numeric=sum(f['cell_state']=='numeric' for f in facts),blank=sum(f['cell_state']=='blank' for f in facts),workbook_raw_cells=len(native),exact_workbook_numeric=len(exact),shared_decimal4_projections=rounded,selected_annual_headlines=len(chosen),export_sha256={p.name:digest(p) for p in sorted(out.glob('*.csv'))},profile_sha256={str(p.relative_to(out)):digest(p) for p in sorted(w.rglob('*.json'))})
 (out/'manifest.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8');print('MOTUS_NORMALIZE_PASS',json.dumps(summary),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=2,type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.archives,a.out)
