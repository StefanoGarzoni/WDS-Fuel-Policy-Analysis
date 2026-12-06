#!/usr/bin/env python3
"""Bounded full-coverage Eurostat SQL replay; never a cumulative DB certification."""
import argparse
import collections
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import tempfile
import time

import cat4_split_matrix_gate as m

GIB = 1024**3
START_FREE = 16*GIB
STOP_FREE = 12*GIB
MAX_POSITIONS = 2500000
DATA_CAP_MB = 2048
LOG_CAP_MB = 1024


def require(ok, message):
    m.require(ok, message)


def header_bytes(h):
    return ('\t'.join([','.join(h['dimensions'])+'\\'+h['axis_name']]+h['axis_native'])+'\n').encode()


def partition(path, qa, target, limit=MAX_POSITIONS):
    """Split by whole original series, retaining row ordinals; check entire input first."""
    target.mkdir()
    plan=[]; full=hashlib.sha256(); totals=collections.Counter(); seen=set()
    with gzip.open(path,'rt',encoding='utf-8',newline='') as f:
        h=json.loads(f.readline());m.check_header(h,qa);hb=header_bytes(h);full.update(hb)
        width=len(h['axis_native']);require(width<=limit,'axis exceeds batch cap')
        rows_per=limit//width
        o=None;counts=None;part_hash=None;first=None;last=None
        def close_part():
            o.close()
            part_qa={**qa,'series':counts['series'],'counts':{k:counts[k] for k in ('numeric','missing')},'runs':{'missing':counts['missing_runs']},'matrix_sha256':part_hash.hexdigest()}
            plan.append({'path':part_path,'first_row':first,'last_row':last,'qa':part_qa,'sha256':m.digest(part_path)})
            totals.update(counts)
        try:
            for i,line in enumerate(f,2):
                row,key,runs=json.loads(line);require(type(row) is int and row==i and key not in seen,'native row/key')
                seen.add(key)
                if o is None or counts['series']==rows_per:
                    if o is not None:close_part();o=None
                    part_path=target/('part-%05d.jsonl.gz'%(len(plan)+1));o=gzip.open(part_path,'wt',encoding='utf-8',newline='\n');o.write(json.dumps(h,ensure_ascii=False)+'\n')
                    counts=collections.Counter();part_hash=hashlib.sha256(hb);first=i
                cells=[];prev=None
                for count,token in runs:
                    require(type(count) is int and 0<count<=width-len(cells) and isinstance(token,str) and token!=prev,'partition run')
                    prev=token;yes,_,_=m.classify(token);cells.extend([token]*count)
                    counts['numeric' if yes else 'missing']+=count
                    if not yes:counts['missing_runs']+=1
                require(len(cells)==width,'partition width')
                raw=('\t'.join([key]+cells)+'\n').encode();part_hash.update(raw);full.update(raw)
                o.write(line);counts['series']+=1;last=i
            if o is not None:close_part();o=None
        finally:
            if o is not None:o.close()
    require(plan and totals['series']==qa['series'] and all(totals[k]==qa['counts'][k] for k in ('numeric','missing')) and totals['missing_runs']==qa['runs']['missing'],'partition census')
    require(full.hexdigest()==qa['matrix_sha256'],'partition full matrix SHA')
    next_row=2
    for p in plan:
        require(p['first_row']==next_row and p['last_row']-p['first_row']+1==p['qa']['series'] and p['qa']['series']*width<=limit,'partition contiguous coverage')
        next_row=p['last_row']+1
    require(next_row==qa['series']+2,'partition final row')
    return h,plan


def check_free(paths, threshold):
    free={str(p):shutil.disk_usage(p).free for p in paths}
    require(all(v>=threshold for v in free.values()),'host disk guard '+json.dumps(free))
    return free


