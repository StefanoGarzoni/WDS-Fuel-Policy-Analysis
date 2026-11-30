#!/usr/bin/env python3
"""Selected exact native UNRAE tables, immutable owner review bundle input."""
import argparse, collections, csv, hashlib, io, json, re, zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
PIN='2bd443b0180fc80096513ed924c90604b1523b4fdf68ce94b1b37b03fa568f3b'
SID='ELECTRIC_MOBILITY__ITALY_REGISTRATIONS'
FIELDS=('source_id','source_snapshot_sha256','cell_id','family','page','table_key','row_no','column_no','geo','market_scope','source_heading','label','role','parent_label','metric','period_start','period_end','report_month','report_year','comparison_year','original_token','cell_state','value','bbox','quality_flag')
META=('source_id','snapshot_sha256','archive_sha256','archive_name','member_path','url','published_date','retrieved_at','publication_date_status')
NUM=re.compile(r'-?\d+(?:\.\d{3})*(?:,\d+)?$')
def req(v,msg):
 if not v:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def csvwrite(p,fields,rows):
 with p.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def jsonwrite(p,obj):p.write_bytes((json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
def value(w):return D(w[4].replace('.','').replace(',','.'))
def groups(page,clip=None):
 words=page.get_text('words',clip=clip);out=[]
 for w in sorted(words,key=lambda w:((w[1]+w[3])/2,w[0])):
  y=(w[1]+w[3])/2
  if out and abs(y-out[-1][0])<2.5:out[-1][1].append(w)
  else:out.append((y,[w]))
 return [(y,sorted(ws,key=lambda w:w[0])) for y,ws in out]
def rawrows(pg,clip,n,miny,maxy,numx=(0,10000),allow_hydrogen=False):
 out=[]
 for y,ws in groups(pg,clip):
  if not miny<=y<=maxy:continue
  ns=[w for w in ws if NUM.fullmatch(w[4]) and numx[0]<=w[0] and w[2]<=numx[1]]
  if len(ns)==n or (allow_hydrogen and len(ns)==n-2 and any(w[4]=='Idrogeno' for w in ws)):
   out.append((y,ns))
 return out
def label_at(pg,y,previous,next_,left,right):
 low=(previous+y)/2 if previous is not None else y-9; high=(next_+y)/2 if next_ is not None else y+9
 ws=[w for w in pg.get_text('words') if left<=w[0] and w[2]<right and low<=(w[1]+w[3])/2<high]
 return ' '.join(w[4] for _,row in groups_from_words(ws) for w in row)
def groups_from_words(words):
 out=[]
 for w in sorted(words,key=lambda w:((w[1]+w[3])/2,w[0])):
  y=(w[1]+w[3])/2
  if out and abs(y-out[-1][0])<2.5:out[-1][1].append(w)
  else:out.append((y,[w]))
 return [(y,sorted(ws,key=lambda w:w[0])) for y,ws in out]
def main():
 a=argparse.ArgumentParser();a.add_argument('--archive',type=Path,required=True);a.add_argument('--out',type=Path,required=True);q=a.parse_args();req(digest(q.archive)==PIN,'archive hash');req(fitz.VersionBind=='1.26.7','PyMuPDF pin');q.out.mkdir(parents=True,exist_ok=False)
 with zipfile.ZipFile(q.archive) as z:
  req(z.testzip() is None,'CRC');manifest=json.loads(z.read('review_manifest.json'));req(len(manifest)==31,'manifest count');req(set(z.namelist())=={x['path'] for x in manifest}|{'review_manifest.json'},'member inventory')
  for x in manifest:
   b=z.read(x['path']);req(len(b)==x['bytes'] and sha(b)==x['sha256'],'member '+x['path'])
  docs={x['sha256']:x for x in json.loads(z.read('document_inventory.json'))};pages=[json.loads(x) for x in z.read('page_inventory.jsonl').splitlines()];leads=json.loads(z.read('new_source_attempts.json'));req(len(docs)==221 and len(pages)==3715 and sum(x['selected_s09_cells'] for x in pages)==50755,'inventory');req(len(leads)==2 and all(x['sha256'] not in docs and x['status']=='ACQUIRED' for x in leads),'new original identity');req(len({(p['pdf_sha256'],p['page']) for p in pages})==3715,'page coordinates')
  meta={};facts=[];tables=[];checks=[];native_review=[]
  for h,d in docs.items():
   if d['used_in_s09']:continue
   b=z.read('supplementary_pdfs/'+h+'.pdf');req(sha(b)==h and len(b)==d['bytes'],'supplementary identity')
   with fitz.open(stream=b,filetype='pdf') as p:
    pp=[x for x in pages if x['pdf_sha256']==h];req(len(p)==len(pp)==d['pages'],'supplementary pages');req(all(pg.get_text(sort=True)==rec['text'] for pg,rec in zip(p,pp)),'native page text replay '+h);native_review.append({'sha256':h,'pages':len(p),'group':d['supplementary_group']})
  def open_doc(prefix):
   hs=[h for h in docs if h.startswith(prefix)]+[x['sha256'] for x in leads if x['sha256'].startswith(prefix)];req(len(hs)==1,'prefix');h=hs[0]
   if h in docs:
    d=docs[h];req(not d['used_in_s09'],'already used');path='supplementary_pdfs/'+h+'.pdf';m={k:d.get(k) for k in META if k not in ('source_id','snapshot_sha256')}
   else:
    d=next(x for x in leads if x['sha256']==h);path=d['path'];m=dict(archive_sha256=PIN,archive_name=q.archive.name,member_path=path,url=d['final_url'],published_date=None,retrieved_at=d['retrieved_utc'],publication_date_status='not_verified')
   meta[h]={'source_id':SID,'snapshot_sha256':h,**m};b=z.read(path);req(sha(b)==h,'source bytes');return h,fitz.open(stream=b,filetype='pdf')
  def add(h,pg,table,ri,ci,label,w,year,reportyear,metric,scope,heading,role='category',parent=None,endmonth=12,comparison=None,flag=None):
   bbox=None if w is None else json.dumps([round(v,3) for v in w[:4]],separators=(',',':'));token=None if w is None else w[4];v=None if w is None else value(w);req(v is None or not metric.endswith('_count') or v>=0 and v==v.to_integral_value(),'count');req(v is None or 'share' not in metric or D(0)<=v<=D(100),'share range')
   if w is not None:
    rect=fitz.Rect(w[:4]);req(token in pg.get_textbox(rect+(-.2,-.2,.2,.2)).strip(),'exact token geometry '+str((h,pg.number,token)))
   cell=sha(json.dumps([h,pg.number+1,table,ri,ci],separators=(',',':')).encode());facts.append(dict(zip(FIELDS,(SID,h,cell,'annual',pg.number+1,table,ri,ci,'IT',scope,heading,label,role,parent,metric,f'{year}-01-01',f'{year}-{endmonth:02d}-'+('31' if endmonth in (3,12) else '30'),None,reportyear,comparison,token,'blank' if w is None else 'numeric',None if v is None else str(v),bbox,flag))))
  for pref,clip,years,ends,edition in [('4c6823d9',(0,115,230,230),[2011,2010,2010],[3,3,12],2011),('524d6ab9',(232,125,450,236),[2012,2011,2010],[12]*3,2012)]:
   h,p=open_doc(pref);pg=p[0];rr=rawrows(pg,fitz.Rect(clip),3,140 if edition==2011 else 151,235)
   req(len(rr)==8,('pocket rows',pref,len(rr)))
   for i,(y,ns) in enumerate(rr):
    row=next(ws for yy,ws in groups(pg,fitz.Rect(clip)) if yy==y);label=' '.join(w[4] for w in row if w[0]<ns[0][0]);req(label.lower() in ('diesel','benzina','gpl','metano','ibride','ibrida','elettrica','etanolo','totale'),'pocket label '+label)
    for j,w in enumerate(ns):add(h,pg,'pocket_fuel_share',i+1,j+1,label,w,years[j],edition,'reported_fuel_share_pct','pocket_fuel_share_as_reported','per alimentazione - Quote %','market_total' if i==7 else 'category',endmonth=ends[j],flag='rounded_share_not_count')
   for j in range(3):checks.append({'table':'pocket_fuel_share','sha256':h,'column':j+1,'sum_category_share':str(sum(value(r[1][j]) for r in rr[:-1])),'printed_total':str(value(rr[-1][1][j]))})
   tables.append({'sha256':h,'page':1,'table':'pocket_fuel_share','positions':24});p.close()
  h,p=open_doc('cf624f');pg=p[6];rr=rawrows(pg,None,5,180,380);req(len(rr)==8,'2012 book rows')
  for i,(y,ns) in enumerate(rr):
   label=label_at(pg,y,rr[i-1][0] if i else None,rr[i+1][0] if i+1<len(rr) else None,70,180);req(label.lower() in ('diesel','benzina','gpl','metano','ibride','elettriche','etanolo','totale'),'book label '+label)
   for j,(w,year,metric,comp) in enumerate(zip(ns,[2010,2011,2011,2012,2012],['annual_count','annual_count','annual_change_pct','annual_count','annual_change_pct'],[None,None,2010,None,2011])):add(h,pg,'book_fuel_counts',i+1,j+1,label,w,year,2012,metric,'book_market_as_reported','Immatricolazioni per motorizzazione','market_total' if i==7 else 'category',comparison=comp)
  for j in [0,1,3]:checks.append({'table':'book_fuel_counts','sha256':h,'column':j+1,'residual':str(sum(value(r[1][j]) for r in rr[:-1])-value(rr[-1][1][j]))})
  tables.append({'sha256':h,'page':7,'table':'book_fuel_counts','positions':40});p.close()
  channels=['privati','autoim','nlt','nbt','societa_enti','totale']
  for pref,edition,pgno,years in [('90416d',2022,24,[2019,2020,2021,2022]),('ee4241',2023,24,[2019,2022,2023]),('ecd326',2024,24,[2019,2023,2024]),('fecbc8',2025,26,[2019,2024,2025])]:
   h,p=open_doc(pref);pg=p[pgno-1];rr=rawrows(pg,None,12,160,425);req(len(rr)==10,'channel rows '+pref)
   for i,(y,ns) in enumerate(rr):
    label=label_at(pg,y,rr[i-1][0] if i else None,rr[i+1][0] if i+1<len(rr) else None,0,198 if edition<=2023 else 215);req(label and (i!=5 or 'plug-in' in label.lower()) and (i!=7 or 'ECV' in label),'channel label '+repr(label));role='market_total' if i==9 else 'overlap_aggregate' if i==7 else 'category'
    for j,w in enumerate(ns):add(h,pg,'book_channel_mix',i+1,j+1,label,w,edition,edition,('fuel_share_within_' if j<6 else 'channel_share_within_fuel_')+channels[j%6]+'_pct','book_channel_mix_as_reported','Immatricolazioni per alimentazione e canali di vendita',role,flag='distinct_share_denominator')
   for j in range(6):checks.append({'table':'book_channel_mix','sha256':h,'column':j+1,'sum_excluding_ecv_overlap':str(sum(value(r[1][j]) for i,r in enumerate(rr[:-1]) if i!=7)),'printed_total':str(value(rr[-1][1][j]))})
   for i,r in enumerate(rr):checks.append({'table':'book_channel_mix','sha256':h,'row':i+1,'sum_channel_shares':str(sum(value(w) for w in r[1][6:11])),'printed_total':str(value(r[1][11]))})
   tables.append({'sha256':h,'page':pgno,'table':'book_channel_mix','positions':120})
   pg=p[pgno+1];n=2*len(years);xmin={2022:235,2023:310,2024:315,2025:300}[edition];xmax={2022:670,2023:630,2024:690,2025:660}[edition];rr=rawrows(pg,None,n,125,450,(xmin,xmax),allow_hydrogen=edition==2022);expect={2022:13,2023:14,2024:14,2025:15}[edition];req(len(rr)==expect,('auto rows',pref,len(rr)))
   parent=None
   for i,(y,ns) in enumerate(rr):
    label=label_at(pg,y,rr[i-1][0] if i else None,rr[i+1][0] if i+1<len(rr) else None,0,xmin);req(label,'auto empty label');low=label.lower();role='market_total' if low=='totale' else 'overlap_aggregate' if low.startswith('totale ecv') else 'subcategory' if low in ('benzina+elettrica','diesel+elettrica','gpll+elettrica') or low.startswith(('ibride benzina','ibride diesel','plug-in benzina','plug-in diesel')) else 'category'
    if role=='category':parent=label
    if len(ns)==n-2:req(edition==2022 and low=='idrogeno','blank hydrogen');ns=ns[:2]+[None,None]+ns[2:]
    req(len(ns)==n,'auto width')
    for j,w in enumerate(ns):add(h,pg,'book_autoimm',i+1,j+1,label,w,years[j%len(years)],edition,'autoimm_count' if j<len(years) else 'autoimm_share_pct','book_autoimm_as_reported','Autoimmatricolazioni per alimentazione',role,parent if role=='subcategory' else None,flag='native_blank' if w is None else None)
   tables.append({'sha256':h,'page':pgno+2,'table':'book_autoimm','positions':expect*n});p.close()
  req(len(facts)==930 and len(meta)==7,'selected count '+str((len(facts),len(meta))));req(len({x['cell_id'] for x in facts})==930,'cell ids');req(sum(x['cell_state']=='blank' for x in facts)==2,'blank count')
  # Compare overlapping auto-registration vintages by exact label, parent, period and metric, not approximate label matches.
  overlaps=collections.defaultdict(list)
  for x in facts:
   if x['table_key']=='book_autoimm' and x['cell_state']=='numeric':overlaps[(x['label'],x['parent_label'],x['period_start'],x['metric'])].append(x)
  revisions=[{'key':list(k),'values':[{'report_year':x['report_year'],'value':x['value'],'cell_id':x['cell_id']} for x in v]} for k,v in overlaps.items() if len(v)>1 and len({D(x['value']) for x in v})>1]
  # Compare reported annual Pocket shares against the Book 2012 count denominator.
  book={(x['period_start'],x['label'].lower()):D(x['value']) for x in facts if x['table_key']=='book_fuel_counts' and x['metric']=='annual_count'}
  pocket_checks=[]
  for x in facts:
   if x['table_key']!='pocket_fuel_share' or not x['period_end'].endswith('12-31'):continue
   label={'ibrida':'ibride','elettrica':'elettriche'}.get(x['label'].lower(),x['label'].lower());den=book[(x['period_start'],'totale')];expected=book[(x['period_start'],label)]*100/den;reported=D(x['value']);pocket_checks.append({'cell_id':x['cell_id'],'year':x['period_start'][:4],'label':x['label'],'reported':str(reported),'book_calculated':str(expected.quantize(D('0.000001'))),'within_display_rounding':abs(reported-expected)<=D('0.005')})
  auto_checks=[]
  for h in meta:
   for yr in sorted({x['period_start'] for x in facts if x['source_snapshot_sha256']==h and x['table_key']=='book_autoimm'}):
    rr=[x for x in facts if x['source_snapshot_sha256']==h and x['table_key']=='book_autoimm' and x['period_start']==yr];counts={x['row_no']:x for x in rr if x['metric']=='autoimm_count'};shares={x['row_no']:x for x in rr if x['metric']=='autoimm_share_pct'};total=next(D(x['value']) for x in counts.values() if x['role']=='market_total')
    vals=[x for x in counts.values() if x['role']=='category'];auto_checks.append({'sha256':h,'period':yr,'type':'category_total','missing_categories':sum(x['value'] is None for x in vals),'residual':str(sum(D(x['value']) for x in vals if x['value'] is not None)-total)})
    for k,x in counts.items():
     if x['value'] is not None:
      expected=D(x['value'])*100/total;reported=D(shares[k]['value']);auto_checks.append({'cell_id':shares[k]['cell_id'],'type':'share','within_display_rounding':abs(reported-expected)<=D('0.05'),'difference_pp':str((reported-expected).quantize(D('0.000001')))})
  facts.sort(key=lambda x:(x['source_snapshot_sha256'],x['page'],x['table_key'],x['row_no'],x['column_no']));csvwrite(q.out/'unrae_r3_cells.csv',FIELDS,facts);csvwrite(q.out/'unrae_r3_snapshots.csv',META,[meta[h] for h in sorted(meta)])
  qa={'source_zip_sha256':PIN,'documents':7,'physical_positions':len(facts),'states':dict(collections.Counter(x['cell_state'] for x in facts)),'tables':tables,'table_checks':checks,'pocket_annual_share_comparisons':pocket_checks,'autoimm_checks':auto_checks,'autoimm_exact_label_revision_groups':len(revisions),'autoimm_revision_evidence':revisions,'all_supplementary_pdf_text_replay':native_review,'supplementary_pages':sum(x['pages'] for x in native_review),'frozen_pages':len(pages),'new_pocket_sha256':[x['sha256'] for x in leads],'old_month_gaps_not_reconstructed':True,'scope':'selected literal tables only; no exhaustive extraction, no imputation, no SQL proof'};jsonwrite(q.out/'unrae_r3_qa.json',qa);print('UNRAE_R3_NORMALIZATION_PASS',json.dumps({k:qa[k] for k in ('documents','physical_positions','states','autoimm_exact_label_revision_groups','supplementary_pages')},ensure_ascii=False));print({x.name:digest(x) for x in q.out.iterdir()})
if __name__=='__main__':main()
