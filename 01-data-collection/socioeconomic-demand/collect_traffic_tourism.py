#!/usr/bin/env python3
"""Selected official traffic/tourism acquisition; immutable originals and resumable receipts."""
import argparse, collections, datetime as dt, gzip, hashlib, json, os, re, subprocess, tempfile, time, urllib.error, urllib.request, zipfile
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urldefrag, unquote
import xml.etree.ElementTree as ET

IST='https://esploradati.istat.it/SDMXWS/rest/'
EST='https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/'
STRUCT='application/vnd.sdmx.structure+xml;version=2.1'
GENERIC='application/vnd.sdmx.genericdata+xml;version=2.1'
BASE_PIN='66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47'
CAT_PIN='34e1e566d296dbb806592e9c70d910440d4dce023ed1ab2cfebf93da878d065e'
EU_PIN='55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1'
FLOWS={f'122_54_DF_DCSC_TUR_{i}':s for i,s in [(11,'region_residence'),(12,'annual_type_residence'),(13,'monthly_arrivals_nights_stay'),(3,'monthly_accommodation_type'),(7,'annual_accommodation_type')]}
EU={'tour_occ_arm':'M','tour_occ_nim':'M','tour_occ_nin2m':'M','road_go_tq_tott':'Q','road_go_ta_tott':'A'}
MIT='https://www.mit.gov.it'; ANAS='https://www.stradeanas.it'; HIST='https://seriestoriche.istat.it'
INDEX={
 MIT+'/node/19507':'mit_observatory',MIT+'/comunicazione/news/rapporti-mit':'mit_reports',
 MIT+'/node/21408':'cnit_2023_24',MIT+'/node/20030':'cnit_2022_23',MIT+'/node/8679':'cnit_2005',
 ANAS+'/it/le-strade/osservatorio-del-traffico/archivio-osservatorio-del-traffico':'anas_archive',ANAS+'/it/le-strade/osservatorio-del-traffico':'anas_index',
 HIST+'/index.php?cHash=5d697b239e6cb277322ecee780310ee7&id=1&no_cache=1&tx_usercento_centofe%5Baction%5D=show&tx_usercento_centofe%5Bcategoria%5D=18&tx_usercento_centofe%5Bcontroller%5D=Categoria':'istat_history',
 'https://www.istat.it/tavole-di-dati/movimento-degli-esercizi-ricettivi/':'istat_2009',
 'https://www.istat.it/tavole-di-dati/movimento-dei-clienti-negli-esercizi-ricettivi-dati-definitivi-anno-2010/':'istat_2010',
 'https://www.istat.it/informazioni-sulla-rilevazione/movimento-dei-clienti-negli-esercizi-ricettivi/':'istat_method',
 'https://www.istat.it/produzione-editoriale/turismo/':'istat_history_2026'}
CKAN='https://dati.mit.gov.it/catalog/dataset/a9b851f0-cb05-4e7e-ae43-040926a368db/resource/'
DIRECT={
 MIT+'/nfsmitgov/files/media/notizia/2026-11/REPORT_II%20trimestre%202026_nov26.pdf':('mit_2026q2','pdf'),
 MIT+'/nfsmitgov/files/media/notizia/2026-07/REPORT_I%20trimestre%202026_0.pdf':('mit_2026q1','pdf'),
 MIT+'/nfsmitgov/files/REPORT_IV%20trimestre%202025.pdf':('mit_2025q4','pdf'),
 MIT+'/nfsmitgov/files/media/pubblicazioni/2026-02/REPORT_III%20trimestre%202025.pdf':('mit_2025q3','pdf'),
 MIT+'/nfsmitgov/files/media/pubblicazioni/2018-08/conto_nazionale_dei_trasporti_2008___20_conto_mnazionale.pdf':('cnit_2008','pdf'),
 ANAS+'/sites/default/files/OsservatorioTraffico/SMI4-Osservatorio-del-Traffico-Settembre-2024.pdf':('anas_2024_09','pdf'),
 ANAS+'/sites/default/files/OsservatorioTraffico/SMI4-Osservatorio-del-Traffico-Novembre-2024.pdf':('anas_2024_11','pdf'),
 CKAN+'09935ff0-da89-4b11-afe9-9902fad9ea57/download/tgm_nov2015.zip':('anas_tgm_2015_11','zip'),
 CKAN+'be437e01-6e6a-40f0-bbad-669881b2a726/download/metadata.json':('anas_tgm_metadata','json'),
 HIST+'/fileadmin/documenti/18_Storia%20delle%20fonti_Turismo.pdf':('istat_history_method','pdf')}
