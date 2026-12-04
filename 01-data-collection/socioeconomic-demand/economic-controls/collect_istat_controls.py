#!/usr/bin/env python3
"""ISTAT Economic Controls: bounded, resumable official SDMX and historical acquisition."""
import argparse,collections,datetime as dt,hashlib,json,os,re,sys,time,urllib.request,urllib.error,xml.etree.ElementTree as ET,zipfile,tempfile,io
from pathlib import Path
from urllib.parse import urlsplit
BASE='https://esploradati.istat.it/SDMXWS/rest/'
XML='application/vnd.sdmx.structure+xml;version=2.1'
DATA='application/vnd.sdmx.genericdata+xml;version=2.1'
# Candidate identifiers from the indexed dataflow inventory; exact identities resolved against official catalog.
FLOWS={
 '115_333_DF_DCSC_INDXPRODIND_1_6':'industrial_2021',
 '115_333_DF_DCSC_INDXPRODIND_1_1':'industrial_2015',
 '115_333_DF_DCSC_INDXPRODIND_1_4':'industrial_2010',
 '115_333_DF_DCSC_INDXPRODIND_1_5':'industrial_2005',
 '163_184_DF_DCCN_PILQ_1':'gdp_quarterly',
 '163_156_DF_DCCN_SQCQ_1':'resources_uses_quarterly',
 '92_1225_DF_DCCN_ANA1_1':'production_value_added_annual',
 '93_498_DF_DCCN_PILT_1':'gdp_territorial',
 '93_1227_DF_DCCN_TNA1_1':'value_added_territorial',
 '150_875_DF_DCCV_OCCUPATIMENS1_2':'employed_monthly',
 '151_877_DF_DCCV_DISOCCUPTMENS1_1':'unemployed_monthly',
 '150_872_DF_DCCV_TAXOCCUMENS1_1':'employment_rate_monthly',
 '151_874_DF_DCCV_TAXDISOCCUMENS1_1':'unemployment_rate_monthly',
 '150_876_DF_DCCV_TAXATVTMENS1_1':'activity_rate_monthly',
 '150_915_DF_DCCV_TAXOCCU1_4':'employment_rate_regional',
 '150_1190_DF_DCCV_FORZLV1_UNT2020_7':'labour_force_historical',
 '151_1193_DF_DCCV_TAXDISOCCU1_UNT2020_8':'unemployment_rate_historical',
 '163_88_DF_DCCN_OCCQSEC2010_1':'national_accounts_employment_quarterly'}
HISTORY={
 'https://www.istat.it/wp-content/uploads/2011/04/tavole6.zip':('accounts_1970_2010','zip'),
 'https://www.istat.it/wp-content/uploads/2011/04/indice2.pdf':('accounts_index','pdf'),
 'https://www.istat.it/wp-content/uploads/2011/04/nota_informativa3.pdf':('accounts_method','pdf'),
 'https://www.istat.it/wp-content/uploads/2011/04/glossario1.pdf':('accounts_glossary','pdf'),
 'https://www.istat.it/wp-content/uploads/2011/06/Tavole.zip':('labour_input_1970_2010','zip'),
 'https://www.istat.it/wp-content/uploads/2011/06/indice2.pdf':('labour_index','pdf'),
 'https://www.istat.it/wp-content/uploads/2011/06/nota_metodologica4.pdf':('labour_method','pdf'),
 'https://www.istat.it/wp-content/uploads/2011/06/glossario3.pdf':('labour_glossary','pdf'),
 'https://www.istat.it/wp-content/uploads/2011/06/approfondimenti.pdf':('labour_details','pdf')}
