#!/usr/bin/env python3
"""B03E2: bounded, restartable ACI stock and turnover import into certified B03E1."""
import argparse, csv, datetime as dt, gzip, hashlib, json, os, re, shutil, subprocess, sys, time, types, uuid, zipfile
from pathlib import Path
from collections import Counter
DB='01-data-collection/database/'
ACI='01-data-collection/electric-mobility/aci-fleet/'
AREF='47b0372e0b7a7c5b09d270a336394820ffbdd783'
ABLOB='aab765cb6dc9449ff0c98a41bb115709e1a055d3'
DREF='b811cf99e515528e635c8ea6280a862e5d8e966d'
DBLOB='334306dd295031f7bdbab07a12b39b3b9072052e'
E1EVID='45a65913a502a7f0a98fd3c6f2123084fa5f637d346392ecbc93cd84f8a1d584'
DEVID='1bed04c1a82a5ae3e4de26ecb882b959d4ee13d3742ff1616fcd60c1f0017f80'
ASSET_BLOB='f0f2c804b122936f4abb0825ace2f4d1cb7a8272'
STOCK_TAG='electric-mobility-aci-fleet-archive-20261129'
TURN_TAG='electric-mobility-aci-turnover-20261202'
SID='ELECTRIC_MOBILITY__ACI_FLEET'
ISTAT=SID+'_ISTAT_COMPARISON'
TURN='ELECTRIC_MOBILITY__ACI_TURNOVER'
AUTO=TURN+'_AUTOTREND'
IDS=(SID,ISTAT,TURN,AUTO)
IEA=('ELECTRIC_MOBILITY__GLOBAL_EV_TRENDS','ELECTRIC_MOBILITY__VEHICLE_AFFORDABILITY')
REG=[(SID,'electric-mobility','aci-fleet','https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/autoritratto/'),(ISTAT,'electric-mobility','aci-fleet/gap-recovery/istat-tax-paid','https://www.istat.it/it/files/2011/03/sommariostatistichestoriche1926-1985_pp201-300.pdf'),(TURN,'electric-mobility','aci-turnover','https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/autoritratto/'),(AUTO,'electric-mobility','aci-turnover-autotrend','https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/auto-trend/')]
ADD={'data_sources':4,'source_snapshots':112,'aci_snapshot_metadata':63,'aci_source_sheets':3969,'aci_source_rows':4194257,'aci_stock_matrix_rows':3135931,'vehicle_fleet':30485,'aci_turnover_source_rows':28197,'aci_turnover_observations':93031}
PRIOR_TOTAL=6262479;FINAL_TOTAL=13748528
GIB=1024**3
TURN_ROWS={'source_id':'varchar(64)','source_snapshot_sha256':'char(64)','member_sha256':'char(64)','member_path':'nvarchar(500)','sheet':'nvarchar(128)','row_no':'int','edition_year':'int','family':'varchar(40)','cells_json':'nvarchar(max)','payload_sha256':'char(64)'}
TURN_FACT={'source_id':'varchar(64)','source_snapshot_sha256':'char(64)','member_sha256':'char(64)','member_path':'nvarchar(500)','sheet':'nvarchar(128)','row_no':'int','column_no':'int','fact_id':'char(64)','edition_year':'int','period_year':'int','period_month':'int','metric':'varchar(40)','vehicle_category':'nvarchar(256)','geography_label':'nvarchar(256)','cause':'nvarchar(256)','cohort_label':'nvarchar(128)','fuel_label':'nvarchar(256)','engine_band':'nvarchar(128)','family':'varchar(40)','original_value':'nvarchar(128)','value':'bigint','quality_flag':'nvarchar(256)'}
REG_TYPES={'source_id':'varchar(64)','category':'varchar(64)','dataset_slug':'varchar(100)','official_url':'nvarchar(1000)'}
def req(ok,msg):
    if not ok: raise ValueError(msg)
def read(p):return json.loads(Path(p).read_bytes())
def helper(repo,ref,name,pin):
    raw=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',ref+':'+DB+name])
    req(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==pin,'helper blob '+name)
    m=types.ModuleType(name[:-3]);exec(compile(raw,name,'exec'),m.__dict__);return m
def evidence(a,p,pin,member):
    req(a.sha(p)==pin,'prior evidence pin '+str(p))
    with zipfile.ZipFile(p) as z:
        req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'evidence CRC/duplicates')
        req(json.loads(z.read('summary.json'))['status']=='PASS','prior status')
        return json.loads(z.read(member))
def stage(a,bare,ga,root):
    prefixes=(ACI,'01-data-collection/electric-mobility/ev-registrations/raw/monthly_ev_sales.csv')
    rows=[r for r in ga['files'] if r['path'].startswith(prefixes)]
    actual={}
    for x in a.git(bare,'ls-tree','-r','-z',a.BASE,'--',*prefixes).split(b'\0'):
        if x:
            meta,path=x.split(b'\t',1);mode,kind,h=meta.decode().split();req(kind=='blob' and mode in ('100644','100755'),'tree entry');actual[path.decode()]=h
    req(rows and actual=={r['path']:r['blob'] for r in rows},'frozen ACI tree identity')
    for r in rows:
        p=root/r['path'];req(not r['lfs_pointer'] and p.resolve().is_relative_to(root.resolve()),'unsafe source path')
        raw=a.git(bare,'cat-file','blob',r['blob']);req(a.blob(raw)==r['blob'] and len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256'],'source blob '+r['path'])
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);req(a.sha(p)==r['sha256'],'staged readback '+r['path'])
    return {'files':len(rows),'bytes':sum(r['bytes'] for r in rows)}