HOSTS={'ec.europa.eu','esploradati.istat.it','www.istat.it','istat.it','seriestoriche.istat.it','www.mit.gov.it','mit.gov.it','dati.mit.gov.it','www.stradeanas.it','stradeanas.it','www.anas.it','anas.it'}
MAX_OBJECT=250*1024**2; MAX_RAW=1800*1024**2; PART=420*1024**2
EXT={'.pdf':'pdf','.zip':'zip','.xls':'xls','.xlsx':'zip','.xlsb':'zip','.csv':'csv','.json':'json','.ods':'zip'}
TOKEN=re.compile(r'(?P<v>[:]|[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)(?:\s+(?P<f>[^\s]+(?:\s+[^\s]+)*))?\Z')
def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,o):
    t=p.with_suffix('.tmp');t.write_bytes((json.dumps(o,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode());t.replace(p)
def tag(x):return x.tag.rsplit('}',1)[-1]
def allowed(u):
    p=urlsplit(u);return p.scheme=='https' and p.hostname in HOSTS and not p.username and not p.password and p.port in (None,443)
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        require(allowed(newurl),'redirect outside official hosts');return super().redirect_request(req,fp,code,msg,headers,newurl)
class Links(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.items=[];self.href=None;self.text=[]
    def handle_starttag(self,t,a):
        if t=='a':self.href=dict(a).get('href');self.text=[]
    def handle_data(self,d):
        if self.href:self.text.append(d)
    def handle_endtag(self,t):
        if t=='a' and self.href:self.items.append((self.href,' '.join(' '.join(self.text).split())));self.href=None

def links(p,url):
    a=Links();a.feed(p.read_text(encoding='utf-8',errors='replace'));out=[]
    for h,label in a.items:
        u=urldefrag(urljoin(url,h))[0]
        if u.startswith('http://'):u='https://'+u[7:]
        if allowed(u) and u!=url:out.append((u,label))
    return out

def profile(p,kind,identity=None):
    if kind=='html':
        b=p.read_bytes();require(re.search(br'<(?:!doctype\s+html|html|head|body)\b',b[:65536],re.I),'not HTML');a=Links();a.feed(b.decode('utf-8',errors='replace'));return {'links':len(a.items)}
    if kind=='pdf':
        with p.open('rb') as f:
            require(f.read(5)==b'%PDF-','not PDF');f.seek(max(0,p.stat().st_size-8192));require(b'%%EOF' in f.read(),'PDF EOF')
        return {}
    if kind=='zip':
        with zipfile.ZipFile(p) as z:
            a=z.infolist();require(len({v.filename for v in a})==len(a) and sum(v.file_size for v in a)<=3*1024**3 and z.testzip() is None,'nested ZIP integrity');return {'members':[{'name':v.filename,'bytes':v.file_size,'crc32':f'{v.CRC:08x}'} for v in a]}
    if kind=='xls':
        with p.open('rb') as f:require(f.read(8)==bytes.fromhex('d0cf11e0a1b11ae1'),'not legacy Excel');return {}
    if kind=='json':json.loads(p.read_bytes());return {}
    if kind=='csv':
        with p.open('rb') as f:require(b'<' not in f.read(128) and p.stat().st_size>0,'not CSV');return {}
    if kind=='structure':
        with p.open('rb') as f:root=ET.parse(f).getroot()
        require(tag(root)=='Structure','SDMX structure root');agency,identifier=identity;items=[x for x in root.iter() if tag(x) in ('Dataflow','DataStructure') and x.get('agencyID')==agency and x.get('id')==identifier];require(items,'wrong structure identity');ds=[x for x in root.iter() if tag(x)=='DataStructure' and x.get('id')];cl=[x for x in root.iter() if tag(x)=='Codelist' and x.get('id')];require(ds and cl,'DSD/codelist missing');
        if agency=='ESTAT':
            flows=[v for v in items if tag(v)=='Dataflow'];require(len(flows)==1,'ESTAT flow count');refs=[v for v in flows[0].iter() if tag(v)=='Ref' and v.get('class')=='DataStructure'];require(len(refs)==1 and sum(all(x.get(k)==refs[0].get(k) for k in ('agencyID','id','version')) for x in ds)==1,'ESTAT DSD reference')
        return {'structures':len(ds),'codelists':len(cl),'identity':list(identity)}
    if kind=='sdmx':
        n=series=missing=0;periods=set();dims=set();stack=[];header=False
        with p.open('rb') as f:
            for ev,x in ET.iterparse(f,events=('start','end')):
                t=tag(x)
                if ev=='start':
                    if not stack:require(t=='GenericData','not SDMX GenericData')
                    stack.append(x);continue
                if t=='Header':header=any(tag(v)=='Ref' and v.get('id')==identity and v.get('agencyID')=='IT1' for v in x.iter())
                if t=='SeriesKey':dims.update(v.get('id') for v in x if tag(v)=='Value' and v.get('id'))
                if t=='Obs':
                    pp=[v.get('value') for v in x if tag(v)=='ObsDimension'];vv=[v.get('value') for v in x if tag(v)=='ObsValue'];require(len(pp)==1 and re.fullmatch(r'\d{4}(?:-[MQSW]?\d{1,2})?',pp[0] or '') and len(vv)<=1,'invalid SDMX observation');periods.add(pp[0]);n+=1;missing+=not vv or vv[0] in ('',None)
                if t=='Series':series+=1
                if t in ('Series','Obs'):
                    if len(stack)>1:stack[-2].remove(x)
                    x.clear()
                stack.pop()
        require(header and n,'wrong flow or no observations');return {'positions':n,'series':series,'missing_value_positions':missing,'periods':sorted(periods),'dimensions':sorted(dims)}
    if kind=='tsv':
        freq=EU[identity];seen=set();obs=set();flags=collections.Counter();counts=collections.Counter();codes=collections.defaultdict(set);cache={}
        with gzip.open(p,'rt',encoding='utf-8-sig',newline='') as f:
            h=f.readline().rstrip('\r\n').split('\t');head,sep,axis=h[0].partition('\\');ds=head.split(',');ts=[t.strip() for t in h[1:]];pat={'A':r'\d{4}','M':r'\d{4}-(0[1-9]|1[0-2])','Q':r'\d{4}-Q[1-4]'}[freq];require(sep and axis.upper()=='TIME_PERIOD' and {'freq','geo','unit'}<=set(ds) and len(ds)==len(set(ds)) and ts and len(ts)==len(set(ts)) and all(re.fullmatch(pat,t) and int(t[:4])>=1970 for t in ts),'TSV header')
            for line in f:
                row=line.rstrip('\r\n').split('\t');k=tuple(row[0].split(','));require(len(row)==len(h) and len(k)==len(ds) and all(k) and k not in seen and k[ds.index('freq')]==freq,'TSV native series');seen.add(k)
                for name,val in zip(ds,k):codes[name].add(val)
                for t,v in zip(ts,row[1:]):
                    if v not in cache:
                        q=TOKEN.fullmatch(v.strip());require(q is not None,'unknown TSV token '+repr(v));cache[v]=(q['v']!=':',q['f'] or '')
                    ok,flag=cache[v];state='numeric' if ok else 'missing';counts[state]+=1;flags[state+'|'+flag]+=1
                    if ok:obs.add(t)
                require(sum(counts.values())<=100_000_000,'TSV position cap')
        require(seen and obs,'empty TSV');return {'series':len(seen),'counts':dict(counts),'flags':dict(flags),'periods':sorted(obs),'dimensions':ds,'dimension_codes':{k:sorted(v) for k,v in codes.items()}}
    raise ValueError('unknown kind '+kind)

class Collector:
    def __init__(self,out):
        self.out=out;out.mkdir(parents=True,exist_ok=True);self.raw=out/'raw';self.raw.mkdir(exist_ok=True);self.state=out/'receipts.json';self.rs=json.loads(self.state.read_bytes()) if self.state.exists() else {};self.opener=urllib.request.build_opener(Redirect());self.last=time.monotonic();self.blocked=set()
    def get(self,url,family,kind,identity=None,accept='*/*'):
        require(allowed(url),'unapproved URL');k=sha((url+'\n'+accept).encode());old=self.rs.get(k);host=urlsplit(url).hostname
        if old and old['status']=='OK':
            p=self.out/old['path'];require(p.parent.resolve()==self.raw.resolve() and old['url']==url and old['kind']==kind and old.get('identity')==(list(identity) if isinstance(identity,tuple) else identity) and p.stat().st_size==old['size_bytes'] and digest(p)==old['sha256'],'cache mismatch');print('REUSE',family,kind,flush=True);return p
        if host in self.blocked:return None
        if url.startswith(IST):time.sleep(max(0,16-(time.monotonic()-self.last)))
        else:time.sleep(2)
        tmp=self.out/'download.partial'
        try:
            with self.opener.open(urllib.request.Request(url,headers={'Accept':accept,'Accept-Encoding':'identity','User-Agent':'WDS academic statistical acquisition'}),timeout=180) as res,tmp.open('wb') as f:
                require(res.status==200 and allowed(res.geturl()),'HTTP status/host');n=0;remaining=MAX_RAW-sum(p.stat().st_size for p in self.raw.iterdir())
                while True:
                    b=res.read(1024**2)
                    if not b:break
                    n+=len(b);require(n<=min(MAX_OBJECT,remaining),'object/total raw cap');f.write(b)
                length=res.headers.get('Content-Length');require(length is None or n==int(length),'response length');meta={'final_url':res.geturl(),'content_type':res.headers.get('Content-Type'),'etag':res.headers.get('ETag'),'last_modified':res.headers.get('Last-Modified')}
            q=profile(tmp,kind,identity);h=digest(tmp);suffix={'sdmx':'xml','structure':'xml','tsv':'tsv.gz'}.get(kind,kind);p=self.raw/(h+'.'+suffix)
            if p.exists():require(digest(p)==h,'raw collision');tmp.unlink()
            else:tmp.replace(p)
            self.rs[k]=dict(status='OK',url=url,family=family,kind=kind,accept=accept,identity=identity,path=p.relative_to(self.out).as_posix(),sha256=h,size_bytes=n,retrieved_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),profile=q,**meta);print('OK',family,kind,n,flush=True);return p
        except Exception as e:
            self.rs[k]=dict(status='FAILED',url=url,family=family,kind=kind,accept=accept,identity=identity,error=str(e)[:500]);print('FAILED',family,kind,str(e)[:250],flush=True)
            if isinstance(e,urllib.error.HTTPError) and e.code in (403,429):self.blocked.add(host)
            return None
        finally:
            if url.startswith(IST):self.last=time.monotonic()
            tmp.unlink(missing_ok=True);save(self.state,self.rs)

def catalogue(base):
    require(digest(base)==BASE_PIN,'ISTAT baseline archive pin')
    with zipfile.ZipFile(base) as z:b=z.read('raw/'+CAT_PIN+'.xml')
    require(sha(b)==CAT_PIN,'catalogue pin');root=ET.fromstring(b);out={}
    for e in root.iter():
        if tag(e)=='Dataflow' and e.get('agencyID')=='IT1' and e.get('id') in FLOWS:
            refs=[x for x in e.iter() if tag(x)=='Ref' and x.get('class')=='DataStructure'];require(len(refs)==1 and e.get('version')=='1.0','flow reference');r=refs[0];require(r.get('agencyID')=='IT1' and r.get('id')=='DCSC_TUR' and r.get('version')=='1.0','DSD reference');require(e.get('id') not in out,'duplicate catalogue flow');out[e.get('id')]={'version':e.get('version'),'names':[v.text for v in e if tag(v)=='Name']}
    require(set(out)==set(FLOWS),'catalogue scope');return out

def acquire(c,base):
    cat=catalogue(base);selected={};issues=[];discovery=[]
    d=c.get(IST+'datastructure/IT1/DCSC_TUR/1.0?references=all','istat_tourism_dsd','structure',('IT1','DCSC_TUR'),STRUCT)
    if d:
        for fid,name in FLOWS.items():
            prefix=IST+f'data/IT1,{fid},1.0/all?';u=prefix+'startPeriod=1970&dimensionAtObservation=TIME_PERIOD';p=c.get(u,'istat_'+name,'sdmx',fid,GENERIC)
            if p:selected[fid]={'mode':'full','objects':[digest(p)]};continue
            # Bound expensive retries; actual returned periods will be reconciled offline.
            if 'esploradati.istat.it' in c.blocked:issues.append({'flow':fid,'reason':'API blocked'});break
            pieces=[]
            for start,end in [('1970','1999'),('2000','2009'),('2010','2014'),('2015','2019'),('2020','2023'),('2024',None)]:
                u=prefix+'startPeriod='+start+('&endPeriod='+end if end else '')+'&dimensionAtObservation=TIME_PERIOD';q=c.get(u,'istat_'+name+'_'+start,'sdmx',fid,GENERIC);pieces.append({'start':start,'end':end,'sha256':digest(q) if q else None})
                if 'esploradati.istat.it' in c.blocked:break
            selected[fid]={'mode':'partitions_review_required','windows':pieces};issues.append({'flow':fid,'reason':'unpartitioned request failed; inspect actual partition coverage'})
    else:issues.append({'reason':'ISTAT DSD missing'})
    for code in EU:
        for kind,u,ident,accept in [('structure',EST+f'dataflow/ESTAT/{code.upper()}?references=descendants',('ESTAT',code.upper()),STRUCT),('tsv',EST+f'data/{code.upper()}?format=TSV&compressed=true',code,'*/*')]:
            p=c.get(u,'eurostat_'+code,kind,ident,accept)
            if not p:issues.append({'flow':code,'kind':kind,'reason':'missing'})
    for u,(family,kind) in DIRECT.items():
        if not c.get(u,family,kind):issues.append({'url':u,'reason':'direct original missing'})
    queue=[(u,f,0) for u,f in INDEX.items()];seen=set();docs=set(DIRECT)
    while queue and len(seen)<90:
        u,family,depth=queue.pop(0)
        if u in seen:continue
        seen.add(u);p=c.get(u,family,'html')
        if not p:issues.append({'url':u,'reason':'index unavailable'});continue
        found=0
        for link,label in links(p,u):
            ext=Path(unquote(urlsplit(link).path)).suffix.lower();kind=EXT.get(ext);scope=(label+' '+unquote(link)).lower()
            if family.startswith('mit_') and not re.search(r'osservatorio|trimestre|report[_ -].*202[0-9]|mobilit.*merci',scope):continue
            if family.startswith('anas_') and not re.search(r'osservatorio|traffico|bollettino|\b20[12]\d\b',scope):continue
            if family.startswith('istat_history') and not re.search(r'movimento|ricettiv|turismo|presenz|arriv|tavol|storia.*fonti',scope):continue
            if family=='istat_method':continue
            if kind and family.startswith('cnit_') and not re.search(r'conto|cnit|appendic|statistic',scope):continue
            if kind:
                found+=1;discovery.append({'index':u,'url':link,'label':label,'family':family,'kind':kind})
                if link not in docs:
                    docs.add(link)
                    if len(docs)>220:issues.append({'reason':'document cap','url':link});continue
                    if not c.get(link,family,kind):issues.append({'url':link,'reason':'linked original missing'})
            elif depth<1 and (family.startswith('mit_') or family.startswith('anas_')) and re.search(r'osservatorio|trimestre|bollettino|archivio.*traffico',label.lower()):queue.append((link,family,depth+1))
        if found==0 and family!='istat_method':issues.append({'url':u,'reason':'no selected file links at index; review dynamically rendered content'})
    if queue:issues.append({'reason':'index crawl cap','remaining':len(queue)})
    return {'catalogue_archive_sha256':BASE_PIN,'catalogue_sha256':CAT_PIN,'official_istat_flows':cat,'istat_data':selected,'eurostat_flows':EU,'index_links':discovery,'issues':issues}

def publish(repo,archive,out):
    remote='StefanoGarzoni/WDS-Fuel-Policy-Analysis';target='cf9f8ae874a8ab9d157c97522e12505062f9d3cc';tagname='cat4-eurostat-macro-s03-20261205';report={'status':'PENDING','tag':tagname,'target':target}
    def gh(*a):return subprocess.check_output(['gh',*map(str,a)]).decode('utf-8').strip()
    def git_tag():
        lines=subprocess.check_output(['git','-C',str(repo),'ls-remote','--tags','origin','refs/tags/'+tagname,'refs/tags/'+tagname+'^{}']).decode().splitlines();return next((l.split()[0] for l in lines if l.endswith('^{}')),lines[0].split()[0] if lines else None)
    try:
        require(digest(archive)==EU_PIN,'Eurostat archive pin');require(gh('repo','view',remote,'--json','isPrivate','--jq','.isPrivate')=='true','private repository');require(git_tag() in (None,target),'wrong existing tag');tags=gh('api',f'repos/{remote}/releases?per_page=100','--paginate','--jq','.[].tag_name').splitlines()
        if tagname not in tags:subprocess.run(['gh','release','create',tagname,'--repo',remote,'--target',target,'--title','Category 4 Eurostat macro originals','--notes','Selected S03 and structural S04 audit. SQL pending.'],check=True)
        require(git_tag()==target,'remote tag target');meta=lambda:json.loads(gh('api',f'repos/{remote}/releases/tags/{tagname}'));m=meta();assets=[x for x in m['assets'] if x['name']==archive.name]
        if not assets:subprocess.run(['gh','release','upload',tagname,str(archive),'--repo',remote],check=True)
        m=meta();assets=[x for x in m['assets'] if x['name']==archive.name];require(len(assets)==1,'asset identity');a=assets[0];require(a['digest']=='sha256:'+EU_PIN and a['size']==archive.stat().st_size and a['state']=='uploaded','remote metadata')
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(['gh','release','download',tagname,'--repo',remote,'--pattern',archive.name,'--dir',t],check=True);require(digest(Path(t)/archive.name)==EU_PIN,'fresh download SHA')
        report.update(status='EUROSTAT_PUBLICATION_PASS',release_id=m['id'],asset_id=a['id'],name=archive.name,sha256=EU_PIN,size_bytes=a['size'])
    except Exception as e:report.update(status='EUROSTAT_PUBLICATION_PENDING',error=str(e)[:500])
    save(out/'publication_eurostat.json',report);print(report['status'],report.get('asset_id',''),report.get('error',''),flush=True)

def package(c,result):
    ok=[v for v in c.rs.values() if v['status']=='OK'];raw={v['path'] for v in ok};require(raw=={p.relative_to(c.out).as_posix() for p in c.raw.iterdir()},'raw inventory')
    for v in ok:
        p=c.out/v['path'];require(p.stat().st_size==v['size_bytes'] and digest(p)==v['sha256'],'raw integrity')
    result.update(receipts=c.rs,unique_objects=len(raw),raw_bytes=sum((c.out/p).stat().st_size for p in raw),status='SELECTED_ACQUISITION_REVIEW_PENDING' if not result['issues'] else 'ACQUISITION_PARTIAL_REVIEW_PENDING');save(c.out/'manifest.json',result)
    groups=[[]];size=0
    for n in sorted(raw):
        p=c.out/n
        if groups[-1] and size+p.stat().st_size>PART:groups.append([]);size=0
        groups[-1].append(n);size+=p.stat().st_size
    stamp=dt.datetime.now().strftime('%Y%m%d-%H%M%S');archives=[]
    # Prefer one ZIP; split only if the actual compressed archive exceeds the upload cap.
    single=c.out.parent/(c.out.name+'_'+stamp+'_EVIDENCE.zip')
    def write(a,group):
        with zipfile.ZipFile(a,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for n in group:z.write(c.out/n,n)
            for p in sorted(c.out.glob('*.json')):z.write(p,p.name)
        with zipfile.ZipFile(a) as z:require(z.testzip() is None,'archive CRC')
    write(single,sorted(raw))
    if single.stat().st_size<=PART:
        groups=[sorted(raw)]
    else:single.unlink()
    for i,group in enumerate(groups,1):
        name=c.out.name+'_'+stamp+(f'_PART{i:02d}of{len(groups):02d}' if len(groups)>1 else '')+'_EVIDENCE.zip';a=c.out.parent/name
        if a!=single or not single.is_file():write(a,group)
        archives.append({'name':name,'sha256':digest(a),'size_bytes':a.stat().st_size});print('EVIDENCE:',a,'SHA256:',archives[-1]['sha256'],flush=True)
    print(result['status'],'objects',len(raw),'issues',len(result['issues']),'archives',len(archives),flush=True);return 0 if not result['issues'] else 2

def selftest():
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'fixture';p.write_bytes(gzip.compress(b'freq,unit,geo\\TIME_PERIOD\t2024-Q1\t2024-Q2\nQ,T,IT\t0 p\t: @C\n'));q=profile(p,'tsv','road_go_tq_tott');require(q['counts']=={'numeric':1,'missing':1},'quarter TSV')
        p.write_bytes(gzip.compress(b'freq,unit,geo\\TIME_PERIOD\t2024-Q1\nQ,T,IT\t1\nQ,T,IT\t2\n'))
        try:profile(p,'tsv','road_go_tq_tott')
        except ValueError:pass
        else:raise AssertionError('duplicate accepted')
        fid=next(iter(FLOWS));xml=f'<GenericData><Header><Ref agencyID="IT1" id="{fid}"/></Header><DataSet><Series><SeriesKey><Value id="FREQ" value="M"/></SeriesKey><Obs><ObsDimension value="2024-01"/><ObsValue value="0"/></Obs></Series></DataSet></GenericData>';p.write_bytes(xml.encode());require(profile(p,'sdmx',fid)['positions']==1,'SDMX')
        p.write_bytes(xml.replace(fid,'WRONG').encode())
        try:profile(p,'sdmx',fid)
        except ValueError:pass
        else:raise AssertionError('wrong flow accepted')
        p.unlink();p.write_text('<html><a href="/x.pdf">Report</a><a href="https://evil.example/x.pdf">bad</a></html>',encoding='utf-8');require(links(p,MIT)==[(MIT+'/x.pdf','Report')],'link guard');require(profile(p,'html')['links']==2,'HTML');require(not allowed('https://www.mit.gov.it.evil.example/a'),'host guard')
        with zipfile.ZipFile(p,'w') as z:z.writestr('x.csv','a,b\n1,2\n')
        require(profile(p,'zip')['members'][0]['name']=='x.csv','ZIP')
    print('SELF_TEST_PASS',flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--base',type=Path);p.add_argument('--out',type=Path);p.add_argument('--repo',type=Path);p.add_argument('--eurostat-archive',type=Path);a=p.parse_args()
    if a.self_test:selftest();return 0
    if not a.base or not a.out:p.error('--base and --out required')
    c=Collector(a.out);catalogue(a.base)
    if a.repo and a.eurostat_archive:publish(a.repo,a.eurostat_archive,a.out)
    try:result=acquire(c,a.base)
    except Exception as e:result={'issues':[{'reason':'acquisition exception','error':str(e)[:500]}]}
    return package(c,result)
if __name__=='__main__':raise SystemExit(main())
