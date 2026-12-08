#!/usr/bin/env python3
"""B03F1: guarded persistent historical MIMIT 2019Q1 pair; no other quarter."""
import argparse, csv, hashlib, json, re, shutil, subprocess, sys, time, types, uuid, zipfile
from pathlib import Path
DB='01-data-collection/database/'
PREF='62b7e7fb17c9b43afb196085acf49dd404653db9'
PBLOB='fece9236b7820e50be8d608618819b74105873da'
F0='3e019897a81c2035665d2d0e5a35ad27ec0e424093d97e9d10a87796097b72c3'
PRICE='FUEL_MARKET__MIMIT_STATION_PRICES'
REG='FUEL_MARKET__MIMIT_STATION_REGISTRY'
IDS=(PRICE,REG)
PN=8398152; RN=2010651; GIB=1024**3
PT='station_fuel_prices'; RT='station_registry_snapshots'
URL='https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi'
REGURL='https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti'
REGISTRY=[(PRICE,'fuel-market','mimit-station-prices',URL),(REG,'fuel-market','mimit-station-registry',REGURL)]
def req(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):return json.loads(Path(p).read_bytes())
def put(p,x):Path(p).write_text(json.dumps(x,indent=2,sort_keys=True,default=str)+'\n',encoding='utf8')
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pinned(repo,ref,name,pin):
    raw=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',ref+':'+DB+name])
    req(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==pin,'helper blob '+name)
    m=types.ModuleType(name[:-3]);exec(compile(raw,name,'exec'),m.__dict__);return m
def pilot_evidence(p):
    req(sha(p)==F0,'B03F0 evidence SHA')
    with zipfile.ZipFile(p) as z:
        req(z.testzip() is None and len(z.namelist())==11 and len(set(z.namelist()))==11,'B03F0 ZIP')
        x={n:json.loads(z.read(n)) for n in z.namelist()}
    req(x['summary.json']['status']=='PASS' and set(x['summary.json']['gates'].values())=={'PASS'},'pilot gates')
    req(x['load.json']['first_exact']==x['verification.json']['post_compression_exact']=={'prices':PN,'registry':RN},'pilot load')
    req(x['verification.json']['new_rows_second']==0 and x['verification.json']['same_day_joins_exact_twice']==90 and x['verification.json']['trusted_constraints'],'pilot verification')
    req(x['prior.json']['counts']==x['after.json']['counts'] and x['after.json']['schema_equal'],'pilot prior preservation')
    return x
def query_count(c,q,*args):return int(c.execute(q,*args).fetchone()[0])
def prior_fingerprints(c):
    spec={'data_sources':'source_id','source_snapshots':'source_id,snapshot_sha256',
          PT:'source_id,snapshot_date,station_id,source_fuel_label_sha256,is_self',
          RT:'source_id,snapshot_date,station_id'}
    result={}
    for t,order in spec.items():
        h=hashlib.sha256();n=0
        for row in c.execute('SELECT * FROM wds.['+t+'] WHERE source_id NOT IN (?,?) ORDER BY '+order,*IDS):
            h.update((json.dumps(list(row),default=str,ensure_ascii=False,separators=(',',':'))+'\n').encode());n+=1
        result[t]={'rows':n,'sha256':h.hexdigest()}
    return result
def station_ids(c):return {int(r[0]) for r in c.execute('SELECT station_id FROM wds.stations')}
def scoped(c,t,sid):
    return {str(r[0]):int(r[1]) for r in c.execute('SELECT snapshot_date,COUNT_BIG(*) FROM wds.['+t+'] WHERE source_id=? GROUP BY snapshot_date',sid)}
def subset_days(actual,expected):
    req(set(actual)<=set(expected) and all(v==expected[k] for k,v in actual.items()),'partial or unexpected historical day')
def baseline(c,old,partial,marker):
    fp=prior_fingerprints(c)
    req(all(v['rows']==old['counts'][t] for t,v in fp.items()),'prior non-historical counts')
    stations=station_ids(c)
    if marker is not None:
        req(fp==marker['prior_fingerprints'] and set(marker['prior_station_ids'])<=stations,'prior historical baseline regression')
    else:
        req(not partial and len(stations)==old['counts']['stations'],'initial stations')
    return fp,stations
