#!/usr/bin/env python3
"""One frozen post-S09 Motus-E normalization, source preservation and cumulative SQL test."""
import argparse, collections, csv, datetime as dt, hashlib, json, os, re, subprocess, sys, zipfile
from decimal import Decimal as D
from pathlib import Path
import bs4, fitz

HERE=Path(__file__).resolve().parent
SID='ELECTRIC_MOBILITY__MOTUS_E_CHARGING'
PACKAGE_SHA='c29cdb1b94ed792feab3615f670b5e542c7d57ce2ca7a53bdbfcdbb457e6bcc3'
MANIFEST_SHA='f7f87da85326c24924360cefc81718754b03e7fe6e0a0516d9be8586139fe807'
NEW_NAME='WDS_MOTUS_POST_S09_NEW_ORIGINALS_20261201.zip'
TAG='electric-mobility-motus-e-post-s09-originals-20261201'
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
BASE_ARCHIVES={'WDS_MOTUS_20261129_151412.zip':'a047561053e94895a1ae8ac75fe2e363351103a03bfe46676c8befbf19229e76','WDS_MOTUS_RECOVERY_20261129_160229.zip':'f68b7a85943ee67a1dd23ba0ff035d1521b75323b3c909ded0d8fe486ea10bea'}
BASE_RUNNER_SHA='ce3a31697a343f8f6a9154b24074ed140e2b1b611528ba09c4cb216da5692d01'

def req(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x): return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
def member(h): return 'objects/'+h[:2]+'/'+h
def readcsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def writecsv(p,rows,fields):
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def cmd(*args):
    r=subprocess.run([str(x) for x in args],capture_output=True,text=True,encoding='utf8',errors='replace')
    req(r.returncode==0,' '.join(str(x) for x in args[:3])+': '+r.stderr);return r.stdout.strip()
def token_number(token,unit):
    if unit=='fraction':
        req(token.endswith('%'),'percent token');v=D(token[:-1].replace(',','.'))/100;req(0<=v<=1,'fraction range')
    elif unit in ('points','areas'):
        req(re.fullmatch(r'\d{1,3}(?:\.\d{3})+|\d+',token),'count token');v=D(token.replace('.',''))
    else:
        req(unit=='points_per_100km','unit');v=D(token.replace(',','.'))
    req(v>=0 and v==v.quantize(D('0.0001')),'decimal/sign');return format(v.quantize(D('0.0001')),'f')
def geo(x):
    if x=='IT':return 'italy'
    req(re.fullmatch(r'(?:p/)?[a-z-]+',x),'geography')
    return 'italy/province/'+x[2:] if x.startswith('p/') else 'italy/region/'+x

