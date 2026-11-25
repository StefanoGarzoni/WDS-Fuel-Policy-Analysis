"""Extract literal FIGISC national historical tables from the frozen gap archive.
The network-specific, MIMIT, IEA and OPEC documents are not parsed by this module.
Preserve the original numerical token/unit and normalize only exact EUR/klt -> EUR/L.
"""
import argparse,calendar,collections,csv,datetime as dt,hashlib,io,json,pathlib,re,zipfile
from decimal import Decimal
import fitz
ARCHIVE_SHA='2013a6f03188f42d2a62b604a70cf8e4695ac36c90823f8656c90d7dd72c3375'
MONTHS='gen feb mar apr mag giu lug ago set ott nov dic'.split()
MONTH_RE=re.compile(r'(?:'+'|'.join(MONTHS)+r')-\d{2}')
YEAR_RE=re.compile(r'(?:199[6-9]|20[012]\d)')
NUMBER=re.compile(r'-?(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2,4}')
SHA=lambda b:hashlib.sha256(b).hexdigest()
def parse_period(s):
    if MONTH_RE.fullmatch(s):
        m=MONTHS.index(s[:3])+1;y=2000+int(s[-2:]);return 'M',dt.date(y,m,1),dt.date(y,m,calendar.monthrange(y,m)[1])
    if YEAR_RE.fullmatch(s):
        y=int(s);return 'Y',dt.date(y,1,1),dt.date(y,12,31)
    raise ValueError(s)
def numeric(s):
    if not NUMBER.fullmatch(s):raise ValueError('Nondecimal '+repr(s))
    return Decimal(s.replace('.','').replace(',','.'))
def extract_rows(d,pages,pattern,n,expected):
    output=[]
    for page in pages:
        tokens=[t.strip() for t in d[page-1].get_text().splitlines() if t.strip()]
        # First consecutive row of exact width; stop when table ends. Fail if expected periods not recovered.
        start=next(i for i,t in enumerate(tokens) if pattern.fullmatch(t) and all(NUMBER.fullmatch(v) for v in tokens[i+1:i+1+n]) and len(tokens[i+1:i+1+n])==n)
        i=start
        while i<len(tokens) and pattern.fullmatch(tokens[i]):
            raw=tokens[i+1:i+1+n]
            if len(raw)!=n or not all(NUMBER.fullmatch(t) for t in raw):raise ValueError(('bad row',page,tokens[i],raw))
            output.append((page,tokens[i],raw));i+=n+1
    if [x[1] for x in output]!=expected:raise ValueError(('period inventory mismatch',pages,len(output),len(expected),[x[1] for x in output][:3],[x[1] for x in output][-3:]))
    return output

