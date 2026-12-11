#!/usr/bin/env python3
"""OPT08A: package accepted analytical SQL database as a checksum-pinned backup.
No historical reload, no restore, no overwrite of existing databases or volumes.
The backup is a delivery candidate until clean restore and release verification."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
import traceback
import uuid
import zipfile
from pathlib import Path
import opt07a_live_census as p
import opt07b_semantics as b
import load_mimit_analytical as a
import load_cat4_cat5_analytical as r2

B_SHA="1646f86dbe1b171e64b5185641c1a57ddd3e6d6adbe3cd949f58767ac3607126"
A_SHA="71568cf63db5217cac60c8988ab148639d30708ff0a28a850888d8eeef86e1e6"
CHUNK=512*1024**2
BLOCK=8*1024**2
GIB=1024**3
req=a.req
put=a.put

def split_stream(src,dest,limit=CHUNK,block=BLOCK):
    req(limit>0 and block>0,"Chunk sizes")
    whole=hashlib.sha256();parts=[];total=0
    while True:
        first=src.read(min(block,limit))
        if not first:break
        path=dest/("analytical.bak.part%03d"%(len(parts)+1))
        digest=hashlib.sha256();size=0
        with path.open("xb") as f:
            data=first
            while data:
                req(size+len(data)<=limit,"Chunk overflow")
                f.write(data);digest.update(data);whole.update(data)
                size+=len(data);total+=len(data)
                if size==limit:break
                data=src.read(min(block,limit-size))
        req(a.sha(path)==digest.hexdigest() and path.stat().st_size==size,"Chunk readback")
        parts.append({"name":path.name,"bytes":size,"sha256":digest.hexdigest()})
    req(parts and total>0,"Empty backup")
    return {"bytes":total,"sha256":whole.hexdigest(),"parts":parts}

def selftest():
    import io,tempfile
    data=b"0123456789"*37
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);result=split_stream(io.BytesIO(data),root,limit=128,block=31)
        req([v["bytes"] for v in result["parts"]]==[128,128,114],"Split boundary fixture")
        req(b"".join((root/v["name"]).read_bytes() for v in result["parts"])==data,"Reassembly fixture")
        req(result["sha256"]==hashlib.sha256(data).hexdigest(),"Whole digest fixture")
    # Exercise capacity with an injected Docker command (no real Docker in fixtures).
    class FakeCursor:
        def execute(self,sql):
            req("sys.database_files" in sql,"Capacity SQL fixture")
            return self
        def fetchone(self):return (GIB,)
    from unittest.mock import patch
    from types import SimpleNamespace
    calls=[]
    def fake_cmd(*args):
        calls.append(args)
        return b"Filesystem 1024-blocks Used Available Capacity Mounted on\nfixture 99999999 1 8388608 1% /var/opt/mssql/data\n"
    with patch.object(shutil,"disk_usage",return_value=SimpleNamespace(free=8*GIB)):
        result=capacity(FakeCursor(),"fixture",Path("."),fake_cmd)
    req(result=={"database_allocated_bytes":GIB,"host_free_bytes":8*GIB,"docker_free_bytes":8*GIB},"Capacity fixture")
    req(calls==[("docker","exec","fixture","df","-Pk","/var/opt/mssql/data")],"Docker dispatch fixture")
    print("OPT08A_SELF_TEST_PASS",flush=True)

def evidence(x):
    with a.checked_zip(x.opt07a_evidence,A_SHA) as z:
        req(json.loads(z.read("summary.json"))["status"]=="PASS_LIVE_CENSUS_NOT_FINAL","OPT07A status")
        physical=json.loads(z.read("physical_census.json"));schema=json.loads(z.read("schema_snapshot.json"));source=json.loads(z.read("source_census.json"))
    with a.checked_zip(x.opt07b_evidence,B_SHA) as z:
        req(json.loads(z.read("summary.json"))["status"]=="PASS_SEMANTIC_CORE_CANDIDATE_NOT_DELIVERED","OPT07B status")
        metrics=json.loads(z.read("monthly_reconciliation.json"));panel=json.loads(z.read("integration_review.json"))
        req(metrics=={"national_groups":564,"regional_groups":11796,"comparable_observations":287541095,"unknown_fuel_observations":98394059},"OPT07B moments")
        req(panel["rows"]==336 and panel["distinct_months"]==84 and not panel["forecast_ready"],"OPT07B panel")
    req(physical["tables"]==107 and physical["physical_rows"]==43069215 and physical["constraints_trusted"],"OPT07A census")
    return physical,schema,source

def capacity(c,cid,out,cmd):
    size=int(c.execute("SELECT SUM(CONVERT(bigint,size))*8192 FROM sys.database_files").fetchone()[0])
    req(size>0,"Database allocation")
    free=shutil.disk_usage(out).free
    lines=cmd("docker","exec",cid,"df","-Pk","/var/opt/mssql/data").decode().splitlines()
    docker_free=int(lines[-1].split()[3])*1024
    # Conservative combined headroom for Docker storage and host destination
    # potentially on same physical disk. No unverified compression assumption.
    req(free>=2*size+2*GIB and docker_free>=size+GIB,
        "Insufficient backup headroom: host free=%d Docker free=%d allocated=%d"%(free,docker_free,size))
    return {"database_allocated_bytes":size,"host_free_bytes":free,"docker_free_bytes":docker_free}

def exact_evidence_copy(src,dest,name,digest):
    target=dest/name
    shutil.copyfile(src,target)
    req(a.sha(target)==digest,"Evidence copy "+name)
    return {"name":name,"bytes":target.stat().st_size,"sha256":digest}

def main():
    ap=argparse.ArgumentParser()
    for k in ("repo","cache","build","out","r3-evidence","opt07a-evidence","opt07b-evidence","b02","b03e2"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--self-test",action="store_true")
    x=ap.parse_args();selftest()
    if x.self_test:return
    keys=("repo","cache","build","out","r3_evidence","opt07a_evidence","opt07b_evidence","b02","b03e2")
    req(all(getattr(x,k) for k in keys),"Paths required")
    for k in keys:setattr(x,k,getattr(x,k).resolve())
    req(x.build.is_dir() and x.cache.is_dir() and not x.out.exists() and not x.out.is_relative_to(x.repo),"Existing build paths")
    x.out.mkdir(parents=True)
    package=x.out/"package";package.mkdir()
    lock=x.cache/"b03_lock";locked=False;conn=admin=None;cid=inside=None;status="FAIL";start=time.perf_counter()
    try:
        physical,schema,source=evidence(x)
        prior,c5,loaders,baseline,global_summary,_=p.evidence(x.r3_evidence)
        native=b.native_maps(b.original_inventory(x.r3_evidence))
        import pyodbc
        pyodbc.pooling=False;req(pyodbc.version=="5.5.0","ODBC pin")
        lock.mkdir();locked=True
        identity=a.read(x.build/"identity.json")
        req(identity["database"]==physical["database"]=="WDS_analytical_"+a.CHECKPOINT_SHA[:12] and identity["global_zip_sha256"]==a.GLOBAL_SHA,"Analytical identity")
        f1=a.helper(x.repo,a.F1REF,"build_integrated_f1.py",a.F1BLOB);h=f1.pinned(x.repo,f1.PREF,"b03f_capacity_pilot.py",f1.PBLOB)
        aa=h.helper(x.repo,h.AREF,"build_integrated_a.py",h.ABLOB);dd=h.helper(x.repo,h.DREF,"build_integrated_d.py",h.DBLOB)
        old,st=h.evidence(x.b03e2);e,_,_=aa.load_evidence(x.b02)
        req(st==aa.read(x.cache/"b03_instance.json") and st["container_id"]==identity["container_id"] and st["database"]!=identity["database"],"Full/analytical identity")
        req(old["counts"]==baseline,"Baseline evidence identity")
        actual,port,pwd=aa.instance(x.cache,e);req(actual==st,"SQL instance changed")
        db=identity["database"];cid=st["container_id"]
        def connect(db,auto):return pyodbc.connect(r2.conn_string(port,pwd,db),autocommit=auto,timeout=10)
        conn=p.wait_for_sql(connect,pyodbc.Error,db,e,lambda:p.connection_state(cid),lambda v:put(x.out/"sql_readiness.json",v))
        c=conn.cursor();c.execute("SET XACT_ABORT ON; SET NOCOUNT ON; SET LOCK_TIMEOUT 30000")
        def verify(c):
            req(dd.schema_snapshot(aa,c)==schema,"Schema drift")
            req(p.census(c,schema,baseline)==physical["counts"],"Physical census drift")
            req(p.sources(c,schema)==source,"Source census drift")
            r3=__import__("finish_cat5_r3");r3.verify_live(c,prior)
            p.c5_live(c,c5,loaders)
            req(p.mimit_partitions(c,global_summary)==182,"Partition census")
            b.inventories_live(c,native)
        verify(c)
        put(x.out/"capacity.json",capacity(c,cid,package,aa.cmd))
        fileinfo=[{"logical_name":str(v[0]),"type":str(v[1]),"allocated_bytes":int(v[2])*8192}
                  for v in c.execute("SELECT name,type_desc,size FROM sys.database_files ORDER BY file_id").fetchall()]
        req(len(fileinfo)==2 and {v["type"] for v in fileinfo}=={"ROWS","LOG"},"Expected data/log layout")
        conn.rollback();conn.close();conn=None
        admin=connect("master",True);c=admin.cursor()
        inside="/var/opt/mssql/data/wds_opt08_"+uuid.uuid4().hex+".bak"
        req(re.fullmatch(r"/var/opt/mssql/data/wds_opt08_[0-9a-f]{32}\.bak",inside),"Backup path")
        aa.cmd("docker","exec",cid,"test","!","-e",inside)
        put(x.out/"backup_location.json",{"container_backup_path":inside,"database":db})
        print("OPT08A_BACKUP_START",db,flush=True)
        a.drain(c,"BACKUP DATABASE "+a.ident(db)+" TO DISK="+a.qlit(inside)+" WITH COPY_ONLY, COMPRESSION, CHECKSUM, STATS=10")
        a.drain(c,"RESTORE VERIFYONLY FROM DISK="+a.qlit(inside)+" WITH CHECKSUM")
        print("OPT08A_BACKUP_VERIFYONLY_PASS",flush=True)
        cur=c.execute("RESTORE FILELISTONLY FROM DISK="+a.qlit(inside));cols=[v[0] for v in cur.description]
        fl=[dict(zip(cols,v)) for v in cur.fetchall()]
        req(len(fl)==2 and {str(v["Type"]).strip() for v in fl}=={"D","L"},"Backup file layout")
        req({v["LogicalName"] for v in fl}=={v["logical_name"] for v in fileinfo},"Backup logical identity")
        admin.close();admin=None
        remote_sha=aa.cmd("docker","exec",cid,"sha256sum",inside).decode().split()[0]
        remote_bytes=int(aa.cmd("docker","exec",cid,"stat","-c","%s",inside).decode().strip())
        print("OPT08A_BACKUP_BYTES",remote_bytes,flush=True)
        # No TTY: preserve raw binary bytes. Keep stderr separate from the stream.
        with (x.out/"transfer_stderr.log").open("wb") as err:
            with subprocess.Popen(["docker","exec",cid,"cat",inside],stdout=subprocess.PIPE,stderr=err) as proc:
                try:backup=split_stream(proc.stdout,package)
                except BaseException:
                    proc.kill();raise
                req(proc.wait()==0,"Docker backup stream failed")
        req((backup["sha256"],backup["bytes"])==(remote_sha,remote_bytes),"Backup transfer digest")
        print("OPT08A_BACKUP_TRANSFER_PASS",len(backup["parts"]),backup["sha256"],flush=True)
        # Confirm no visible source census drift through the backup operation.
        conn=connect(db,False);verify(conn.cursor());conn.rollback();conn.close();conn=None
        attachments=[exact_evidence_copy(src,package,name,digest) for src,name,digest in (
            (x.r3_evidence,"OPT06B_R3_EVIDENCE.zip",p.R3_SHA),
            (x.opt07a_evidence,"OPT07A_R2_EVIDENCE.zip",A_SHA),
            (x.opt07b_evidence,"OPT07B_EVIDENCE.zip",B_SHA))]
        manifest={"format_version":1,"profile":"analytical","status":"BACKUP_CANDIDATE_NOT_RESTORE_CERTIFIED",
                  "source_database":db,"sql_server_version":e["server_version"],"sql_server_edition":e["edition"],
                  "docker_image_id":st["image"],"backup":backup,"logical_files":fileinfo,
                  "physical_tables":107,"physical_rows":43069215,"evidence":attachments,
                  "copy_only":True,"sql_checksum_verified":True,"independent_restore_pass":False,
                  "release_uploaded":False}
        put(package/"manifest.json",manifest)
        put(x.out/"backup_review.json",manifest)
        # Remove only this run's private scratch, after complete local hash verification.
        aa.cmd("docker","exec",cid,"rm","--",inside)
        status="PASS_BACKUP_PACKAGE_NOT_RESTORE_CERTIFIED"
        print("OPT08A_PACKAGE_PASS",package,flush=True)
    except (Exception,KeyboardInterrupt) as ex:
        if conn:
            try:conn.rollback()
            except Exception:pass
        put(x.out/"error.json",{"type":type(ex).__name__,"error":str(ex),"traceback":traceback.format_exc(),"owned_backup_scratch":inside})
        print("OPT08A_STOP",type(ex).__name__,str(ex),flush=True)
    finally:
        if conn:conn.close()
        if admin:admin.close()
        if locked:lock.rmdir()
        put(x.out/"summary.json",{"status":status,"seconds":round(time.perf_counter()-start,3),"final_db_ready":False,"full_db_modified":False,"independent_restore_pass":False})
        dest=x.out/"WDS_OPT08A_EVIDENCE.zip"
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(x.out.glob("*.json")):z.write(f,f.name)
            if (package/"manifest.json").is_file():z.write(package/"manifest.json","package_manifest.json")
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("OPT08A_EVIDENCE",dest,a.sha(dest),flush=True)
    if status!="PASS_BACKUP_PACKAGE_NOT_RESTORE_CERTIFIED":sys.exit(2)

if __name__=="__main__":main()
