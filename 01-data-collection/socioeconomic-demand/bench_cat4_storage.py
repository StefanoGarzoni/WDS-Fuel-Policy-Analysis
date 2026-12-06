#!/usr/bin/env python3
"""Bounded native Eurostat storage benchmark; isolated disposable SQL Server only."""
import argparse, collections, gzip, hashlib, io, itertools, json, os, re, secrets, sqlite3, subprocess, time, zipfile
from decimal import Decimal
from pathlib import Path
PINS={'macro':('WDS_CAT4_EUROSTAT_MACRO_20261205-160358_EVIDENCE.zip','55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1'),'traffic':('WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip','629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b'),'delta':('WDS_CAT4_TRAFFIC_TOURISM_R2_20261206-094832_EVIDENCE.zip','e256ab420da9ab89525ff8f47795e4f5a005259f45e1f2daca0738bbf29faee9')}
CODES=set('nama_10r_2hhinc prc_hicp_midx prc_hicp_manr prc_hicp_mmor prc_hicp_mv12r prc_hicp_minr road_go_ta_tott road_go_tq_tott tour_occ_arm tour_occ_nim tour_occ_nin2m'.split())
TOKEN=re.compile(rb'(:|[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)(?:\s+\S+(?:\s+\S+)*)?\Z')
LAYOUTS=('dense','hybrid','rle')
IMAGE='mcr.microsoft.com/mssql/server:2022-latest'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def token(b):
    m=TOKEN.fullmatch(b.strip());require(m is not None and len(b)<=128,'native token');return m[1]!=b':'
def sample(downloads):
    picked={};source_counts={}
    for name,pin in PINS.values():
        p=downloads/name;require(digest(p)==pin,'archive pin '+name)
        with zipfile.ZipFile(p) as z:
            m=json.loads(z.read('manifest.json'));require(m['receipts']==json.loads(z.read('receipts.json')),'receipt manifest')
            for r in m['receipts'].values():
                code=r.get('code') or r.get('family','').removeprefix('eurostat_')
                if r['status']!='OK' or r['kind'] not in ('data','tsv') or code not in CODES:continue
                require(code not in picked,'duplicate flow');raw=z.read(r['path']);require(sha(raw)==r['sha256'] and len(raw)==r['size_bytes'],'raw pin');groups=collections.defaultdict(list);counts=collections.Counter();series_count=0
                with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
                    h=f.readline().rstrip(b'\r\n').split(b'\t');names,sep,axis=h[0].partition(b'\\');dims=names.decode('utf-8-sig').split(',');periods=[t.strip().decode() for t in h[1:]];require(sep and axis.upper()==b'TIME_PERIOD' and periods and len(set(periods))==len(periods),'axis');geo=dims.index('geo');keys=set()
                    for row,line in enumerate(f,2):
                        k,sep,cells=line.rstrip(b'\r\n').partition(b'\t');parts=k.decode().split(',');require(sep and len(parts)==len(dims) and k not in keys,'native key');keys.add(k);series_count+=1;g=parts[geo] if parts[geo] in ('IT','DE','FR','ES') else 'OTHER';counts[g]+=1;rank=sha(code.encode()+b'\0'+k);limit=64 if g=='OTHER' else 32;a=groups[g]
                        if len(a)<limit or rank>a[0][0]:
                            # Keep lexicographically largest deterministic SHA ranks.
                            a.append((rank,row,k,cells,parts[geo]));a.sort(key=lambda x:x[0]);del a[:-limit]
                require(series_count==r['profile']['series'],'source series census');selected=[]
                for g,a in sorted(groups.items()):
                    for rank,row,k,cells,geo in a:
                        v=cells.split(b'\t');require(len(v)==len(periods),'row width');selected.append((k,row,geo,v))
                picked[code]=(periods,sorted(selected),r['sha256'],dims);source_counts[code]=dict(counts)
    require(set(picked)==CODES,'flow inventory');series=[];axes=[];dense=[];hybrid=[];rle=[];flow_meta={};sid=0
    for fid,(code,(periods,selected,pin,dims)) in enumerate(sorted(picked.items()),1):
        axes.extend((fid,i,t) for i,t in enumerate(periods,1));flow_meta[code]={'flow_id':fid,'raw_sha256':pin,'dimensions':dims,'source_strata':source_counts[code],'series':len(selected),'positions':len(selected)*len(periods)}
        for k,row,geo,values in selected:
            sid+=1;series.append((sid,fid,geo,k.decode(),row));flags=[int(token(v)) for v in values]
            dense.extend((sid,i,v,n) for i,(v,n) in enumerate(zip(values,flags),1))
            start=1
            for (v,n),group in itertools.groupby(zip(values,flags)):
                count=len(list(group));end=start+count-1;rle.append((sid,start,end,v,n))
                if n:hybrid.extend((sid,i,i,v,n) for i in range(start,end+1))
                else:hybrid.append((sid,start,end,v,n))
                start=end+1
    require(dense and len(dense)<=1500000,'bounded benchmark cap');return series,axes,dict(dense=dense,hybrid=hybrid,rle=rle),flow_meta

