#!/usr/bin/env python3
"""Extract printed source values only from frozen CIF MED handoff. No OCR or value digitization."""
import argparse,calendar,collections,csv,gzip,hashlib,json,re,statistics,zipfile
from pathlib import Path
from datetime import date
from decimal import Decimal
import fitz

EXPECTED_ARCHIVE_SHA256="ce236d714fa0d67cfba20f9ceb2441bced85a74dade049cc093a8ec0056fbc9d"
MONTHS='gen feb mar apr mag giu lug ago set ott nov dic'.split()
IT='gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split()
SHA=lambda b:hashlib.sha256(b).hexdigest()
def period(y,m):return f'{y:04d}-{m:02d}-01',f'{y:04d}-{m:02d}-{calendar.monthrange(y,m)[1]:02d}'
def months(y,m,n):return [period((y*12+m-1+i)//12,(y*12+m-1+i)%12+1) for i in range(n)]
def num(s):return Decimal(s.replace('.','').replace(',','.'))
def center(r):return (r.x0+r.x1)/2,(r.y0+r.y1)/2
def labels(page):
    for block in page.get_text('rawdict')['blocks']:
        for line in block.get('lines',[]):
            for sp in line['spans']:
                chars=sp['chars']; s=''.join(c['c'] for c in chars)
                for m in re.finditer(r'\d,\d{2}',s):
                    bb=fitz.Rect(chars[m.start()]['bbox'])
                    for c in chars[m.start()+1:m.end()]:bb|=fitz.Rect(c['bbox'])
                    yield m.group(),bb

def rectangles(page,col):
    out=[]
    for d in page.get_drawings():
        if not d['fill'] or tuple(round(x,2) for x in d['fill'])!=col:continue
        items=d['items'];i=0
        while i<len(items):
            a=items[i]
            if a[0]=='re':out.append(a[1]);i+=1
            elif a[0]=='l' and i+4<=len(items) and all(x[0]=='l' for x in items[i:i+4]):
                pts=[p for x in items[i:i+4] for p in x[1:]]
                r=fitz.Rect(min(p.x for p in pts),min(p.y for p in pts),max(p.x for p in pts),max(p.y for p in pts))
                if all(abs(p.x-r.x0)<.2 or abs(p.x-r.x1)<.2 for p in pts) and all(abs(p.y-r.y0)<.2 or abs(p.y-r.y1)<.2 for p in pts):out.append(r)
                i+=4
            else:i+=1
    return [r for r in out if r.width>2 and r.height>3]
def chart_scale(page, quote):
    baseline=statistics.median(b.y1 for b in quote); left=quote[0].x0
    words=page.get_text('words'); ticks=[]
    for w in words:
        if w[2]<left and w[2]>left-70 and re.fullmatch(r'[0-2],[05]0',w[4]):
            ticks.append((float(num(w[4])),(w[1]+w[3])/2))
    zeros=[y for v,y in ticks if v==0 and abs(y-baseline)<8];assert len(zeros)==1,(baseline,zeros,ticks)
    zero=zeros[0]; one=[y for v,y in ticks if v==1 and 10<zero-y<page.rect.height*.30];assert one,(baseline,ticks)
    scale=zero-max(one);assert scale>20
    return scale

def choose(rect,ls,step,scale):
    x,y=center(rect)
    # Only associate a literal printed number. Use no geometric price conversion.
    cand=[]
    for raw,b in ls:
        bx,by=center(b)
        if abs(x-bx)<=step*.49 and rect.y0-10<=by<=rect.y1+10 and abs(float(num(raw))-rect.height/scale)<=.012:
            cand.append((abs(y-by),abs(x-bx),raw,b))
    cand.sort(key=lambda k:(k[0],k[1]));
    if not cand:return None
    if len(cand)>1 and cand[1][0]-cand[0][0]<1:return None
    return cand[0][2],cand[0][3]
def run(src,out):
    assert SHA(src.read_bytes())==EXPECTED_ARCHIVE_SHA256, "Source archive SHA-256 mismatch"
    out.mkdir(parents=True,exist_ok=True); rows=[]; gaps=[]; inventory=[]
    with zipfile.ZipFile(src) as z:
        assert z.testzip() is None
        checks={p:h for h,p in (l.split('  ',1) for l in z.read('SHA256SUMS.txt').decode().splitlines())}; assert set(checks)==set(z.namelist())-{'SHA256SUMS.txt'}
        assert all(SHA(z.read(p))==h for p,h in checks.items())
        manifest=json.loads(z.read('manifest.json'))
        for r in manifest['files']:
            data=z.read(r['relative_path']);assert SHA(data)==r['sha256'] and len(data)==r['size_bytes']
            if r['kind']!='pdf':continue
            d=fitz.open(stream=data,filetype='pdf');family=r['family']; inventory.append(dict(path=r['relative_path'],pages=len(d),label=r['link_label'],sha256=r['sha256'],url=r['requested_url']))
            def add(series,kind,product,market,service,grain,start,end,unit,raw,page,locator,source_label):
                rows.append(dict(dataset=kind,series=series,product=product,market=market,service=service,frequency=grain,period_start=start,period_end=end,unit=unit,value=str(num(raw)),original_text=raw,original_label=source_label,source_sha256=r['sha256'],source_path=r['relative_path'],source_url=r['requested_url'],report_label=r['link_label'],pdf_page=page,locator=locator))
            if family=='mimit_monthly':
                for idx,fuel in [(1,'petrol'),(2,'diesel')]:
                    p=d[idx]; dates=[w for w in p.get_text('words') if re.fullmatch(r'[a-z]{3}-\d{2}',w[4])]; dates.sort(key=lambda x:x[0]);
                    dates=[period(2000+int(w[4][-2:]),MONTHS.index(w[4][:3])+1) for w in dates]
                    assert dates==months(int(dates[0][0][:4]),int(dates[0][0][5:7]),len(dates))
                    qcol,mcol=((.71,.78,.91),(.05,.42,.75)) if fuel=='petrol' else ((.97,.8,.68),(.77,.35,.07))
                    for kind,col in [('wholesale',qcol),('margin',mcol)]:
                        # Each color is also used once in the legend; keep actual stacked chart segments.
                        rects=sorted([b for b in rectangles(p,col) if 150<b.x0<735 and 180<b.y0<390 and b.y1<390],key=lambda b:b.x0)
                        quote=sorted([b for b in rectangles(p,qcol) if 150<b.x0<735 and 180<b.y0<390 and b.y1<390],key=lambda b:b.x0)
                        assert len(quote)==len(dates),(r['link_label'],fuel,len(quote),len(dates))
                        step=statistics.median(b.x0-a.x0 for a,b in zip(quote,quote[1:]))
                        ls=list(labels(p));scale=chart_scale(p,quote)
                        for q,(start,end) in zip(quote,dates):
                            rs=[b for b in rects if abs(center(b)[0]-center(q)[0])<step*.2]
                            a=choose(rs[0],ls,step,scale) if len(rs)==1 else None
                            if a:
                                raw,bb=a;add('MIMIT_MONTHLY_CIF_MED' if kind=='wholesale' else 'MIMIT_MONTHLY_THEORETICAL_MARGIN',kind,fuel,'Mediterranean' if kind=='wholesale' else 'IT','not_specified','M',start,end,'EUR/L',raw,idx+1,','.join(f'{v:.2f}' for v in bb),'Quotazione internazionale' if kind=='wholesale' else 'Distribuzione')
                            else:gaps.append([r['relative_path'],idx+1,kind,fuel,start,'no uniquely aligned printed label'])
            elif family=='mimit_quarterly' and r['link_label'].startswith('Tabelle'):
                p=d[2]; lab=r['link_label'].lower(); year=int(re.search(r'20\d\d',lab).group());endmonth=next(i+1 for i,x in enumerate(IT) if re.search(r'-\s*'+x,lab));n=(year-2022)*12+endmonth;dates=months(2022,1,n)
                for fuel,half in [('petrol',0),('diesel',1)]:
                    quote=sorted([b for b in rectangles(p,(.87,.92,.97)) if (center(b)[1]<p.rect.height*.48)==(half==0) and b.y1<p.rect.height*.85 and b.height>10],key=lambda b:b.x0)
                    assert len(quote)==n,(r['link_label'],fuel,len(quote),n)
                    step=statistics.median(b.x0-a.x0 for a,b in zip(quote,quote[1:]));ls=list(labels(p));scale=chart_scale(p,quote)
                    for kind,col in [('wholesale',(.87,.92,.97)),('margin',(.77,.88,.71))]:
                        rects=[b for b in rectangles(p,col) if (center(b)[1]<p.rect.height*.48)==(half==0) and b.y1<p.rect.height*.85]
                        for q,(start,end) in zip(quote,dates):
                            rs=[b for b in rects if abs(center(b)[0]-center(q)[0])<step*.2]
                            a=choose(rs[0],ls,step,scale) if len(rs)==1 else None
                            if a:
                                raw,bb=a;add('MIMIT_QUARTERLY_CIF_MED' if kind=='wholesale' else 'MIMIT_QUARTERLY_THEORETICAL_MARGIN',kind,fuel,'Mediterranean' if kind=='wholesale' else 'IT','not_specified','M',start,end,'EUR/L',raw,3,','.join(f'{v:.2f}' for v in bb),'Quotazione Internazionale del prodotto raffinato' if kind=='wholesale' else 'Distribuzione')
                            else:gaps.append([r['relative_path'],3,kind,fuel,start,'no uniquely aligned printed label'])
            elif family=='figisc_monthly_2011_2026':
                seen=collections.Counter()
                for idx in range(8,15):
                    t=[s.strip() for s in d[idx].get_text().splitlines()];i=0
                    while i<len(t):
                        if re.fullmatch(r'[A-Z]{3}-\d{2}',t[i]) and t[i][:3].lower() in MONTHS:
                            s=t[i];start,end=period(2000+int(s[-2:]),MONTHS.index(s[:3].lower())+1);seen[s]+=1;assert seen[s]<=2;fuel=['petrol','diesel'][seen[s]-1];vals=t[i+1:i+5];assert len(vals)==4 and all(re.fullmatch(r'\d+,\d{2}',v) for v in vals),(idx,s,vals)
                            for j,(market,v) in enumerate(zip(['US Gulf','Rotterdam','Mediterranean','Singapore'],vals)):add('FIGISC_REGIONAL_REFINED_QUOTE','wholesale',fuel,market,'not_specified','M',start,end,'USD/bbl',v,idx+1,f'line {i+1+j+1}',market)
                            i+=5
                        else:i+=1
                assert len(seen)==190 and set(seen.values())=={2}
            elif family=='figisc_annual_daily_graphs_2000_2024':
                def table(idx,n):
                    t=[s.strip() for s in d[idx].get_text().splitlines()];out={}
                    for i,s in enumerate(t):
                        if re.fullmatch(r'20\d\d(?: \(GENNAIO-LUGLIO\))?',s):
                            vals=t[i+1:i+1+n];assert len(vals)==n and all(re.fullmatch(r'[\d.]+,\d+',v) for v in vals);out[int(s[:4])]=(vals,i+1)
                    assert set(out)==set(range(2000,2025));return out
                a,b=table(5,4),table(8,3)
                for y,(vals,i) in a.items():
                    assert vals[2:]==b[y][0][1:]; start=f'{y}-01-01';end=f'{y}-07-31' if y==2024 else f'{y}-12-31';grain='PARTIAL_Y' if y==2024 else 'Y'
                    for j,(fuel,unit,raw,orig) in enumerate(zip(['petrol','diesel','petrol','diesel'],['USD/t','USD/t','EUR/L','EUR/L'],vals,['BENZINA $/TON','GASOLIO $/TON','BENZINA €/LT','GASOLIO $/LT'])):add('FIGISC_ANNUAL_CIF_MED','wholesale',fuel,'Mediterranean','not_specified',grain,start,end,unit,raw,6,f'line {i+j+1}',orig)
                    for j,(fuel,raw) in enumerate(zip(['petrol','diesel'],b[y][0][1:])):add('FIGISC_ANNUAL_CIF_MED','wholesale',fuel,'Mediterranean','not_specified',grain,start,end,'EUR/L',raw,9,f'line {b[y][1]+2+j}','PLATT’S CIF MED '+('BENZINA' if fuel=='petrol' else 'GASOLIO')+' €/LT')
                for idx,fuel in [(20,'petrol'),(22,'diesel')]:
                    for y,(vals,i) in table(idx,2).items():
                        for j,(service,raw) in enumerate(zip(['served','self'],vals)):add('FIGISC_ANNUAL_GROSS_MARGIN','margin',fuel,'IT',service,'PARTIAL_Y' if y==2024 else 'Y',f'{y}-01-01',f'{y}-07-31' if y==2024 else f'{y}-12-31','EUR/L',raw,idx+1,f'line {i+j+1}',('SERVITO' if service=='served' else 'SELF')+' €/LITRO')
        # Every literal observation retained, including cross-publication differences.
        assert len({(r['source_sha256'],r['pdf_page'],r['locator']) for r in rows})==len(rows), "A printed cell has been reused"
        keys=[(r['source_sha256'],r['pdf_page'],r['locator'],r['series'],r['product'],r['market'],r['service'],r['period_start'],r['unit']) for r in rows];assert len(keys)==len(set(keys))
        for r,k in zip(rows,keys):r['observation_id']=SHA(json.dumps(k,ensure_ascii=False,separators=(',',':')).encode())
        rows.sort(key=lambda x:x['observation_id']);groups=collections.defaultdict(list)
        for r in rows:groups[tuple(r[k] for k in ['series','product','market','service','frequency','period_start','period_end','unit'])].append(r)
        conflicts=[dict(key=k,values=sorted(set(r['value'] for r in v)),observation_ids=[r['observation_id'] for r in v]) for k,v in groups.items() if len(set(Decimal(r['value']) for r in v))>1]
        for kind in ('wholesale','margin'):
            rr=[r for r in rows if r['dataset']==kind];assert rr
            with (out/(kind+'_observations.csv')).open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rr[0]),lineterminator="\n");w.writeheader();w.writerows(rr)
        exports={}
        for kind in ('wholesale','margin'):
            path=out/(kind+'_observations.csv'); compressed=path.with_suffix('.csv.gz')
            with compressed.open('wb') as f:
                with gzip.GzipFile(filename='', mode='wb', fileobj=f, mtime=0, compresslevel=9) as gz:gz.write(path.read_bytes())
            exports[kind]=dict(rows=sum(r['dataset']==kind for r in rows),csv_sha256=SHA(path.read_bytes()),gzip_sha256=SHA(compressed.read_bytes()))
        coverage=[]
        series_groups=collections.defaultdict(set)
        for r in rows:series_groups[tuple(r[k] for k in ['series','product','market','service','unit'])].add(r['period_start'])
        for k,periods in sorted(series_groups.items()):coverage.append(dict(series=k[0],product=k[1],market=k[2],service=k[3],unit=k[4],distinct_periods=len(periods),first=min(periods),last=max(periods)))
        cross=collections.defaultdict(lambda:collections.defaultdict(set))
        for r in rows:
            if r['series'].startswith('MIMIT'):
                cross[(r['dataset'],r['product'],r['period_start'])][r['series']].add(r['value'])
        missing=[(kind,fuel,start) for kind in ('wholesale','margin') for fuel in ('petrol','diesel') for start,end in months(2022,1,58) if (kind,fuel,start) not in cross]
        assert not missing, missing
        cross_conflicts=[dict(key=k,values={s:sorted(v) for s,v in vs.items()}) for k,vs in sorted(cross.items()) if len(vs)>1 and len(set.union(*vs.values()))>1]
        assert not conflicts, 'Unexpected conflicting values within a source series; review before promotion'
        assert all(max(Decimal(x) for v in c['values'].values() for x in v)-min(Decimal(x) for v in c['values'].values() for x in v)==Decimal('0.01') for c in cross_conflicts)
        assert len(inventory)==38 and sum(x['pages'] for x in inventory)==1266
        assert exports['wholesale']['rows']==2718 and exports['margin']['rows']==1157
        qa=dict(status='S06 printed-value extraction; SQL not executed',archive_sha256=SHA(src.read_bytes()),checksums=len(checks),pdfs=inventory,counts=dict(collections.Counter(r['series'] for r in rows)),gaps=gaps,gap_count=len(gaps),within_series_conflicts=conflicts,cross_publication_differences=cross_conflicts,acquisition_errors=manifest['errors'],distinct_series_periods=len(groups),total=len(rows),coverage=coverage,mimit_combined_month_product_measure_missing=missing,exports=exports,extractor_pymupdf_version=fitz.__version__)
        (out/'extraction_qa.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:qa[k] for k in ['counts','total','distinct_series_periods','exports']},indent=2));print('gaps',len(gaps),'cross-publication differences',len(cross_conflicts))
        (out/'source_manifest.json').write_bytes(z.read('manifest.json'))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.archive,a.out)