def assets(a,repo,cache):
    raw=a.git(repo,'cat-file','blob',ASSET_BLOB);req(a.blob(raw)==ASSET_BLOB,'asset inventory')
    rr=[r for r in json.loads(raw)['assets'] if r['tag']==TURN_TAG or (r['tag']==STOCK_TAG and 'WDS_ACI_SQL_PART_' not in r['name'])]
    req(len(rr)==7,'seven used ACI assets')
    ar={};proof=[]
    for r in rr:
        p=cache/'releases'/r['tag']/r['name'];identity={k:r[k] for k in ('tag','asset_id','name','bytes','sha256')}
        req(read(p.with_name(p.name+'.receipt.json'))['identity']==identity and p.stat().st_size==r['bytes'] and a.sha(p)==r['sha256'],'cached asset '+r['name'])
        ar[r['sha256']]=p;proof.append(identity)
    return ar,proof
def stream_hash(f):
    h=hashlib.sha256();n=0
    for b in iter(lambda:f.read(1024*1024),b''):
        h.update(b);n+=len(b)
    return h.hexdigest(),n
def decoded(p):
    op=gzip.open if p.suffix=='.gz' else open
    with op(p,'rb') as f:return stream_hash(f)
def records(p):
    op=gzip.open if p.suffix=='.gz' else open
    with op(p,'rt',encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f);req(r.fieldnames and len(set(r.fieldnames))==len(r.fieldnames),'CSV header '+p.name)
        for row in r:
            req(None not in row and all(v is not None for v in row.values()),'CSV width '+p.name);yield row
def zip_ok(z):req(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()),'ZIP integrity')
def stock_lineage(meta,archives):
    hits=[]
    for name,p in archives.items():
        rows=[r for r in meta if r['archive_name']==name]
        with zipfile.ZipFile(p) as z:
            zip_ok(z)
            for r in rows:
                with z.open(r['raw_file_path']) as f:h,n=stream_hash(f)
                req(h==r['snapshot_sha256'],'stock original snapshot '+r['raw_file_path'])
                hits.append({'source_id':r['source_id'],'sha256':h,'archive':name,'member':r['raw_file_path'],'bytes':n})
    req(len(hits)==63 and len({(x['source_id'],x['sha256']) for x in hits})==63,'stock snapshot lineage')
    return hits
def archive_hash_index(paths):
    by={}
    for p in paths:
        with zipfile.ZipFile(p) as z:
            zip_ok(z)
            for i in z.infolist():
                if i.is_dir():continue
                with z.open(i) as f:h,n=stream_hash(f)
                by.setdefault(h,[]).append({'archive':p.name,'member':i.filename,'bytes':n})
    return by
