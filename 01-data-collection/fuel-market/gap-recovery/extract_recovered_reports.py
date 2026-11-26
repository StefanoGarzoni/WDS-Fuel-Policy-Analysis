#!/usr/bin/env python3
"""Recover source-printed price/margin cells from frozen archive; no geometric price estimates.
Only explicit scoped numeric tables and chart labels. Unparsed layouts remain in QA.
"""
import argparse,calendar,collections,csv,datetime as dt,gzip,hashlib,json,re,statistics,zipfile
from pathlib import Path
from decimal import Decimal
import fitz
SHA=lambda b:hashlib.sha256(b).hexdigest()
ARCHIVE_SHA='2013a6f03188f42d2a62b604a70cf8e4695ac36c90823f8656c90d7dd72c3375'
IT='gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split()
EN='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
NUMBER=re.compile(r'\d+,\d{2,3}')
USD=re.compile(r'\d+\.\d{2}')

def period(y,m=None,endmonth=None):
 if m:return 'M',f'{y:04d}-{m:02d}-01',f'{y:04d}-{m:02d}-{calendar.monthrange(y,m)[1]:02d}'
 e=endmonth or 12;return ('Y' if e==12 else 'PARTIAL_Y'),f'{y:04d}-01-01',f'{y:04d}-{e:02d}-{calendar.monthrange(y,e)[1]:02d}'
def shift(y,m,n):
 a=y*12+m-1+n;return a//12,a%12+1

def lines(p):return [x.strip() for x in p.get_text().splitlines() if x.strip()]
def center(r):return (r.x0+r.x1)/2,(r.y0+r.y1)/2

def native_labels(p):
 for b in p.get_text('rawdict')['blocks']:
  for l in b.get('lines',[]):
   for s in l['spans']:
    cs=s['chars']; text=''.join(c['c'] for c in cs)
    for m in re.finditer(r'\d,\d{2}',text):
     bb=fitz.Rect(cs[m.start()]['bbox'])
     for c in cs[m.start()+1:m.end()]:bb|=fitz.Rect(c['bbox'])
     yield m.group(),bb

def rects(p,color,old):
 a=[]
 for d in p.get_drawings():
  if not d['fill'] or tuple(round(x,2) for x in d['fill'])!=color:continue
  if old and len(d['items'])<10:continue
  for i in d['items']:
   if i[0]!='re':continue
   r=i[1]
   if r.width>2 and r.width<40 and r.height>3 and r.x0>130 and (r.y1<400 if not old else r.y0>p.rect.height*.30):a.append(r)
 return sorted(a,key=lambda r:r.x0)

