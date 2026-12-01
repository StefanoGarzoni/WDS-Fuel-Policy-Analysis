#!/usr/bin/env python3
"""Visually transcribed printed labels, not OCR or bar-height estimation.
Replays verify source bytes and image identity; they do not independently reread pixels.
BBox is the entire chart region; row/column are logical metric/year coordinates.
"""
import argparse,collections, csv,hashlib,json,re,zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
from normalize_unrae_r9 import PIN,SID,FIELDS,META,req,sha,digest,save,jwrite
# Each entry: report year, EV page, first year, EV counts/shares/YoY,
# hybrid counts/shares/YoY, optional gasoline/diesel/plug-in count rows.
# '-' means not selected (never emitted as zero). 2010 EV share partly clipped; omitted.
EARLY=(2013,11,2010,
 '116 307 524 864','- 0,02 0,04 0,07','- - +70,7% +64,9%',
 '4.843 5.162 6.836 14.926','0,2 0,3 0,5 1,1','- - +32,4% +118,3%',None,None,None)
DATA={
 '06fe8d53':EARLY,'1c68bb73':EARLY,
 '60375892':(2014,12,2011,'307 524 864 1.097','0,02% 0,04% 0,07% 0,08%','164,7% 70,7% 64,9% 27,0%','5.162 6.836 15.156 21.370','0,3% 0,5% 1,2% 1,6%','6,6% 32,4% 121,7% 41,0%',None,None,None),
 '806f142d':(2015,11,2011,'307 524 864 1.100 1.452','0,02% 0,04% 0,07% 0,08% 0,09%','162,4% 70,7% 64,9% 27,3% 32,0%','5.162 6.836 15.156 21.488 26.114','0,3% 0,5% 1,2% 1,6% 1,7%','6,6% 32,4% 121,7% 41,8% 21,5%','5.150 5.638 14.057 20.831 25.475','12 1.198 1.099 657 639',None),
 'a839b295':(2016,11,2011,'307 524 864 1.100 1.452 1.375','0,02% 0,04% 0,07% 0,08% 0,09% 0,08%','162,4% 70,7% 64,9% 27,3% 32,0% -5,3%','5.162 6.836 15.156 21.488 26.171 38.578','0,3% 0,5% 1,2% 1,6% 1,7% 2,1%','6,6% 32,4% 121,7% 41,8% 21,8% 47,4%','5.150 5.638 14.057 20.831 25.532 38.086','12 1.198 1.099 657 639 492',None),
 '025111bc':(2017,9,2011,'307 524 864 1.100 1.452 1.377 1.965','0,02% 0,04% 0,07% 0,08% 0,09% 0,08% 0,10%','162,4% 70,7% 64,9% 27,3% 32,0% -5,2% 42,7%','5.162 6.836 15.156 21.488 26.169 38.690 66.255','0,3% 0,5% 1,2% 1,6% 1,7% 2,1% 3,4%','6,6% 32,4% 121,7% 41,8% 21,8% 47,4% 71,2%','5.150 5.638 14.057 20.831 25.530 38.198 65.924','12 1.198 1.099 657 639 492 331',None),
 'b3600004':(2018,9,2011,'307 524 864 1.100 1.452 1.377 2.020 4.996','0,02% 0,04% 0,07% 0,08% 0,09% 0,08% 0,10% 0,26%','162,4% 70,7% 64,9% 27,3% 32,0% -5,2% 46,7% 147,3%','5.162 6.836 15.156 21.488 26.168 38.690 66.361 86.616','0,3% 0,5% 1,2% 1,6% 1,7% 2,1% 3,4% 4,5%','6,6% 32,4% 121,7% 41,8% 21,8% 47,9% 71,5% 30,5%','5.150 5.638 14.057 20.831 25.529 38.198 66.030 84.327','12 1.198 1.099 657 639 492 331 2.289','0 0 200 369 889 1.444 2.865 4.569')}

