#!/usr/bin/env python3
"""Extract exact UNRAE regional CO2 and band distributions from pinned baseline PDFs."""
import argparse, collections, csv, hashlib, json, re, zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
BASE='d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f'
TRANSPORT='8cabc81669b56a7b34d8d990e03d86d1fdf6bffe67f842795f95da4f46a1bbbb'
SID='ELECTRIC_MOBILITY__ITALY_REGISTRATIONS'
FIELDS='source_id source_snapshot_sha256 cell_id family page table_key row_no column_no geo market_scope source_heading label role parent_label metric period_start period_end report_month report_year comparison_year original_token cell_state value bbox quality_flag'.split()
META='source_id snapshot_sha256 archive_sha256 archive_name member_path url published_date retrieved_at publication_date_status'.split()
SOURCES=[('65324173edd7b57adacf8f21a1ade14627e799e293d07d6aefa6f457176918be',55,2014,2006),('814d97e194683a029c5f4f2ce208d8efa17156e9cf67f2ef400dbb3b821bfd9c',51,2013,2006),('81c153ba9bcfc5347327c5918677c3ed14cff178abe25db579b0a98590a54539',57,2025,2016),('8bda8803dc66da45d1c03626eaa02f41c68973b4c603fee0b5a5878bffbaabf1',59,2015,2006),('9be6eb926c2a01f86a7371564203e571befa4f3eb05972cd61027b50e128f716',59,2016,2007),('ba984017a49acbd3d62953cda9ed0c55c3e7e5eea95db1044b5e9e2f64e298d9',59,2020,2011)]
REGIONS="PIEMONTE|VALLE D'AOSTA|LOMBARDIA|TRENTINO ALTO ADIGE|VENETO|FRIULI VENEZIA GIULIA|LIGURIA|EMILIA ROMAGNA|TOSCANA|UMBRIA|MARCHE|LAZIO|ABRUZZO|MOLISE|CAMPANIA|PUGLIA|BASILICATA|CALABRIA|SICILIA|SARDEGNA|ITALIA".split('|')
BANDS25='0|1-20|21-50|51-60|TOT. FINO A 60|61-94|95-135|136-190|>190|N.D.**|TOTALE'.split('|')
BANDS20C='FINO A 20|21-60|61-90|91-110|111-160|161-175|176-200|201-250|OLTRE 250|TOTALE'.split('|')
BANDS20S='FINO A 20|21-60|61-70|71-95|96-160|161-175|176-200|201-250|OLTRE 250|TOTALE'.split('|')
def require(ok,msg):
 if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def cy(w):return (w[1]+w[3])/2
