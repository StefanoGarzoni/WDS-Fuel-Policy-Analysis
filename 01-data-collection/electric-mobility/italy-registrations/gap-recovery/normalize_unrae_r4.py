#!/usr/bin/env python3
"""UNRAE R4 selected native regional and CO2-channel tables, source-vintage preserving."""
import argparse,collections,csv,json,re,zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
from normalize_unrae_r3 import PIN,SID,FIELDS,META,req,sha,digest,csvwrite,jsonwrite,groups
REGIONS="PIEMONTE|VALLE D'AOSTA|LOMBARDIA|TRENTINO ALTO ADIGE|VENETO|FRIULI VENEZIA GIULIA|LIGURIA|EMILIA ROMAGNA|TOSCANA|UMBRIA|MARCHE|LAZIO|ABRUZZO|MOLISE|CAMPANIA|PUGLIA|BASILICATA|CALABRIA|SICILIA|SARDEGNA".split('|')
SPECS=[('227b',32,2019,[2018,2019],['count','share','count','share','change']),('f9fb',32,2019,[2018,2019],['count','share','count','share','change']),('dd513',35,2020,[2018,2019,2020],['count','share']*3+['change']),('c228',40,2021,[2019,2020,2021],['count','share','change']*3),('90416',40,2022,[2019,2020,2021,2022],['count','share','change']*4),('ee424',45,2023,[2019,2022,2023],['count','share','change']*3),('ecd326',45,2024,[2019,2023,2024],['count','change']*3),('fecbc',47,2025,[2019,2024,2025],['count','change']*3)]
NUM=re.compile(r'[+-]?\d+(?:\.\d{3})*(?:,\d+)?%?$')
BANDS=['0','1-20','21-50','51-60','tot. fino a 60','61-94','95-135','136-190','>190','n.d.*','Totale']
CHANNELS=['privati','autoimm','nlt','nbt','societa','totale']
def num(w):return D(w[4].rstrip('%').replace('.','').replace(',','.'))
def main():
 a=argparse.ArgumentParser();a.add_argument('--archive',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--r3-snapshots',type=Path,required=True);q=a.parse_args();req(digest(q.archive)==PIN,'archive SHA');req(fitz.VersionBind=='1.26.7','PyMuPDF');req(digest(q.r3_snapshots)=='bf0731ad982cebdc5111f932210fe76307a599ed3ded625a0834ee36e2eb9178','R3 meta pin');q.out.mkdir(parents=True,exist_ok=False)
 with q.r3_snapshots.open(encoding='utf8',newline='') as f:prior={r['snapshot_sha256'] for r in csv.DictReader(f)}
 with zipfile.ZipFile(q.archive) as z:
  req(z.testzip() is None,'CRC');manifest=json.loads(z.read('review_manifest.json'));req(len(manifest)==31,'manifest');
  for x in manifest:
   b=z.read(x['path']);req(sha(b)==x['sha256'] and len(b)==x['bytes'],'member '+x['path'])
  docs={x['sha256']:x for x in json.loads(z.read('document_inventory.json'))};pageindex=[json.loads(x) for x in z.read('page_inventory.jsonl').splitlines()];req(len(docs)==221 and len(pageindex)==3715,'census');facts=[];meta={};tables=[];checks=[];revisions=collections.defaultdict(set);pagekeys=set(); textpages={}
  def op(pref):
   hs=[h for h in docs if h.startswith(pref)];req(len(hs)==1,'prefix');h=hs[0];d=docs[h];req(not d['used_in_s09'],'baseline contributing PDF');b=z.read('supplementary_pdfs/'+h+'.pdf');req(sha(b)==h and len(b)==d['bytes'],'PDF identity');
   if h not in prior:meta[h]={'source_id':SID,'snapshot_sha256':h,**{k:d.get(k) for k in META if k not in ('source_id','snapshot_sha256')}}
   return h,fitz.open(stream=b,filetype='pdf')
  def add(h,pg,t,ri,ci,label,w,year,edition,metric,scope,heading,role,comp=None,monthly=False,ytd=False,flag=None):
   token=w[4] if w else None;v=num(w) if w else None;bbox=json.dumps([round(v,3) for v in w[:4]],separators=(',',':')) if w else None
   if w:
    key=(h,pg.number)
    if key not in textpages:textpages[key]={tuple(x[:5]) for x in pg.get_text("words",sort=True)}
    req(tuple(w[:5]) in textpages[key],'source token mismatch '+str((h,pg.number,token)))
   req(v is None or not metric.endswith('_count') or v>=0 and v==v.to_integral_value(),'count');req(v is None or not metric.endswith('_share_pct') or D(0)<=v<=100,'share')
   cell=sha(json.dumps([h,pg.number+1,t,ri,ci],separators=(',',':')).encode());start=f'{year}-10-01' if monthly and not ytd else f'{year}-01-01';end=f'{year}-10-31' if monthly else f'{year}-12-31'
   facts.append(dict(zip(FIELDS,(SID,h,cell,'indexed' if monthly else 'annual',pg.number+1,t,ri,ci,'IT',scope,heading,label,role,None,metric,start,end,'2026-10-01' if monthly else None,edition,comp,token,'numeric' if w else 'blank',str(v) if v is not None else None,bbox,flag))))
  for pref,pageno,edition,years,types in SPECS:
   h,doc=op(pref);pg=doc[pageno-1];rr=[];pagekeys.add((h,pageno));
   for y,ws in groups(pg):
    first=next((i for i,w in enumerate(ws) if NUM.fullmatch(w[4])),len(ws));label=' '.join(w[4] for w in ws[:first]);ns=ws[first:]
    if label.upper() not in REGIONS+['TOTAL','TOTALE']:continue
    req(len(ns)==len(types) and all(NUM.fullmatch(w[4]) for w in ns),'region row '+str((pref,label,ns)));rr.append((label,ns))
   req(len(rr)==21 and {x[0].upper() for x in rr[:-1]}==set(REGIONS) and rr[-1][0].upper() in ('TOTAL','TOTALE'),'region census '+pref)
   colyears=[];yi=-1
   for t in types:
    if t=='count':yi+=1
    colyears.append(years[yi])
   for i,(label,ns) in enumerate(rr):
    for j,(w,ty,year) in enumerate(zip(ns,types,colyears)):
     add(h,pg,'book_regional_market',i+1,j+1,label,w,year,edition,'regional_'+{'count':'count','share':'share_pct','change':'change_pct'}[ty],'book_regional_all_fuels','Immatricolazioni per regione','market_total' if i==20 else 'category',comp=year-1 if ty=='change' else None,flag='territory_in_label_all_fuels')
     if ty=='count':revisions[(label.upper() if i<20 else 'TOTAL',year)].add(num(w))
   for j,(ty,year) in enumerate(zip(types,colyears)):
    if ty=='count':checks.append({'kind':'region_sum','sha256':h,'year':year,'residual':str(sum(num(r[1][j]) for r in rr[:-1])-num(rr[-1][1][j]))})
    elif ty=='share':
     cj=next(k for k,(t,y) in enumerate(zip(types,colyears)) if t=='count' and y==year);den=num(rr[-1][1][cj]);
     for label,ns in rr:checks.append({'kind':'region_share','sha256':h,'year':year,'label':label,'residual':str(num(ns[j])-num(ns[cj])*100/den),'within_rounding':abs(num(ns[j])-num(ns[cj])*100/den)<=D('.05')})
    else:
     if year-1 not in years:continue
     prev=next(k for k,(t,y) in enumerate(zip(types,colyears)) if t=='count' and y==year-1);cur=next(k for k,(t,y) in enumerate(zip(types,colyears)) if t=='count' and y==year)
     for label,ns in rr:checks.append({'kind':'region_change','sha256':h,'year':year,'label':label,'within_rounding':abs(num(ns[j])-(num(ns[cur])/num(ns[prev])-1)*100)<=D('.05')})
   tables.append({'sha256':h,'page':pageno,'table':'book_regional_market','positions':21*len(types)});doc.close()
  h,doc=op('6dca');pg=doc[2];pagekeys.add((h,3));blocks=[]
  for k,(lo,hi,kind) in enumerate([(100,225,'count'),(265,386,'share_pct'),(427,548,'change_pct')]):
   rr=[]
   for y,ws in groups(pg):
    if not lo<=y<=hi:continue
    label=' '.join(w[4] for w in ws if w[2]<105);ns=[w for w in ws if w[2]>110 and NUM.fullmatch(w[4])]
    if label not in BANDS:continue
    rr.append((label,ns))
   req([r[0] for r in rr]==BANDS,'CO2 row labels '+str(rr));anchors=[w[2] for w in rr[0][1]];req(len(anchors)==12,'CO2 anchors');matrix=[]
   for i,(label,ns) in enumerate(rr):
    cells=[None]*12
    for w in ns:
     j=min(range(12),key=lambda j:abs(anchors[j]-w[2]));req(abs(anchors[j]-w[2])<2 and cells[j] is None,'CO2 coordinate');cells[j]=w
    req(sum(w is None for w in cells)==(1 if k==0 and i==1 else 0),'CO2 blank pattern '+str((k,i,[(j,w[4] if w else None) for j,w in enumerate(cells)])));matrix.append(cells)
    for j,w in enumerate(cells):
     add(h,pg,'co2_channel_'+kind,i+1,j+1,label,w,2026,2026,('ytd_' if j>=6 else 'month_')+'co2_'+CHANNELS[j%6]+'_'+kind,'co2_channel_all_fuels','Immatricolazioni autovetture e fuoristrada - Fasce CO2 (g/km)','market_total' if i==10 else 'overlap_aggregate' if i==4 else 'category',comp=2025 if kind=='change_pct' else None,monthly=True,ytd=j>=6,flag='wltp_not_available' if i==9 else 'reported_band_not_drivetrain')
   blocks.append(matrix);tables.append({'sha256':h,'page':3,'table':'co2_channel_'+kind,'positions':132})
  counts,shares,changes=blocks
  for j in range(12):
   for i in range(11):
    if counts[i][j] is not None:checks.append({'kind':'co2_share','row':i+1,'column':j+1,'within_rounding':abs(num(shares[i][j])-num(counts[i][j])*100/num(counts[10][j]))<=D('.05')})
   for indices,tot in [(range(4),4),([0,1,2,3,5,6,7,8,9],10)]:
    vs=[counts[i][j] for i in indices];checks.append({'kind':'co2_column_sum','column':j+1,'total_row':tot+1,'complete':all(v is not None for v in vs),'residual_of_present':str(sum(num(v) for v in vs if v is not None)-num(counts[tot][j]))})
  for i,row in enumerate(counts):
   for j in [0,6]:checks.append({'kind':'co2_row_sum','row':i+1,'first_column':j+1,'complete':all(w is not None for w in row[j:j+5]),'residual_of_present':str(sum(num(w) for w in row[j:j+5] if w is not None)-num(row[j+5]))})
  doc.close();facts.sort(key=lambda r:(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']));req(len(facts)==1635 and len({r['cell_id'] for r in facts})==1635 and len(meta)==5,'extension census');req(len(pagekeys)==9,'pages');req(collections.Counter(r['cell_state'] for r in facts)=={'numeric':1634,'blank':1},'states')
  # All page-level dispositions remain explicit; unreviewed is not excluded.
  audit={'documents':9,'new_snapshots':5,'existing_r3_snapshots':4,'tables':tables,'positions':len(facts),'states':dict(collections.Counter(r['cell_state'] for r in facts)),'checks':checks,'regional_count_revision_groups':[{'label':k[0],'year':k[1],'values':sorted(map(str,v))} for k,v in sorted(revisions.items()) if len(v)>1],'page_inventory':{'original_pages':3715,'selected_new_pages':[{'sha256':h,'page':p} for h,p in sorted(pagekeys)],'textless_pages':[{'sha256':p['pdf_sha256'],'page':p['page']} for p in pageindex if p['text_state']=='no_native_text']},'scope':'8 regional tables all fuels and 3 CO2/channel tables, not territory-specific EV counts; source vintages kept; no inferred values or dates; remaining tables not exhaustively extracted'}
  csvwrite(q.out/'unrae_r4_cells.csv',FIELDS,facts);csvwrite(q.out/'unrae_r4_snapshots.csv',META,[meta[h] for h in sorted(meta)]);jsonwrite(q.out/'unrae_r4_qa.json',audit)
  print('UNRAE_R4_NORMALIZATION_PASS',json.dumps({'positions':len(facts),'new_snapshots':len(meta),'checks':dict(collections.Counter(x['kind'] for x in checks)),'regional_revision_groups':len(audit['regional_count_revision_groups'])}),flush=True)
if __name__=='__main__':main()