def run(archive,out):
    if hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()!=ARCHIVE_SHA:raise ValueError('Archive SHA mismatch')
    out.mkdir(parents=True,exist_ok=True);rows=[]; checks=[]; arithmetic=[]
    with zipfile.ZipFile(archive) as z:
        manifest=json.loads(z.read('manifest.json'));jobmap={x['id']:x for x in manifest['jobs']}
        def open_doc(job):
            f,= [f for f in jobmap[job]['files'] if f['kind']=='pdf'];raw=z.read(f['relative_path']);assert SHA(raw)==f['sha256'] and len(raw)==f['size_bytes'];return fitz.open(stream=raw,filetype='pdf'),f
        def add(f,job,page,period,table,column,product,dataset,series,label,unit,text):
            frequency,start,end=parse_period(period);val=numeric(text);normalized=val/1000 if unit=='EUR/klt' else val; norm_unit='EUR/L' if unit=='EUR/klt' else unit
            if dataset=='wholesale' and val<=0:raise ValueError('nonpositive quote')
            locator=f'{table}:{period}:c{column}'
            key=[f['sha256'],page,locator,series,product,period,unit]
            rows.append(dict(observation_id=SHA(json.dumps(key,separators=(',',':')).encode()),source_id='FUEL_MARKET__REFINED_WHOLESALE' if dataset=='wholesale' else 'FUEL_MARKET__RETAIL_MARGINS',dataset=dataset,series=series,product=product,market='Mediterranean' if dataset=='wholesale' else 'IT',service='not_specified',frequency=frequency,period_start=str(start),period_end=str(end),unit=norm_unit,value=format(normalized,'f'),original_unit=unit,original_text=text,original_label=label,source_sha256=f['sha256'],source_path=f['relative_path'],source_url=f['final_url'],report_label=job,pdf_page=page,locator=locator))
        job='figisc_monthly_2000_2024'; d,f=open_doc(job)
        expected=[f'{MONTHS[m-1]}-{str(y)[-2:]}' for y in range(2000,2025) for m in range(1,13) if (y,m)<=(2024,5)]
        r=extract_rows(d,range(2,12),MONTH_RE,7,expected)
        benchmark={}
        for page,period,v in r:
            for product,k in [('petrol',3),('diesel',5)]:
                add(f,job,page,period,'T1',k+1,product,'wholesale','FIGISC_MONTHLY_CIF_MED','PLATT’S CIF MED $/tonn','USD/t',v[k]);add(f,job,page,period,'T1',k+2,product,'wholesale','FIGISC_MONTHLY_CIF_MED','PLATT’S CIF MED €/klt','EUR/klt',v[k+1]);benchmark[(period,product)]=numeric(v[k+1])
        for product,pages,table in [('petrol',range(16,26),'T2'),('diesel',range(27,37),'T3')]:
            for page,period,v in extract_rows(d,pages,MONTH_RE,7,expected):
                add(f,job,page,period,table,5,product,'wholesale','FIGISC_MONTHLY_CIF_MED_COMPONENT','Platt’s CIF Med','EUR/klt',v[4]);add(f,job,page,period,table,6,product,'margin','FIGISC_MONTHLY_GROSS_MARGIN','Margine lordo','EUR/klt',v[5]);delta=numeric(v[4])-benchmark[(period,product)]
                if delta:checks.append({'job':job,'product':product,'period':period,'table':table,'quote_difference_eur_klt':str(delta)})
                residual=numeric(v[6])-numeric(v[4])-numeric(v[5]);
                if abs(residual)>Decimal('0.01'):arithmetic.append({'job':job,'product':product,'period':period,'page':page,'industrial_minus_quote_margin_eur_klt':str(residual)})
        d.close()
        for job,first,last,pricepages,compages,pricewidth,compwidth in [('figisc_annual_1996_2022',1996,2022,[7],[6],4,6),('figisc_annual_1997_2024',1997,2024,[10],[8],6,9),('figisc_annual_1997_2025',1997,2025,[11,12],[9,10],6,9)]:
            d,f=open_doc(job);expected=[str(y) for y in range(first,last+1)];bench={}
            for page,period,v in extract_rows(d,pricepages,YEAR_RE,pricewidth,expected):
                for product,k in [('petrol',0),('diesel',2)]:
                    add(f,job,page,period,'quotes',k+1,product,'wholesale','FIGISC_ANNUAL_CIF_MED_DETAILED','CIF MED $/TONN','USD/t',v[k]);add(f,job,page,period,'quotes',k+2,product,'wholesale','FIGISC_ANNUAL_CIF_MED_DETAILED','CIF MED €/KLT','EUR/klt',v[k+1]);bench[(period,product)]=numeric(v[k+1])/1000
            for page,period,v in extract_rows(d,compages,YEAR_RE,compwidth,expected):
                for product,k in [('petrol',0),('diesel',3)]:
                    add(f,job,page,period,'components',k+2,product,'wholesale','FIGISC_ANNUAL_CIF_MED_COMPONENT','QUOTAZIONI CIF MED / PLATT’S MED','EUR/L',v[k+1]);add(f,job,page,period,'components',k+3,product,'margin','FIGISC_ANNUAL_INDUSTRIAL_MARGIN','RICAVO IND.LE' if first==1996 else 'MARGINE','EUR/L',v[k+2]);delta=numeric(v[k+1])-bench[(period,product)]
                    if abs(delta)>Decimal('0.0005'):checks.append({'job':job,'product':product,'period':period,'table':'components','quote_difference_eur_l':str(delta)})
                    residual=numeric(v[k])-numeric(v[k+1])-numeric(v[k+2]);
                    if abs(residual)>Decimal('0.001'):arithmetic.append({'job':job,'product':product,'period':period,'page':page,'industrial_minus_quote_margin_eur_l':str(residual)})
            d.close()
    assert len(rows)==3016,(len(rows)) # 293 * 8 + 84 * 8
    assert len({r['observation_id'] for r in rows})==len(rows)
    coverage=collections.defaultdict(set); groups=collections.defaultdict(set)
    for r in rows:
        key=(r['series'],r['product'],r['unit']);coverage[key].add(r['period_start']);groups[key+(r['period_start'],)].add(r['value'])
    conflicts=[{'key':k,'values':sorted(v)} for k,v in sorted(groups.items()) if len({Decimal(x) for x in v})>1]
    rows.sort(key=lambda r:(r['dataset'],r['series'],r['product'],r['period_start'],r['source_sha256'],r['pdf_page'],r['locator']))
    csvpath=out/'figisc_historical_observations.csv'
    with csvpath.open('w',encoding='utf-8',newline='') as f:writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    import gzip
    (out/'figisc_historical_observations.csv.gz').write_bytes(gzip.compress(csvpath.read_bytes(),mtime=0))
    qa={'status':'candidate extraction; SQL not certified','archive_sha256':ARCHIVE_SHA,'rows':len(rows),'counts':dict(collections.Counter(r['dataset'] for r in rows)),'by_series':dict(collections.Counter(r['series'] for r in rows)),'coverage':[{'series':k[0],'product':k[1],'unit':k[2],'periods':len(v),'first':min(v),'last':max(v)} for k,v in sorted(coverage.items())],'same_series_conflicts':conflicts,'table_quote_discrepancies':checks,'arithmetic_discrepancies':arithmetic,'csv_sha256':SHA(csvpath.read_bytes()),'gzip_sha256':SHA((out/'figisc_historical_observations.csv.gz').read_bytes())}
    (out/'figisc_historical_qa.json').write_text(json.dumps(qa,indent=2,ensure_ascii=False)+'\n',encoding='utf-8');print(json.dumps(qa,ensure_ascii=False,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--archive',type=pathlib.Path,default=pathlib.Path.home()/'WDS_CIF_MED_GAP_RECOVERY.zip');p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();run(a.archive,a.out)
