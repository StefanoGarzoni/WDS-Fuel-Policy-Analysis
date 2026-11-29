"""Recover five indexed MIMIT PDFs; preserve archive evidence, not inferred originals."""
import argparse, datetime as dt, hashlib, json, pathlib, re, urllib.request, urllib.error, urllib.parse, zipfile, time
BASE='https://osservaprezzi.mise.gov.it'
INDEX=BASE+'/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-ricarica-elettrica-per-autovetture'
MONTHS=[f'2025{i:02}' for i in range(8,13)]
INPUT_HASH='b5bb98d073236f738c098f8e527aae6a146f5f6df7f6a67e1866f7f2792e2004'
DEFAULT='WDS_MIMIT_CHARGING_20261129_193707_038402.zip'
HEAD={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36','Accept':'application/pdf,application/json,text/html;q=0.9,*/*;q=0.8','Referer':INDEX,'Cache-Control':'no-cache','Accept-Language':'it-IT,it;q=0.9,en;q=0.8'}
def sha(b): return hashlib.sha256(b).hexdigest()
def utc(): return dt.datetime.now(dt.timezone.utc).isoformat()
def is_pdf(b): return b.startswith(b'%PDF-') and b'%%EOF' in b[-4096:]
def variants(url):
    other=url.replace('/documenti/','/images/documenti/',1) if '/images/documenti/' not in url else url.replace('/images/documenti/','/documenti/',1)
    return list(dict.fromkeys([url,other,url+'?download=1',other+'?download=1']))
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers=HEAD),timeout=20) as r:
        b=r.read(25*1024*1024+1)
        if len(b)>25*1024*1024: raise ValueError('response exceeds size limit')
        return b,{'http_status':r.status,'final_url':r.geturl(),'content_type':r.headers.get('Content-Type'),'last_modified':r.headers.get('Last-Modified'),'etag':r.headers.get('ETag')}
def attempt(url,kind,files,records,month,original):
    a={'month':month,'url':url,'kind':kind,'indexed_url':original,'retrieved_utc':utc()}
    try:
        b,meta=get(url); a.update(meta); a.update(bytes=len(b),sha256=sha(b))
        if kind=='wayback_availability':
            path=f'metadata/{month}_{sha(url.encode())[:12]}.json';files[path]=b;a['path']=path
            obj=json.loads(b);a['status']='OK';return a,obj
        if not is_pdf(b):
            a['status']='NOT_PDF';return a,None
        path=f'raw/{month}/{sha(b)[:16]}_Analisi_Colonnine_{month}.pdf';files[path]=b;a.update(path=path,status='OK');return a,b
    except Exception as e:
        a.update(status='FAILED',error=str(e),http_status=getattr(e,'code',a.get('http_status')));return a,None
    finally:
        records.append(a);print(month,kind,a['status'],a.get('http_status',''),url,flush=True)
def run(inp,outdir):
    if sha(inp.read_bytes())!=INPUT_HASH: raise SystemExit('Unexpected original acquisition ZIP SHA256')
    with zipfile.ZipFile(inp) as z:
        if z.testzip() is not None: raise SystemExit('Invalid original ZIP')
        m=json.loads(z.read('manifest.json'))
    links={x['month_hint']:x['url'] for x in m['discovered_report_links'] if x['month_hint'] in MONTHS}
    if sorted(links)!=MONTHS: raise SystemExit('Unexpected indexed month inventory')
    files={};records=[];results={}
    for month,original in sorted(links.items()):
        success=False
        for url in variants(original):
            a,b=attempt(url,'official_retry',files,records,month,original)
            if b is not None: results[month]={'status':'OFFICIAL_PDF','path':a['path'],'sha256':a['sha256']};success=True;break
        if success: continue
        # Public Internet Archive API, not a guess that a snapshot exists.
        for target in variants(original)[:2]:
            query='https://archive.org/wayback/available?'+urllib.parse.urlencode({'url':target,'timestamp':'20260501'})
            a,obj=attempt(query,'wayback_availability',files,records,month,original)
            snap=(obj or {}).get('archived_snapshots',{}).get('closest',{})
            if not snap.get('available') or str(snap.get('status'))!='200':continue
            capture=snap.get('url','');stamp=snap.get('timestamp','')
            u=urllib.parse.urlparse(capture)
            if u.hostname!='web.archive.org' or not re.fullmatch(r'\d{14}',stamp):continue
            # id_ asks for unmodified payload. Archive capture time is not publication time.
            replay='https://web.archive.org/web/'+stamp+'id_/'+target
            a,b=attempt(replay,'wayback_archived_pdf',files,records,month,original)
            if b is not None:
                results[month]={'status':'ARCHIVED_PDF_UNVERIFIED_IDENTITY','path':a['path'],'sha256':a['sha256'],'capture_timestamp':stamp,'captured_url':target};success=True;break
        if not success: results[month]={'status':'NOT_RECOVERED'}
    manifest={'source_id':m['source_id'],'input_zip_sha256':INPUT_HASH,'created_utc':utc(),'results':results,'requests':records,'limitations':['PDF signature and EOF checked; month/content must be independently validated.','Archived copies are distinct provenance, not proven identical to original published bytes.','Failed retrieval does not establish that the source was never published.']}
    files['manifest.json']=(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n').encode()
    outdir.mkdir(parents=True,exist_ok=True); path=outdir/('WDS_MIMIT_CHARGING_RECOVERY_'+dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.zip')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(files.items()): z.writestr(name,b)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        for name,b in files.items():assert z.read(name)==b
    print('ARCHIVE='+str(path));print('SHA256='+sha(path.read_bytes()));print('RESULTS='+json.dumps(results));print('RETURN_ARCHIVE')
    return path
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=pathlib.Path,default=pathlib.Path.home()/'Downloads'/DEFAULT);p.add_argument('--outdir',type=pathlib.Path,default=pathlib.Path.home()/'Downloads');a=p.parse_args();run(a.input,a.outdir)