def num(t):return D(t.rstrip('%').replace('.','').replace(',','.'))
def chart(pg):
 # All selected charts consist of one wide image or two stacked wide images;
 # exclude decorative headers/footer and commentary. Verify chart locator from source.
 infos=[i for i in pg.get_image_info(xrefs=True) if i['width']>=1200 and i['height']>=400 and i['xref']>0 and i['bbox'][1]>50 and i['bbox'][3]<pg.rect.height*.75]
 req(len(infos) in (1,2),'chart region');infos.sort(key=lambda i:i['bbox'][1]);b=[min(i['bbox'][0] for i in infos),min(i['bbox'][1] for i in infos),max(i['bbox'][2] for i in infos),max(i['bbox'][3] for i in infos)]
 return [round(x,3) for x in b],[{'xref':i['xref'],'decoded_md5':i['digest'].hex(),'width':i['width'],'height':i['height'],'bbox':[round(x,3) for x in i['bbox']]} for i in infos]
def build(archive):
 req(digest(archive)==PIN and fitz.VersionBind=='1.26.7','source pin/version');rows=[];meta=[];checks=[];charts=[];revisions=collections.defaultdict(list);omitted=[]
 with zipfile.ZipFile(archive) as z:
  mf=json.loads(z.read('review_manifest.json'));req(z.testzip() is None and len(mf)==31 and set(z.namelist())=={x['path'] for x in mf}|{'review_manifest.json'},'archive inventory')
  for x in mf:
   b=z.read(x['path']);req(len(b)==x['bytes'] and sha(b)==x['sha256'],'archive member')
  inv=json.loads(z.read('document_inventory.json'));req(len(inv)==221,'inventory census')
  for pref,d in sorted(DATA.items()):
   yr,p,start,ec,es,ey,hc,hs,hy,hg,hd,hp=d;m=[x for x in inv if x['sha256'].startswith(pref)];req(len(m)==1,'prefix');m=m[0];h=m['sha256'];b=z.read('supplementary_pdfs/'+h+'.pdf');req(sha(b)==h and len(b)==m['bytes'] and not m['used_in_s09'],'source identity');req(m['publication_date_status']=='official_article_unique' and m['published_date'],'publication date');meta.append(dict(zip(META,[SID,h,m['archive_sha256'],m['archive_name'],m['member_path'],m['url'],m['published_date'],m['retrieved_at'],m['publication_date_status']])))
   with fitz.open(stream=b,filetype='pdf') as doc:
    for kind,page,seq in [('electric',p,[ec,es,ey]),('hybrid',p-1,[hc,hs,hy,hg,hd,hp])]:
     pg=doc[page-1];bbox,parts=chart(pg);table='book_raster_'+kind;label='Elettriche' if kind=='electric' else 'Ibride';heading=('Alimentazioni: immatricolazioni '+label if yr==2013 else 'Immatricolazioni: alimentazione '+label if yr==2014 else 'Immatricolazioni: alimentazione '+('Elettrica' if kind=='electric' else 'Ibrida'));metrics=['book_raster_registration_count','book_raster_registration_share_pct','book_raster_registration_change_pct','book_raster_hybrid_gasoline_count','book_raster_hybrid_diesel_count','book_raster_hybrid_plugin_count'];n=yr-start+1
     charts.append(dict(snapshot_sha256=h,page=page,table_key=table,chart_bbox=bbox,image_parts=parts,transcription_method='manual_visual_printed_label; bbox chart region; no OCR or height estimate'))
     indexed={}
     for i,line in enumerate(seq,1):
      if line is None:continue
      tokens=line.split();req(len(tokens)==n,'year width')
      for j,t in enumerate(tokens,1):
       y=start+j-1
       if t=='-':omitted.append(dict(snapshot_sha256=h,page=page,metric=metrics[i-1],year=y,reason='not printed or partly clipped; not inferred'));continue
       v=num(t);req(v>=-100 if i==3 else v>=0,'range');req(i!=2 or v<=100,'share');req(i in (2,3) or v==v.to_integral_value(),'count');cid=sha(json.dumps([h,page,table,i,j],separators=(',',':')).encode());flag='manual_visual_printed_label;chart_region_bbox';flag+=(';identical_chart_variant' if pref in ('06fe8d53','1c68bb73') else '');role='category' if i<=3 else 'subset';lab=label if i<=3 else ['Benzina','Diesel','Plug-in'][i-4];parent=None if i<=3 else label
       r=dict(zip(FIELDS,(SID,h,cid,'annual',page,table,i,j,'IT','book_raster_as_reported',heading,lab,role,parent,metrics[i-1],f'{y}-01-01',f'{y}-12-31',None,yr,y-1 if i==3 else None,t,'numeric',str(v),json.dumps(bbox,separators=(',',':')),flag)));rows.append(r);indexed[i,y]=r;revisions[kind,metrics[i-1],y].append(r)
     for y in range(start,yr+1):
      if (3,y) in indexed and (1,y-1) in indexed:
       r=indexed[3,y];actual=D(r['value']);prev=D(indexed[1,y-1]['value']);expected=(D(indexed[1,y]['value'])/prev-1)*100;tol=D('.05');ok=abs(actual-expected)<=tol;checks.append(dict(kind='same_chart_yoy',snapshot_sha256=h,page=page,year=y,actual=str(actual),expected=str(expected),tolerance=str(tol),passed=ok));
       if not ok:r['quality_flag']+=';printed_yoy_difference'
      if (4,y) in indexed and (5,y) in indexed:
       r=indexed[1,y];actual=D(r['value']);expected=D(indexed[4,y]['value'])+D(indexed[5,y]['value']);ok=actual==expected;checks.append(dict(kind='hybrid_components',snapshot_sha256=h,page=page,year=y,actual=str(actual),expected=str(expected),tolerance='0',passed=ok));
       if not ok:r['quality_flag']+=';printed_component_difference'
 groups=[]
 for (kind,metric,y),rr in sorted(revisions.items()):
  if len({D(r['value']) for r in rr})>1:groups.append(dict(kind=kind,metric=metric,year=y,values=[dict(snapshot_sha256=r['source_snapshot_sha256'],report_year=r['report_year'],value=r['value']) for r in rr]))
 early=[x for x in charts if x['snapshot_sha256'][:8] in ('06fe8d53','1c68bb73')];req(len(early)==4 and all([x['decoded_md5'] for x in early[0]['image_parts']]==[x['decoded_md5'] for x in early[2]['image_parts']] for _ in [0]) and [x['decoded_md5'] for x in early[1]['image_parts']]==[x['decoded_md5'] for x in early[3]['image_parts']],'2013 identical chart variants');rows.sort(key=lambda r:(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']));meta.sort(key=lambda r:r['snapshot_sha256']);req(len(rows)==len({r['cell_id'] for r in rows}) and len(meta)==7 and len(charts)==14,'census')
 qa=dict(scope='selected raster printed labels only; manual transcription replay, not independent pixel interpretation',archive_sha256=PIN,positions=len(rows),documents=len(meta),charts=charts,metric_counts=dict(collections.Counter(r['metric'] for r in rows)),document_counts=dict(collections.Counter(r['source_snapshot_sha256'] for r in rows)),checks=checks,failed_checks=[x for x in checks if not x['passed']],revision_groups=groups,omitted=omitted,grouped_checksums=len({(r['source_snapshot_sha256'],r['table_key'],r['metric']) for r in rows}))
 return rows,meta,qa
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();rows,meta,qa=build(a.archive);a.out.mkdir(parents=True,exist_ok=False);save(a.out/'unrae_r10_cells.csv',FIELDS,rows);save(a.out/'unrae_r10_snapshots.csv',META,meta);jwrite(a.out/'unrae_r10_qa.json',qa);print('UNRAE_R10_NORMALIZATION_PASS',len(rows),len(meta),len(qa['charts']),len(qa['checks']),len(qa['failed_checks']),len(qa['revision_groups']),qa['grouped_checksums']);print({f.name:digest(f) for f in sorted(a.out.iterdir())})
if __name__=='__main__':main()