def checkpoint(p,a,d,c,st,cache,out,old,marker,fp,stations):
    path=cache/'b03f1_checkpoint.json'
    if marker is not None:
        x=marker;req(x['status']=='PASS' and x['b03e2_sha256']==p.E2 and x['b03f0_sha256']==F0 and x['database']==st['database'] and x['container_id']==st['container_id'],'checkpoint identity')
        inside=x['inside'];dest=Path(x['host_copy'])
        req(re.fullmatch(r'/var/opt/mssql/data/wds_b03e2_checkpoint_[0-9a-f]{32}\.bak',inside) is not None and dest.parent==cache/'checkpoints' and dest.name==inside.rsplit('/',1)[-1],'checkpoint paths')
        req(dest.stat().st_size==x['bytes'] and sha(dest)==x['sha256'] and a.cmd('docker','exec',st['container_id'],'sha256sum',inside).decode().split()[0]==x['sha256'],'checkpoint copies')
    else:
        db=st['database'];req(re.fullmatch(r'WDS_build_[0-9a-f]{16}',db) is not None,'database name')
        name='wds_b03e2_checkpoint_'+uuid.uuid4().hex+'.bak';inside='/var/opt/mssql/data/'+name
        dest=cache/'checkpoints'/name;dest.parent.mkdir(exist_ok=True)
        a.cmd('docker','exec',st['container_id'],'test','!','-e',inside)
        d.drain(c,"BACKUP DATABASE ["+db+"] TO DISK=N'"+inside+"' WITH COPY_ONLY,CHECKSUM,COMPRESSION,STATS=10")
        d.drain(c,"RESTORE VERIFYONLY FROM DISK=N'"+inside+"' WITH CHECKSUM")
        row=c.execute("SELECT TOP(1) s.type,s.is_copy_only,s.has_backup_checksums,s.is_damaged FROM msdb.dbo.backupset s JOIN msdb.dbo.backupmediafamily m ON s.media_set_id=m.media_set_id WHERE s.database_name=? AND m.physical_device_name=? ORDER BY s.backup_set_id DESC",db,inside).fetchone()
        req(row is not None and tuple(row)==('D',True,True,False),'backup metadata')
        digest=a.cmd('docker','exec',st['container_id'],'sha256sum',inside).decode().split()[0]
        size=int(a.cmd('docker','exec',st['container_id'],'stat','-c','%s',inside).decode().strip())
        a.cmd('docker','cp',st['container_id']+':'+inside,str(dest))
        req(dest.stat().st_size==size and sha(dest)==digest,'backup copied')
        x={'status':'PASS','database':db,'container_id':st['container_id'],'b03e2_sha256':p.E2,'b03f0_sha256':F0,'inside':inside,'host_copy':str(dest),'bytes':size,'sha256':digest,'copy_only':True,'checksum':True,'verifyonly_pass':True,'actual_restore_tested':False,'prior_fingerprints':fp,'prior_station_ids':sorted(stations)}
        tmp=path.with_suffix('.tmp');put(tmp,x);tmp.replace(path)
    put(out/'checkpoint.json',x);print('B03F1_CHECKPOINT_PASS',x['bytes'],x['sha256'],flush=True);return x
def provenance(c,paths,write=False):
    desired={sid:(sid,cat,slug,url) for sid,cat,slug,url in REGISTRY}
    rows={r[0]:tuple(r) for r in c.execute('SELECT source_id,category,dataset_slug,official_url FROM wds.data_sources WHERE source_id IN (?,?)',*IDS)}
    want={}
    for sid,kind in ((PRICE,'prezzi'),(REG,'anagrafica')):
        x=paths[kind][1];want[sid]=(sid,x['sha256'],x['github_url'],None,None)
    snaps={r[0]:tuple(r) for r in c.execute('SELECT source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at FROM wds.source_snapshots WHERE source_id IN (?,?)',*IDS)}
    req(query_count(c,'SELECT COUNT_BIG(*) FROM wds.source_snapshots WHERE source_id IN (?,?)',*IDS)==len(snaps),'unexpected duplicate historical snapshots')
    req(all(desired.get(k)==v for k,v in rows.items()) and all(want.get(k)==v for k,v in snaps.items()),'historical provenance collision')
    if write:
        for sid,r in desired.items():
            if sid not in rows:c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES(?,?,?,?)',*r)
        for sid,r in want.items():
            if sid not in snaps:c.execute('INSERT INTO wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at) VALUES(?,?,?,?,?)',*r)
        req(provenance(c,paths)==(2,2),'provenance exact')
    return len(rows),len(snaps)
