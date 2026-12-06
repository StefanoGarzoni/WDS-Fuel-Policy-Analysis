#!/usr/bin/env python3
"""Full native Eurostat split-matrix candidate gate (isolated SQL, not certification)."""
import argparse
import collections
from decimal import Decimal
from functools import lru_cache
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import subprocess
import time

IMAGE = 'mcr.microsoft.com/mssql/server:2022-latest'
NUM = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?\Z', re.ASCII)
SOURCES = {'nama_10r_2hhinc': 'REGIONAL_INCOME', 'prc_hicp_midx': 'INFLATION_HICP',
           'prc_hicp_manr': 'INFLATION_HICP', 'prc_hicp_mmor': 'INFLATION_HICP',
           'prc_hicp_mv12r': 'INFLATION_HICP', 'prc_hicp_minr': 'INFLATION_HICP',
           'road_go_ta_tott': 'TRAFFIC_ACTIVITY', 'road_go_tq_tott': 'TRAFFIC_ACTIVITY',
           'tour_occ_arm': 'TOURISM_SEASONALITY', 'tour_occ_nim': 'TOURISM_SEASONALITY',
           'tour_occ_nin2m': 'TOURISM_SEASONALITY'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def js(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


@lru_cache(maxsize=65536)
def classify(token):
    b = token.encode('utf-8')
    require(0 < len(b) <= 128 and bool(token.strip()), 'token width/state')
    first = token.strip().split()[0]
    if first == ':':
        return False, b, None
    require(NUM.fullmatch(first), 'non-numeric token '+repr(token))
    d = Decimal(first)
    if not d:
        return True, b, '0'
    sign, digits, exponent = d.as_tuple()
    while digits[-1] == 0:
        digits = digits[:-1]
        exponent += 1
    if exponent < -12 or len(digits)+exponent > 26:
        return True, b, None
    return True, b, format(Decimal((sign, digits, exponent)), 'f')


def pieces(fid, row, runs, width):
    pos = 1
    prev = None
    numeric, missing = [], []
    for count, token in runs:
        require(type(count) is int and count > 0 and pos+count-1 <= width, 'run bounds')
        require(isinstance(token, str) and token != prev, 'noncanonical run')
        prev = token
        yes, raw, projected = classify(token)
        if yes:
            numeric.extend((fid,row,i,raw,projected) for i in range(pos,pos+count))
        else:
            missing.append((fid,row,pos,pos+count-1,raw))
        pos += count
    require(pos == width+1, 'short axis')
    return numeric, missing


def ddl(sql):
    projection = 'DECIMAL(38,12)' if sql else 'TEXT'
    return [
        'CREATE TABLE flow (fid INT PRIMARY KEY, code VARCHAR(64) NOT NULL UNIQUE, source_id VARCHAR(64) NOT NULL, header NVARCHAR(MAX) NOT NULL)' if sql else
        'CREATE TABLE flow (fid INT PRIMARY KEY, code VARCHAR(64) NOT NULL UNIQUE, source_id VARCHAR(64) NOT NULL, header TEXT NOT NULL)',
        'CREATE TABLE axis (fid INT NOT NULL, pos INT NOT NULL, raw_period VARBINARY(128) NOT NULL, PRIMARY KEY(fid,pos), FOREIGN KEY(fid) REFERENCES flow(fid), CHECK(pos>0))',
        'CREATE TABLE series (fid INT NOT NULL, row_id INT NOT NULL, native_key VARBINARY(512) NOT NULL, geo VARCHAR(32) NOT NULL, PRIMARY KEY(fid,row_id), UNIQUE(fid,native_key), FOREIGN KEY(fid) REFERENCES flow(fid), CHECK(row_id>=2))',
        'CREATE TABLE numeric_cell (fid INT NOT NULL, row_id INT NOT NULL, pos INT NOT NULL, raw_token VARBINARY(128) NOT NULL, projected '+projection+' NULL, PRIMARY KEY(fid,row_id,pos), FOREIGN KEY(fid,row_id) REFERENCES series(fid,row_id), FOREIGN KEY(fid,pos) REFERENCES axis(fid,pos))',
        'CREATE TABLE missing_run (fid INT NOT NULL, row_id INT NOT NULL, first_pos INT NOT NULL, last_pos INT NOT NULL, raw_token VARBINARY(128) NOT NULL, PRIMARY KEY(fid,row_id,first_pos), FOREIGN KEY(fid,row_id) REFERENCES series(fid,row_id), FOREIGN KEY(fid,first_pos) REFERENCES axis(fid,pos), FOREIGN KEY(fid,last_pos) REFERENCES axis(fid,pos), CHECK(first_pos<=last_pos))',
        'CREATE VIEW numeric_direct AS SELECT f.code,f.source_id,s.native_key,s.geo,a.raw_period,n.raw_token,n.projected FROM numeric_cell n JOIN flow f ON f.fid=n.fid JOIN series s ON s.fid=n.fid AND s.row_id=n.row_id JOIN axis a ON a.fid=n.fid AND a.pos=n.pos',
    ]


def scalar(cur, query, *params):
    return cur.execute(query, params).fetchone()[0]


def check_header(header, qa):
    for k in ('code','data_sha256','metadata_sha256','metadata_archive_sha256'):
        require(header[k] == qa[k], 'header pin '+k)
    require(header['axis_name'].upper() == 'TIME_PERIOD', 'axis name')
    require(len(header['axis_native']) == qa['axis_columns'], 'axis size')
    require(len(set(x.strip() for x in header['axis_native'])) == qa['axis_columns'], 'axis keys')
    require(len(set(header['dimensions'])) == len(header['dimensions']) and 'geo' in header['dimensions'], 'dimensions')
    archive = ('55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1' if header['code'].startswith(('prc_', 'nama_')) else 'e256ab420da9ab89525ff8f47795e4f5a005259f45e1f2daca0738bbf29faee9' if header['code']=='tour_occ_nin2m' else '629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b')
    require(header['archive_sha256']==archive, 'data archive pin')


def load(conn, path, qa, fid, sql, guard=lambda:None, first_row=2):
    cur = conn.cursor()
    require(scalar(cur,'SELECT COUNT(*) FROM flow WHERE fid=?',fid)==0, 'already staged')
    with gzip.open(path,'rt',encoding='utf-8',newline='') as f:
        h = json.loads(f.readline()); check_header(h,qa)
        # Header is a source-specific native scope; canonical registry binding is a later gate.
        cur.execute('INSERT INTO flow VALUES(?,?,?,?)',(fid,h['code'],'SOCIOECONOMIC_DEMAND__'+SOURCES[h['code']],js(h)))
        ax = [(fid,i,v.encode('utf-8')) for i,v in enumerate(h['axis_native'],1)]
        require(all(0<len(x[2])<=128 for x in ax),'axis width')
        cur.executemany('INSERT INTO axis VALUES(?,?,?)',ax)
        rows, nums, miss = [], [], []
        count = collections.Counter(); geo_idx = h['dimensions'].index('geo')
        study = {i for i,v in enumerate(h['axis_native'],1) if '2019'<=v.strip()[:4]<='2025'}
        pending_guard = 0
        def flush():
            nonlocal pending_guard
            if not rows:return
            if sql:cur.fast_executemany=True
            cur.executemany('INSERT INTO series VALUES(?,?,?,?)',rows)
            if nums:cur.executemany('INSERT INTO numeric_cell VALUES(?,?,?,?,CONVERT(decimal(38,12),CAST(? AS varchar(64))))' if sql else 'INSERT INTO numeric_cell VALUES(?,?,?,?,?)',nums)
            if miss:cur.executemany('INSERT INTO missing_run VALUES(?,?,?,?,?)',miss)
            if sql:cur.fast_executemany=False
            conn.commit()  # isolated disposable candidate only; not production atomicity proof
            pending_guard += len(nums)+len(miss)
            rows.clear(); nums.clear(); miss.clear()
            if pending_guard>=250000:guard();pending_guard=0
        for expected,line in enumerate(f,first_row):
            row,key,runs = json.loads(line); require(row==expected,'source row ordinal')
            parts=key.split(','); raw=key.encode('utf-8')
            require(len(parts)==len(h['dimensions']) and 0<len(raw)<=512 and len(parts[geo_idx])<=32,'series key width')
            n,m=pieces(fid,row,runs,len(ax)); rows.append((fid,row,raw,parts[geo_idx]));nums.extend(n);miss.extend(m)
            count['series']+=1;count['numeric']+=len(n);count['missing']+=sum(r[3]-r[2]+1 for r in m);count['missing_runs']+=len(m);count['unprojectable']+=sum(r[4] is None for r in n)
            if parts[geo_idx] in ('IT','DE','FR','ES'):count['study_numeric']+=sum(r[2] in study for r in n)
            if len(nums)+len(miss)>=20000 or len(rows)>=1000:flush()
        flush()
    require(count['series']==qa['series'] and all(count[k]==qa['counts'][k] for k in ('numeric','missing')) and count['missing_runs']==qa['runs']['missing'],'load census')
    count.setdefault('study_numeric',0)
    return dict(count)


def verify(conn, path, qa, fid, first_row=2, whole_sha=None):
    cur=conn.cursor(); header=cur.execute('SELECT code,source_id,header FROM flow WHERE fid=?',(fid,)).fetchone()
    require(header is not None,'missing flow'); h=json.loads(header[2]);check_header(h,qa)
    require(header[0]==qa['code'] and header[1]=='SOCIOECONOMIC_DEMAND__'+SOURCES[qa['code']],'flow identity')
    axis=[(i,bytes(v).decode('utf-8')) for i,v in cur.execute('SELECT pos,raw_period FROM axis WHERE fid=? ORDER BY pos',(fid,))]
    require(axis==list(enumerate(h['axis_native'],1)),'SQL axis')
    series=cur.execute('SELECT row_id,native_key,geo FROM series WHERE fid=? ORDER BY row_id',(fid,)).fetchall()
    require(len(series)==qa['series'],'SQL series count')
    # Both sides of UNION need separately bound parameters; stream without materializing facts.
    cur.execute('SELECT row_id,pos,pos AS last_pos,raw_token,projected,1 AS state FROM numeric_cell WHERE fid=? UNION ALL SELECT row_id,first_pos,last_pos,raw_token,NULL,0 FROM missing_run WHERE fid=? ORDER BY row_id,pos',(fid,fid))
    def iter_rows():
        while True:
            batch=cur.fetchmany(8192)
            if not batch:return
            yield from batch
    it=iter(iter_rows()); pending=next(it,None); sha=hashlib.sha256(); counts=collections.Counter();width=len(axis);study={i for i,v in axis if '2019'<=v.strip()[:4]<='2025'}
    sha.update(('\t'.join([','.join(h['dimensions'])+'\\'+h['axis_name']]+h['axis_native'])+'\n').encode())
    with gzip.open(path,'rt',encoding='utf-8',newline='') as f:
        require(json.loads(f.readline())==h,'header readback')
        for i,(row,key,geo) in enumerate(series,first_row):
            line=f.readline();require(bool(line),'extra SQL series');exrow,exkey,_=json.loads(line)
            key=bytes(key).decode('utf-8');require(row==i==exrow and key==exkey and geo==key.split(',')[h['dimensions'].index('geo')],'SQL series readback')
            cells=[];pos=1
            while pending is not None and pending[0]==row:
                _,start,end,raw,proj,state=pending;token=bytes(raw).decode('utf-8');yes,_,expected=classify(token)
                require(start==pos and start<=end<=width and bool(state)==yes,'SQL interval coverage/state')
                if yes:
                    require(start==end and ((expected is None and proj is None) or (expected is not None and proj is not None and Decimal(str(proj))==Decimal(expected))),'SQL exact decimal projection');counts['numeric']+=1;counts['unprojectable']+=expected is None
                    if geo in ('IT','DE','FR','ES') and start in study:counts['study_numeric']+=1
                else:
                    require(proj is None,'missing projection');counts['missing']+=end-start+1;counts['missing_runs']+=1
                cells.extend([token]*(end-start+1));pos=end+1;pending=next(it,None)
            require(pos==width+1,'SQL incomplete axis');counts['series']+=1
            reconstructed=('\t'.join([key]+cells)+'\n').encode()
            sha.update(reconstructed)
            if whole_sha is not None:whole_sha.update(reconstructed)
        require(pending is None and not f.readline(),'SQL trailing rows')
    require(sha.hexdigest()==qa['matrix_sha256'],'SQL matrix fingerprint')
    require(all(counts[k]==qa['counts'][k] for k in ('numeric','missing')) and counts['missing_runs']==qa['runs']['missing'],'SQL reconstruction census')
    counts.setdefault('study_numeric',0)
    return {'matrix_sha256':sha.hexdigest(),'counts':dict(counts)}


def docker(*args,env=None):
    return subprocess.check_output(['docker',*args],stderr=subprocess.STDOUT,env=env).decode().strip()


def sql_run(native, frozen, output):
    import pyodbc
    require(docker('info','--format','{{.OSType}}')=='linux','Linux Docker required')
    require(shutil.disk_usage(output.parent).free>=35*1024**3,'35 GiB host free required')
    image=docker('image','inspect',IMAGE,'--format','{{.Id}}');require(re.fullmatch('sha256:[0-9a-f]{64}',image),'image pin')
    require('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18')
    name='wds-cat4-split-'+secrets.token_hex(6);password='Wds!'+secrets.token_urlsafe(24)+'9a';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=password
    created=False;conn=None;reports=[]
    try:
        docker('run','-d','--name',name,'--label','wds.cat4.split=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',image,env=env);created=True
        port=docker('port',name,'1433/tcp').rsplit(':',1)[1];require(port.isdigit(),'port');deadline=time.monotonic()+240
        while time.monotonic()<deadline:
            try:
                conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={password};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
            except pyodbc.Error:time.sleep(3)
        require(conn is not None,'SQL startup');cur=conn.cursor();version=scalar(cur,"SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))")
        # A capped scratch database in a new disposable container, no persistent volume.
        cur.execute("CREATE DATABASE WDS_cat4_split ON PRIMARY (NAME=WDS_cat4_split, FILENAME='/var/opt/mssql/data/WDS_cat4_split.mdf', SIZE=64MB, FILEGROWTH=128MB, MAXSIZE=12GB) LOG ON (NAME=WDS_cat4_split_log, FILENAME='/var/opt/mssql/data/WDS_cat4_split.ldf', SIZE=64MB, FILEGROWTH=128MB, MAXSIZE=4GB)")
        cur.execute('ALTER DATABASE WDS_cat4_split SET RECOVERY SIMPLE')
        cur.execute('USE WDS_cat4_split');conn.autocommit=False
        def guard():
            require(shutil.disk_usage(output.parent).free>=20*1024**3,'host free space guard')
            free=int(docker('exec',name,'df','-Pk','/var/opt/mssql').splitlines()[-1].split()[3])*1024
            require(free>=20*1024**3,'Docker filesystem free space guard')
        guard()
        for q in ddl(True):cur.execute(q)
        conn.commit()
        for fid,qa in enumerate(sorted(frozen['flows'],key=lambda x:x['code']),1):
            guard()
            path=native/(qa['code']+'.jsonl.gz');start=time.perf_counter();loaded=load(conn,path,qa,fid,True,guard);load_s=time.perf_counter()-start
            first=verify(conn,path,qa,fid);second=verify(conn,path,qa,fid);require(first==second,'double SQL readback')
            start=time.perf_counter();study=scalar(cur,"SELECT COUNT_BIG(*) FROM numeric_direct WHERE code=? AND geo IN ('IT','DE','FR','ES') AND LEFT(CONVERT(varchar(128),raw_period),4) BETWEEN '2019' AND '2025'",qa['code']);study_s=time.perf_counter()-start
            require(study==loaded['study_numeric'],'direct study query count')
            require(all(first['counts'].get(k,0)==v for k,v in loaded.items()),'load/read counts')
            reports.append({'code':qa['code'],'loaded':loaded,'readback':first,'load_seconds':round(load_s,3),'double_readback':True,'study_numeric':study,'study_seconds':round(study_s,3)})
            output.write_text(json.dumps({'status':'PARTIAL','server_version':version,'image_id':image,'flows':reports},indent=2)+'\n',encoding='utf-8');print('FLOW_SQL_PASS',qa['code'],loaded,flush=True)
        require(len(reports)==11 and sum(r['loaded']['numeric'] for r in reports)==42615214 and sum(r['loaded']['missing_runs'] for r in reports)==405782,'full census')
        require(scalar(cur,'SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1')==0,'FK trust')
        require(scalar(cur,'SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1')==0,'CHECK trust')
        pages=[list(x) for x in cur.execute("SELECT OBJECT_NAME(object_id),SUM(used_page_count),SUM(reserved_page_count) FROM sys.dm_db_partition_stats WHERE OBJECT_NAME(object_id) IN ('flow','axis','series','numeric_cell','missing_run') GROUP BY object_id ORDER BY OBJECT_NAME(object_id)")]
        conn.commit();return {'status':'CAT4_SPLIT_FULL_NATIVE_SQL_PASS_NOT_CERTIFICATION','server_version':version,'image_id':image,'flows':reports,'pages':pages}
    finally:
        try:
            if conn is not None:conn.close()
        finally:
            if created:docker('rm','-f',name)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--native',type=Path,required=True);p.add_argument('--frozen-qa',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    q=json.loads(a.frozen_qa.read_text(encoding='utf-8'));require({x['code'] for x in q['flows']}==set(SOURCES) and q['positions']==69917722,'frozen full scope')
    require(not a.out.exists(),'output already exists');require(all((a.native/(c+'.jsonl.gz')).is_file() for c in SOURCES),'native inputs missing')
    actual=sql_run(a.native,q,a.out);a.out.write_text(json.dumps(actual,indent=2)+'\n',encoding='utf-8');print(actual['status'],flush=True)


if __name__=='__main__':main()
