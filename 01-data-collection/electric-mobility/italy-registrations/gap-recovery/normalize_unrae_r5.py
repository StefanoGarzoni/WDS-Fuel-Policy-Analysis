#!/usr/bin/env python3
"""Selected R5 exact province/brand matrix, non-passenger fuel tables, and printed CO2 series."""
import argparse,collections,csv,json,re,zipfile,unicodedata
from decimal import Decimal as D
from pathlib import Path
import fitz
from normalize_unrae_r3 import PIN,SID,FIELDS,META,req,sha,digest,csvwrite,jsonwrite,groups
NUM=re.compile(r'[+-]?\d+(?:\.\d{3})*(?:,\d+)?%?$')
# year columns, comparison pairs in printed order, first/last numeric row centres, row count.
VANS=[('dd513',64,2020,[2019,2020],[(2020,2019)],270,467,9),('c228',65,2021,[2019,2020,2021],[(2021,2019),(2021,2020)],209,407,9),('90416',72,2022,[2019,2020,2021,2022],[(2021,2019),(2021,2020),(2022,2021)],181,383,9),('ee424',81,2023,[2019,2022,2023],[(2023,2019),(2023,2022)],170,392,9),('ecd326',79,2024,[2019,2023,2024],[(2024,2019),(2024,2023)],187,415,9),('fecbc',83,2025,[2019,2024,2025],[(2025,2019),(2025,2024)],187,415,9)]
TRUCKS=[('dd513',71,2020,[2018,2019,2020],[],260,468,9),('c228',70,2021,[2019,2020,2021],[],205,392,8),('90416',77,2022,[2019,2020,2021,2022],[],170,387,9),('ee424',86,2023,[2019,2022,2023],[],158,403,10),('ecd326',84,2024,[2019,2023,2024],[],171,427,10),('fecbc',89,2025,[2019,2024,2025],[],148,432,11)]
# Exact label matching by year x, not geometric inference of bar values. Axis year y verified visually.
CO2=[('227b',35,2019,'car','protocol_unspecified',2008,2019,438),('f9fb',35,2019,'car','protocol_unspecified',2008,2019,465),('c228',43,2021,'car','nedc',2008,2018,380),('c228',43,2021,'car','wltp',2019,2021,385),('c228',66,2021,'commercial','nedc',2012,2019,381),('c228',66,2021,'commercial','wltp',2020,2021,386),('90416',43,2022,'car','wltp',2019,2022,376),('90416',73,2022,'commercial','wltp',2020,2022,373),('ee424',49,2023,'car','wltp',2019,2023,376),('ee424',82,2023,'commercial','wltp',2020,2023,372),('ecd326',50,2024,'car','wltp',2019,2024,394),('ecd326',80,2024,'commercial','wltp',2021,2024,394),('fecbc',52,2025,'car','wltp',2019,2025,394),('fecbc',84,2025,'commercial','wltp',2021,2025,394)]
def cx(w):return (w[0]+w[2])/2
def cy(w):return (w[1]+w[3])/2
def val(w):return D(w[4].rstrip('%').replace('.','').replace(',','.'))
def slug(s):return re.sub(r'[^a-z0-9]+','_',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('_')
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--r3-snapshots',type=Path,required=True);p.add_argument('--r4-snapshots',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();req(digest(a.archive)==PIN,'archive pin');req(fitz.VersionBind=='1.26.7','PyMuPDF');a.out.mkdir(parents=True,exist_ok=False)
 for p,h in [(a.r3_snapshots,'bf0731ad982cebdc5111f932210fe76307a599ed3ded625a0834ee36e2eb9178'),(a.r4_snapshots,'2fb6ba46d1051435a904d6259c0cb7be534b732c08b458705bc1a032e5ae9b2f')]:req(digest(p)==h,'prior meta pin')
 prior=set()
 for p in (a.r3_snapshots,a.r4_snapshots):
  with p.open(encoding='utf8',newline='') as f:prior.update(x['snapshot_sha256'] for x in csv.DictReader(f))
 req(len(prior)==12,'prior meta')
 with zipfile.ZipFile(a.archive) as z:
  manifest=json.loads(z.read('review_manifest.json'));req(z.testzip() is None and len(manifest)==31 and set(z.namelist())=={x['path'] for x in manifest}|{'review_manifest.json'},'archive census')
  for x in manifest:
   b=z.read(x['path']);req(len(b)==x['bytes'] and sha(b)==x['sha256'],'member '+x['path'])
  docs={x['sha256']:x for x in json.loads(z.read('document_inventory.json'))};req(len(docs)==221,'doc census');facts=[];meta={};tables=[];checks=[];rev=collections.defaultdict(set);used=set();readbacks={}
  def op(pref):
   hs=[h for h in docs if h.startswith(pref)];req(len(hs)==1,'prefix');h=hs[0];d=docs[h];req(not d['used_in_s09'],'base contributor');b=z.read('supplementary_pdfs/'+h+'.pdf');req(sha(b)==h and len(b)==d['bytes'],'pdf pin');used.add(h)
   if h not in prior:meta[h]={'source_id':SID,'snapshot_sha256':h,**{k:d.get(k) for k in META if k not in ('source_id','snapshot_sha256')}}
   return h,fitz.open(stream=b,filetype='pdf')
  def add(h,pg,t,row,col,label,w,year,edition,metric,scope,heading,role='category',parent=None,comp=None,flag=None,monthly=False):
   token=w[4] if w else None;state='blank' if w is None else 'dash' if token=='-' else 'numeric';v=val(w) if state=='numeric' else None;box=json.dumps([round(q,3) for q in w[:4]],separators=(',',':')) if w else None
   if w:
    key=(h,pg.number)
    if key not in readbacks:readbacks[key]={tuple(x[:5]) for x in pg.get_text('words',sort=True)}
    req(tuple(w[:5]) in readbacks[key],'native token readback')
   req(v is None or not metric.endswith('_count') or v>=0 and v==v.to_integral_value(),'count value');req(v is None or not metric.endswith('_share_pct') or 0<=v<=100,'share value')
   cell=sha(json.dumps([h,pg.number+1,t,row,col],separators=(',',':')).encode());start=f'{year}-10-01' if monthly else f'{year}-01-01';end=f'{year}-10-31' if monthly else f'{year}-12-31'
   facts.append(dict(zip(FIELDS,(SID,h,cell,'indexed' if monthly else 'annual',pg.number+1,t,row,col,'IT',scope,heading,label,role,parent,metric,start,end,'2026-10-01' if monthly else None,edition,comp,token,state,str(v) if v is not None else None,box,flag))))
   return v
  # MIT matrix, exact headers from rotated words and numeric column right edges.
  h,doc=op('6dca');allmatrix=[];brandheaders=None
  for pg in doc[13:15]:
   gg=groups(pg);header=[w for w in pg.get_text('words') if 270<cy(w)<390 and w[0]>275];hg=collections.defaultdict(list)
   for w in header:hg[round(cx(w),0)].append(w)
   hdr=[' '.join(w[4] for w in sorted(ws,key=cy,reverse=True)) for _,ws in sorted(hg.items())];req(len(hdr)==40 and hdr[-1].lower()=='totale','MIT header '+str(hdr));req(len(set(map(slug,hdr)))==40,'header slug collision')
   if brandheaders is None:brandheaders=hdr
   else:req(hdr==brandheaders,'header consistency')
   # Header columns equal-spaced; values right-aligned about 29pt from header center.
   anchors=[x+29 for x in sorted(hg)];rr=[];carry=[]
   for y,ws in gg:
    if y<415:continue
    left=[w[4] for w in ws if w[2]<275];ns=[w for w in ws if w[0]>275];req(all(NUM.fullmatch(w[4]) for w in ns),'MIT nonnumeric token')
    if not ns:
     req(left and not carry,'unexpected wrapped label');carry=left;continue
    label=' '.join(carry+left);carry=[];req(label,'missing province label');cells=[None]*40
    for w in ns:
     j=min(range(40),key=lambda j:abs(anchors[j]-w[2]));req(abs(anchors[j]-w[2])<10 and cells[j] is None,'MIT column '+str((label,w,anchors[j])));cells[j]=w
    req(cells[-1] is not None,'missing total');rr.append((label,cells))
   req(not carry,'orphan wrapped label')
   for ri,(label,cells) in enumerate(rr,1):
    vals=[add(h,pg,'mit_province_brand',ri,j+1,label,w,2026,2026,'mit_brand_'+slug(hdr[j])+'_count','mit_owner_residence_all_fuels','MIT - Immatricolazioni per provincia di residenza del proprietario, ottobre 2026','market_total' if label=='TOTALE' else 'category',flag='brand_not_drivetrain;territory_in_label',monthly=True) for j,w in enumerate(cells)]
    checks.append({'kind':'mit_row_sum','province':label,'complete':all(v is not None for v in vals[:-1]),'residual':str(sum(v for v in vals[:-1] if v is not None)-vals[-1])});allmatrix.append((label,vals))
   tables.append({'sha256':h,'page':pg.number+1,'table':'mit_province_brand','positions':len(rr)*40,'headers':hdr})
  req(allmatrix[-1][0]=='TOTALE' and len(set(x[0] for x in allmatrix))==len(allmatrix),'MIT province census')
  for j,brand in enumerate(brandheaders):
   vs=[v[j] for _,v in allmatrix[:-1]];checks.append({'kind':'mit_column_sum','brand':brand,'complete':all(v is not None for v in vs),'residual':str(sum(v for v in vs if v is not None)-allmatrix[-1][1][j])})
  doc.close()
  for specs,kind in [(VANS,'commercial'),(TRUCKS,'industrial')]:
   for pref,pageno,edition,years,comps,lo,hi,nrows in specs:
    h,doc=op(pref);pg=doc[pageno-1];ws=pg.get_text('words');n=len(years);nc=n*2+len(comps);total=[(y,w) for y,w in groups(pg) if abs(y-hi)<=2];req(len(total)==1,'total anchor');tw=[w for w in total[0][1] if NUM.fullmatch(w[4])];req(len(tw)==nc,'total column count');axis=(lambda w:w[2]) if kind=='commercial' and pref in ('dd513','c228') else cx;anchors=[axis(w) for w in tw];cut=anchors[0]-(anchors[1]-anchors[0])*.48
    ns=[w for w in ws if lo-8<=cy(w)<=hi+8 and cx(w)>cut and (NUM.fullmatch(w[4]) or w[4]=='-')];base=[]
    for y,ww in groups(pg):
     if lo-2<=y<=hi+2 and sum(bool(NUM.fullmatch(w[4])) and cx(w)>cut for w in ww)>=max(2,nc-4):base.append(y)
    req(len(base)==nrows,'row census '+str((pref,pageno,base)))
    matrix=[[None]*nc for _ in base];labels=[]
    for w in ns:
     i=min(range(nrows),key=lambda i:abs(base[i]-cy(w)));j=min(range(nc),key=lambda j:abs(anchors[j]-axis(w)));req(abs(base[i]-cy(w))<=8 and abs(anchors[j]-axis(w))<9 and matrix[i][j] is None,'table coordinate '+str((pref,pageno,w,i,j)));matrix[i][j]=w
    for i,y in enumerate(base):
     lower=(base[i-1]+y)/2 if i else y-9;upper=(y+base[i+1])/2 if i+1<len(base) else y+9
     lw=[w for w in ws if lower<=cy(w)<upper and cx(w)<cut];label=' '.join(w[4] for _,ww in groups_from(lw) for w in ww);req(label,'label missing');labels.append(label)
    req(labels[-1].lower()=='totale','total label');cols=[(y,'count',None) for y in years]+[(y,'change_pct',p) for y,p in comps]+[(y,'share_pct',None) for y in years]
    vals=[]
    for i,(label,row) in enumerate(zip(labels,matrix)):
     role='market_total' if i==nrows-1 else 'overlap_aggregate' if label.lower().startswith('totale ecv') else 'subcategory' if label.lower().startswith('di cui') else 'category';parent='GNL' if role=='subcategory' else None;flag='printed_vehicle_class;vintage_retained'
     if kind=='industrial' and edition<=2022:flag+=';early_industrial_scope'
     if kind=='industrial' and edition==2020:flag+=';early_gnl_labels_retained'
     if kind=='commercial' and edition==2025:flag+=';page_provisional_note_unassigned'
     vals.append([add(h,pg,'book_'+kind+'_fuel',i+1,j+1,label,w,y,edition,kind+'_fuel_'+m,'book_'+kind+'_fuel','Veicoli Commerciali per alimentazione' if kind=='commercial' else ('Veicoli Industriali > 3,5t per alimentazione' if edition>=2023 else 'Veicoli Industriali per alimentazione'),role,parent,p,flag+(';edition_year_provisional' if y==edition and kind=='commercial' and edition<=2024 or y==edition and kind=='industrial' and edition in (2022,2023,2024) else '')) for j,(w,(y,m,p)) in enumerate(zip(row,cols))])
    for j,(y,m,p) in enumerate(cols):
     if m=='count':
      ii=[i for i,l in enumerate(labels[:-1]) if not l.lower().startswith(('totale ecv','di cui'))];vs=[vals[i][j] for i in ii];checks.append({'kind':'fuel_total','document':h,'vehicle':kind,'year':y,'complete':all(v is not None for v in vs),'residual':str(sum(v for v in vs if v is not None)-vals[-1][j])});
     for i,l in enumerate(labels):
      v=vals[i][j]
      if v is None:continue
      if m=='count':rev[(kind,l.lower(),y)].add(str(v))
      elif m=='share_pct':
       ci=years.index(y);num=vals[i][ci];den=vals[-1][ci]
       if num is not None and den:checks.append({'kind':'fuel_share','document':h,'label':l,'vehicle':kind,'year':y,'residual':str(v-num*100/den),'within_rounding':abs(v-num*100/den)<=D('.05')})
      else:
       num=vals[i][years.index(y)];den=vals[i][years.index(p)]
       if num is not None and den:
        token=matrix[i][j][4].rstrip('%');tol=D('.05') if ',' in token else D('.5');checks.append({'kind':'fuel_change','document':h,'label':l,'vehicle':kind,'year':y,'prior':p,'within_rounding':abs(v-(num/den-1)*100)<=tol})
    tables.append({'sha256':h,'page':pageno,'table':'book_'+kind+'_fuel','positions':nrows*nc,'labels':labels,'columns':cols});doc.close()
  for pref,pageno,edition,kind,protocol,first,last,yaxis in CO2:
   h,doc=op(pref);pg=doc[pageno-1];ws=pg.get_text('words');ys=[w for w in ws if abs(cy(w)-yaxis)<2 and re.fullmatch(r'20\d\d\*?',w[4]) and first<=int(w[4].rstrip('*'))<=last];ys.sort(key=cx);req([int(w[4].rstrip('*')) for w in ys]==list(range(first,last+1)),'year labels');t='co2_'+kind+'_'+protocol
   for i,w in enumerate(ys):
    cs=[v for v in ws if re.fullmatch(r'\d{2,3},\d',v[4]) and abs(cx(v)-cx(w))<4 and cy(v)<cy(w)-12];req(len(cs)==1,'CO2 exact value '+str((pref,pageno,w,cs)));year=int(w[4].rstrip('*'));v=add(h,pg,t,i+1,1,kind,cs[0],year,edition,'co2_'+kind+'_'+protocol+'_g_km','book_'+kind+'_co2','Media su nuove immatricolazioni - CO2 g/km',flag='printed_chart_label;'+protocol+(';provisional_printed' if w[4].endswith('*') else ''));rev[(t,kind,year)].add(str(v))
   tables.append({'sha256':h,'page':pageno,'table':t,'positions':len(ys),'protocol':protocol});doc.close()
  facts.sort(key=lambda r:(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']));req(len({x['cell_id'] for x in facts})==len(facts),'cell collision');req(len({(x['source_snapshot_sha256'],x['page'],x['table_key'],x['row_no'],x['column_no']) for x in facts})==len(facts),'coordinate collision');req(set(meta)==used-prior,'metadata coverage');req(sum(x['positions'] for x in tables)==len(facts),'position census')
  unused=[{'sha256':h,'group':d['supplementary_group'],'pages':d['pages'],'url':d['url']} for h,d in sorted(docs.items()) if not d['used_in_s09'] and h not in prior|used];qa={'documents':len(used),'new_snapshots':len(meta),'tables':tables,'positions':len(facts),'states':dict(collections.Counter(x['cell_state'] for x in facts)),'mit_province_rows':len(allmatrix)-1,'mit_grand_total':str(allmatrix[-1][1][-1]),'mit_column_labels':brandheaders,'checks':checks,'revision_groups':[{'key':k,'values':sorted(v)} for k,v in sorted(rev.items()) if len(v)>1],'remaining_unused_pdfs':unused,'scope':'selected MIT owner-residence brand table and commercial/industrial fuel and printed CO2 chart labels; not exhaustive; blanks and source discrepancies retained'}
  req(len(facts)==5198 and len(meta)==0 and len(used)==9 and len(allmatrix)==108 and allmatrix[-1][1][-1]==131921,'frozen R5 census')
  req(qa['states']=={'numeric':4781,'blank':412,'dash':5},'cell-state census');req(len(qa['revision_groups'])==80,'revision census')
  req(collections.Counter(c['kind'] for c in checks)=={'fuel_share':334,'mit_row_sum':108,'fuel_change':103,'mit_column_sum':40,'fuel_total':37},'check census');req(all(c.get('within_rounding',True) and ('residual' not in c or c['kind'] not in ('mit_row_sum','mit_column_sum','fuel_total') or D(c['residual'])==0) for c in checks),'unexpected reconciliation residual')
  pageindex=[json.loads(line) for line in z.read('page_inventory.jsonl').splitlines()];textless=[{'sha256':r['pdf_sha256'],'page':r['page'],'reviewer_disposition':'visual_topic_screen_only' if r['pdf_sha256'].startswith(('06fe8d53','1c68bb73')) else 'original_bytes_required_from_base_archive'} for r in pageindex if r['text_state']=='no_native_text'];req(len(textless)==43 and sum(r['reviewer_disposition']=='visual_topic_screen_only' for r in textless)==28,'textless census');qa['textless_pages']=textless
  qa['book2013_textless_topics']={str(p):t for p,t in [(1,'cover'),(17,'buyer sex shares'),(21,'regional rankings'),(22,'provincial rankings'),(23,'private registrations by sex and area'),(28,'body types'),(35,'used market counterpart'),(38,'exports by age'),(40,'turnover by channel'),(41,'consumer credit'),(44,'scenario narrative'),(45,'forecast not observation'),(53,'business profile'),(54,'methodology')]}
  csvwrite(a.out/'unrae_r5_cells.csv',FIELDS,facts);csvwrite(a.out/'unrae_r5_snapshots.csv',META,[meta[h] for h in sorted(meta)]);jsonwrite(a.out/'unrae_r5_qa.json',qa);print('UNRAE_R5_NORMALIZATION_PASS',json.dumps({k:qa[k] for k in ('documents','new_snapshots','positions','states','mit_province_rows','mit_grand_total')}))
def groups_from(words):
 out=[]
 for w in sorted(words,key=lambda w:(cy(w),w[0])):
  if out and abs(cy(w)-out[-1][0])<2.5:out[-1][1].append(w)
  else:out.append((cy(w),[w]))
 return [(y,sorted(w,key=lambda w:w[0])) for y,w in out]
if __name__=='__main__':main()