def selected(package,spec):
    req(fitz.VersionBind=='1.26.7' and bs4.__version__=='4.14.3','replay dependency pin')
    req(zipfile.is_zipfile(package),'review package signature')
    records={};objects={};texts={}
    with zipfile.ZipFile(package) as z:
        req(z.testzip() is None,'package CRC');mb=z.read('manifest.json');req(sha(mb)==MANIFEST_SHA,'review manifest hash');m=json.loads(mb)
        req(len(m['records'])==23 and m['unique_objects']==23,'source census')
        for r in m['records']:
            h=r['sha256'];b=z.read(member(h));req(h not in records and sha(b)==h and len(b)==r['bytes'],'object identity');records[h]=r;objects[h]=b
        req(len(z.namelist())==24 and set(z.namelist())=={'manifest.json',*(member(h) for h in records)},'package member census')
    req(collections.Counter(r['status'] for r in records.values())=={'archived_original':20,'retrieved':3},'source status')
    prefix={h[:8]:h for h in records};req(len(prefix)==23,'prefix collision');facts=[];qa=[];rowcounts=collections.Counter();keys=set()
    for line in spec.read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):continue
        pref,loc,period,metric,unit,series,pairs,flag=line.split('|');h=prefix[pref];r=records[h];key=(h,loc)
        req(re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])',period),'period')
        if key not in texts:
            if loc.startswith('h'):
                req(r['format']=='html','HTML locator');s=bs4.BeautifulSoup(objects[h],'html.parser');e=s.select_one('.elementor-widget-theme-post-content') or s.select_one('.entry-content') or s.select_one('article') or s
                texts[key]=[x.get_text(' ',strip=True) for x in e.find_all(['p','li'])][int(loc[1:])]
            else:
                req(loc.startswith('p') and r['format']=='pdf','PDF locator')
                with fitz.open(stream=objects[h],filetype='pdf') as d:texts[key]=d[int(loc[1:])-1].get_text(sort=True)
        text=texts[key];section='post_s09/'+('html/paragraph_' if loc[0]=='h' else 'pdf/page_')+loc[1:];did=sha((SID+'\n'+h+'\n'+section).encode());rowcounts[key]+=1;row=rowcounts[key]
        for col,pair in enumerate(pairs.split(';'),1):
            place,token=pair.split(':');req(re.search(r'(?<!\d)'+re.escape(token)+r'(?!\d|[.,]\d)',text),'source token '+pref+' '+loc+' '+token)
            v=token_number(token,unit);geography=geo(place);sem=(geography,period,metric,series,unit);req(sem not in keys,'candidate semantic repeat '+str(sem));keys.add(sem)
            flags='post_s09;normalized_geography_label;'+('native_html_claim' if loc[0]=='h' else 'native_pdf_label_visual_reviewed')+';'+flag
            facts.append(dict(source_id=SID,document_id=did,source_snapshot_sha256=h,row_no=row,column_no=col,geography=geography,original_row_label=place,period_label=period,frequency='reference_month',metric=metric,unit=unit,regime='Motus-E as reported',original_header=series,series_label=series,original_value=token,cell_state='numeric',value=v,quality_flag=flags))
            qa.append(dict(document_id=did,row_no=row,column_no=col,source_sha256=h,locator=loc,text_sha256=sha(text.encode()),original_token=token,geography=geography,period=period,metric=metric,series=series))
    req(len(facts)==192 and len({(x['document_id'],x['row_no'],x['column_no']) for x in facts})==192,'candidate census')
    req({r['sha256'] for r in records.values() if r['status']=='retrieved'}<={x['source_snapshot_sha256'] for x in facts},'new sources contribute')
    for period in ('2023-09','2024-03'):
        vals=[D(x['value']) for x in facts if x['period_label']==period and x['metric']=='installed_points_power_share'];req(abs(sum(vals)-1)<=D('0.0001'),'power share sum '+period)
    return records,objects,facts,qa

def new_archive(out,records,objects):
    new=[r for r in records.values() if r['status']=='retrieved'];p=out/NEW_NAME
    with zipfile.ZipFile(p,'x',compression=zipfile.ZIP_STORED) as z:
        def put(name,b):
            info=zipfile.ZipInfo(name,date_time=(2026,12,1,0,0,0));info.create_system=0;z.writestr(info,b)
        for r in sorted(new,key=lambda r:r['sha256']):put(member(r['sha256']),objects[r['sha256']])
        put('manifest.json',canon(dict(source_review_package_sha256=PACKAGE_SHA,records=new,scope='three newly retrieved originals only; public-source URLs, no blanket redistribution permission')))
    with zipfile.ZipFile(p) as z:req(z.testzip() is None,'new archive CRC')
    return p

def rebuild_review(archives,new_originals,manifest,out):
    """Recreate the same logical source package; do not require duplicate storage of old objects."""
    mb=manifest.read_bytes();req(sha(mb)==MANIFEST_SHA,'review manifest hash')
    contract=json.loads((HERE/'post_s09_contract.json').read_text(encoding='utf-8'));req(digest(new_originals)==contract['normalization']['originals_sha256'],'new archive pin')
    m=json.loads(mb);paths={p.name:p for p in archives};paths[NEW_NAME]=new_originals
    with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_STORED) as target:
        for r in m['records']:
            h=r['sha256'];name=NEW_NAME if r['status']=='retrieved' else r['original_archive'];key=member(h) if name==NEW_NAME else r['original_member']
            with zipfile.ZipFile(paths[name]) as z:b=z.read(key)
            req(sha(b)==h and len(b)==r['bytes'],'reconstructed object pin');target.writestr(member(h),b)
        target.writestr('manifest.json',mb)
    selected(out,HERE/'selection.txt');return out