LIMIT=200*1024**2
TOTAL=1024**3
def tag(e):return e.tag.rsplit('}',1)[-1]
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,v):
    t=p.with_suffix('.tmp');t.write_bytes((json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode());t.replace(p)
def allowed(u):
    p=urlsplit(u);return p.scheme=='https' and p.hostname in ('www.istat.it','esploradati.istat.it') and not p.username and not p.password and p.port in (None,443)
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl):raise ValueError('redirect outside official host')
        if urlsplit(req.full_url).hostname!=urlsplit(newurl).hostname:raise ValueError('cross-host redirect requires review')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def catalog(p):
    with p.open('rb') as stream:root=ET.parse(stream).getroot()
    if tag(root)!='Structure':raise ValueError('not SDMX structure')
    out={}
    for e in root.iter():
        if tag(e)!='Dataflow':continue
        agency=e.get('agencyID');fid=e.get('id');ver=e.get('version')
        if agency!='IT1' or fid not in FLOWS:continue
        refs=[x for x in e.iter() if tag(x)=='Ref' and x.get('class')=='DataStructure']
        names={x.get('{http://www.w3.org/XML/1998/namespace}lang',''):x.text for x in e if tag(x)=='Name'}
        if len(refs)!=1 or not ver or not names:raise ValueError('invalid dataflow metadata '+str(fid))
        a,i,v=(refs[0].get(k) for k in ('agencyID','id','version'))
        if not all(re.fullmatch(r'[A-Za-z0-9_.-]+',str(x)) for x in (a,i,v,ver)):raise ValueError('invalid DSD reference')
        if fid in out:raise ValueError('ambiguous dataflow version '+fid)
        out[fid]={'agency':agency,'version':ver,'names':names,'dsd':[a,i,v],'family':FLOWS[fid]}
    return out
def profile(p,kind):
    if kind=='zip':
        with zipfile.ZipFile(p) as z:
            infos=z.infolist()
            if len({x.filename for x in infos})!=len(infos) or sum(x.file_size for x in infos)>TOTAL or z.testzip() is not None:raise ValueError('ZIP integrity or size')
            return {'members':[{'name':x.filename,'size':x.file_size,'crc32':f'{x.CRC:08x}'} for x in infos]}
    if kind=='pdf':
        with p.open('rb') as f:
            if not f.read(5)==b'%PDF-':raise ValueError('not PDF')
            f.seek(max(0,p.stat().st_size-8192))
            if b'%%EOF' not in f.read():raise ValueError('PDF EOF absent')
        return {}
    if kind in ('catalog','structure'):
        with p.open('rb') as stream:root=ET.parse(stream).getroot()
        if tag(root)!='Structure':raise ValueError('not SDMX structure')
        if kind=='catalog':return {'selected_flows':len(catalog(p))}
        ds=[{'agency':x.get('agencyID'),'id':x.get('id'),'version':x.get('version')} for x in root.iter() if tag(x)=='DataStructure' and x.get('id')]
        if not ds:raise ValueError('no DSD in metadata')
        return {'structures':ds,'codelists':sum(tag(x)=='Codelist' for x in root.iter())}
    stack=[];n=0;series=0;periods=set();attrs=collections.Counter();dimensions=set();missing=0
    # Explicit ownership closes the source even on early rejection (Python 3.11/Windows).
    with p.open('rb') as stream:
        for event,e in ET.iterparse(stream,events=('start','end')):
            t=tag(e)
            if event=='start':
                if not stack and t!='GenericData':raise ValueError('expected SDMX GenericData, got '+t)
                stack.append(e);continue
            if t=='SeriesKey':
                dimensions.update(x.get('id') for x in e if tag(x)=='Value' and x.get('id'))
            if t=='Obs':
                dims=[x.get('value') for x in e if tag(x)=='ObsDimension']
                vals=[x.get('value') for x in e if tag(x)=='ObsValue']
                if len(dims)!=1 or not re.fullmatch(r'\d{4}(?:-[MQSW]?\d{1,2})?',dims[0] or ''):raise ValueError('unexpected observation period')
                if len(vals)>1:raise ValueError('multiple observation values')
                periods.add(dims[0]);n+=1;missing+=not vals or vals[0] is None or vals[0]==''
                for x in e.iter():
                    if tag(x)=='Value' and x.get('id'):attrs[x.get('id')]+=1
            if t=='Series':series+=1
            if t in ('Obs','Series'):
                if len(stack)>1:stack[-2].remove(e)
                e.clear()
            stack.pop()
    if n==0:raise ValueError('no observations')
    return {'observations':n,'series':series,'periods':sorted(periods),'series_dimensions':sorted(dimensions),'observation_attributes':dict(attrs),'missing_value_positions':missing}