def sql_run(native, frozen, output, scratch):
    import pyodbc
    paths=[native,output.parent,scratch]
    if os.name=='nt':
        backing=Path(os.environ['LOCALAPPDATA'])/'Docker/wsl/disk/docker_data.vhdx'
        require(backing.is_file(),'expected Docker backing VHDX not found; check disk location')
        paths.append(backing.parent)
    check_free(paths,START_FREE)
    require(m.docker('info','--format','{{.OSType}}')=='linux','Linux Docker required')
    image=m.docker('image','inspect',m.IMAGE,'--format','{{.Id}}');require(re.fullmatch('sha256:[0-9a-f]{64}',image),'image pin')
    require('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18')
    name='wds-cat4-batches-'+secrets.token_hex(6);password='Wds!'+secrets.token_urlsafe(24)+'9a';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=password
    conn=None;created=False;reports=[];partial=[]
    try:
        m.docker('run','-d','--name',name,'--label','wds.cat4.batches=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',image,env=env);created=True
        port=m.docker('port',name,'1433/tcp').rsplit(':',1)[1];require(port.isdigit(),'port');deadline=time.monotonic()+240
        while time.monotonic()<deadline:
            try:
                conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={password};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
            except pyodbc.Error:time.sleep(3)
        require(conn is not None,'SQL startup');cur=conn.cursor();version=m.scalar(cur,"SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))")
        def guard():
            free=check_free(paths,STOP_FREE)
            virtual=int(m.docker('exec',name,'df','-Pk','/var/opt/mssql').splitlines()[-1].split()[3])*1024
            require(virtual>=STOP_FREE,'Docker filesystem guard');return {'host_min_free_bytes':min(free.values()),'docker_free_bytes':virtual}
        guard()
        cur.execute(f"CREATE DATABASE WDS_cat4_batch ON PRIMARY (NAME=WDS_cat4_batch, FILENAME='/var/opt/mssql/data/WDS_cat4_batch.mdf', SIZE=64MB, FILEGROWTH=64MB, MAXSIZE={DATA_CAP_MB}MB) LOG ON (NAME=WDS_cat4_batch_log, FILENAME='/var/opt/mssql/data/WDS_cat4_batch.ldf', SIZE=64MB, FILEGROWTH=64MB, MAXSIZE={LOG_CAP_MB}MB)")
        cur.execute('ALTER DATABASE WDS_cat4_batch SET RECOVERY SIMPLE');cur.execute('USE WDS_cat4_batch');conn.autocommit=False
        def report(status):
            return {'status':status,'mode':'BATCHED_FULL_COVERAGE_NOT_CUMULATIVE','server_version':version,'image_id':image,'max_positions_per_batch':MAX_POSITIONS,'data_cap_mb':DATA_CAP_MB,'log_cap_mb':LOG_CAP_MB,'flows':reports,'current_batches':partial}
        def save():
            tmp=output.with_suffix('.tmp');tmp.write_text(json.dumps(report('PARTIAL'),indent=2)+'\n',encoding='utf-8');tmp.replace(output)
        for fid,qa in enumerate(sorted(frozen['flows'],key=lambda x:x['code']),1):
            guard();partial=[]
            with tempfile.TemporaryDirectory(prefix='cat4-shards-',dir=scratch) as tmp:
                h,plan=partition(native/(qa['code']+'.jsonl.gz'),qa,Path(tmp)/'parts')
                whole=[hashlib.sha256(header_bytes(h)),hashlib.sha256(header_bytes(h))];counts=collections.Counter()
                for i,p in enumerate(plan,1):
                    guard();path=p['path'];q=p['qa'];require(m.digest(path)==p['sha256'],'shard file pin')
                    for statement in m.ddl(True):cur.execute(statement)
                    conn.commit()
                    start=time.perf_counter();loaded=m.load(conn,path,q,fid,True,guard,first_row=p['first_row']);load_s=time.perf_counter()-start
                    guard();start=time.perf_counter();first=m.verify(conn,path,q,fid,first_row=p['first_row'],whole_sha=whole[0]);guard();second=m.verify(conn,path,q,fid,first_row=p['first_row'],whole_sha=whole[1]);read_s=time.perf_counter()-start
                    require(first==second and all(first['counts'].get(k,0)==v for k,v in loaded.items()),'batch readback parity')
                    study=m.scalar(cur,"SELECT COUNT_BIG(*) FROM numeric_direct WHERE code=? AND geo IN ('IT','DE','FR','ES') AND LEFT(CONVERT(varchar(128),raw_period),4) BETWEEN '2019' AND '2025'",qa['code']);require(study==loaded['study_numeric'],'study count')
                    require(m.scalar(cur,'SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1')==0,'FK trust')
                    require(m.scalar(cur,'SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1')==0,'CHECK trust')
                    pages=[list(x) for x in cur.execute("SELECT name,type_desc,size FROM sys.database_files ORDER BY file_id")];counts.update(loaded)
                    partial.append({'batch':i,'first_row':p['first_row'],'last_row':p['last_row'],'matrix_sha256':first['matrix_sha256'],'counts':loaded,'double_readback':True,'load_seconds':round(load_s,3),'two_readback_seconds':round(read_s,3),'allocated_pages':pages,'disk':guard()});save()
                    print('BATCH_SQL_PASS',qa['code'],f'{i}/{len(plan)}',loaded,flush=True)
                    cur.execute('DROP VIEW numeric_direct')
                    for table in ('numeric_cell','missing_run','series','axis','flow'):cur.execute('DROP TABLE '+table)
                    conn.commit();cur.execute('CHECKPOINT');conn.commit();guard()
                require(all(x.hexdigest()==qa['matrix_sha256'] for x in whole),'full SQL matrix digest')
                require(counts['series']==qa['series'] and all(counts[k]==qa['counts'][k] for k in ('numeric','missing')) and counts['missing_runs']==qa['runs']['missing'],'full SQL flow census')
                reports.append({'code':qa['code'],'matrix_sha256':whole[0].hexdigest(),'second_matrix_sha256':whole[1].hexdigest(),'counts':dict(counts),'batches':partial});partial=[];save();print('FLOW_SQL_PASS',qa['code'],dict(counts),flush=True)
        require(len(reports)==11 and sum(r['counts']['numeric'] for r in reports)==42615214 and sum(r['counts']['missing'] for r in reports)==27302508 and sum(r['counts']['missing_runs'] for r in reports)==405782,'full census')
        return report('CAT4_BATCHED_FULL_NATIVE_SQL_PASS_NOT_CERTIFICATION')
    finally:
        try:
            if conn is not None:conn.close()
        finally:
            if created:m.docker('rm','-f','-v',name)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('native','frozen-qa','out','scratch'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();q=json.loads(a.frozen_qa.read_text(encoding='utf-8'))
    require(len(q['flows'])==11 and {x['code'] for x in q['flows']}==set(m.SOURCES) and q['positions']==69917722,'frozen full scope')
    require(not a.out.exists(),'output exists');require(all((a.native/(c+'.jsonl.gz')).is_file() for c in m.SOURCES),'native inputs missing')
    result=sql_run(a.native,q,a.out,a.scratch);a.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(result['status'],flush=True)


if __name__=='__main__':main()