def file_sizes(c):
    return [{'name':r[0],'type':r[1],'allocated_bytes':int(r[2]),'used_bytes':int(r[3]) if r[3] is not None else None} for r in c.execute("SELECT name,type_desc,CONVERT(bigint,size)*8192,CONVERT(bigint,FILEPROPERTY(name,'SpaceUsed'))*8192 FROM sys.database_files")]
def full_census(d,c,old,pdays,rdays,pr,rs,stations,initial):
    actual=d.totals(c,old['counts']);want=dict(old['counts'])
    want[PT]+=sum(pdays.values());want[RT]+=sum(rdays.values())
    want['data_sources']+=pr;want['source_snapshots']+=rs
    want['stations']+=len(stations-initial)
    req(actual==want,'persistent global census');return actual
def self_test():
    req(PN+RN==10408803 and len(IDS)==2 and len(REGISTRY)==2,'scope')
    subset_days({'2019-01-01':3},{'2019-01-01':3,'2019-01-02':4})
    for bad in ({'2019-01-01':2},{'2018-01-01':3}):
        try:subset_days(bad,{'2019-01-01':3})
        except ValueError:pass
        else:raise AssertionError('partial/unexpected day accepted')
    print('B03F1_SELF_TEST_PASS',flush=True)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('repo','cache','b02','b03e2','b03f0','out'):parser.add_argument('--'+n,type=Path)
    parser.add_argument('--self-test',action='store_true');q=parser.parse_args();self_test()
    if q.self_test:return
    req(all((q.repo,q.cache,q.b02,q.b03e2,q.b03f0,q.out)) and not q.out.exists(),'fresh out and exact inputs')
    q.out.mkdir(parents=True);work=q.out/'work';lock=q.cache/'b03_lock';locked=False;admin=con=None;pwd=None;status={}
    try:
        import pyodbc
        pyodbc.pooling=False;req(sys.version_info[:2]==(3,11) and pyodbc.version=='5.5.0','dependency versions')
        p=pinned(q.repo,PREF,'b03f_capacity_pilot.py',PBLOB)
        a=p.helper(q.repo,p.AREF,'build_integrated_a.py',p.ABLOB);d=p.helper(q.repo,p.DREF,'build_integrated_d.py',p.DBLOB)
        lock.mkdir();locked=True;e,_,ga=a.load_evidence(q.b02);old,st=p.evidence(q.b03e2);f0=pilot_evidence(q.b03f0)
        req(old['counts']==old['expected']==f0['after.json']['counts'] and len(old['counts'])==64 and sum(old['counts'].values())==13748528,'prior census')
        req(st==a.read(q.cache/'b03_instance.json'),'persistent identity')
        bare=q.cache/'git_objects';req(a.oid(bare,'refs/wds/base')==p.BASE,'frozen Git cache')
        root=work/'frozen';proof=p.stage(a,bare,ga,root);paths,assets=p.assets(a,q.repo,q.cache,root)
        req(assets==f0['inputs.json']['assets'],'original asset identity vs pilot')
        req(min(shutil.disk_usage(q.cache).free,shutil.disk_usage(q.out).free)>=100*GIB,'physical host capacity before spool')
        # Reuse the exact normalized outputs of the passed pilot, not its unchecked spool.
        prev=q.b03f0.parent/'work';pnorm=prev/'prices.csv.gz';rnorm=prev/'registry.csv.gz'
        pq=f0['price_qa.json'];rq=f0['registry_qa.json']
        req(sha(pnorm)==pq['normalized_full_fuel_csv_sha256'] and sha(rnorm)==rq['normalized_csv_sha256'],'pilot normalized pins')
        req(sha(prev/'price_exceptions.jsonl.gz')==pq['source_exceptions_jsonl_gz_sha256'] and sha(prev/'registry_exceptions.jsonl.gz')==rq['source_anomaly_ledger_sha256'],'pilot anomaly pins')
        sys.path.insert(0,str(root/p.R));sys.path.insert(0,str(root/p.P))
        import normalize_full_original_price_quarter as pn
        import verify_original_price_sql_quarter_daily_bounded as pv
        import verify_real_price_sql_day as pd
        import load_registry_sqlserver as rv
        import run_mimit_missing_sql_local as old_runner
        ep=next(x for x in read(root/p.P/'processed/2015_2026_all_fuel_original_price_s06_qa.json')['full_original_source_quarter_evidence'] if x['year']==2019 and x['quarter']==1)
        er=next(x for x in read(root/p.R/'processed/2015_2026_historical_registry_s09_evidence.json')['full_original_SQL_evidence']['source_original_quarter_records'] if x['year']==2019 and x['quarter']==1)
        old_runner.assert_source_reproducible(pq,ep,paths['prezzi'][1])
        req(rq['normalized_csv_sha256']==er['normalized_csv_sha256'] and rq['source_archive_sha256']==er['source_sha256'] and rq['counts']['normalized_rows']==er['normalized_sql_rows']==RN,'registry certified export')
        pdir=work/'price_days';rdir=work/'registry_days';pdir.mkdir();rdir.mkdir()
        print('B03F1_SPOOL verified pilot exports',flush=True)
        pp,pc,_=pv.source_spool(pnorm,pq,pdir);rp,rr,ids=rv.spool(rnorm,rq,rdir)
        req(len(pp)==len(rp)==90 and set(pp)==set(rp)==set(f0['load.json']['days']) and sum(pc.values())==PN and sum(rr.values())==RN,'quarter day census')
        req(all(pc[day]==f0['load.json']['days'][day]['prices'] for day in pp),'daily price pins')
        put(q.out/'inputs.json',{'git':proof,'assets':assets,'b03e2_sha256':p.E2,'b03f0_sha256':F0,'normalized_price_sha256':sha(pnorm),'normalized_registry_sha256':sha(rnorm),'downloads':0});status['inputs']='PASS'
        actual,port,pwd=a.instance(q.cache,e);req(actual==st,'instance changed')
        def connect(auto):
            return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={st["database"]};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;UseFMTONLY=Yes;',autocommit=auto,timeout=10)
        for i in range(90):
            try:admin=connect(True);break
            except pyodbc.Error:time.sleep(2)
        req(admin is not None,'SQL unavailable');c=admin.cursor()
        c.execute('SET XACT_ABORT ON; SET NOCOUNT OFF; SET ANSI_NULLS ON; SET ANSI_PADDING ON; SET ANSI_WARNINGS ON; SET ARITHABORT ON; SET CONCAT_NULL_YIELDS_NULL ON; SET QUOTED_IDENTIFIER ON; SET NUMERIC_ROUNDABORT OFF')
        p.capacity(a,q.cache,q.out,st,100*GIB)
        req(tuple(c.execute("SELECT DB_NAME(),CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion')),recovery_model_desc FROM sys.databases WHERE database_id=DB_ID()").fetchone())==(st['database'],e['server_version'],'SIMPLE'),'SQL identity/version/recovery')
        schema=d.schema_snapshot(a,c);req(schema==old['schema_after'] and schema['untrusted'][0]['n']==0,'prior schema')
        pr,rs=provenance(c,paths);pdays=scoped(c,PT,PRICE);rdays=scoped(c,RT,REG)
        subset_days(pdays,pc);subset_days(rdays,rr)
        req(not query_count(c,'SELECT COUNT_BIG(*) FROM wds.station_fuel_prices WHERE source_id=?',REG) and not query_count(c,'SELECT COUNT_BIG(*) FROM wds.station_registry_snapshots WHERE source_id=?',PRICE),'crossed source IDs')
        mark=q.cache/'b03f1_checkpoint.json';marker=read(mark) if mark.is_file() else None
        fp,stations=baseline(c,old,bool(pr or rs or pdays or rdays),marker)
        initial=set(marker['prior_station_ids']) if marker else stations
        committed_ids=set()
        for day in pdays:
            committed_ids.update(r[4] for r in rv.expected_for_day(rp[day]))
        req(stations==initial|committed_ids and stations<=initial|ids,'station dimension matches committed days')
        full_census(d,c,old,pdays,rdays,pr,rs,stations,initial)
        # Each committed day must be atomic across both original feeds.
        req(set(pdays)==set(rdays),'non-atomic partial pair')
        req(not pdays or pr==rs==2,'partial provenance')
        p.capacity(a,q.cache,q.out,st,90*GIB)
        marker=checkpoint(p,a,d,c,st,q.cache,q.out,old,marker,fp,stations);status['checkpoint']='PASS'
        initial=set(marker['prior_station_ids']);req(len(initial)==old['counts']['stations'],'initial dimension pin')
        before=p.footprint(c);put(q.out/'before.json',{'footprint':before,'database_files':file_sizes(c),'capacity':p.capacity(a,q.cache,q.out,st,80*GIB),'prior_counts':d.totals(c,old['counts'])})
        for t in (PT,RT):
            modes={x['compression'] for x in p.footprint(c)[t]['indexes']}
            if modes=={'PAGE'}:continue
            req(modes=={'NONE'} and not pdays and not rdays,'unexpected compression state')
            print('B03F1_PAGE_REBUILD',t,flush=True)
            c.execute('ALTER INDEX ALL ON wds.['+t+'] REBUILD WITH (DATA_COMPRESSION=PAGE,MAXDOP=2)')
        req(all(x['compression']=='PAGE' for t in (PT,RT) for x in p.footprint(c)[t]['indexes']),'PAGE index metadata')
        req(prior_fingerprints(c)==marker['prior_fingerprints'] and d.schema_snapshot(a,c)==schema,'compression prior regression')
        if 'compressed_baseline' not in marker:
            req(not pdays and not rdays,'missing pre-history compressed measurement')
            marker['compressed_baseline']={'footprint':p.footprint(c),'database_files':file_sizes(c),'capacity':p.capacity(a,q.cache,q.out,st,80*GIB)}
            tmp=mark.with_suffix('.tmp');put(tmp,marker);tmp.replace(mark)
        put(q.out/'compressed_baseline.json',marker['compressed_baseline'])
        status['compression']='PASS'
        con=connect(False);cur=con.cursor()
        cur.execute('SET XACT_ABORT ON; SET NOCOUNT OFF; SET ANSI_NULLS ON; SET ANSI_PADDING ON; SET ANSI_WARNINGS ON; SET ARITHABORT ON; SET CONCAT_NULL_YIELDS_NULL ON; SET QUOTED_IDENTIFIER ON; SET NUMERIC_ROUNDABORT OFF')
        provenance(cur,paths,True);con.commit()
        rsql='INSERT INTO wds.station_registry_snapshots ('+','.join(rv.SQL_COLS)+') VALUES ('+','.join('?' for _ in rv.SQL_COLS)+')'
        psql='INSERT INTO wds.station_fuel_prices ('+','.join(pn.SQL_COLUMNS)+') VALUES ('+','.join('?' for _ in pn.SQL_COLUMNS)+')'
        first={'prices':0,'registry':0};added={'prices':0,'registry':0};daily={};growth=[]
        existing_stations=station_ids(cur);con.commit()
        for i,day in enumerate(sorted(pp),1):
            p.capacity(a,q.cache,q.out,st,80*GIB)
            rrows=rv.expected_for_day(rp[day]);prows=pv.load_day(pp[day])
            req(len(rrows)==rr[day] and len(prows)==pc[day],'daily normalized census')
            dayids={r[4] for r in rrows};missing=sorted(dayids-existing_stations)
            if day in pdays:
                req(not missing,'committed day dimension missing')
            else:
                if missing:rv.insert_rows(cur,'INSERT INTO wds.stations(station_id) VALUES (?)',[(v,) for v in missing])
                rv.insert_rows(cur,rsql,rrows);rv.insert_rows(cur,psql,list(prows.values()))
            nr=rv.check_day(cur,day,rrows);np=pd.compare(cur,day,prows)
            matched=sum(r[4] in dayids for r in prows.values())
            got=tuple(cur.execute("SELECT COUNT_BIG(*),SUM(CONVERT(bigint,has_same_day_registry)) FROM wds.v_station_prices_with_registry WHERE snapshot_date=?",day).fetchone())
            req(got==(np,matched) and matched==f0['load.json']['days'][day]['matched'],'same-day join '+day)
            con.commit();existing_stations.update(missing)
            first['registry']+=nr;first['prices']+=np
            if day not in pdays:added['registry']+=nr;added['prices']+=np
            daily[day]={'prices':np,'registry':nr,'matched':matched,'unmatched':np-matched,'inserted':day not in pdays}
            put(q.out/'load_progress.json',{'verified':first,'inserted_this_run':added,'days':daily})
            if i%5==0 or i==90:
                c.execute('CHECKPOINT')
                growth.append({'day':day,'verified':dict(first),'footprint':p.footprint(c),'database_files':file_sizes(c),'capacity':p.capacity(a,q.cache,q.out,st,80*GIB)})
                put(q.out/'growth.json',growth)
                print('B03F1_LOAD',i,90,first,added,flush=True)
        req(first=={'prices':PN,'registry':RN} and sum(v['unmatched'] for v in daily.values())==2160,'first census')
        req(added=={'prices':PN-sum(pdays.values()),'registry':RN-sum(rdays.values())},'first insert census')
        second={'prices':0,'registry':0}
        for i,day in enumerate(sorted(pp),1):
            p.capacity(a,q.cache,q.out,st,80*GIB)
            rrows=rv.expected_for_day(rp[day]);prows=pv.load_day(pp[day])
            second['registry']+=rv.check_day(cur,day,rrows);second['prices']+=pd.compare(cur,day,prows)
            got=tuple(cur.execute("SELECT COUNT_BIG(*),SUM(CONVERT(bigint,has_same_day_registry)) FROM wds.v_station_prices_with_registry WHERE snapshot_date=?",day).fetchone())
            req(got==(daily[day]['prices'],daily[day]['matched']),'repeat join '+day);con.commit()
            if i%5==0 or i==90:print('B03F1_VERIFY',i,90,second,flush=True)
        req(second==first and scoped(c,PT,PRICE)==dict(pc) and scoped(c,RT,REG)==dict(rr),'final exact day scope')
        req(provenance(c,paths)==(2,2),'final source registry')
        allids=station_ids(c);req(allids==initial|ids,'final exact station IDs')
        counts=full_census(d,c,old,dict(pc),dict(rr),2,2,allids,initial)
        req(prior_fingerprints(c)==marker['prior_fingerprints'] and d.schema_snapshot(a,c)==schema,'prior content/schema unchanged')
        after=p.footprint(c);req(all(x['compression']=='PAGE' for t in (PT,RT) for x in after[t]['indexes']),'final PAGE metadata')
        put(q.out/'final_census.json',{'counts':counts,'schema_after':schema,'prior_counts':old['counts'],'prior_fingerprints':marker['prior_fingerprints'],'station_ids':len(allids),'new_stations':len(allids-initial),'historical_quarters_complete':['2019Q1'],'instance':st})
        put(q.out/'verification.json',{'first_exact':first,'second_exact':second,'first_inserted_this_run':added,'second_inserted':0,'join_days':90,'unmatched':2160,'trusted_constraints':True,'prior_content_unchanged':True})
        basefp=marker['compressed_baseline']['footprint'];delta={t:after[t]['reserved_bytes']-basefp[t]['reserved_bytes'] for t in (PT,RT)}
        req(all(v>0 for v in delta.values()),'positive measured historical growth')
        est={t:round(delta[t]*p.FULL[t]/n) for t,n in ((PT,PN),(RT,RN))}
        put(q.out/'after.json',{'footprint':after,'database_files':file_sizes(c),'capacity':p.capacity(a,q.cache,q.out,st,80*GIB),'history_reserved_byte_delta':delta,'extrapolated_history_bytes':est,'extrapolated_history_total_bytes':sum(est.values()),'estimate_only':True})
        status['integration']='PASS'
    except Exception as exc:
        import traceback
        if con is not None:
            try:con.rollback()
            except Exception:status['rollback_error']='inspect SQL state before retry'
        err=str(exc).replace(pwd,'[REDACTED]') if pwd else str(exc);status['error']=err
        trace=traceback.format_exc();put(q.out/'error.json',{'error':err,'traceback':trace.replace(pwd,'[REDACTED]') if pwd else trace});print('B03F1_FAIL',err,flush=True)
    finally:
        if con is not None:con.close()
        if admin is not None:admin.close()
        if locked:lock.rmdir()
    passed=status.get('integration')=='PASS'
    # Only the fresh spool generated by this run is removed; all prior files and evidence retained.
    if passed:
        try:shutil.rmtree(work);status['fresh_spool_cleanup']='PASS'
        except OSError:status['fresh_spool_cleanup']='RETAINED'
    put(q.out/'summary.json',{'status':'PASS' if passed else 'PARTIAL','gates':status,'scope':'B03F1 2019Q1 only; remaining 46 pairs and later categories open','partial_day_commits_possible':True})
    zpath=q.out/'WDS_B03F1_EVIDENCE.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(q.out.glob('*.json')):z.write(f,f.name)
    with zipfile.ZipFile(zpath) as z:req(z.testzip() is None,'evidence CRC')
    print('B03F1_EVIDENCE',zpath,sha(zpath),flush=True);print('B03F1_PASS' if passed else 'B03F1_PARTIAL',flush=True)
    if not passed:sys.exit(2)
if __name__=='__main__':main()
