#!/usr/bin/env python3
"""R17A: native summary percentages and selected 2023 treemaps, no inferred chart values."""
import argparse,calendar,collections,csv,hashlib,json,re,zipfile
from decimal import Decimal
from pathlib import Path
import fitz
FIELDS='source_id source_snapshot_sha256 cell_id family page table_key row_no column_no geo market_scope source_heading label role parent_label metric period_start period_end report_month report_year comparison_year original_token cell_state value bbox quality_flag'.split()
META='source_id snapshot_sha256 archive_sha256 archive_name member_path url published_date retrieved_at publication_date_status'.split()
SID='ELECTRIC_MOBILITY__ITALY_REGISTRATIONS'
ARCHIVES={'944735d0645be224908345097c4990e5ea16457382045c7c3a722ea2422585c8','7669404b4100ef726eba1e6b869f763c1716dc6b97651bc5ffaf7b48f8011760','07b35511d6d23248d8a2d411085aec4c291e936379c2ee1c89a1e94e6e867f39'}
YEAR={'ad5e47f8':2023,'fc3b0fe1':2024,'190684e2':2024,'576a88a7':2025,'99b7bf0e':2026,'5b4667d1':2026}
PENDING={'ad5e47f8':[3,4,14,25,32],'fc3b0fe1':[3,4,6,7,8,9,12,14,17,18,29,30,37],'190684e2':[3,4,6,7,8,9,16,17,18,22,23,28,29,30,34,35,36,37],'576a88a7':[3,4,6,7,8,9,16,17,18,22,23,28,29,30,34,35,36,37],'99b7bf0e':[3,4,6,7,8,9,16,17,18,22,23,28,29,30,34,35,36,37]}
TREEMAP={14:(220,'4cb80850ce3412f930299ab01b35782d'),25:(370,'47ce2bb3d9d107ce7165d0c319ac18d9'),32:(442,'eab2fa0a2cc866f44f249a69bb9287d5')}
def req(ok,msg):
 if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def bbox(w):return [round(float(x),3) for x in w[:4]]
def sources(paths):
 docs={};seen=set()
 for a in paths:
  h=sha(a.read_bytes());req(h in ARCHIVES and h not in seen,'archive hash');seen.add(h)
  with zipfile.ZipFile(a) as z:
   req(z.testzip() is None,'archive CRC');m=json.loads(z.read('acquisition_manifest.json'))
   for r in m.get('records',[m]):
    b=z.read(r['member_path']);req(sha(b)==r['sha256'] and len(b)==r['bytes'],'PDF identity');docs[r['sha256']]=b
 req(seen==ARCHIVES and len(docs)==6 and {x[:8] for x in docs}==set(YEAR),'source census');return docs