def build(package,spec,out):
    out.mkdir(parents=True,exist_ok=False);records,objects,facts,qa=selected(package,spec);p=new_archive(out,records,objects)
    writecsv(out/'post_s09_observations.csv',facts,list(facts[0]));(out/'post_s09_locators.json').write_bytes(canon(qa))
    review=dict(positions=len(facts),sources=len({x['source_snapshot_sha256'] for x in facts}),sections=len({x['document_id'] for x in facts}),metrics=dict(collections.Counter(x['metric'] for x in facts)),geo_levels=dict(collections.Counter(x['geography'].split('/')[1] if '/' in x['geography'] else 'national' for x in facts)),new_snapshots=3,originals_sha256=digest(p),exports={n:digest(out/n) for n in ('post_s09_observations.csv','post_s09_locators.json')})
    (out/'normalization_review.json').write_bytes(canon(review));return records,facts,review

def extend(a,snaps,docs,facts,raw,exact):
    # The canonical baseline runner has already verified the full original archive census and five pinned exports.
    out=a.post_output;records,new,review=build(a.post_package,HERE/'selection.txt',out)
    contract=json.loads((HERE/'post_s09_contract.json').read_text(encoding='utf-8'));req(review==contract['normalization'] and digest(HERE/'selection.txt')==contract['selection_sha256'] and digest(Path(__file__))==contract['normalizer_sha256'],'independent candidate replay or code mismatch')
    old_snap={x['snapshot_sha256']:x for x in snaps};baseline_snapshots=set(old_snap);old_doc={x['document_id'] for x in docs};oldkey={(x['document_id'],int(x['row_no']),int(x['column_no'])) for x in facts}
    existing_sem={(x['geography'],x['period_label'],x['metric'],x['series_label'],x['unit']) for x in facts if x['cell_state']=='numeric'}
    refs=collections.defaultdict(list)
    for p in a.archives:
        with zipfile.ZipFile(p) as z:
            for r in json.loads(z.read('manifest.json'))['references']:refs[r['sha256']].append((p.name,r))
    newdocs={};new_snaps=[];rows=[];prior_matches=[];locators={q['document_id']:q['locator'] for q in json.loads((out/'post_s09_locators.json').read_text(encoding='utf-8'))}
    for x in new:
        h=x['source_snapshot_sha256'];r=records[h];did=x['document_id'];key=(did,int(x['row_no']),int(x['column_no']));req(key not in oldkey and did not in old_doc,'old physical overlap');oldkey.add(key)
        sem=(x['geography'],x['period_label'],x['metric'],x['series_label'],x['unit']);req(sem not in existing_sem,'exact semantic overlap '+str(sem))
        # Report broader same metric/geography/month matches without deduplicating different source scope or series.
        if any((y['geography'],y['period_label'],y['metric'],y['unit'])==(x['geography'],x['period_label'],x['metric'],x['unit']) for y in facts):prior_matches.append(key)
        if r['status']=='retrieved':
            name=NEW_NAME;archive_sha=review['originals_sha256'];path=member(h);retrieved=r['retrieved_utc'];req(h not in refs and h not in baseline_snapshots,'new snapshot already present')
        else:
            matches=[(n,t) for n,t in refs[h] if n==r['original_archive'] and t['path']==r['original_member']];req(matches and h in old_snap,'archive lineage');name,t=next(((n,t) for n,t in matches if t['url']==r['target']),matches[0]);archive_sha=BASE_ARCHIVES[name];path=t['path'];retrieved=t['retrieved_utc']
        if h not in old_snap:
            t=dt.datetime.fromisoformat(retrieved).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat();v=dict(source_id=SID,snapshot_sha256=h,raw_file_path=name+'!'+path,retrieved_at=t,published_at='');old_snap[h]=v;new_snaps.append(v)
        loc=locators[did];section='post_s09/'+('html/paragraph_' if loc[0]=='h' else 'pdf/page_')+loc[1:]
        if did not in newdocs:newdocs[did]=dict(source_id=SID,document_id=did,snapshot_sha256=h,archive_sha256=archive_sha,archive_name=name,object_path=path,source_url=r['target'],page_key=section,page_sha256='',page_url=r['target'],retrieved_utc=retrieved,family='motus_html' if loc[0]=='h' else 'motus_pdf',file_geography='italy',header_present=int(loc[0]=='p'),data_rows=0,columns=0)
        d=newdocs[did];d['data_rows']=max(d['data_rows'],x['row_no']);d['columns']=max(d['columns'],x['column_no']);rows.append(x);exact[key]=D(x['value'])
    req(len(new_snaps)==3 and len(newdocs)==review['sections'],'new lineage census');snaps.extend(new_snaps);docs.extend(newdocs.values());facts.extend(rows)
    writecsv(out/'post_s09_documents.csv',list(newdocs.values()),list(next(iter(newdocs.values()))));writecsv(out/'post_s09_snapshots.csv',new_snaps,list(new_snaps[0]))
    proof=dict(review,combined_snapshots=len(snaps),combined_documents=len(docs),combined_facts=len(facts),combined_native=len(raw),broader_prior_comparison_matches=len(prior_matches),added_document_sha256=digest(out/'post_s09_documents.csv'),added_snapshot_sha256=digest(out/'post_s09_snapshots.csv'))
    req(len(facts)==1849 and len(snaps)==329 and len(exact)==1849,'combined census');print('MOTUS_POST_S09_PREFLIGHT_PASS',json.dumps(proof,sort_keys=True),flush=True);return proof

