#!/usr/bin/env python3
"""First scoped extraction: national category/fuel matrices and Annuario regional counts."""
import argparse,collections,csv,hashlib,json,zipfile,re
from pathlib import Path
from profile_recovered import BASE,require,archive,sha,file_sha
from read_core import core,xls,xlsx,norm

def number(v):
 if isinstance(v,(int,float)) and int(v)==v:return int(v),'numeric' if v>=0 else 'negative_count'
 if v is None or v=='':return None,'blank'
 if isinstance(v,str) and not v.strip():return None,'whitespace'
 if isinstance(v,str) and v.strip()=='-':return None,'dash'
 raise ValueError('unexpected value '+repr(v))

def run(path,out):
 out.mkdir(parents=True,exist_ok=True);facts=[];issues=[];checks=collections.Counter();annualities=[];geo_years=set();titles=collections.Counter();totals={};hashes={}
 def emit(a,member,bhash,sheet,r,c,y,basis,level,geo,category,fuel,heading,v):
  n,state=number(v);key=[a['sha256'],member,sheet,r,c+1];facts.append(dict(source_id='ELECTRIC_MOBILITY__ACI_FLEET',source_snapshot_sha256=a['sha256'],member_path=member,member_sha256=bhash,cell_id=sha(json.dumps(key,ensure_ascii=False,separators=(',',':')).encode()),sheet=sheet,row_no=r,column_no=c+1,observation_year=y,stock_basis=basis,geo_level=level,geo_label=geo,vehicle_category=category,fuel_label=fuel,source_heading=heading,cell_state=state,original_value='' if v is None else v,vehicle_count=n));return n
 def check(expected,actual,kind,context,partial):
  checks[kind]+=1;checks['partial_checks']+=int(partial)
  if expected!=actual:issues.append(dict(kind=kind,context=context,delta=actual-expected,partial=partial))
 with archive(path,BASE)[0] as z:
  for year,basis,a,member,b,e in sorted(core(z),key=lambda x:(x[0],x[1])):
   found=list((xls if e=='.xls' else xlsx)(b,lambda n:norm(n) in ('categoria alimentazione','alimentazione categoria')))
   if not found and basis=='user':continue
   require(len(found)==1,'fuel table count');sheet,rows=found[0];heading=rows[1][0];h=[(i,r) for i,r in rows.items() if any(isinstance(v,str) and v.strip().upper()=='BENZINA' for v in r.values())];require(len(h)==1,'fuel header');hr,header=h[0];cols=[(c,v) for c,v in sorted(header.items()) if c>0 and isinstance(v,str) and v.strip()];require(cols[-1][1].strip().upper()=='TOTALE','missing total column');last=cols[-1][0];matrix=[];bhash=sha(b);annualities.append((year,basis));hashes[member]=bhash
   for i,r in sorted(rows.items()):
    if i<=hr:continue
    label=r.get(0)
    if not isinstance(label,str) or not label.strip():continue
    if i>hr and label.startswith('Sono presenti'):break
    vals=[emit(a,member,bhash,sheet,i,c,year,basis,'national','ITALIA',label,fuel,heading,r.get(c)) for c,fuel in cols];require(vals[-1] is not None,'missing printed total');check(sum(v for v in vals[:-1] if v is not None),vals[-1],'national_row_total',[year,basis,label],any(v is None for v in vals[:-1]));matrix.append(vals)
    if label.strip().upper()=='AUTOVETTURE':totals[year,basis]=vals[-1]
    if label.strip().upper()=='TOTALE':break
   require(matrix and label.strip().upper()=='TOTALE','missing table total row');
   for j,(_,fuel) in enumerate(cols):
    v=matrix[-1][j]
    if v is not None:check(sum(r[j] for r in matrix[:-1] if r[j] is not None),v,'national_column_total',[year,basis,fuel],any(r[j] is None for r in matrix[:-1]))
  m=json.loads(z.read('manifest.json'));editions=[]
  for a in m['attachments']:
   if not any(r['family']=='annuario' and r['kind']=='fleet' for r in a['references']):continue
   member=a['url'].split('/')[-1];b=z.read(a['path']);e=Path(a['path']).suffix;edition=int(re.search(r'20\d\d',member).group());editions.append(edition);bhash=sha(b)
   # Discover all regional passenger-car count tables by actual title; never infer fuel from table number.
   for sheet,rows in (xls if e=='.xls' else xlsx)(b,lambda n:bool(re.fullmatch(r'TABIII\d+',n,re.I))):
    heading=rows.get(1,{}).get(0,'');up=str(heading).upper()
    if not up.startswith('CONSISTENZA DEL PARCO AUTOVETTURE') or 'NELLE REGIONI' not in up:continue
    hdr=rows.get(3,{});types=rows.get(4,{});abscols=[c for c,v in types.items() if isinstance(v,str) and v.strip().lower()=='valori assoluti'];idxcols=[c for c,v in types.items() if isinstance(v,str) and v.strip().lower()=='numeri indice'];require(len(abscols)<=1 and len(idxcols)==1,'regional block headers '+member+' '+sheet);abscols=abscols or [1];cols=[(c,int(hdr[c])) for c in range(abscols[0],idxcols[0]) if isinstance(hdr.get(c),(int,float))];require(all(1900<=y<=2026 for c,y in cols),'regional years');index_years=[int(v) for c,v in sorted(hdr.items()) if c>=idxcols[0] and isinstance(v,(int,float))];
    if [y for c,y in cols]!=index_years:issues.append({'kind':'index_header_mismatch','context':[edition,sheet],'absolute_years':[y for c,y in cols],'index_years':index_years})
    label=up.removeprefix('CONSISTENZA DEL PARCO AUTOVETTURE').removesuffix('NELLE REGIONI').strip() or 'TOTALE';titles[label]+=1
    rr=[]
    for i,r in sorted(rows.items()):
     if i<=4:continue
     g=r.get(0)
     if not isinstance(g,str) or not g.strip() or g.lower().startswith('fonte'):continue
     level='national' if g.strip().upper()=='ITALIA' else 'unknown' if g.lower().startswith('non ident') else 'region';vals=[emit(a,member,bhash,sheet,i,c,y,'annuario_as_reported',level,g,'AUTOVETTURE',label,heading,r.get(c)) for c,y in cols];rr.append(vals);geo_years.update(y for c,y in cols)
     if level=='national':break
    require(level=='national','regional total missing');require(len(rr)>=21,'region census')
    for j,(c,y) in enumerate(cols):
     if rr[-1][j] is not None:check(sum(r[j] for r in rr[:-1] if r[j] is not None),rr[-1][j],'annuario_region_total',[edition,sheet,y],any(r[j] is None for r in rr[:-1]))
 require(annualities==[(y,'owner') for y in range(2002,2026)],'owner years');require(sorted(editions)==list(range(2007,2027)),'edition census');require(len(facts)==len({r['cell_id'] for r in facts}),'duplicate physical key')
 with (out/'aci_core_fuel_cells.csv').open('w',newline='',encoding='utf8') as f:w=csv.DictWriter(f,fieldnames=list(facts[0]),lineterminator='\n');w.writeheader();w.writerows(facts)
 report={'status':'S04 partial extraction','archive_sha256':BASE,'cells':len(facts),'states':dict(collections.Counter(r['cell_state'] for r in facts)),'families':dict(collections.Counter(r['stock_basis'] for r in facts)),'owner_years':[y for y,b in annualities],'annuario_editions':sorted(editions),'annuario_years':sorted(geo_years),'annuario_title_counts':dict(titles),'checks':dict(checks),'exceptions':issues,'national_passenger_car_totals':{str(y):n for (y,b),n in totals.items()},'csv_sha256':file_sha(out/'aci_core_fuel_cells.csv'),'scope_exclusions':'not all stock tables; indices, other technical/territorial matrices and user tables pending'}
 (out/'core_fuel_profile.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.base,a.out)