def build(docs,spec):
 rows=[];locators=[];coverage=[];selected=set();counts=collections.Counter();sources_by_prefix={h[:8]:h for h in docs}
 with fitz.open(stream=docs[sources_by_prefix['ad5e47f8']],filetype='pdf') as d:
  for p,(xref,md5) in TREEMAP.items():
   ims=[i for i in d[p-1].get_image_info(xrefs=True) if i['xref']==xref];req(len(ims)==1 and ims[0]['digest'].hex()==md5,'treemap image pin')
 for line in spec.splitlines():
  if not line or line.startswith('#'):continue
  q=line.split('|');is_map=q[0]=='T'
  if is_map:
   _,p,scope,metric,raw=q;pref='ad5e47f8';p=int(p);items=[x.rsplit(':',1) for x in raw.split(';')];req(len(items)==5 and len({x[0] for x in items})==5,'top5 unique');vals=[Decimal(x[1]) for x in items];req(vals==sorted(vals,reverse=True) and sum(vals)<100,'top5 partial rank');m=12;window='year_label_only';extra='top5_partial;repeat_possible';key='r17a_'+scope+'_top5';heading='Top 5 Regioni 2023';col=counts[(pref,p,key)]+1;counts[(pref,p,key)]=col
   h=sources_by_prefix[pref]
   with fitz.open(stream=docs[h],filetype='pdf') as d:
    xref=TREEMAP[p][0];im=next(x for x in d[p-1].get_image_info(xrefs=True) if x['xref']==xref);box=bbox(im['bbox'])
   data=[(i,lab,t+'%',Decimal(t),box,None) for i,(lab,t) in enumerate(items,1)];kind='manual_visual_printed_label;chart_region_bbox'
  else:
   pref,p,idx,token,scope,metric,label,m,window,extra=q;p,idx,m=int(p),int(idx),int(m);h=sources_by_prefix[pref];key='r17a_'+scope+'_summary';heading='Considerazioni '+str(p-2)+'/2';col=1
   with fitz.open(stream=docs[h],filetype='pdf') as d:
    w=d[p-1].get_text('words')[idx];found=re.search(r'[+-]?\d+(?:[.,]\d+)?%',w[4]);req(found is not None and found.group()==token,'native token mismatch '+pref+':'+str(p)+':'+str(idx));box=bbox(w);v=Decimal(token[:-1].replace(',','.'));v=-v if 'negative_sign_from_prose' in extra else v
   data=[(idx+1,label,token,v,box,list(w[5:]))];kind='native_printed_claim;native_word_bbox;repeat_possible'
  req(p in PENDING[pref],'page outside pending inventory');selected.add((pref,p));y=YEAR[pref];end=f'{y}-{m:02d}-{calendar.monthrange(y,m)[1]}';start=f'{y}-01-01'
  for i,lab,token,value,box,locator in data:
   flags=';'.join(x for x in (kind,window,extra) if x);req(len(flags)<=128 and len('r17a_'+metric)<=64 and len(lab)<=100,'SQL width');req(not metric.endswith('_share_pct') or Decimal(0)<=value<=Decimal(100),'share range');req(value==value.quantize(Decimal('.0001')),'SQL precision')
   cid=sha(canon([h,p,key,i,col]).encode());comparison=y-1 if metric.endswith('_change_pct') and window=='jan_to_month' else None
   rows.append(dict(zip(FIELDS,(SID,h,cid,'annual',p,key,i,col,'IT','credit_full_'+scope,heading,lab,'category',None,'r17a_'+metric,start,end,None,y,comparison,token,'numeric',str(value),canon(box),flags))))
   locators.append([pref,p,i,col,box,locator])
 for pref,pages in sorted(PENDING.items()):
  h=sources_by_prefix[pref]
  with fitz.open(stream=docs[h],filetype='pdf') as d:
   for p in pages:
    pg=d[p-1];images=[i for i in pg.get_image_info(xrefs=True) if i['xref']!=17];coverage.append(dict(source_sha256=h,page=p,kind='native_summary' if p in (3,4) else 'raster_chart_with_native_prose' if pref=='fc3b0fe1' and p==14 else 'raster_chart',status='selected_r17a' if (pref,p) in selected else 'pending_quantitative_extraction',native_words=len(pg.get_text('words')),images=[[i['xref'],i['digest'].hex(),i['width'],i['height'],bbox(i['bbox'])] for i in images]))
 req(len(rows)==86 and len(selected)==13 and len(coverage)==72,'selection census');req(len({x['cell_id'] for x in rows})==86 and len({(x['source_snapshot_sha256'],x['page'],x['table_key'],x['row_no'],x['column_no']) for x in rows})==86,'keys')
 return rows,locators,coverage

def save(out,rows,locators,coverage):
 out.mkdir(parents=True,exist_ok=False)
 with (out/'unrae_r17a_cells.csv').open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,FIELDS,lineterminator='\n');w.writeheader();w.writerows(rows)
 with (out/'unrae_r17a_snapshots.csv').open('w',encoding='utf-8',newline='') as f:csv.writer(f,lineterminator='\n').writerow(META)
 qa=dict(scope='selected native summary percentages and frozen printed 2023 top5 labels; no independent raster rereading or estimates',positions=len(rows),native=51,visual=35,selected_pages=13,pending_pages=59,prior_pages_screened=72,new_snapshots=0,flags=dict(sorted(collections.Counter(f for r in rows for f in r['quality_flag'].split(';')).items())),scope_counts=dict(sorted(collections.Counter(r['market_scope'] for r in rows).items())),locators=locators,coverage=coverage,omissions=['qualitative claims and euro bin boundaries are not numeric outcomes','3-5 or 1-2 month approximate lead windows retained in original prose, not treated as exact outcomes','one auto in four financing claim not converted into a new percentage','repeat_possible: source claims and top5 labels are not independent samples of prior chart observations','other 59 pages and quantitative material in selected pages not claimed exhaustive'])
 (out/'unrae_r17a_qa.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
 return {p.name:sha(p.read_bytes()) for p in sorted(out.iterdir())}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=3,type=Path,required=True);p.add_argument('--spec',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();d=sources(a.archives);rows,l,c=build(d,a.spec.read_text(encoding='utf-8'));print('R17A_NORMALIZATION_PASS',len(rows),sum(x['status']=='selected_r17a' for x in c),json.dumps(save(a.out,rows,l,c),sort_keys=True))
