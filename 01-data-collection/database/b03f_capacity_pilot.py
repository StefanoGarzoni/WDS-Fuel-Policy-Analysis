#!/usr/bin/env python3
"""B03F0: real original 2019Q1 capacity/compression trial; never write the B03E2 database."""
import argparse, csv, hashlib, json, os, re, shutil, subprocess, sys, time, types, uuid, zipfile
from pathlib import Path
DB='01-data-collection/database/'
FM='01-data-collection/fuel-market/'
P=FM+'mimit-station-prices/'
R=FM+'mimit-station-registry/'
AREF='47b0372e0b7a7c5b09d270a336394820ffbdd783'
ABLOB='aab765cb6dc9449ff0c98a41bb115709e1a055d3'
DREF='b811cf99e515528e635c8ea6280a862e5d8e966d'
DBLOB='334306dd295031f7bdbab07a12b39b3b9072052e'
E2='096781adf40e4500040d190ad13d32eef737e50751666cf7a732ebf72db10f64'
ASSET_BLOB='f0f2c804b122936f4abb0825ace2f4d1cb7a8272'
BASE='6af98d24e3026a4698dde1df9d6cf500c663b886'
PN=8398152; RN=2010651
FULL={'station_fuel_prices':385935154,'station_registry_snapshots':94609790}
TABLES=tuple(FULL)
GIB=1024**3
FILES=[P+x for x in ('normalize_full_original_price_quarter.py','s05_audit_original_prices.py','verify_real_price_sql_day.py','verify_original_price_sql_quarter_daily_bounded.py','run_mimit_missing_sql_local.py','processed/2015_2026_all_fuel_original_price_s06_qa.json','manifest/github_release_assets.json')]+[R+x for x in ('normalize_registry_quarter.py','load_registry_sqlserver.py','profile_joint_2019q1.py','s05_validate_recovery.py','processed/2015_2026_historical_registry_s09_evidence.json')]+[DB+'schema/'+x for x in ('001_provenance.sql','007_station_fuel_prices.sql','008_station_registry_snapshots.sql','009_station_price_registry_view.sql','024_mimit_registry_original_manager_unbounded.sql','025_mimit_price_original_fuel_binary_key.sql')]
def req(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def helper(repo,ref,name,pin):
    raw=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',ref+':'+DB+name])
    req(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==pin,'helper blob '+name)
    m=types.ModuleType(name[:-3]);exec(compile(raw,name,'exec'),m.__dict__);return m
def evidence(p):
    req(sha(p)==E2,'B03E2 evidence SHA')
    with zipfile.ZipFile(p) as z:
        req(z.testzip() is None and len(z.namelist())==10 and len(set(z.namelist()))==10,'B03E2 ZIP integrity')
        req(json.loads(z.read('summary.json'))['status']=='PASS','B03E2 PASS')
        return json.loads(z.read('final_census.json')),json.loads(z.read('instance.json'))
def stage(a,bare,ga,root):
    audit={r['path']:r for r in ga['files']};proof=[]
    for path in FILES:
        r=audit[path];raw=a.git(bare,'cat-file','blob',BASE+':'+path)
        req(not r['lfs_pointer'] and a.blob(raw)==r['blob'] and len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256'],'frozen file '+path)
        dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        req(sha(dest)==r['sha256'],'stage readback '+path);proof.append({'path':path,'blob':r['blob'],'sha256':r['sha256'],'bytes':r['bytes']})
    return proof
def assets(a,repo,cache,root):
    raw=a.git(repo,'cat-file','blob',ASSET_BLOB);req(a.blob(raw)==ASSET_BLOB,'asset inventory')
    inv=json.loads(raw)['assets'];history=read(root/P/'manifest/github_release_assets.json')['assets']
    h=[x for x in history if x['year']==2019 and x['quarter']==1];req(len(h)==2,'source quarter pair')
    paths={};proof=[]
    for x in h:
        hits=[r for r in inv if r['tag']==x['release_tag'] and r['name']==x['name']]
        req(len(hits)==1,'asset inventory identity');r=hits[0];req(r['sha256']==x['sha256'] and r['bytes']==x['size_bytes'],'source manifest identity')
        p=cache/'releases'/r['tag']/r['name'];identity={k:r[k] for k in ('tag','asset_id','name','bytes','sha256')}
        req(read(p.with_name(p.name+'.receipt.json'))['identity']==identity and p.stat().st_size==r['bytes'] and sha(p)==r['sha256'],'cached source '+r['name'])
        paths[x['kind']]=(p,x);proof.append(identity)
    req(set(paths)=={'prezzi','anagrafica'},'source types')
    return paths,proof
def capacity(a,cache,out,st,minimum):
    host=shutil.disk_usage(cache).free;output=shutil.disk_usage(out).free
    df=a.cmd('docker','exec',st['container_id'],'df','-Pk','/var/opt/mssql').decode().strip().splitlines()[-1].split()
    docker=int(df[3])*1024
    req(min(host,output,docker)>=minimum,'capacity guard '+repr([host,output,docker,minimum]))
    return {'host_free':host,'out_free':output,'docker_free':docker,'required':minimum}
def footprint(c):
    result={}
    for t in TABLES:
        sql="""SELECT i.index_id,i.name,p.data_compression_desc,
            SUM(s.row_count),SUM(s.reserved_page_count)*CONVERT(bigint,8192),SUM(s.used_page_count)*CONVERT(bigint,8192)
            FROM sys.dm_db_partition_stats s JOIN sys.indexes i ON s.object_id=i.object_id AND s.index_id=i.index_id
            JOIN sys.partitions p ON p.partition_id=s.partition_id
            WHERE s.object_id=OBJECT_ID(?) GROUP BY i.index_id,i.name,p.data_compression_desc ORDER BY i.index_id"""
        rows=[{'index_id':r[0],'name':r[1],'compression':r[2],'rows':int(r[3]),'reserved_bytes':int(r[4]),'used_bytes':int(r[5])} for r in c.execute(sql,'wds.'+t)]
        req(len(rows)==3 and rows[0]['index_id']==1,'canonical index inventory '+t)
        req(all(x['rows']==rows[0]['rows'] for x in rows),'index coverage '+t)
        result[t]={'rows':rows[0]['rows'],'reserved_bytes':sum(x['reserved_bytes'] for x in rows),'used_bytes':sum(x['used_bytes'] for x in rows),'indexes':rows}
    return result
def projection(uncompressed,compressed):
    out={}
    for t,total in FULL.items():
        u,v=uncompressed[t],compressed[t];req(u['rows']==v['rows'] and u['rows']>0,'projection census')
        out[t]={'sample_rows':v['rows'],'historical_rows':total,
                'uncompressed_bytes_per_row':u['reserved_bytes']/u['rows'],
                'page_bytes_per_row':v['reserved_bytes']/v['rows'],
                'estimated_uncompressed_bytes':round(total*u['reserved_bytes']/u['rows']),
                'estimated_page_bytes':round(total*v['reserved_bytes']/v['rows']),
                'observed_savings_fraction':1-v['reserved_bytes']/u['reserved_bytes']}
    return {'tables':out,'estimated_uncompressed_bytes':sum(r['estimated_uncompressed_bytes'] for r in out.values()),'estimated_page_bytes':sum(r['estimated_page_bytes'] for r in out.values()),
            'method':'2019Q1 measured actual indexes; extrapolation only, no full-history capacity certification'}
def self_test():
    req(PN+RN==10408803 and sum(FULL.values())==480544944,'scope arithmetic')
    x={t:{'rows':10,'reserved_bytes':1000} for t in TABLES};y={t:{'rows':10,'reserved_bytes':400} for t in TABLES};p=projection(x,y)
    req(p['estimated_page_bytes']==sum(FULL.values())*40 and p['estimated_uncompressed_bytes']==sum(FULL.values())*100,'capacity projection fixture')
    try:projection(x,{**y,TABLES[0]:{'rows':9,'reserved_bytes':400}})
    except ValueError:pass
    else:raise AssertionError('mismatched footprint accepted')
    print('B03F0_SELF_TEST_PASS',flush=True)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('repo','cache','b02','b03e2','out'):parser.add_argument('--'+n,type=Path)
    parser.add_argument('--self-test',action='store_true');q=parser.parse_args();self_test()
    if q.self_test:return
    req(all((q.repo,q.cache,q.b02,q.b03e2,q.out)) and not q.out.exists(),'fresh out and exact inputs')
    q.out.mkdir(parents=True);lock=q.cache/'b03_lock';locked=False;admin=live=pilot=None;created=False;pwd=None;status={};db=None;bak=None
    work=q.out/'work'
    try:
        import pyodbc
        pyodbc.pooling=False;req(sys.version_info[:2]==(3,11) and pyodbc.version=='5.5.0','dependency versions')
        a=helper(q.repo,AREF,'build_integrated_a.py',ABLOB);d=helper(q.repo,DREF,'build_integrated_d.py',DBLOB)
        lock.mkdir();locked=True;e,_,ga=a.load_evidence(q.b02);old,st=evidence(q.b03e2)
        req(old['counts']==old['expected'] and sum(old['counts'].values())==13748528 and len(old['counts'])==64,'B03E2 census')
        req(st==a.read(q.cache/'b03_instance.json'),'B03E2 persistent identity')
        bare=q.cache/'git_objects';req(a.oid(bare,'refs/wds/base')==BASE,'frozen Git cache')
        root=work/'frozen';proof=stage(a,bare,ga,root);paths,ap=assets(a,q.repo,q.cache,root)
        a.put(q.out/'inputs.json',{'git':proof,'assets':ap,'b03e2_sha256':E2,'downloads':0})
        actual,port,pwd=a.instance(q.cache,e);req(actual==st,'persistent instance changed')
        def connect(name,auto):
            return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={name};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;UseFMTONLY=Yes;',autocommit=auto,timeout=10)
        for i in range(90):
            try:live=connect(st['database'],True);break
            except pyodbc.Error:time.sleep(2)
        req(live is not None,'SQL unavailable')
        c=live.cursor();req(tuple(c.execute("SELECT DB_NAME(),CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion'))").fetchone())==(st['database'],e['server_version']),'database/version')
        req(d.totals(c,old['counts'])==old['counts'] and d.schema_snapshot(a,c)==old['schema_after'],'certified live database changed')
        a.put(q.out/'prior.json',{'counts':old['counts'],'schema_equal':True,'capacity':capacity(a,q.cache,q.out,st,40*GIB)})
        # Load the exact certified Python modules and original archives, not source websites.
        sys.path.insert(0,str(root/R));sys.path.insert(0,str(root/P))
        import normalize_full_original_price_quarter as pn
        import normalize_registry_quarter as rn
        import verify_original_price_sql_quarter_daily_bounded as pv
        import verify_real_price_sql_day as pd
        import load_registry_sqlserver as rv
        import run_mimit_missing_sql_local as old_runner
        psrc,pa=paths['prezzi'];rsrc,ra=paths['anagrafica']
        pnorm=work/'prices.csv.gz';rnorm=work/'registry.csv.gz'
        pqa=q.out/'price_qa.json';rqa=q.out/'registry_qa.json'
        print('B03F0_NORMALIZE prices 2019Q1',flush=True)
        pn.create(psrc,pa['sha256'],pnorm,pqa,work/'price_exceptions.jsonl.gz')
        pq=read(pqa);expectedp=next(x for x in read(root/P/'processed/2015_2026_all_fuel_original_price_s06_qa.json')['full_original_source_quarter_evidence'] if x['year']==2019 and x['quarter']==1)
        old_runner.assert_source_reproducible(pq,expectedp,pa);req(pq['counts']['normalized_source_rows']==PN,'price certified rows')
        print('B03F0_NORMALIZE registry 2019Q1',flush=True)
        rn.emit(rsrc,ra['sha256'],rnorm,rqa,work/'registry_exceptions.jsonl.gz')
        rq=read(rqa);expectedr=next(x for x in read(root/R/'processed/2015_2026_historical_registry_s09_evidence.json')['full_original_SQL_evidence']['source_original_quarter_records'] if x['year']==2019 and x['quarter']==1)
        rc=rq['counts'];req(rq['source_archive_sha256']==expectedr['source_sha256'] and rq['normalized_csv_sha256']==expectedr['normalized_csv_sha256'] and rc['normalized_rows']==expectedr['normalized_sql_rows']==RN and rc['source_rows']==expectedr['source_rows'] and rc.get('recovered_rows',0)==expectedr['source_reconstructed_rows'] and rc.get('duplicate_exact_rows',0)==expectedr['source_identical_duplicate_rows'] and rc.get('quarantined_rows',0)==expectedr['unresolved_quarantine_rows'],'registry frozen source replay')
        pdir=work/'price_days';rdir=work/'registry_days';pdir.mkdir();rdir.mkdir()
        pp,pc,_=pv.source_spool(pnorm,pq,pdir);rp,rr,ids=rv.spool(rnorm,rq,rdir)
        req(len(pp)==len(rp)==90 and set(pp)==set(rp) and sum(pc.values())==PN and sum(rr.values())==RN,'quarter exact day census')
        status['raw_replay']='PASS'
        capacity(a,q.cache,q.out,st,30*GIB)
        # New temporary database on the existing engine; explicit file caps and a unique name.
        db='WDS_mimit_capacity_'+uuid.uuid4().hex;req(re.fullmatch(r'WDS_mimit_capacity_[0-9a-f]{32}',db) is not None and db!=st['database'],'pilot name')
        admin=connect('master',True);m=admin.cursor();req(m.execute('SELECT DB_ID(?)',db).fetchone()[0] is None,'pilot collision')
        m.execute("CREATE DATABASE ["+db+"] ON PRIMARY (NAME=N'"+db+"', FILENAME=N'/var/opt/mssql/data/"+db+".mdf', SIZE=64MB, MAXSIZE=20480MB, FILEGROWTH=128MB) LOG ON (NAME=N'"+db+"_log', FILENAME=N'/var/opt/mssql/data/"+db+".ldf', SIZE=64MB, MAXSIZE=8192MB, FILEGROWTH=128MB)")
        created=True;m.execute("ALTER DATABASE ["+db+"] SET RECOVERY SIMPLE")
        pilot=connect(db,False);cur=pilot.cursor();req(cur.execute('SELECT DB_NAME()').fetchone()[0]==db,'pilot connection guard')
        cur.execute('SET XACT_ABORT ON; SET NOCOUNT OFF; SET ANSI_NULLS ON; SET ANSI_PADDING ON; SET ANSI_WARNINGS ON; SET ARITHABORT ON; SET CONCAT_NULL_YIELDS_NULL ON; SET QUOTED_IDENTIFIER ON; SET NUMERIC_ROUNDABORT OFF')
        rv.setup(cur,ra['sha256'],ra['github_url']);pd.init(cur,pa['sha256'],pa['github_url'])
        cur.execute((root/DB/'schema/025_mimit_price_original_fuel_binary_key.sql').read_text(encoding='utf8'))
        cur.execute((root/DB/'schema/009_station_price_registry_view.sql').read_text(encoding='utf8'));pilot.commit()
        req(cur.execute("SELECT COUNT(*) FROM sys.key_constraints WHERE parent_object_id=OBJECT_ID('wds.station_fuel_prices') AND name='PK_wds_station_fuel_prices_source_binary'").fetchone()[0]==1,'binary price identity')
        req(cur.execute("SELECT max_length FROM sys.columns WHERE object_id=OBJECT_ID('wds.station_registry_snapshots') AND name='source_manager'").fetchone()[0]==-1,'manager preservation')
        rv.insert_rows(cur,'INSERT INTO wds.stations(station_id) VALUES (?)',[(v,) for v in sorted(ids)]);pilot.commit()
        rsql='INSERT INTO wds.station_registry_snapshots ('+','.join(rv.SQL_COLS)+') VALUES ('+','.join('?' for _ in rv.SQL_COLS)+')'
        psql='INSERT INTO wds.station_fuel_prices ('+','.join(pn.SQL_COLUMNS)+') VALUES ('+','.join('?' for _ in pn.SQL_COLUMNS)+')'
        first={'prices':0,'registry':0};joins={}
        for i,day in enumerate(sorted(pp),1):
            rvrows=rv.expected_for_day(rp[day]);pvrows=pv.load_day(pp[day])
            req(len(rvrows)==rr[day] and len(pvrows)==pc[day],'daily source rows')
            rv.insert_rows(cur,rsql,rvrows);rv.insert_rows(cur,psql,list(pvrows.values()))
            first['registry']+=rv.check_day(cur,day,rvrows);first['prices']+=pd.compare(cur,day,pvrows)
            ids_day={r[4] for r in rvrows};matched=sum(r[4] in ids_day for r in pvrows.values())
            got=tuple(cur.execute("SELECT COUNT_BIG(*),SUM(CONVERT(bigint,has_same_day_registry)) FROM wds.v_station_prices_with_registry WHERE snapshot_date=?",day).fetchone())
            req(got==(len(pvrows),matched),'same-day join '+day);joins[day]={'prices':got[0],'matched':got[1],'unmatched':got[0]-got[1]}
            pilot.commit()
            if i%5==0 or i==90:
                print('B03F0_LOAD',i,90,first,flush=True);capacity(a,q.cache,q.out,st,20*GIB)
        req(first=={'prices':PN,'registry':RN} and sum(v['unmatched'] for v in joins.values())==2160,'quarter load/join total')
        a.put(q.out/'load.json',{'first_exact':first,'days':joins,'total_unmatched':2160})
        uncompressed=footprint(cur);req([uncompressed[t]['rows'] for t in TABLES]==[PN,RN] and all(x['compression']=='NONE' for t in TABLES for x in uncompressed[t]['indexes']),'initial footprint')
        a.put(q.out/'uncompressed.json',uncompressed)
        for t in TABLES:
            capacity(a,q.cache,q.out,st,20*GIB);print('B03F0_PAGE_REBUILD',t,flush=True)
            cur.execute('ALTER INDEX ALL ON wds.['+t+'] REBUILD WITH (DATA_COMPRESSION=PAGE,MAXDOP=2)');pilot.commit()
        compressed=footprint(cur)
        req(all(x['compression']=='PAGE' for t in TABLES for x in compressed[t]['indexes']),'PAGE compression index coverage')
        a.put(q.out/'compressed.json',compressed)
        second={'prices':0,'registry':0}
        for i,day in enumerate(sorted(pp),1):
            # Exactly the certified guarded repeat load: already present day must equal every source field.
            rvrows=rv.expected_for_day(rp[day]);pvrows=pv.load_day(pp[day])
            second['registry']+=rv.check_day(cur,day,rvrows);second['prices']+=pd.compare(cur,day,pvrows)
            got=tuple(cur.execute("SELECT COUNT_BIG(*),SUM(CONVERT(bigint,has_same_day_registry)) FROM wds.v_station_prices_with_registry WHERE snapshot_date=?",day).fetchone())
            req(got==(joins[day]['prices'],joins[day]['matched']),'compressed join regression '+day);pilot.commit()
            if i%5==0 or i==90:
                print('B03F0_VERIFY_COMPRESSED',i,90,second,flush=True);capacity(a,q.cache,q.out,st,20*GIB)
        req(second==first and footprint(cur)==compressed,'compression exact replay and no new rows')
        req(cur.execute("SELECT COUNT_BIG(*) FROM sys.check_constraints WHERE is_not_trusted=1 OR is_disabled=1").fetchone()[0]==0 and cur.execute("SELECT COUNT_BIG(*) FROM sys.foreign_keys WHERE is_not_trusted=1 OR is_disabled=1").fetchone()[0]==0,'pilot trusted constraints')
        a.put(q.out/'verification.json',{'post_compression_exact':second,'new_rows_second':0,'same_day_joins_exact_twice':90,'trusted_constraints':True,'station_ids':len(ids)})
        # Measure a genuine compressed, checksum-protected pilot backup. No restore is claimed.
        capacity(a,q.cache,q.out,st,20*GIB);bak='/var/opt/mssql/data/'+db+'.bak'
        a.cmd('docker','exec',st['container_id'],'test','!','-e',bak)
        print('B03F0_BACKUP_TRIAL',flush=True)
        d.drain(m,"BACKUP DATABASE ["+db+"] TO DISK=N'"+bak+"' WITH COPY_ONLY,CHECKSUM,COMPRESSION,STATS=10")
        d.drain(m,"RESTORE VERIFYONLY FROM DISK=N'"+bak+"' WITH CHECKSUM")
        row=m.execute("SELECT TOP(1) s.type,s.is_copy_only,s.has_backup_checksums,s.is_damaged,s.compressed_backup_size FROM msdb.dbo.backupset s JOIN msdb.dbo.backupmediafamily b ON s.media_set_id=b.media_set_id WHERE s.database_name=? AND b.physical_device_name=? ORDER BY s.backup_set_id DESC",db,bak).fetchone()
        req(row is not None and tuple(row[:4])==('D',True,True,False),'pilot backup metadata')
        bbytes=int(a.cmd('docker','exec',st['container_id'],'stat','-c','%s',bak).decode().strip());bhash=a.cmd('docker','exec',st['container_id'],'sha256sum',bak).decode().split()[0]
        req(bbytes>0 and re.fullmatch(r'[0-9a-f]{64}',bhash) is not None,'pilot backup identity')
        est=projection(uncompressed,compressed);est['pilot_backup']={'bytes':bbytes,'sha256':bhash,'verifyonly_pass':True,'actual_restore_tested':False,'copy_only':True,'checksum':True};est['rough_history_backup_bytes']=round(bbytes*sum(FULL.values())/(PN+RN))
        est['planning_margin_fraction']=0.30;est['minimum_estimated_additional_live_bytes']=round(1.30*est['estimated_page_bytes']+20*GIB);est['minimum_estimated_live_plus_backup_bytes']=round(1.30*(est['estimated_page_bytes']+est['rough_history_backup_bytes'])+20*GIB)
        a.put(q.out/'projection.json',est);status['capacity_trial']='PASS'
    except Exception as exc:
        import traceback
        if pilot is not None:
            try:pilot.rollback()
            except Exception:pass
        err=str(exc).replace(pwd,'[REDACTED]') if pwd else str(exc);status['error']=err
        trace=traceback.format_exc();(q.out/'error.json').write_text(json.dumps({'error':err,'traceback':trace.replace(pwd,'[REDACTED]') if pwd else trace},indent=2),encoding='utf8');print('B03F0_FAIL',err,flush=True)
    finally:
        if pilot is not None:pilot.close()
        if created:
            try:
                req(re.fullmatch(r'WDS_mimit_capacity_[0-9a-f]{32}',db) is not None and db!=st['database'],'cleanup pilot identity')
                admin.cursor().execute('DROP DATABASE ['+db+']')
                req(admin.cursor().execute('SELECT DB_ID(?)',db).fetchone()[0] is None,'pilot cleanup');status['pilot_cleanup']='PASS'
            except Exception:status['pilot_cleanup']='FAIL';status['retained_pilot_name']=db
        if bak is not None:
            try:
                req(re.fullmatch(r'/var/opt/mssql/data/WDS_mimit_capacity_[0-9a-f]{32}\.bak',bak) is not None and bak.endswith('/'+db+'.bak'),'pilot backup cleanup identity')
                a.cmd('docker','exec',st['container_id'],'rm','-f','--',bak);a.cmd('docker','exec',st['container_id'],'test','!','-e',bak);status['pilot_backup_cleanup']='PASS'
            except Exception:status['pilot_backup_cleanup']='FAIL'
        if admin is not None:admin.close()
        if live is not None:
            try:
                c=live.cursor();req(d.totals(c,old['counts'])==old['counts'] and d.schema_snapshot(a,c)==old['schema_after'],'persistent regression')
                a.put(q.out/'after.json',{'counts':old['counts'],'schema_equal':True,'capacity':capacity(a,q.cache,q.out,st,0)})
                status['persistent_unchanged']='PASS'
            except Exception:status['persistent_unchanged']='FAIL'
            live.close()
        if locked:lock.rmdir()
    passed=all(status.get(k)=='PASS' for k in ('raw_replay','capacity_trial','pilot_cleanup','pilot_backup_cleanup','persistent_unchanged'))
    a_summary={'status':'PASS' if passed else 'FAIL','gates':status,'scope':'B03F0 capacity pilot only; B03E2 untouched, historical integration not yet authorized','physical_projection_not_guarantee':True}
    (q.out/'summary.json').write_text(json.dumps(a_summary,indent=2)+'\n',encoding='utf8')
    zpath=q.out/'WDS_B03F0_EVIDENCE.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(q.out.glob('*.json')):z.write(f,f.name)
    with zipfile.ZipFile(zpath) as z:req(z.testzip() is None,'evidence CRC')
    print('B03F0_EVIDENCE',zpath,sha(zpath),flush=True);print('B03F0_PASS' if passed else 'B03F0_FAIL',flush=True)
    if not passed:sys.exit(2)
if __name__=='__main__':main()