def mimit(d,job,add,gaps,details):
 cover=d[0].get_text(); match=re.search(r'Aggiornamento:\s*([a-z]+)\s+(20\d\d)',cover,re.I);assert match,job
 y=int(match[2]);m=IT.index(match[1].lower())+1;old=d[1].rect.width>800; start=(2022,1) if old else (2024,1);n=(y-start[0])*12+m-start[1]+1
 # 42 old chart endpoints independently visually inspected; all native date axes also checked.
 for idx,prod in [(1,'petrol'),(2,'diesel')]:
  p=d[idx];qcol,mcol=((.87,.92,.97),(.77,.88,.71)) if old else (((.71,.78,.91),(.05,.42,.75)) if prod=='petrol' else ((.97,.8,.68),(.77,.35,.07)))
  q=rects(p,qcol,old);mr=rects(p,mcol,old);assert len(q)==n,(job,prod,len(q),n)
  base=statistics.median(x.y1 for x in q);assert max(abs(x.y1-base) for x in q)<1
  step=statistics.median(b.x0-a.x0 for a,b in zip(q,q[1:]));assert max(abs((b.x0-a.x0)-step) for a,b in zip(q,q[1:]))<1
  dates=sorted([w for w in p.get_text('words') if re.fullmatch(r'[a-z]{3}-\d{2}',w[4]) and w[1]>p.rect.height*.5],key=lambda w:w[0]);expected=[f'{IT[mo-1][:3]}-{yy%100:02d}' for yy,mo in (shift(*start,k) for k in range(n))]
  if dates:assert [w[4] for w in dates]==expected,(job,prod,'date axis mismatch')
  ticks=[(float(w[4].replace(',','.')),(w[1]+w[3])/2) for w in p.get_text('words') if q[0].x0-80<w[2]<q[0].x0 and re.fullmatch(r'[012],[05]0',w[4]) and base-250<(w[1]+w[3])/2<base+10]
  ones=[v for a,v in ticks if a==1 and base-v>20]; assert len(ones)==1,(job,prod,ticks)
  # scale based on axis ticks, never used as a data value.
  scale=base-ones[0];ls=list(native_labels(p));used=set();accepted=collections.Counter()
  for k,b in enumerate(q):
   yy,mo=shift(*start,k); per=period(yy,mo)
   for ds,rs in [('wholesale',[b]),('margin',[r for r in mr if abs(center(r)[0]-center(b)[0])<step*.2])]:
    cand=[]
    if len(rs)==1:
     r=rs[0];x,yc=center(r)
     for raw,bb in ls:
      bx,by=center(bb);loc=','.join(f'{v:.3f}' for v in bb)
      if abs(x-bx)<=step*.49 and r.y0-10<=by<=r.y1+10 and abs(float(raw.replace(',','.'))-r.height/scale)<=.012 and loc not in used:cand.append((abs(yc-by),abs(x-bx),raw,loc))
    cand.sort()
    if not cand or len(cand)>1 and cand[1][0]-cand[0][0]<1:
     gaps.append([job,idx+1,ds,prod,per[1],'no unique validated printed chart label']);continue
    _,_,raw,loc=cand[0];used.add(loc);accepted[ds]+=1
    add(ds,'MIMIT_MONTHLY_CIF_MED' if ds=='wholesale' else 'MIMIT_MONTHLY_THEORETICAL_MARGIN',prod,'Mediterranean' if ds=='wholesale' else 'IT','not_specified','not_specified','CIF MED 10ppm' if ds=='wholesale' else 'gross theoretical distribution', 'CIF' if ds=='wholesale' else 'not_applicable',per,'EUR/L',raw,idx+1,loc,'Quotazione internazionale del prodotto raffinato' if ds=='wholesale' else 'Distribuzione')
  details.append(dict(job=job,page=idx+1,axis='native' if dates else 'visually verified endpoints; cover month and exact consecutive bar count',first=expected[0],last=expected[-1],bars=n,accepted=dict(accepted)))