class StopAPI(Exception):pass
class Collector:
    def __init__(self,root):
        self.root=root;root.mkdir(parents=True,exist_ok=True);(root/'raw').mkdir(exist_ok=True)
        self.state=root/'receipts.json';self.receipts=json.loads(self.state.read_text(encoding='utf8')) if self.state.exists() else {}
        self.last=time.monotonic();self.blocked=False;self.opener=urllib.request.build_opener(Redirect())
    def get(self,url,kind,accept,family):
        key=sha((url+'\n'+accept).encode());old=self.receipts.get(key)
        if old and old['status']=='OK':
            p=self.root/old['path']
            if not p.is_file() or p.stat().st_size!=old['size_bytes'] or digest(p)!=old['sha256']:raise ValueError('cache integrity mismatch '+key)
            print('REUSE',family,kind,flush=True);return p
        if not allowed(url):raise ValueError('unapproved URL')
        api=url.startswith(BASE)
        if api and self.blocked:raise StopAPI('API stopped after rate-limit/access response')
        if api:
            time.sleep(max(0,16-(time.monotonic()-self.last)))
        temp=self.root/'download.partial'
        try:
            request=urllib.request.Request(url,headers={'Accept':accept,'Accept-Encoding':'identity','User-Agent':'WDS academic statistical acquisition'})
            with self.opener.open(request,timeout=90) as res, temp.open('wb') as f:
                if not allowed(res.geturl()) or res.status!=200:raise ValueError('response status/host')
                length=res.headers.get('Content-Length');size=0
                remaining=TOTAL-sum(x.stat().st_size for x in (self.root/'raw').iterdir() if x.is_file())
                while True:
                    b=res.read(1024**2)
                    if not b:break
                    size+=len(b)
                    if size>min(LIMIT,remaining):raise ValueError('acquisition size cap reached')
                    f.write(b)
                if length is not None and size!=int(length):raise ValueError('response length mismatch')
                headers=dict(final_url=res.geturl(),content_type=res.headers.get('Content-Type'),last_modified=res.headers.get('Last-Modified'),etag=res.headers.get('ETag'))
            info=profile(temp,kind);h=digest(temp);ext='xml' if kind in ('catalog','structure','data') else kind
            p=self.root/'raw'/f'{h}.{ext}'
            if p.exists():
                if digest(p)!=h:raise ValueError('raw object mismatch')
                temp.unlink()
            else:temp.replace(p)
            self.receipts[key]=dict(status='OK',url=url,accept=accept,kind=kind,family=family,sha256=h,size_bytes=size,path=p.relative_to(self.root).as_posix(),retrieved_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),profile=info,**headers)
            print('OK',family,kind,size,info.get('observations',''),flush=True);return p
        except Exception as e:
            if isinstance(e,urllib.error.HTTPError) and e.code in (403,429) and api:self.blocked=True
            self.receipts[key]=dict(status='FAILED',url=url,accept=accept,kind=kind,family=family,error=str(e)[:500])
            print('FAILED',family,kind,str(e)[:200],flush=True);return None
        finally:
            if api:self.last=time.monotonic()
            temp.unlink(missing_ok=True);save(self.state,self.receipts)