def sql_extra(c,conn,facts,proof):
    expected=collections.defaultdict(list)
    for x in facts[-192:]:expected[x['metric']].append(D(x['value']))
    got={tuple(r) for r in c.execute("SELECT i.metric,COUNT_BIG(*),SUM(i.value) FROM wds.charging_infrastructure i JOIN wds.charging_source_documents d ON d.source_id=i.source_id AND d.document_id=i.document_id WHERE i.source_id=? AND d.page_key LIKE 'post_s09/%' GROUP BY i.metric",SID)}
    req(got=={(k,len(v),sum(v)) for k,v in expected.items()},'post-S09 aggregate mismatch');conn.commit()
    import pyodbc
    target=facts[-192];key=(SID,target['document_id'],target['row_no'],target['column_no']);neg=[]
    for assignment in ('value=NULL',"source_snapshot_sha256=REPLICATE('0',64)"):
        rejected=False
        try:c.execute('UPDATE wds.charging_infrastructure SET '+assignment+' WHERE source_id=? AND document_id=? AND row_no=? AND column_no=?',*key)
        except pyodbc.Error as exc:rejected='547' in str(exc)
        finally:conn.rollback()
        req(rejected,'negative constraint accepted');r=c.execute('SELECT value,source_snapshot_sha256 FROM wds.charging_infrastructure WHERE source_id=? AND document_id=? AND row_no=? AND column_no=?',*key).fetchone();req(r[0]==D(target['value']) and r[1]==target['source_snapshot_sha256'],'rollback mismatch');neg.append(assignment)
    proof.update(sql_aggregate_groups=len(got),sql_negative_checks=neg,combined_exact_view=True);conn.commit()

def patch_runner(base,out):
    s=base.read_bytes().replace(b'\r\n',b'\n');req(sha(s)==BASE_RUNNER_SHA,'baseline SQL runner pin');s=s.decode()
    def rep(old,new):
        nonlocal s
        req(s.count(old)==1,'runner patch anchor '+old);s=s.replace(old,new)
    rep('import argparse,collections','from motus_post_s09 import extend,sql_extra\nimport argparse,collections')
    rep("a=p.parse_args();d=a.data", "p.add_argument('--post-package',type=Path,required=True);p.add_argument('--post-output',type=Path,required=True);a=p.parse_args();d=a.data")
    rep(' if a.preflight_only:return',' post_proof=extend(a,snaps,docs,facts,raw,exact)\n if a.preflight_only:return')
    rep("require(got==exact,'exact native view mismatch')","require(got==exact,'exact native view mismatch');sql_extra(c,conn,facts,post_proof)")
    rep("a.evidence.parent.mkdir(parents=True,exist_ok=True)","result['post_s09']=post_proof;a.evidence.parent.mkdir(parents=True,exist_ok=True)")
    compile(s,str(out),'exec');out.write_bytes(s.encode());return out

def archive_paths(dataset,cache,out):
    paths=[]
    for i,(name,h) in enumerate(BASE_ARCHIVES.items()):
        options=[cache/name,*sorted(cache.glob(Path(name).stem+'*.zip')),dataset/'raw'/name];p=next((x for x in options if x.is_file() and digest(x)==h),None)
        if p is None and i==0:
            asset='a047561053e94895a1ae-'+name;cmd('gh','release','download','electric-mobility-motus-e-charging-archive-20261129','--repo',REPO,'--pattern',asset,'--dir',out);p=out/asset
            # The canonical runner expects the original logical filename.
            q=out/name;p.rename(q);p=q
        req(p is not None and digest(p)==h,'baseline archive '+name)
        if p.name!=name:
            import shutil
            q=out/name;shutil.copyfile(p,q);p=q
        paths.append(p)
    return paths