def norm(s):return s.replace('’',"'").upper()
def save(p,fields,rows):
 with p.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();require(digest(a.archive) in (BASE,TRANSPORT),'archive pin');require(fitz.VersionBind=='1.26.7','PyMuPDF pin');a.out.mkdir(parents=True,exist_ok=False)
 facts=[];tables=[];revisions=collections.defaultdict(list);checks=[]
 with zipfile.ZipFile(a.archive) as z:
  require(z.testzip() is None,'archive CRC')
  for h,pg,edition,start in SOURCES:
   b=z.read('pdf/'+h+'.pdf');require(sha(b)==h,'PDF pin');d=fitz.open(stream=b,filetype='pdf');page=d[pg-1];ws=page.get_text('words');native=page.get_text();years=list(range(start,edition+1));
   def table(key,header,header_index,labels,heading,metric,scope,kind):
    hs=sorted([w for w in ws if w[4].lower()==header and w[0]<70],key=cy);require(len(hs)>header_index,(h,key,'header'));hy=cy(hs[header_index]);ys=sorted([w for w in ws if abs(cy(w)-hy)<2 and re.fullmatch(r'20\d\d\*?',w[4])],key=lambda w:w[2]);require([int(w[4].rstrip('*')) for w in ys]==years,(h,key,'years',ys));
    # Row anchors: first-column words only, native PDF word coordinates; right-aligned printed year columns.
    candidates=sorted([w for w in ws if cy(w)>hy+3 and abs(w[0]-hs[header_index][0])<2.5],key=cy);result={};last=hy
    for i,label in enumerate(labels,1):
     match=[]
     for anchor in candidates:
      y=cy(anchor)
      if y<=last+3:continue
      line=sorted([w for w in ws if abs(cy(w)-y)<2 and w[2]<ys[0][2]-18],key=lambda w:w[0]);lab=' '.join(w[4] for w in line)
      if norm(lab)==norm(label):match.append((y,lab))
     require(match,(h,key,label,'missing row'));y,lab=match[0];last=y
     row=[]
     for j,yw in enumerate(ys,1):
      yy=int(yw[4].rstrip('*'));pat=r'\d+(?:,\d+)?' if kind!='count' else r'\d+(?:\.\d{3})*';matches=[w for w in ws if abs(cy(w)-y)<2 and abs(w[2]-yw[2])<3.5 and re.fullmatch(pat,w[4])];require(len(matches)<=1,(h,key,lab,yy,'ambiguous'));w=matches[0] if matches else None
      require(w is not None or (edition==2025 and kind=='count' and label=='1-20'),(h,key,lab,yy,'unexpected blank'))
      v=D(w[4].replace('.','').replace(',','.')) if w else None;role='market_total' if lab in ('ITALIA','TOTALE') else 'overlap_aggregate' if label=='TOT. FINO A 60' else 'category';flag='printed_table;'+('WLTP' if yw[4].endswith('*') else 'protocol_unspecified');
      if edition==2020 and kind in ('count','share'):flag+=';band_labels_conflict_between_tables'
      if label=='N.D.**':flag+=';WLTP_unavailable_as_printed'
      if w is None:flag+=';original_blank'
      mm=metric+('_wltp' if yw[4].endswith('*') else '_unspecified')+('_count' if kind=='count' else '_pct' if kind=='share' else '_g_km');cell=sha(json.dumps([h,pg,key,i,j],separators=(',',':')).encode());bbox=json.dumps([round(q,3) for q in w[:4]],separators=(',',':')) if w else None
      facts.append(dict(zip(FIELDS,(SID,h,cell,'annual',pg,key,i,j,'IT',scope,heading,lab,role,None,mm,f'{yy}-01-01',f'{yy}-12-31',None,edition,None,w[4] if w else None,'numeric' if w else 'blank',str(v) if w else None,bbox,flag))));row.append(v)
      if kind=='region':revisions[(norm(lab),mm,yy)].append((h,edition,str(v)))
     result[label]=row
    tables.append(dict(sha256=h,page=pg,edition=edition,table=key,positions=len(labels)*len(years),years=[w[4] for w in ys],labels=list(result)));return result
   require('MEDIA PONDERATA DI EMISSIONI CO2' in native and 'per regione' in native,'region heading')
   table('book_regional_co2','regione',0,REGIONS,'MEDIA PONDERATA DI EMISSIONI CO2 SULLE IMMATRICOLAZIONI DI AUTOVETTURE E FUORISTRADA per regione','regional_new_car_co2','book_regional_co2','region')
   if edition in (2020,2025):
    if edition==2025:require('* Dati WLTP.' in native,'WLTP footnote')
    cl=BANDS25 if edition==2025 else BANDS20C;sl=BANDS25 if edition==2025 else BANDS20S
    c=table('book_co2_band_count','fasce',0,cl,'IMMATRICOLAZIONI IN ITALIA DI AUTOVETTURE E FUORISTRADA PER FASCE DI CO2','annual_co2_band','book_co2_band_as_reported','count');s=table('book_co2_band_share','fasce',1,sl,'QUOTE DI MERCATO IN ITALIA DI AUTOVETTURE E FUORISTRADA PER FASCE DI CO2','annual_co2_band_share','book_co2_band_as_reported','share')
    for j,y in enumerate(years):
     cats=[k for k in cl if k not in ('TOTALE','TOT. FINO A 60')];present=sum(c[k][j] for k in cats if c[k][j] is not None);checks.append(dict(edition=edition,year=y,check='count_sum',delta=str(present-c['TOTALE'][j]),partial=any(c[k][j] is None for k in cats)))
     if edition==2025:
      vals=[c[k][j] for k in cl[:4]];checks.append(dict(edition=edition,year=y,check='subtotal_sum',delta=str(sum(v for v in vals if v is not None)-c['TOT. FINO A 60'][j]),partial=any(v is None for v in vals)))
     for k in set(cl)&set(sl):
      if c[k][j] is not None:
       delta=s[k][j]-100*c[k][j]/c['TOTALE'][j];checks.append(dict(edition=edition,year=y,check='same_label_share',label=k,delta=str(delta.quantize(D('.000001'))),within_rounding=abs(delta)<=D('.05')))
   d.close()
 facts.sort(key=lambda r:(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']));require(len(facts)==len({r['cell_id'] for r in facts})==sum(t['positions'] for t in tables),'census');require(all(len(r['quality_flag'])<=128 and len(r['metric'])<=64 and len(r['market_scope'])<=40 and len(r['source_heading'])<=255 and (r['value'] is None or D(r['value'])==D(r['value']).quantize(D('.0001'))) for r in facts),'schema width/precision');checks.sort(key=lambda x:(x['edition'],x['year'],x['check'],x.get('label','')))
 qa=dict(scope='exact printed regional CO2 and annual emission bands; no inferred protocol or band harmonization',source_archive_sha256=BASE,documents=len(SOURCES),positions=len(facts),tables=tables,metric_counts=dict(collections.Counter(r['metric'] for r in facts)),states=dict(collections.Counter(r['cell_state'] for r in facts)),checks=checks,revision_groups=[dict(key=k,values=v) for k,v in sorted(revisions.items()) if len({D(x[2]) for x in v})>1]);save(a.out/'unrae_r7_cells.csv',FIELDS,facts);save(a.out/'unrae_r7_snapshots.csv',META,[]);(a.out/'unrae_r7_qa.json').write_bytes((json.dumps(qa,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode());print('UNRAE_R7_NORMALIZATION_PASS',len(facts),qa['states'],qa['metric_counts'],len(qa['revision_groups']));print({f.name:digest(f) for f in a.out.iterdir()})
if __name__=='__main__':main()