def as_prov(r):
    # The stock certificate uses archive!member and the original UTC timestamp.
    received=dt.datetime.fromisoformat(r['retrieved_utc']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat() if r['retrieved_utc'] else None
    return {'source_id':r['source_id'],'snapshot_sha256':r['snapshot_sha256'],'raw_file_path':r['archive_name']+'!'+r['raw_file_path'],'retrieved_at':received,'published_at':None}
def prepare(a,root,ar,out):
    base=root/ACI;pr=base/'processed';m=read(pr/'sql_candidate_manifest.json')
    req(m['counts']=={'sheets':3969,'snapshots':63,'facts':30485,'source_rows':4194257,'source_cells':26801148,'matrix_rows':3135931,'matrix_cells':15576021},'stock manifest census')
    h=a.module(base/'run_aci_sql_local.py')
    req(h.SID==SID and h.ISTAT==ISTAT,'stock source IDs')
    pmap={n:(pr/n if (pr/n).is_file() else ar[pin]) for n,pin in m['exports'].items()}
    archives={n:(base/'raw'/n if (base/'raw'/n).is_file() else ar[pin]) for n,pin in m['archives'].items()}
    for n,p in {**pmap,**archives}.items():req(a.sha(p)==(m['exports']|m['archives'])[n],'stock pin '+n)
    meta=list(records(pmap['aci_snapshots_final.csv']));sheets=list(records(pmap['aci_sheets.csv']));facts=list(records(pmap['aci_vehicle_fleet_final.csv']))
    req([len(meta),len(sheets),len(facts)]==[63,3969,30485],'stock metadata census')
    req(all(r['archive_sha256']==m['archives'][r['archive_name']] for r in meta),'stock metadata archive pins')
    lineage=stock_lineage(meta,archives)
    for r in sheets:r['source_id']=SID
    req(len({r['sheet_id'] for r in sheets})==3969 and sum(int(r['row_count']) for r in sheets)==4194257 and sum(int(r['cell_count']) for r in sheets)==26801148,'stock sheets')
    prov=[as_prov(r) for r in meta]
    req({r['source_id'] for r in prov}=={SID,ISTAT} and {r['source_id'] for r in facts}=={SID,ISTAT},'stock source scope')
    stock_keys={(r['source_id'],r['snapshot_sha256']) for r in prov};req({(r['source_id'],r['source_snapshot_sha256']) for r in sheets+facts}<=stock_keys,'stock snapshot links')
    req(len({(r['source_id'],r['fact_id']) for r in facts})==30485,'stock fact keys')
    for data,fields in [(meta,h.META),(sheets,h.SHEETS),(facts,h.FACT),(prov,h.PROV)]:
        for r in data:h.typed(r,fields)
    turn=read(base/'gap-recovery/final_20261202/s09_review.json')
    rel=read(base/'gap-recovery/final_20261202/release_evidence.json')
    names={r['name']:ar[r['sha256']] for r in rel['assets']}
    req(len(names)==4 and turn['facts']==93031 and turn['source_rows']==28197 and turn['snapshots']==49,'turnover certificate')
    hand=names['WDS_ACI_TURNOVER_FINAL_HANDOFF.zip']
    pins=read(base/'gap-recovery/turnover_candidate.json')['handoff']['members']
    with zipfile.ZipFile(hand) as z:
        zip_ok(z)
        for n,pin in pins.items():
            hits=[x for x in z.namelist() if x.rsplit('/',1)[-1]==n];req(len(hits)==1 and hashlib.sha256(z.read(hits[0])).hexdigest()==pin,'handoff member '+n)
    # Use the already certified frozen normalization, not an unreviewed parser.
    folder=out/'turnover';folder.mkdir()
    tmap={}
    with zipfile.ZipFile(names['WDS_ACI_TURNOVER_NORMALIZED_20261202.zip']) as z:
        zip_ok(z)
        for n,pin in turn['decoded_csv_sha256'].items():
            hits=[x for x in z.namelist() if x.rsplit('/',1)[-1]==n];req(len(hits)==1,'normalized member '+n)
            p=folder/n
            with z.open(hits[0]) as src,p.open('xb') as dst:shutil.copyfileobj(src,dst,1024*1024)
            req(decoded(p)[0]==pin,'normalized decoded pin '+n);tmap[n]=p
    ts=list(records(tmap['turnover_snapshots.csv']));tr=list(records(tmap['turnover_rows.csv.gz']));tf=list(records(tmap['turnover_facts.csv.gz']))
    req([len(ts),len(tr),len(tf)]==[49,28197,93031],'turnover exports census')
    # The canonical provenance CSV is required; alternatively use the explicit
    # archive metadata format already defined by the stock contract.
    if all(set(h.PROV)<=set(r) for r in ts):tp=[{k:r[k] for k in h.PROV} for r in ts]
    elif all(set(h.PROV)-{'published_at'}<=set(r) for r in ts) and all('published_at' not in r for r in ts):tp=[{**{k:r[k] for k in h.PROV if k!='published_at'},'published_at':None} for r in ts]
    elif all(set(h.META)<=set(r) for r in ts):tp=[as_prov(r) for r in ts]
    else:raise ValueError('unsupported certified turnover snapshot header '+repr(list(ts[0])))
    req({r['source_id'] for r in tp}=={TURN,AUTO} and {r['source_id'] for r in tf}=={TURN,AUTO} and {r['source_id'] for r in tr}=={TURN},'turnover source scope')
    index=archive_hash_index([names['WDS_ACI_POST_S09_20261202-162950.zip'],names['WDS_ACI_AUTOTREND_JAN2024_20261202.zip']])
    for r in tp:
        digest=r['snapshot_sha256'];req(digest in index,'turnover original SHA not in archives '+digest)
        lineage.append({'source_id':r['source_id'],'sha256':digest,'sql_raw_file_path':r['raw_file_path'],'members':index[digest]})
    req(len({(r['source_id'],r['snapshot_sha256']) for r in prov+tp})==112,'combined provenance key census')
    for data,fields in [(tp,h.PROV),(tr,TURN_ROWS),(tf,TURN_FACT)]:
        for r in data:h.typed(r,fields)
    native_keys={(r['source_id'],r['source_snapshot_sha256'],r['member_sha256'],r['sheet'],int(r['row_no'])) for r in tr}
    req(len(native_keys)==28197,'turnover native keys')
    workbook=[r for r in tf if r['family']!='autotrend']
    req(len(workbook)==82806 and all((r['source_id'],r['source_snapshot_sha256'],r['member_sha256'],r['sheet'],int(r['row_no'])) in native_keys for r in workbook),'turnover workbook row lineage')
    req(len({(r['source_id'],r['fact_id']) for r in tf})==93031,'turnover fact keys')
    req(len({(r['source_id'],r['source_snapshot_sha256'],r['member_sha256'],r['sheet'],int(r['row_no']),int(r['column_no'])) for r in tf})==93031,'turnover physical coordinates')
    snapshot_keys={(r['source_id'],r['snapshot_sha256']) for r in tp}
    req({(r['source_id'],r['source_snapshot_sha256']) for r in tr+tf}<=snapshot_keys,'turnover snapshot links')
    req(sum(len(json.loads(r['cells_json'])) for r in tr)==294195,'turnover native cells')
    pdf=[r for r in tf if r['family']=='autotrend'];annual={};monthly={}
    for r in pdf:
        k=tuple(r[x] for x in ('source_id','source_snapshot_sha256','edition_year','period_year','metric','vehicle_category'));mo=int(r['period_month']);v=int(r['value'])
        if mo==0: req(k not in annual,'duplicate annual Auto-Trend group');annual[k]=v
        else:
            mm=monthly.setdefault(k,{});req(mo not in mm,'duplicate monthly Auto-Trend group');mm[mo]=v
    complete={k:(v,sum(monthly[k].values())) for k,v in annual.items() if k in monthly and set(monthly[k])==set(range(1,13))}
    req(len(complete)==725 and all(x==y for x,y in complete.values()),'frozen Auto-Trend annual reconciliation')
    # Stream size only; no decompressed multi-million-row files are created.
    sizes={n:decoded(pmap[n])[1] for n in ('aci_source_rows.csv.gz','aci_matrix_rows.csv.gz')}
    a.put(out/'lineage.json',{'stock_and_turnover':lineage,'snapshot_count':112,'stock_frozen_exports':m['exports'],'turnover_decoded_exports':turn['decoded_csv_sha256'],'stock_original_reextraction':False,'turnover_original_reextraction':False,'decoded_large_csv_bytes':sizes})
    ember=root/'01-data-collection/electric-mobility/ev-registrations/raw/monthly_ev_sales.csv'
    req(a.sha(ember)==m['ember_sha256'],'Ember frozen source')
    flows={};months={}
    for r in records(ember):
        if r['Area']=='Italy' and r['Drivetrain']=='All drivetrains' and r['Date'][:4] in {str(y) for y in range(2019,2026)}:
            y=int(r['Date'][:4]);days=months.setdefault(y,set());req(r['Date'] not in days,'Ember duplicate month');days.add(r['Date']);flows[y]=flows.get(y,0)+int(r['Registrations'])
    req(len(flows)==7 and all(len(v)==12 for v in months.values()),'Ember annual source coverage')
    spec=[('data_sources',REG_TYPES,['source_id'],lambda:iter(dict(zip(REG_TYPES,x)) for x in REG),4),
          ('source_snapshots',h.PROV,['source_id','snapshot_sha256'],lambda:iter(prov+tp),112),
          ('aci_snapshot_metadata',h.META,['source_id','snapshot_sha256'],lambda:iter(meta),63),
          ('aci_source_sheets',h.SHEETS,['sheet_id'],lambda:iter(sheets),3969),
          ('aci_source_rows',h.ROWS,['sheet_id','row_no'],lambda:records(pmap['aci_source_rows.csv.gz']),4194257),
          ('aci_stock_matrix_rows',h.MATRIX,['sheet_id','row_no'],lambda:records(pmap['aci_matrix_rows.csv.gz']),3135931),
          ('vehicle_fleet',h.FACT,['source_id','fact_id'],lambda:iter(facts),30485),
          ('aci_turnover_source_rows',TURN_ROWS,['source_id','source_snapshot_sha256','member_sha256','sheet','row_no'],lambda:iter(tr),28197),
          ('aci_turnover_observations',TURN_FACT,['source_id','fact_id'],lambda:iter(tf),93031)]
    req({t:n for t,_,_,_,n in spec}==ADD,'load plan census')
    return h,spec,facts,flows,sum(sizes.values())
def scope_count(c,t):
    q='SELECT COUNT_BIG(*) FROM wds.['+t+']'
    return int(c.execute(q+' WHERE source_id IN (?,?,?,?)',*IDS).fetchone()[0]) if t in ('data_sources','source_snapshots') else int(c.execute(q).fetchone()[0])
def prior_shared(c,t,exclude):
    cols=[r[0] for r in c.execute("SELECT name FROM sys.columns WHERE object_id=OBJECT_ID('wds.'+?) ORDER BY column_id",t)]
    names=','.join('['+x+']' for x in cols);h=hashlib.sha256()
    for r in c.execute('SELECT '+names+' FROM wds.['+t+'] WHERE source_id NOT IN ('+','.join('?' for _ in exclude)+') ORDER BY '+names,*exclude):
        h.update((json.dumps(list(r),default=str,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    return h.hexdigest()
def table_fingerprint(c,t,schema):
    cols=[r['col'] for r in schema['columns'] if r['name']==t]
    keys=[r['column_name'] for r in sorted((r for r in schema['keys'] if r['table_name']==t and r['is_primary_key'] and r['key_ordinal']>0),key=lambda r:r['key_ordinal'])]
    req(cols and keys,'missing fingerprint metadata '+t)
    names=','.join('['+x+']' for x in cols);order=','.join('['+x+']' for x in keys);h=hashlib.sha256()
    for r in c.execute('SELECT '+names+' FROM wds.['+t+'] ORDER BY '+order):h.update((json.dumps(list(r),default=str,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    return h.hexdigest()
def capacity(a,cache,out,st,minimum):
    host=shutil.disk_usage(cache).free;output=shutil.disk_usage(out).free
    df=a.cmd('docker','exec',st['container_id'],'df','-Pk','/var/opt/mssql').decode('utf-8').strip().splitlines()[-1].split()
    docker=int(df[3])*1024
    req(min(host,output,docker)>=minimum,'capacity guard host/out/docker GiB '+repr([round(x/GIB,2) for x in (host,output,docker)])+' required '+str(round(minimum/GIB,2)))
    return {'host_free':host,'out_free':output,'docker_free':docker,'required':minimum}
def station_capacity(a,c):
    # Diagnostic for B03F: measured current daily footprint, not a validated historical sizing model.
    q="SELECT OBJECT_NAME(object_id) AS table_name,SUM(CASE WHEN index_id IN (0,1) THEN row_count ELSE 0 END) AS row_count,SUM(reserved_page_count)*8192 AS reserved_bytes,SUM(used_page_count)*8192 AS used_bytes FROM sys.dm_db_partition_stats WHERE object_id IN (OBJECT_ID('wds.station_fuel_prices'),OBJECT_ID('wds.station_registry_snapshots'),OBJECT_ID('wds.stations')) GROUP BY object_id ORDER BY table_name"
    return a.qrows(c,q)
def checkpoint(a,d,c,st,cache,out,current,old):
    marker=cache/'b03e2_checkpoint.json'
    if marker.is_file():
        proof=read(marker)
        req(proof['e1_evidence_sha256']==E1EVID and proof['database']==st['database'] and proof['container_id']==st['container_id'] and proof['status']=='PASS' and proof['backup_checksums'] and proof['verifyonly_pass'] and proof['copy_only'],'checkpoint identity')
        inside=proof['inside'];dest=Path(proof['host_copy'])
        req(re.fullmatch(r'/var/opt/mssql/data/wds_b03e1_checkpoint_[0-9a-f]{32}\.bak',inside) is not None and dest.parent==cache/'checkpoints' and dest.name==inside.rsplit('/',1)[-1],'unsafe checkpoint path')
        req(dest.stat().st_size==proof['bytes'] and a.sha(dest)==proof['sha256'],'checkpoint host copy')
        req(a.cmd('docker','exec',st['container_id'],'sha256sum',inside).decode().split()[0]==proof['sha256'],'checkpoint container copy')
    else:
        req(current==old['counts'],'partial ACI state without verified checkpoint')
        db=st['database'];req(re.fullmatch(r'WDS_build_[0-9a-f]{16}',db),'checkpoint database')
        name='wds_b03e1_checkpoint_'+uuid.uuid4().hex+'.bak';inside='/var/opt/mssql/data/'+name
        dest=cache/'checkpoints'/name;dest.parent.mkdir(exist_ok=True)
        a.cmd('docker','exec',st['container_id'],'test','!','-e',inside)
        d.drain(c,"BACKUP DATABASE ["+db+"] TO DISK=N'"+inside+"' WITH COPY_ONLY,CHECKSUM,COMPRESSION,STATS=10")
        d.drain(c,"RESTORE VERIFYONLY FROM DISK=N'"+inside+"' WITH CHECKSUM")
        row=c.execute("SELECT TOP(1) s.type,s.is_copy_only,s.has_backup_checksums,s.is_damaged,s.compressed_backup_size FROM msdb.dbo.backupset s JOIN msdb.dbo.backupmediafamily m ON s.media_set_id=m.media_set_id WHERE s.database_name=? AND m.physical_device_name=? ORDER BY s.backup_set_id DESC",db,inside).fetchone()
        req(row is not None and tuple(row[:4])==('D',True,True,False),'backup metadata')
        digest=a.cmd('docker','exec',st['container_id'],'sha256sum',inside).decode().split()[0];size=int(a.cmd('docker','exec',st['container_id'],'stat','-c','%s',inside).decode().strip())
        a.cmd('docker','cp',st['container_id']+':'+inside,str(dest))
        req(dest.stat().st_size==size and a.sha(dest)==digest,'checkpoint copied hash')
        proof={'status':'PASS','database':db,'container_id':st['container_id'],'e1_evidence_sha256':E1EVID,'inside':inside,'host_copy':str(dest),'bytes':size,'sha256':digest,'backup_checksums':True,'copy_only':True,'verifyonly_pass':True,'actual_restore_tested':False}
        tmp=marker.with_suffix('.tmp');a.put(tmp,proof);tmp.replace(marker)
    a.put(out/'checkpoint.json',proof);print('B03E2_CHECKPOINT_PASS',proof['bytes'],proof['sha256'],flush=True)
def stream_load(h,c,con,t,fields,keys,factory,n,guard):
    table='wds.['+t+']';cols=','.join('['+k+']' for k in fields);join=' AND '.join('t.['+k+']=s.['+k+']' for k in keys)
    schema=','.join("["+k+"] "+v+" '$."+k+"'" for k,v in fields.items())
    keycols=','.join('['+k+']' for k in keys)
    projection=lambda alias:','.join('CONVERT(varbinary(max),'+alias+'.['+k+'])' if 'char' in typ else alias+'.['+k+']' for k,typ in fields.items())
    c.execute('DROP TABLE IF EXISTS #aci_batch');c.execute('SELECT TOP(0) '+cols+' INTO #aci_batch FROM '+table)
    sql=("SET NOCOUNT ON; DELETE FROM #aci_batch; INSERT INTO #aci_batch ("+cols+") SELECT "+cols+" FROM OPENJSON(CAST(? AS nvarchar(max))) WITH ("+schema+"); "
         "IF EXISTS(SELECT 1 FROM #aci_batch GROUP BY "+keycols+" HAVING COUNT_BIG(*)>1) THROW 51000,'ACI duplicate batch key',1; "
         "INSERT INTO "+table+" ("+cols+") SELECT "+','.join('s.['+k+']' for k in fields)+" FROM #aci_batch s WHERE NOT EXISTS(SELECT 1 FROM "+table+" t WHERE "+join+"); "
         "DECLARE @added bigint=@@ROWCOUNT; IF EXISTS(SELECT "+projection('s')+" FROM #aci_batch s EXCEPT SELECT "+projection('t')+" FROM "+table+" t JOIN #aci_batch s ON "+join+") THROW 51000,'ACI exact-row mismatch',1; SELECT @added,(SELECT COUNT_BIG(*) FROM #aci_batch);")
    start=scope_count(c,t);req(0<=start<=n,'partial table exceeds scope '+t);con.commit()
    results=[]
    for pass_no in (1,2):
        seen=added=0
        for batch in h.batches(factory(),fields,n=2000):
            c.execute(sql,json.dumps(batch,ensure_ascii=False,separators=(',',':')))
            delta,staged=map(int,c.fetchone());req(staged==len(batch) and 0<=delta<=staged,'batch census '+t)
            added+=delta;seen+=len(batch);con.commit()
            if seen%100000==0 or seen==n:
                print('B03E2_PROGRESS',t,pass_no,seen,'inserted',added,flush=True);guard()
        req(seen==n and scope_count(c,t)==n and added==(n-start if pass_no==1 else 0),'table census/idempotence '+t);con.commit()
        results.append(added)
    c.execute('DROP TABLE #aci_batch');con.commit()
    print('B03E2_TABLE_PASS',t,*results,flush=True)
    return {'prior_rows':start,'first_inserted':results[0],'second_inserted':results[1],'exact_all_fields_twice':True,'expected':n}
def checks(c,facts,flows,ember_hash):
    want={'source_cells':26801148,'matrix_cells':15576021,'fact_lineage':30485,'sheet_lineage_mismatch':0,'source_row_payload_mismatch':0,'matrix_counts_mismatch':0,'turnover_clean':92777,'turnover_pdf':10225,'turnover_native_cells':294195,'turnover_row_lineage':82806,'turnover_payload_mismatch':0}
    queries={'source_cells':'SELECT COUNT_BIG(*) FROM wds.v_aci_source_cells',
             'matrix_cells':'SELECT COUNT_BIG(*) FROM wds.v_aci_fleet_matrix_cells',
             'fact_lineage':'SELECT COUNT_BIG(*) FROM wds.vehicle_fleet f JOIN wds.source_snapshots s ON f.source_id=s.source_id AND f.source_snapshot_sha256=s.snapshot_sha256',
             'sheet_lineage_mismatch':'SELECT COUNT_BIG(*) FROM wds.vehicle_fleet f JOIN wds.aci_source_sheets s ON f.source_sheet_id=s.sheet_id WHERE f.source_id<>s.source_id OR f.source_snapshot_sha256<>s.source_snapshot_sha256',
             'source_row_payload_mismatch':"SELECT COUNT_BIG(*) FROM wds.aci_source_rows WHERE payload_sha256<>LOWER(CONVERT(char(64),HASHBYTES('SHA2_256',CONVERT(varbinary(max),cells_json)),2))",
             'matrix_counts_mismatch':"SELECT COUNT_BIG(*) FROM wds.aci_stock_matrix_rows m CROSS APPLY(SELECT COUNT(*) AS n,COUNT(TRY_CONVERT(bigint,JSON_VALUE(j.value,'$[3]'))) AS nn FROM OPENJSON(m.measures_json) j) q WHERE q.n<>m.measure_count OR q.nn<>m.numeric_count",
             'turnover_clean':'SELECT COUNT_BIG(*) FROM wds.v_aci_turnover_counts',
             'turnover_pdf':'SELECT COUNT_BIG(*) FROM wds.v_aci_autotrend_national',
             'turnover_native_cells':'SELECT COUNT_BIG(*) FROM wds.aci_turnover_source_rows r CROSS APPLY OPENJSON(r.cells_json) j',
             'turnover_row_lineage':"SELECT COUNT_BIG(*) FROM wds.aci_turnover_observations f JOIN wds.aci_turnover_source_rows r ON f.source_id=r.source_id AND f.source_snapshot_sha256=r.source_snapshot_sha256 AND f.member_sha256=r.member_sha256 AND f.sheet=r.sheet AND f.row_no=r.row_no WHERE f.family<>'autotrend'",
             'turnover_payload_mismatch':"SELECT COUNT_BIG(*) FROM wds.aci_turnover_source_rows WHERE payload_sha256<>LOWER(CONVERT(char(64),HASHBYTES('SHA2_256',CONVERT(varbinary(max),cells_json)),2))"}
    actual={}
    for k,q in queries.items():
        actual[k]=int(c.execute(q).fetchone()[0]);req(actual[k]==want[k],'ACI SQL check '+k+' '+str(actual[k]));print('B03E2_CHECK_PASS',k,actual[k],flush=True)
    expected={(int(r['period_start_year']),int(r['value'])) for r in facts if r['stock_basis']=='owner' and r['geography_level']=='national' and r['vehicle_category'].strip().upper()=='AUTOVETTURE' and r['fuel_label'].strip().upper()=='TOTALE' and r['cell_state']=='numeric'}
    got={tuple(r) for r in c.execute("SELECT observation_year,vehicle_count FROM wds.v_aci_national_passenger_stock WHERE stock_basis='owner' AND UPPER(LTRIM(RTRIM(fuel_label)))='TOTALE'")}
    hist={(int(r['period_start_year']),int(r['value'])) for r in facts if r['stock_basis']=='historical_as_reported' and r['geography_level']=='national' and r['vehicle_category']=='AUTOVETTURE' and r['cell_state']=='numeric'}
    req(got==expected and len(got)==24 and len(got&hist)==10,'stock analytical totals')
    actual['national_stock_totals']=24;actual['historical_stock_overlaps']=10
    q="WITH e AS (SELECT YEAR(source_date) AS y,SUM(registrations) AS n FROM wds.ev_registrations WHERE source_id='ELECTRIC_MOBILITY__EV_REGISTRATIONS' AND source_snapshot_sha256=? AND area='Italy' AND drivetrain='All drivetrains' AND frequency='Monthly' AND YEAR(source_date) BETWEEN 2019 AND 2025 GROUP BY YEAR(source_date) HAVING COUNT_BIG(*)=12 AND COUNT(registrations)=12) SELECT v.observation_year,v.vehicle_count,e.n FROM wds.v_aci_national_passenger_stock v JOIN e ON v.observation_year=e.y WHERE v.stock_basis='owner' AND UPPER(LTRIM(RTRIM(v.fuel_label)))='TOTALE'"
    pairs={tuple(r) for r in c.execute(q,ember_hash)}
    req(pairs=={(y,n,flows[y]) for y,n in expected if y in flows} and len(pairs)==7,'actual integrated Ember join')
    actual['ember_stock_flow_pairs']=sorted(pairs)
    months={}
    for metric,category,year,month in c.execute("SELECT DISTINCT metric,vehicle_category,period_year,period_month FROM wds.v_aci_autotrend_national WHERE period_month BETWEEN 1 AND 12"):
        months.setdefault((metric,category),set()).add((year,month))
    calendar={(y,m) for y in range(2000,2027) for m in range(1,13) if (y,m)<=(2026,10)}
    req(len(months)==25 and all(v==calendar for v in months.values()),'Auto-Trend monthly coverage')
    actual['autotrend_series']=25;actual['autotrend_months']=322
    annual=c.execute("WITH g AS (SELECT source_id,source_snapshot_sha256,edition_year,period_year,metric,vehicle_category,SUM(CASE WHEN period_month=0 THEN 1 ELSE 0 END) AS annual_n,MAX(CASE WHEN period_month=0 THEN value END) AS annual_value,COUNT(DISTINCT CASE WHEN period_month BETWEEN 1 AND 12 THEN period_month END) AS months_n,SUM(CASE WHEN period_month BETWEEN 1 AND 12 THEN value ELSE 0 END) AS monthly_sum FROM wds.v_aci_autotrend_national GROUP BY source_id,source_snapshot_sha256,edition_year,period_year,metric,vehicle_category) SELECT COUNT_BIG(*),SUM(CASE WHEN annual_value<>monthly_sum THEN 1 ELSE 0 END) FROM g WHERE annual_n=1 AND months_n=12").fetchone()
    req(tuple(annual)==(725,0),'Auto-Trend SQL annual reconciliation');actual['autotrend_annual_checks']=725
    return actual
def self_test():
    req(sum(ADD.values())==7486049 and PRIOR_TOTAL+sum(ADD.values())==FINAL_TOTAL,'census arithmetic')
    req(len(IDS)==4 and len(set(IDS))==4 and len(REG)==4,'source IDs')
    req(len(TURN_ROWS)==10 and len(TURN_FACT)==22 and len(REG_TYPES)==4,'typed schema fields')
    req(len({(x[0],x[1]) for x in REG})==4,'registry')
    row={'source_id':SID,'snapshot_sha256':'a'*64,'archive_name':'x.zip','raw_file_path':'raw/x','retrieved_utc':'2026-12-05T12:00:00+01:00'}
    req(as_prov(row)['retrieved_at']=='2026-12-05T11:00:00' and as_prov(row)['raw_file_path']=='x.zip!raw/x','provenance fixture')
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'sample.zip';payload=b'raw\r\n\x00'
        with zipfile.ZipFile(p,'w') as z:z.writestr('raw/x',payload)
        idx=archive_hash_index([p]);req(idx[hashlib.sha256(payload).hexdigest()][0]['member']=='raw/x','ZIP member fixture')
        f=Path(td)/'data.csv.gz'
        with gzip.open(f,'wb') as g:g.write(b'id,value\n1,2\n')
        req(list(records(f))==[{'id':'1','value':'2'}] and decoded(f)[1]==len(b'id,value\n1,2\n'),'stream fixture')
    class Mock:
        def __init__(self):self.rows={1:{'id':1,'value':'old'}};self.result=None;self.commits=0
        def execute(self,q,*args):
            if q.startswith('SELECT COUNT_BIG(*) FROM wds.'):self.result=(len(self.rows),)
            elif q.startswith('SET NOCOUNT ON;'):
                rows=json.loads(args[0]);added=0
                for row in rows:
                    k=row['id']
                    if k in self.rows:req(self.rows[k]==row,'mock exact mismatch')
                    else:self.rows[k]=row;added+=1
                self.result=(added,len(rows))
            return self
        def fetchone(self):return self.result
        def commit(self):self.commits+=1
    class H:
        @staticmethod
        def batches(factory,fields,n):yield list(factory)
    cur=Mock();fac=lambda:iter([{'id':1,'value':'old'},{'id':2,'value':'new'}]);fields={'id':'int','value':'nvarchar(10)'}
    result=stream_load(H,cur,cur,'fixture',fields,['id'],fac,2,lambda:None)
    req(result['first_inserted']==1 and result['second_inserted']==0 and result['prior_rows']==1,'partial resume fixture')
    try:stream_load(H,cur,cur,'fixture',fields,['id'],lambda:iter([{'id':1,'value':'changed'},{'id':2,'value':'new'}]),2,lambda:None)
    except ValueError:pass
    else:raise AssertionError('mutated existing row accepted')
    print('B03E2_SELF_TEST_PASS',flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('repo','cache','b02','b03d','b03e1','out'):p.add_argument('--'+n,type=Path)
    p.add_argument('--self-test',action='store_true');q=p.parse_args();self_test()
    if q.self_test:return
    req(all((q.repo,q.cache,q.b02,q.b03d,q.b03e1,q.out)) and not q.out.exists(),'fresh out and exact inputs')
    q.out.mkdir(parents=True);lock=q.cache/'b03_lock';locked=False;pwd=None;status={};con=admin=None
    try:
        import pyodbc
        pyodbc.pooling=False;csv.field_size_limit(20_000_000)
        req(sys.version_info[:2]==(3,11) and pyodbc.version=='5.5.0','dependency versions')
        a=helper(q.repo,AREF,'build_integrated_a.py',ABLOB);d=helper(q.repo,DREF,'build_integrated_d.py',DBLOB)
        lock.mkdir();locked=True
        e,_,ga=a.load_evidence(q.b02);old=evidence(a,q.b03e1,E1EVID,'final_census.json');st=evidence(a,q.b03e1,E1EVID,'instance.json')
        policy=evidence(a,q.b03d,DEVID,'final_census.json')
        req(old['counts']==old['expected'] and len(old['counts'])==64 and sum(old['counts'].values())==PRIOR_TOTAL and old['schema_after']==policy['schema_after'],'certified prior census/schema')
        req(st==a.read(q.cache/'b03_instance.json') and all(old['counts'][t]==0 for t in ADD if t not in ('data_sources','source_snapshots')),'prior identity/ACI empty')
        bare=q.cache/'git_objects';req(a.oid(bare,'refs/wds/base')==a.BASE,'frozen Git cache')
        root=q.out/'staged';inp=stage(a,bare,ga,root);ar,ap=assets(a,q.repo,q.cache)
        a.put(q.out/'inputs.json',{'git':inp,'release_assets':ap,'b03e1_sha256':E1EVID,'b03d_sha256':DEVID,'downloads':0})
        h,spec,facts,flows,decoded_bytes=prepare(a,root,ar,q.out);status['originals_and_exports']='PASS'
        actual,port,pwd=a.instance(q.cache,e);req(actual==st,'persistent instance changed')
        def connect(auto):
            return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={st["database"]};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;',autocommit=auto,timeout=10)
        for i in range(90):
            try:admin=connect(True);break
            except pyodbc.Error:time.sleep(2)
        req(admin is not None,'SQL unavailable');c=admin.cursor()
        req(tuple(c.execute("SELECT DB_NAME(),CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion')),recovery_model_desc FROM sys.databases WHERE database_id=DB_ID()").fetchone())==(st['database'],e['server_version'],'SIMPLE'),'database/version/recovery model')
        schema=d.schema_snapshot(a,c);req(schema==old['schema_after'] and schema['untrusted'][0]['n']==0,'B03E1 schema')
        current=d.totals(c,old['counts'])
        for t,n in old['counts'].items():
            req(current[t]==n+(scope_count(c,t) if t in ADD else 0) and current[t]<=n+ADD.get(t,0),'prior/partial census '+t)
        req({t:prior_shared(c,t,IDS+IEA) for t in ('data_sources','source_snapshots')}==old['prior_shared_sha256'],'pre-IEA shared provenance regression')
        shared={t:prior_shared(c,t,IDS) for t in ('data_sources','source_snapshots')}
        pf=policy['passes'][1]['policy_sha256'];req({t:d.fingerprint(c,t,True) for t in pf}==pf,'policy content regression')
        iea={t:table_fingerprint(c,t,schema) for t in old['counts'] if t.startswith('iea_')}
        # Explicit conservative sizing heuristic; actual remaining capacity monitored throughout.
        required=max(30*GIB,8*decoded_bytes+12*GIB)
        cap=capacity(a,q.cache,q.out,st,required);cap['decoded_large_csv_bytes']=decoded_bytes
        cap['database_files']=a.qrows(c,"SELECT name,type_desc,size*8 AS allocated_kib,FILEPROPERTY(name,'SpaceUsed')*8 AS used_kib FROM sys.database_files")
        cap['station_daily_footprint']=station_capacity(a,c)
        a.put(q.out/'capacity_before.json',cap);print('B03E2_CAPACITY_PASS',json.dumps(cap,default=str),flush=True)
        checkpoint(a,d,c,st,q.cache,q.out,current,old);status['checkpoint']='PASS'
        a.put(q.out/'prior_census.json',{'counts':current,'certified':old['counts'],'non_aci_shared_sha256':shared,'iea_sha256':iea,'policy_sha256':pf})
        con=connect(False);cur=con.cursor();cur.execute('SET XACT_ABORT ON');cur.execute('SET NOCOUNT ON');con.commit()
        def guard():capacity(a,q.cache,q.out,st,10*GIB)
        proof={}
        for t,fields,keys,factory,n in spec:
            guard();proof[t]=stream_load(h,cur,con,t,fields,keys,factory,n,guard);a.put(q.out/'load_progress.json',proof)
            # SIMPLE recovery; request checkpoint after each fully verified table.
            c.execute('CHECKPOINT');guard()
        status['tables']='PASS'
        manifest=read(root/ACI/'processed/sql_candidate_manifest.json')
        result=checks(c,facts,flows,manifest['ember_sha256']);a.put(q.out/'aci_checks.json',result)
        counts=d.totals(c,old['counts']);want={t:n+ADD.get(t,0) for t,n in old['counts'].items()}
        req(counts==want and sum(counts.values())==FINAL_TOTAL,'global census')
        req(all(v['second_inserted']==0 for v in proof.values()) and sum(v['first_inserted']+v['prior_rows'] for v in proof.values())==sum(ADD.values()),'insert census')
        req(d.schema_snapshot(a,c)==schema and {t:prior_shared(c,t,IDS) for t in shared}==shared,'schema/prior provenance regression')
        req({t:d.fingerprint(c,t,True) for t in pf}==pf and {t:table_fingerprint(c,t,schema) for t in iea}==iea,'previous policy/IEA content regression')
        a.put(q.out/'final_census.json',{'counts':counts,'expected':want,'schema_after':schema,'prior_shared_sha256':shared,'iea_sha256':iea,'policy_sha256':pf,'database_files':a.qrows(c,"SELECT name,type_desc,size*8 AS allocated_kib,FILEPROPERTY(name,'SpaceUsed')*8 AS used_kib FROM sys.database_files"),'capacity_after':capacity(a,q.cache,q.out,st,10*GIB),'station_daily_footprint':station_capacity(a,c)})
        a.put(q.out/'instance.json',st);status['integration']='PASS'
    except Exception as exc:
        import traceback
        if con is not None:
            try:con.rollback()
            except Exception:status['rollback_error']='inspect SQL state before retry'
        err=str(exc).replace(pwd,'[REDACTED]') if pwd else str(exc);status['error']=err
        trace=traceback.format_exc();(q.out/'error.json').write_text(json.dumps({'error':err,'traceback':trace.replace(pwd,'[REDACTED]') if pwd else trace},indent=2),encoding='utf-8')
        print('B03E2_FAIL',err,flush=True)
    finally:
        if con is not None:con.close()
        if admin is not None:admin.close()
        if locked:lock.rmdir()
    passed=status.get('integration')=='PASS'
    (q.out/'summary.json').write_text(json.dumps({'status':'PASS' if passed else 'PARTIAL','gates':status,'scope':'B03E2 frozen ACI stock and turnover; raw extraction replay, MIMIT historical, B04-B06 open','partial_batch_commits_possible':True},indent=2)+'\n',encoding='utf-8')
    zpath=q.out/'WDS_B03E2_EVIDENCE.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(q.out.glob('*.json')):z.write(f,f.name)
    with zipfile.ZipFile(zpath) as z:req(z.testzip() is None,'evidence CRC')
    print('B03E2_EVIDENCE',zpath,hashlib.sha256(zpath.read_bytes()).hexdigest(),flush=True)
    print('B03E2_PASS' if passed else 'B03E2_PARTIAL',flush=True)
    if not passed:sys.exit(2)
if __name__=='__main__':main()