def network(d,job,add,gaps,details):
 year,last=(2024,3) if job.endswith('2015_2024') else ((2025,6) if job.endswith('june') else (2025,12))
 # Two annual gross/net tables per page 6/7, five reported level cells per year (bio cost not a margin).
 for idx,prod in [(5,'petrol'),(6,'diesel')]:
  t=lines(d[idx]); starts=[i for i,x in enumerate(t) if x in [('BENZINA' if prod=='petrol' else 'GASOLIO')+' SELF',('BENZINA' if prod=='petrol' else 'GASOLIO')+' SERVITO']];assert len(starts)==2,(job,idx,starts)
  for pos,(s,service) in enumerate(zip(starts,['self','served'])):
   end=starts[pos+1] if pos+1<len(starts) else len(t); subset=t[s:end]; ys=[i for i,x in enumerate(subset) if re.fullmatch(r'20\d\d',x)]; assert [int(subset[i]) for i in ys]==list(range(2015,year+1)),(job,idx,service)
   for a,i in enumerate(ys):
    yy=int(subset[i]); vals=subset[i+1:ys[a+1] if a+1<len(ys) else i+1+(5 if yy==2015 else 9)]; assert len(vals)==(5 if yy==2015 else 9),(job,idx,yy,vals)
    ix=[0,1,3,4] if yy==2015 else [0,3,7,8];bio=vals[2 if yy==2015 else 6]; assert NUMBER.fullmatch(bio)
    for k,(basis,net) in zip(ix,[('gross','branded_mean'),('gross','no_logo_mean'),('net_of_biofuel','branded_mean'),('net_of_biofuel','no_logo_mean')]):
     raw=vals[k];assert NUMBER.fullmatch(raw);add('margin','FIGISC_NETWORK_ANNUAL_MARGIN',prod,'IT',service,net,basis,'not_applicable',period(yy,endmonth=last if yy==year else 12),'EUR/L',raw,idx+1,f'levels:{service}:{yy}:c{k+1}',basis+' '+net)
    for k,j in [(ix[0],ix[2]),(ix[1],ix[3])]:
     v=lambda s:Decimal(s.replace(',','.'));delta=v(vals[k])-v(bio)-v(vals[j]);
     if abs(delta)>Decimal('.001'):gaps.append([job,idx+1,service,yy,'gross minus bio cost vs net differs',str(delta)])
 # Brand tables: monthly pages 8,9 (two),10; annual pages 11-14 (may span two tables on same page).
 for p in d:
  t=lines(p); headers=[i for i,x in enumerate(t) if re.match(r'MARGINE LORDO (BENZINA|GASOLIO) (SELF|SERVITO).*MEDIE (MENSILI|ANNUE)',x)]
  for hi,h in enumerate(headers):
   title=t[h];match=re.match(r'MARGINE LORDO (BENZINA|GASOLIO) (SELF|SERVITO).*MEDIE (MENSILI|ANNUE)',title);prod='petrol' if match[1]=='BENZINA' else 'diesel';service=match[2].lower();monthly=match[3]=='MENSILI';subset=t[h:headers[hi+1] if hi+1<len(headers) else len(t)]; cols=['AGIP-ENI','API-IP','ESSO','KUPIT-Q8','TAMOIL']+([] if monthly else ['TOTALERG'])+['SHELL','MEDIA MARCHI','MEDIA NO-LOGO'];
   # Confirm printed header before parsing. Exact widths; no placeholders converted to zero.
   if not all(c in subset[:20] for c in cols):raise ValueError((job,p.number+1,title,subset[:20]))
   pattern=(lambda s:s.lower() in IT or s.startswith('MEDIA 20')) if monthly else (lambda s:bool(re.fullmatch(r'20\d\d',s)))
   ids=[i for i,x in enumerate(subset) if pattern(x)];found=[]
   for j,i in enumerate(ids):
    token=subset[i]; nexti=ids[j+1] if j+1<len(ids) else len(subset);vals=[]
    for v in subset[i+1:nexti]:
     if NUMBER.fullmatch(v) or v=='///':vals.append(v)
     else:break
    if monthly and token.lower() in IT:
     mo=IT.index(token.lower())+1
     if mo>last:
      assert not vals,(job,title,token,vals);continue
     per=period(year,mo);found.append(mo)
    elif monthly:per=period(year,endmonth=last);found.append('mean')
    else:yy=int(token);per=period(yy,endmonth=last if yy==year else 12);found.append(yy)
    assert len(vals)==len(cols),(job,p.number+1,title,token,vals,cols)
    for k,(c,v) in enumerate(zip(cols,vals)):
     if v=='///':gaps.append([job,p.number+1,title,token,c,'source not applicable']);continue
     net={'MEDIA MARCHI':'branded_mean','MEDIA NO-LOGO':'no_logo_mean'}.get(c,c)
     add('margin','FIGISC_NETWORK_MONTHLY_TABLE' if monthly else 'FIGISC_NETWORK_ANNUAL_BRAND_TABLE',prod,'IT',service,net,'gross','not_applicable',per,'EUR/L',v,p.number+1,f'brands:{service}:{prod}:{token}:c{k+1}',c)
   expected=list(range(1,last+1))+['mean'] if monthly else list(range(2015,year+1));assert found==expected,(job,title,found,expected)
   details.append(dict(job=job,page=p.number+1,table=title,rows=len(found)))

def wordrows(p,tol=2):
 out=[]
 for w in sorted(p.get_text('words'),key=lambda w:((w[1]+w[3])/2,w[0])):
  y=(w[1]+w[3])/2
  if out and abs(y-out[-1][0])<tol:out[-1][1].append(w)
  else:out.append([y,[w]])
 return [(y,sorted(ws,key=lambda w:w[0])) for y,ws in out]
def txt(ws):return ' '.join(w[4] for w in ws)
def price_cells(ws,xmin):
 out=[]
 for w in ws:
  if w[0]<xmin or not (USD.fullmatch(w[4]) or w[4].lower() in ['na','n.a.','-','–','—']):continue
  if any(abs(w[0]-v[0])<1 and w[4]==v[4] for v in out):continue
  out.append(w)
 return out