def expected_hash(rows):
    h=hashlib.sha256();n=0
    for sid,pos,raw,num in rows:
        h.update(f'{sid},{pos},{int(num)},{bytes(raw).hex()}\n'.encode());n+=1
    return {'rows':n,'sha256':h.hexdigest()}
def queries(name):
    if name=='dense':base='SELECT d.sid,d.pos,d.raw_token,d.is_numeric FROM dense d JOIN series s ON s.sid=d.sid JOIN axis a ON a.fid=s.fid AND a.pos=d.pos'
    else:base=f'SELECT d.sid,a.pos,d.raw_token,d.is_numeric FROM {name} d JOIN series s ON s.sid=d.sid JOIN axis a ON a.fid=s.fid AND a.pos BETWEEN d.first_pos AND d.last_pos'
    return base

def workloads(series,axes,dense):
    info={s[0]:(s[1],s[2]) for s in series};period={(f,i):p for f,i,p in axes};sid=next(r[0] for r in dense if r[3]);q={}
    q['study_geos']=("s.geo IN ('IT','DE','FR','ES') AND LEFT(a.period,4) BETWEEN '2019' AND '2025' AND d.is_numeric=1",expected_hash(r for r in dense if r[3] and info[r[0]][1] in ('IT','DE','FR','ES') and '2019'<=period[info[r[0]][0],r[1]][:4]<='2025'))
    q['single_series']=(f'd.sid={sid} AND d.is_numeric=1',expected_hash(r for r in dense if r[0]==sid and r[3]));require(all(x[1]['rows']>0 for x in q.values()),'nonempty workload');return q

def local_check(series,axes,layouts):
    db=sqlite3.connect(':memory:');db.executescript('CREATE TABLE series(sid INTEGER PRIMARY KEY,fid INTEGER,geo TEXT,native_key TEXT,source_row INTEGER); CREATE TABLE axis(fid INTEGER,pos INTEGER,period TEXT,PRIMARY KEY(fid,pos)); CREATE TABLE dense(sid INTEGER,pos INTEGER,raw_token BLOB,is_numeric INTEGER,PRIMARY KEY(sid,pos));'+''.join(f'CREATE TABLE {n}(sid INTEGER,first_pos INTEGER,last_pos INTEGER,raw_token BLOB,is_numeric INTEGER,PRIMARY KEY(sid,first_pos));' for n in ('hybrid','rle')));db.executemany('INSERT INTO series VALUES(?,?,?,?,?)',series);db.executemany('INSERT INTO axis VALUES(?,?,?)',axes)
    expected=expected_hash(layouts['dense']);out={};work=workloads(series,axes,layouts['dense'])
    for n,rows in layouts.items():
        db.executemany(f'INSERT INTO {n} VALUES('+','.join('?'*len(rows[0]))+')',rows);q=queries(n)+' ORDER BY d.sid,a.pos';actual=expected_hash(db.execute(q));require(actual==expected,'local exact reconstruction '+n);checks={}
        for k,(where,ex) in work.items():
            actual_q=expected_hash(db.execute(queries(n)+' WHERE '+where.replace('LEFT(a.period,4)','substr(a.period,1,4)')+' ORDER BY d.sid,a.pos'));require(actual_q==ex,'local workload '+k);checks[k]=actual_q
        out[n]={'stored_rows':len(rows),**actual,'workloads':checks}
    db.close();return out