def publish_original(p,target):
    h=digest(p);res=subprocess.run(['gh','api','repos/'+REPO+'/releases/tags/'+TAG],capture_output=True,text=True,encoding='utf8',errors='replace')
    if res.returncode:
        req('404' in res.stderr,'release lookup failed '+res.stderr);cmd('gh','release','create',TAG,p,'--repo',REPO,'--target',target,'--title','Motus-E post-S09: three new original sources','--notes','Three exact original source bytes; public-source provenance, rights not asserted. Certification pending review.','--latest=false')
    r=json.loads(cmd('gh','api','repos/'+REPO+'/releases/tags/'+TAG));matches=[x for x in r['assets'] if x['name']==p.name];req(len(matches)==1,'release asset missing/duplicate');a=matches[0];req(a['size']==p.stat().st_size and a['digest']=='sha256:'+h,'remote archive verification');return dict(tag=TAG,asset_id=a['id'],name=p.name,bytes=a['size'],sha256=h,url=a['browser_download_url'])

def main():
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path);p.add_argument('--rebuild-package',action='store_true');p.add_argument('--new-originals',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--dataset',type=Path);p.add_argument('--cache',type=Path,default=Path.home()/'Downloads');p.add_argument('--target');p.add_argument('--normalize-only',action='store_true');p.add_argument('--preflight-only',action='store_true');a=p.parse_args()
    if a.rebuild_package:
        req(a.dataset and a.new_originals,'dataset and new-originals required');a.out.mkdir(parents=True,exist_ok=False);archives=archive_paths(a.dataset,a.cache,a.out);dest=rebuild_review(archives,a.new_originals,HERE/'review_manifest.json',a.out/'reconstructed_review.zip');print('MOTUS_RECONSTRUCTED_REVIEW_PASS',dest);return
    req(a.package is not None,'review package required')
    if a.normalize_only:
        _,_,r=build(a.package,HERE/'selection.txt',a.out);print(json.dumps(r,sort_keys=True));return
    req(a.dataset is not None and (a.preflight_only or a.target),'dataset and release target required');a.out.mkdir(parents=True,exist_ok=False);archives=archive_paths(a.dataset,a.cache,a.out);processed=a.dataset/'processed';schema=a.dataset.parent.parent/'database/schema';ember=a.dataset.parent/'ev-registrations/raw/monthly_ev_sales.csv'
    runner=patch_runner(a.dataset/'run_motus_sql_local.py',a.out/'generated_sql_runner.py');env=os.environ.copy();env['PYTHONPATH']=str(HERE)+os.pathsep+env.get('PYTHONPATH','');args=[sys.executable,str(runner),'--data',str(processed),'--archives',*map(str,archives),'--schema',str(schema),'--ember',str(ember),'--evidence',str(a.out/'sql_integration_evidence.json'),'--post-package',str(a.package),'--post-output',str(a.out/'candidate')]
    if a.preflight_only:args.append('--preflight-only')
    subprocess.run(args,env=env,check=True)
    if a.preflight_only:return
    evidence=json.loads((a.out/'sql_integration_evidence.json').read_text(encoding='utf-8'));req(evidence['post_s09']['combined_facts']==1849 and evidence['post_s09']['combined_exact_view'],'SQL proof')
    rel=publish_original(a.out/'candidate'/NEW_NAME,a.target);(a.out/'release_evidence.json').write_bytes(canon(rel));print('MOTUS_POST_S09_ORIGINAL_RELEASE_PASS',json.dumps(rel,sort_keys=True),flush=True)
    dest=a.out.parent/(a.out.name+'_EVIDENCE.zip')
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for path in [a.out/'sql_integration_evidence.json',a.out/'release_evidence.json',a.out/'generated_sql_runner.py',*sorted((a.out/'candidate').glob('*.csv')),*sorted((a.out/'candidate').glob('*.json'))]:z.write(path,path.relative_to(a.out).as_posix())
    print('MOTUS_POST_S09_ALL_STEPS_PASS',str(dest),digest(dest),flush=True)
if __name__=='__main__':main()