PAGE_INDEX={'opec_2010_06': [43], 'opec_2011_11': [55], 'opec_2009_09': [38], 'opec_2008_02': [38], 'opec_2007_05': [31], 'opec_2009_05': [41], 'opec_2011_12': [55], 'opec_2009_02': [42], 'opec_2003_01': [], 'opec_2005_07': [15], 'opec_2003_08': [], 'opec_2008_04': [38], 'opec_2006_05': [16], 'opec_2005_10': [19], 'opec_2008_11': [44], 'opec_2005_08': [17], 'opec_2007_01': [15], 'opec_2010_02': [42], 'iea_2003': [41, 108, 177, 247, 317, 385, 452, 520, 583, 647, 709, 776], 'opec_2010_09': [45], 'opec_2010_10': [46], 'opec_2003_11': [], 'opec_2011_01': [45], 'opec_2006_04': [18], 'opec_2003_06': [], 'opec_2009_11': [41], 'opec_2004_08': [16], 'opec_2008_06': [40], 'opec_2008_10': [39], 'opec_2008_03': [39], 'opec_2005_02': [16], 'opec_2010_04': [42], 'opec_2007_11': [36], 'opec_2011_07': [55], 'iea_2007': [31, 82, 133, 186, 241, 295, 343, 401, 455, 509, 565, 621], 'opec_2004_02': [], 'opec_2004_03': [], 'opec_2005_03': [17], 'iea_2004': [34, 97, 156, 217, 280, 346, 405, 459, 509, 560, 613, 662], 'opec_2007_10': [30], 'opec_2011_04': [47], 'opec_2010_07': [45], 'opec_2010_11': [45], 'opec_2009_12': [43], 'opec_2008_12': [41], 'opec_2003_10': [], 'opec_2006_11': [19], 'opec_2006_02': [19], 'opec_2005_11': [16], 'opec_2003_09': [], 'opec_2005_09': [22], 'opec_2004_11': [15], 'opec_2011_03': [46], 'opec_2004_06': [], 'opec_2007_12': [40], 'iea_2009': [39, 101, 157, 213, 271, 327, 387, 448, 511, 574, 635, 697], 'opec_2004_01': [], 'opec_2009_03': [38], 'opec_2007_04': [33], 'opec_2006_07': [18], 'opec_2003_02': [], 'opec_2006_10': [17], 'opec_2009_08': [39], 'opec_2004_05': [], 'opec_2005_01': [14], 'opec_2005_12': [19], 'opec_2011_08': [52], 'iea_2002': [38, 99, 158, 216, 279, 339, 401, 458, 515, 573, 634, 702], 'opec_2008_09': [39], 'opec_2003_07': [], 'opec_2003_04': [], 'opec_2011_06': [54], 'opec_2003_05': [], 'opec_2004_07': [], 'opec_2006_12': [21], 'opec_2009_04': [41], 'opec_2010_01': [41], 'opec_2009_01': [46], 'opec_2006_08': [19], 'opec_2008_05': [40], 'iea_2008': [38, 95, 151, 209, 270, 329, 381, 437, 495, 553, 611, 667], 'iea_2001': [32, 84, 142, 203, 267, 332, 403, 465, 523, 591, 654, 722], 'opec_2004_12': [16], 'iea_2005': [32, 83, 132, 181, 230, 280, 334, 388, 441], 'opec_2010_08': [42], 'opec_2011_09': [53], 'opec_2007_03': [30], 'opec_2011_05': [50], 'opec_2007_09': [34], 'iea_2011': [42, 113, 186, 255, 321, 357, 416, 481, 548, 619, 686, 759], 'opec_2005_06': [20], 'opec_2009_07': [43], 'opec_2009_06': [39], 'opec_2007_08': [37], 'iea_2010': [38, 100, 160, 221, 344, 407, 473, 534, 595, 662, 732], 'opec_2010_12': [48], 'opec_2010_03': [40], 'opec_2004_10': [14], 'opec_2006_01': [20], 'opec_2009_10': [39], 'opec_2007_06': [35], 'iea_2006': [32, 152, 210, 264, 321, 366, 417, 473, 527, 582, 635], 'opec_2007_07': [41], 'opec_2011_10': [54], 'opec_2011_02': [44], 'opec_2004_09': [16], 'opec_2007_02': [16], 'opec_2006_06': [25], 'opec_2006_03': [18], 'opec_2006_09': [18], 'opec_2005_05': [16], 'opec_2008_07': [39], 'opec_2008_08': [38], 'opec_2003_12': [], 'opec_2003_03': [], 'opec_2010_05': [43]}