def selftest():
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'fixture'
        fid=next(iter(FLOWS))
        p.write_text(f'<Structure><Dataflow agencyID="IT1" id="{fid}" version="1.0"><Name>test</Name><Structure><Ref agencyID="IT1" id="TEST" version="1.0" class="DataStructure"/></Structure></Dataflow></Structure>',encoding='utf8')
        assert catalog(p)[fid]['dsd']==['IT1','TEST','1.0']
        p.write_text('<GenericData><DataSet><Series><SeriesKey><Value id="FREQ" value="M"/></SeriesKey><Obs><ObsDimension value="2026-01"/><ObsValue value="0"/></Obs><Obs><ObsDimension value="2026-02"/><Attributes><Value id="OBS_STATUS" value="M"/></Attributes></Obs></Series></DataSet></GenericData>',encoding='utf8')
        q=profile(p,'data');assert q['observations']==2 and q['missing_value_positions']==1 and q['series_dimensions']==['FREQ']
        # Retain tracebacks: open file handles must not survive parser errors.
        rejected=[]
        for invalid,kind in [
            ('<html>error</html>','data'),
            ('<GenericData><DataSet><Obs><ObsDimension value="bad"/></Obs></DataSet></GenericData>','data'),
            ('<GenericData><DataSet>','data'),
            ('<Structure><broken>','catalog'),
            ('<Structure><broken>','structure')]:
            p.write_text(invalid,encoding='utf8')
            try:profile(p,kind)
            except (ValueError,ET.ParseError) as e:rejected.append(e)
            else:raise AssertionError('Invalid response accepted')
            moved=p.with_name('fixture_closed')
            p.rename(moved);moved.unlink()
        assert len(rejected)==5
        with zipfile.ZipFile(p,'w') as z:z.writestr('table.xls',b'fixture')
        assert profile(p,'zip')['members'][0]['name']=='table.xls'
        assert not allowed('https://www.istat.it.evil.example/a') and not allowed('http://www.istat.it/a')
    print('SELF_TEST_PASS',flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:selftest();return 0
    if not a.out:p.error('--out required')
    c=Collector(a.out);issues=[];selected={};done={}
    for u,(f,k) in HISTORY.items():
        c.get(u,k,'*/*',f)
    try:
        cat=c.get(BASE+'dataflow/IT1/all/latest','catalog',XML,'catalog')
        if cat:
            selected=catalog(cat)
            for fid in FLOWS:
                if fid not in selected:issues.append({'flow':fid,'reason':'not_in_official_catalog'})
            for fid in FLOWS:
                if fid not in selected:continue
                m=selected[fid];aa,i,v=m['dsd'];f=m['family']
                structure=c.get(BASE+f'datastructure/{aa}/{i}/{v}?references=all','structure',XML,'DSD:'+i)
                if not structure or {'agency':aa,'id':i,'version':v} not in profile(structure,'structure')['structures']:
                    issues.append({'flow':fid,'reason':'DSD_missing_or_wrong'});continue
                data=c.get(BASE+f'data/IT1,{fid},{m["version"]}/all?startPeriod=1970&dimensionAtObservation=TIME_PERIOD','data',DATA,f)
                if data:
                    done[fid]={'data_sha256':digest(data),'structure_sha256':digest(structure),'profile':profile(data,'data')}
                else:issues.append({'flow':fid,'reason':'data_failed'})
        else:issues.append({'reason':'catalog_failed'})
    except Exception as e:issues.append({'reason':type(e).__name__,'error':str(e)[:500]})
    summary={'target_flows':len(FLOWS),'official_flows':len(selected),'completed_flows':len(done),'history_targets':len(HISTORY),'history_ok':sum(x['status']=='OK' and x['url'] in HISTORY for x in c.receipts.values()),'unique_objects':len(list((a.out/'raw').iterdir())),'failed_receipts':sum(x['status']=='FAILED' for x in c.receipts.values())}
    save(a.out/'manifest.json',dict(scope='selected acquisition, not normalization or certification',target_flows=FLOWS,official_flows=selected,completed=done,receipts=c.receipts,issues=issues,summary=summary))
    stamp=dt.datetime.now().strftime('%Y%m%d-%H%M%S');archive=a.out.parent/(a.out.name+'_'+stamp+'_EVIDENCE.zip')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(a.out.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(a.out).as_posix())
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:raise ValueError('evidence CRC')
    ok=not issues and summary['completed_flows']==len(FLOWS) and summary['history_ok']==len(HISTORY)
    print(json.dumps(summary,sort_keys=True),flush=True);print('ACQUISITION_COMPLETE_REVIEW_PENDING' if ok else 'ACQUISITION_PARTIAL', 'EVIDENCE:',archive,'SHA256:',digest(archive),flush=True)
    return 0 if ok else 2
if __name__=='__main__':raise SystemExit(main())