def sql_check(series,axes,layouts):
    import pyodbc
    def docker(*a,env=None):
        return subprocess.check_output(['docker',*a],env=env,stderr=subprocess.STDOUT).decode().strip()
    require(docker('info','--format','{{.OSType}}')=='linux','Linux Docker required');image=docker('image','inspect',IMAGE,'--format','{{.Id}}');require(re.fullmatch(r'sha256:[0-9a-f]{64}',image),'local image pin');driver='ODBC Driver 18 for SQL Server';require(driver in pyodbc.drivers(),'ODBC 18 missing');name='wds-cat4-bench-'+secrets.token_hex(6);password='Wds!'+secrets.token_urlsafe(24)+'9a';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=password;created=False;conn=None
    try:
        docker('run','-d','--name',name,'--label','wds.cat4.benchmark=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',image,env=env);created=True;port=docker('port',name,'1433/tcp').rsplit(':',1)[1];require(port.isdigit(),'port mapping');deadline=time.monotonic()+180
        while time.monotonic()<deadline:
            try:
                conn=pyodbc.connect(f'DRIVER={{{driver}}};SERVER=127.0.0.1,{port};UID=sa;PWD={password};Encrypt=yes;TrustServerCertificate=yes;DATABASE=tempdb',timeout=3,autocommit=False);break
            except pyodbc.Error:time.sleep(3)
        require(conn is not None,'isolated SQL startup failed');cur=conn.cursor();version=cur.execute('SELECT CONVERT(varchar(128),SERVERPROPERTY(\'ProductVersion\'))').fetchval();cur.execute('CREATE TABLE series(sid INT PRIMARY KEY,fid INT NOT NULL,geo VARCHAR(32) NOT NULL,native_key VARCHAR(512) COLLATE Latin1_General_100_BIN2 NOT NULL,source_row INT NOT NULL); CREATE TABLE axis(fid INT NOT NULL,pos INT NOT NULL,period VARCHAR(16) NOT NULL,PRIMARY KEY(fid,pos)); CREATE TABLE dense(sid INT NOT NULL,pos INT NOT NULL,raw_token VARBINARY(128) NOT NULL,is_numeric BIT NOT NULL,PRIMARY KEY(sid,pos));'+''.join(f'CREATE TABLE {n}(sid INT NOT NULL,first_pos INT NOT NULL,last_pos INT NOT NULL,raw_token VARBINARY(128) NOT NULL,is_numeric BIT NOT NULL,PRIMARY KEY(sid,first_pos),CHECK(first_pos<=last_pos));' for n in ('hybrid','rle')));conn.commit()
        def load(table,rows):
            cur.fast_executemany=True;start=time.perf_counter();q=f'INSERT INTO {table} VALUES('+','.join('?'*len(rows[0]))+')'
            for i in range(0,len(rows),5000):cur.executemany(q,rows[i:i+5000])
            conn.commit();cur.fast_executemany=False;return round(time.perf_counter()-start,3)
        load('series',series);load('axis',axes);expected=expected_hash(layouts['dense']);reports={};work=workloads(series,axes,layouts['dense'])
        for n,rows in layouts.items():
            seconds=load(n,rows);base=queries(n);start=time.perf_counter();actual=expected_hash(cur.execute(base+' ORDER BY d.sid,a.pos'));require(actual==expected,'SQL exact reconstruction '+n);read_seconds=round(time.perf_counter()-start,3);pages=cur.execute('SELECT SUM(used_page_count),SUM(reserved_page_count) FROM sys.dm_db_partition_stats WHERE object_id=OBJECT_ID(?)',n).fetchone();require(pages[0] is not None,'page stats')
            timings={}
            for qname,(where,ex) in work.items():
                elapsed=[];result=None
                for _ in range(4):
                    start=time.perf_counter();result=expected_hash(cur.execute(base+' WHERE '+where+' ORDER BY d.sid,a.pos'));elapsed.append(round(time.perf_counter()-start,6))
                    require(result==ex,'query parity '+qname)
                timings[qname]={'seconds':elapsed,'result':result}
            reports[n]={'stored_rows':len(rows),'load_seconds':seconds,'read_seconds':read_seconds,'used_pages':int(pages[0]),'reserved_pages':int(pages[1]),'exact_readback':actual,'queries':timings};print('SQL_LAYOUT_PASS',n,len(rows),pages[0],flush=True)
        return {'status':'SQL_STORAGE_SAMPLE_PASS_NOT_CERTIFICATION','server_version':version,'image_id':image,'layouts':reports}
    finally:
        try:
            if conn is not None:conn.close()
        finally:
            if created:docker('rm','-f',name)

def main():
    p=argparse.ArgumentParser();p.add_argument('--downloads',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--sql',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);series,axes,layouts,meta=sample(a.downloads);q={'status':'NATIVE_STORAGE_SAMPLE_LOCAL_PASS','flows':meta,'series':len(series),'axis_rows':len(axes),'positions':len(layouts['dense']),'layouts':local_check(series,axes,layouts),'sql_server':'NOT_RUN'};path=a.out/'storage_sample_qa.json';path.write_text(json.dumps(q,sort_keys=True,indent=2)+'\n',encoding='utf-8');print('LOCAL_SAMPLE_PASS',q['series'],q['positions'],{k:v['stored_rows'] for k,v in q['layouts'].items()},flush=True)
    if a.sql:
        result=sql_check(series,axes,layouts);(a.out/'storage_sql_qa.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8');print(result['status'],flush=True)
if __name__=='__main__':main()