def international(d,job,add,gaps,details):
 isiea=job.startswith('iea');count=0
 region=r'^Mediterranean\s*(?:[–—-]\s*Basis Italy,\s*Cargoes FOB|,\s*FOB Cargoes)' if isiea else r'^Mediterranean(?:\s*\(Cargoes\):?)?\s*$'
 for page_idx in PAGE_INDEX[job]:
  p=d[page_idx];t=p.get_text()
  if not re.search(region,t,re.I|re.M):continue
  if isiea:
   if not re.search(r'monthly and weekly averages,\s*\$/bbl',t,re.I):continue
   issue=re.search(r'\b\d{1,2}\s+(JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER)\s+(20\d{2})\b',t,re.I)
   if not issue:gaps.append([job,p.number+1,'issue date absent']);continue
   yy=int(issue[2]);mm=[calendar.month_name[i].lower() for i in range(1,13)].index(issue[1].lower())+1
  else:
   if not re.search(r'Refined product prices',t,re.I) or 'US$/b' not in t:continue
   yy,mm=map(int,job.split('_')[1:]);issue=None
  target=[shift(yy,mm,-3+i) for i in range(3)];rr=wordrows(p)
  hs=[i for i,(_,ws) in enumerate(rr) if re.search(region,txt(ws).strip(),re.I)]
  if len(hs)!=1:gaps.append([job,p.number+1,'ambiguous region header']);continue
  i=hs[0];cols=None
  for _,ws in rr[:i]:
   matches=[w for w in ws if re.fullmatch(r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)(?:-\d{1,2})?',w[4],re.I)]
   for k in range(len(matches)-2):
    a=matches[k:k+3]
    if [w[4][:3].title() for w in a]==[EN[m-1] for _,m in target] and ((.20*p.rect.width<a[0][0]<.36*p.rect.width and a[-1][0]<.45*p.rect.width) if isiea else a[0][0]>p.rect.width*.40):cols=a;break
   if cols:break
  if not cols:gaps.append([job,p.number+1,'header month mismatch or unavailable']);continue
  xs=[center(fitz.Rect(w[:4]))[0] for w in cols];step=statistics.median(b-a for a,b in zip(xs,xs[1:]));xmin=xs[0]-step*.60
  end=next((k for k in range(i+1,len(rr)) if re.search(r'^(?:New York|NY Harbour|NY Harbor|NYH|US Gulf|Singapore|USGC|US Atlantic|U\.S\.|Middle East)',txt(rr[k][1]),re.I)),min(i+12,len(rr)))
  accepted=0
  native_blocks=p.get_text('dict')['blocks'] if isiea else []
  for _,ws in rr[i+1:end]:
   name=txt([w for w in ws if w[0]<xmin]);
   if isiea:
    # Use the complete native label line, not a truncated left-column slice.
    candidates=[]
    rowy=statistics.median((w[1]+w[3])/2 for w in ws)
    for block in native_blocks:
     for line in block.get('lines',[]):
      lb=fitz.Rect(line['bbox']); lab=''.join(sp['text'] for sp in line['spans']).strip()
      if abs(center(lb)[1]-rowy)<3 and lb.x0<xmin and re.match(r'^(?:Premium|Prem\b|Gasoil|ULSD|Diesel)',lab,re.I):candidates.append(re.sub(r'\s+\d+\.\d{2}(?=\s+(?:\d|[-+])|$).*$','',lab).strip())
    if len(set(candidates))==1:name=candidates[0]
    elif re.match(r'^(?:Premium|Prem\b|Gasoil|ULSD|Diesel)',name,re.I):gaps.append([job,p.number+1,name,'native row label ambiguous']);continue
   if not re.match(r'^(?:Premium|Prem\b|Gasoil|ULSD|Diesel)',name,re.I):continue
   if isiea and (name.endswith('93') or name in ('Premium','Premium 50','Premium Unl') or re.search(r'\s\d+\.\d{2}$',name)):
    gaps.append([job,p.number+1,name,'non-Mediterranean or incomplete label rejected']);continue
   if not isiea and '(' not in name:gaps.append([job,p.number+1,name,'grade not aligned']);continue
   prod='petrol' if re.match(r'^Prem',name,re.I) else ('diesel' if re.match(r'^(ULSD|Diesel)',name,re.I) or 'diesel' in name.lower() else 'gasoil')
   vals=price_cells(ws,xmin)
   for (y0,m0),x in zip(target,xs):
    found=[w for w in vals if abs(center(fitz.Rect(w[:4]))[0]-x)<step*.43]
    if len(found)!=1 or not USD.fullmatch(found[0][4]):gaps.append([job,p.number+1,name,f'{y0}-{m0:02d}','missing/ambiguous printed value']);continue
    w=found[0];add('wholesale','IEA_MED_FOB_SPOT' if isiea else 'OPEC_MED_REFINED_SPOT',prod,'Mediterranean','not_specified','not_specified',name,'FOB' if isiea else 'cargoes; delivery basis not specified' if 'Cargoes' in txt(rr[i][1]) else 'not specified',period(y0,m0),'USD/bbl',w[4],p.number+1,','.join(f'{v:.3f}' for v in w[:4]),name);count+=1;accepted+=1
  details.append(dict(job=job,page=p.number+1,issue=issue.group() if issue else job,printed_months=[w[4] for w in cols],accepted=accepted))
 if count==0:gaps.append([job,'no verified Mediterranean monthly refined price rows'])

def iea_summary(d,job,add,gaps,details):
 if job!='iea_2001':return
 for idx in (48,99,156,218):
  p=d[idx];t=lines(p);i=t.index('AVERAGE IEA CIF CRUDE COST AND SPOT CRUDE AND PRODUCT PRICES');assert t[i+1]=='($/bbl)'
  j=t.index('CRUDE OIL PRICES',i);head=t[i+2:j];headers=[]
  for raw in head:
   if re.fullmatch(r'19\d{2}|20\d{2}',raw):headers.append(period(int(raw)))
   elif re.fullmatch(r'[1-4]Q\d{2}',raw):
    q=int(raw[0]);y=1900+int(raw[-2:]) if int(raw[-2:])>50 else 2000+int(raw[-2:]);m=q*3;headers.append(('Q',f'{y:04d}-{m-2:02d}-01',f'{y:04d}-{m:02d}-{calendar.monthrange(y,m)[1]:02d}'))
   else:
    matches=list(re.finditer(r'([A-Z][a-z]{2})\s*(\d{2})',raw));assert ''.join(x.group().replace(' ','') for x in matches)==raw.replace(' ','')
    for a in matches:headers.append(period(2000+int(a[2]),EN.index(a[1])+1))
  assert len(headers)==14,(idx,headers)
  k=t.index('Mediterranean - Basis Italy, Cargoes FOB');end=next((j for j in range(k+1,len(t)) if t[j].startswith(('NY Harbour','NY Harbor','New York','US Gulf','Singapore'))),len(t))
  for label,product in [('Premium 0.15 g/l','petrol'),('Gasoil','gasoil')]:
   at=t.index(label,k+1,end);vals=t[at+1:at+15];assert len(vals)==14 and all(USD.fullmatch(x) for x in vals),(idx,label,vals)
   for col,(per,raw) in enumerate(zip(headers,vals)):
    add('wholesale','IEA_MED_FOB_SUMMARY',product,'Mediterranean','not_specified','not_specified',label,'FOB',per,'USD/bbl',raw,idx+1,f'T8:{label}:c{col+1}',label)
  details.append(dict(job=job,page=idx+1,table='Table 8',accepted=28))

def run(archive,out):
 assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()==ARCHIVE_SHA
 out.mkdir(parents=True,exist_ok=True);rows=[];gaps=[];details=[];errors=[];docs=[]
 with zipfile.ZipFile(archive) as z:
  m=json.loads(z.read('manifest.json'))
  for j in m['jobs']:
   job=j['id'];fn=mimit if job.startswith('mimit') else network if job.startswith('figisc_network') else international if job.startswith(('opec','iea')) else None
   if fn is None:continue
   fs=[f for f in j['files'] if f['kind']=='pdf']
   if not fs:docs.append(dict(job=job,status='not acquired'));continue
   assert len(fs)==1;f=fs[0];data=z.read(f['relative_path']);assert len(data)==f['size_bytes'] and SHA(data)==f['sha256']
   d=fitz.open(stream=data,filetype='pdf');before=len(rows);g0=len(gaps);de0=len(details);vintages={}
   def add(ds,series,product,market,service,network,basis,delivery,per,unit,raw,page,locator,label):
    frequency,start,end=per;v=Decimal(raw.replace(',','.'));assert v>=0 and (v>0 if ds=='wholesale' else True)
    if page not in vintages:
     found=re.search(r'\b\d{1,2}\s+(?:JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER)\s+20\d{2}\b',d[page-1].get_text(),re.I) if job.startswith('iea') else None
     vintages[page]=found.group().upper() if found else job
    key=[f['sha256'],page,locator,series,product,start,end,unit,service,network,basis,delivery]
    rows.append(dict(observation_id=SHA(json.dumps(key,ensure_ascii=False,separators=(',',':')).encode()),source_id='FUEL_MARKET__REFINED_WHOLESALE' if ds=='wholesale' else 'FUEL_MARKET__RETAIL_MARGINS',dataset=ds,series=series,product=product,market=market,service=service,network=network,measure_basis=basis,delivery_basis=delivery,frequency=frequency,period_start=start,period_end=end,unit=unit,value=format(v,'f'),original_unit=unit,original_text=raw,original_label=label,source_sha256=f['sha256'],source_path=f['relative_path'],source_url=f['final_url'],report_label=job,publication_vintage=vintages[page],pdf_page=page,locator=locator))
   try:
    fn(d,job,add,gaps,details)
    if job=='iea_2001':iea_summary(d,job,add,gaps,details)
   except (AssertionError,ValueError,IndexError,StopIteration) as e:
    del rows[before:];del gaps[g0:];del details[de0:];errors.append(dict(job=job,error=repr(e)))
   docs.append(dict(job=job,status='layout rejected' if errors and errors[-1]['job']==job else 'parsed' if len(rows)>before else 'no validated target rows',rows=len(rows)-before,pages=len(d)));d.close()
 assert len({r['observation_id'] for r in rows})==len(rows)
 assert len({(r['source_sha256'],r['pdf_page'],r['locator']) for r in rows})==len(rows)
 rows.sort(key=lambda r:r['observation_id']);groups=collections.defaultdict(set);cov=collections.defaultdict(set)
 for r in rows:
  key=tuple(r[k] for k in ('series','product','market','service','network','measure_basis','delivery_basis','frequency','unit'));cov[key].add((r['period_start'],r['period_end']));groups[key+(r['period_start'],r['period_end'])].add(r['value'])
 conflicts=[{'key':k,'values':sorted(v)} for k,v in sorted(groups.items()) if len({Decimal(x) for x in v})>1]
 file=out/'recovered_observations.csv'
 with file.open('w',encoding='utf8',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 compressed=out/'recovered_observations.csv.gz';compressed.write_bytes(gzip.compress(file.read_bytes(),mtime=0))
 exports={}
 for ds in ('wholesale','margin'):
  rr=[r for r in rows if r['dataset']==ds];p=out/f'recovered_{ds}.csv'
  with p.open('w',encoding='utf8',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(rr[0]),lineterminator='\n');w.writeheader();w.writerows(rr)
  gz=p.with_suffix('.csv.gz');gz.write_bytes(gzip.compress(p.read_bytes(),mtime=0));exports[ds]=dict(rows=len(rr),csv_sha256=SHA(p.read_bytes()),gzip_sha256=SHA(gz.read_bytes()))
 qa=dict(exports=exports,status='candidate printed observations; real SQL not yet verified',archive_sha256=ARCHIVE_SHA,pymupdf=fitz.__version__,total=len(rows),counts=dict(collections.Counter(r['dataset'] for r in rows)),series=dict(collections.Counter(r['series'] for r in rows)),documents=docs,layout_errors=errors,unverified_slots=gaps,details=details,conflicts=conflicts,coverage=[dict(key=k,periods=len(v),first=min(v),last=max(v)) for k,v in sorted(cov.items())],csv_sha256=SHA(file.read_bytes()),gzip_sha256=SHA(compressed.read_bytes()))
 (out/'recovered_qa.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2)+'\n',encoding='utf8'); print(json.dumps({k:qa[k] for k in ('total','counts','series','layout_errors')},ensure_ascii=False,indent=2));print('gaps',len(gaps),'conflicts',len(conflicts))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,default=Path.home()/'WDS_CIF_MED_GAP_RECOVERY.zip');p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.archive,a.out)
