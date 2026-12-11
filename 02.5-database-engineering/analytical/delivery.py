#!/usr/bin/env python3
"""Private analytical delivery, exact backup reassembly and independent restore.
No source imports, no REPLACE, no destructive cleanup. Full profile is separate."""
import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile
from pathlib import Path
from types import SimpleNamespace
import load_mimit_analytical as a
import opt07a_live_census as p
import opt07b_semantics as b
import finish_cat5_r3 as r3
import load_cat4_cat5_analytical as r2

REPO="StefanoGarzoni/WDS-Fuel-Policy-Analysis"
TAG="wds-analytical-opt08-20261211"
TARGET="472b4a26439a408014765ced8b08c57f0967c41e"
MANIFEST_SHA="46d3019ab7a13b2d881f87e82980047d86bfa2dac5bc04fd2d11c61ecc396c51"
E08_SHA="a42a6f1e19212262d7831bd7969cbc609346c56eb4f5f85ed6e11d86d592eb65"
BACKUP_SHA="c99e4b9c40880527672db86fe2a6bcccbca91ccbc955f7f2717287a3505993d1"
RESTORE_EVIDENCE={"name":"OPT09_EVIDENCE.zip","bytes":498481,"sha256":"a6d472f39b08a8c392745991adfcd11830a301c22024cef28f0640441dc881ae"}
IMAGE_REGISTRY="mcr.microsoft.com/mssql/server@sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f"
IMAGE="sha256:548ecf4a83632020d95dfc744bac431f91e31458c2a785b61275941abae7c2bf"
GIB=1024**3
BLOCK=8*1024**2
req=a.req
put=a.put

def cmd(*args,env=None):
    q=subprocess.run([str(x) for x in args],capture_output=True,env=env)
    req(q.returncode==0,str(args[0])+" "+str(args[1])+" failed: "+q.stderr.decode("utf-8","replace")[-2000:])
    return q.stdout

def gh(*args):return cmd("gh",*args)
def api(path):return json.loads(gh("api",path))
def private():
    v=api("repos/"+REPO)
    req(v["private"] is True and v["full_name"].lower()==REPO.lower(),"Repository must be private")

def verify_file(path,entry):
    req(path.is_file() and path.stat().st_size==entry["bytes"] and a.sha(path)==entry["sha256"],"File pin "+entry["name"])

def manifest(path):
    req(path.is_file() and a.sha(path)==MANIFEST_SHA,"Manifest pin")
    m=a.read(path)
    req(m["profile"]=="analytical" and m["status"]=="BACKUP_CANDIDATE_NOT_RESTORE_CERTIFIED" and m["docker_image_id"]==IMAGE,"Profile manifest")
    req(m["physical_tables"]==107 and m["physical_rows"]==43069215 and m["backup"]["sha256"]==BACKUP_SHA and m["backup"]["bytes"]==5335990272 and m["sql_checksum_verified"],"Backup identity")
    parts=m["backup"]["parts"]
    req([v["name"] for v in parts]==["analytical.bak.part%03d"%i for i in range(1,11)] and sum(v["bytes"] for v in parts)==m["backup"]["bytes"],"Chunk order and size")
    req(len(m["evidence"])==3,"Evidence census")
    return m

def entries(m):
    return [{"name":"manifest.json","bytes":3257,"sha256":MANIFEST_SHA}]+m["backup"]["parts"]+m["evidence"]+[{"name":"OPT08A_EVIDENCE.zip","bytes":3731,"sha256":E08_SHA}]

def release(m,allow_missing=False):
    v=api("repos/"+REPO+"/releases/tags/"+TAG)
    req(v["tag_name"]==TAG and not v["draft"],"Release identity")
    ref=api("repos/"+REPO+"/git/ref/tags/"+TAG)["object"]
    req(ref["type"]=="commit" and ref["sha"]==TARGET,"Release tag target")
    expected={e["name"]:e for e in entries(m)}
    required=set(expected)
    expected[RESTORE_EVIDENCE["name"]]=RESTORE_EVIDENCE
    assets={e["name"]:e for e in v["assets"]}
    req(len(assets)==len(v["assets"]) and set(assets)<=set(expected),"Unexpected Release assets")
    for name,e in assets.items():
        pin=expected[name]
        req(e["state"]=="uploaded" and e["size"]==pin["bytes"],"Release asset size/state "+name)
        if e.get("digest"):req(e["digest"]=="sha256:"+pin["sha256"],"Release asset digest "+name)
    if not allow_missing:
        req(required<=set(assets),"Incomplete Release")
        if not v["prerelease"]:req(RESTORE_EVIDENCE["name"] in assets,"Final Release lacks restore evidence")
    return v,assets

def publish(package,evidence,out):
    private()
    m=manifest(package/"manifest.json")
    paths={e["name"]:package/e["name"] for e in entries(m)}
    paths["OPT08A_EVIDENCE.zip"]=evidence
    for e in entries(m):verify_file(paths[e["name"]],e)
    print("OPT08B_LOCAL_PACKAGE_PINS_PASS",flush=True)
    # A missing release is the only permitted creation case. Never overwrite assets.
    check=subprocess.run(["gh","api","repos/"+REPO+"/releases/tags/"+TAG],capture_output=True)
    if check.returncode:
        req("HTTP 404" in check.stderr.decode("utf-8","replace"),"Cannot inspect Release")
        gh("release","create",TAG,"--repo",REPO,"--target",TARGET,"--prerelease",
           "--title","WDS analytical database - restore candidate 2026-12-11",
           "--notes","Private analytical backup candidate. OPT07 core and OPT08A passed; independent restore pending. Not the Full profile.")
    v,assets=release(m,True)
    req(v["prerelease"],"Refusing to modify a final Release")
    for e in entries(m):
        name=e["name"]
        if name not in assets:
            print("OPT08B_UPLOAD",name,e["bytes"],flush=True)
            gh("release","upload",TAG,paths[name],"--repo",REPO)
            # gh uses the local filename; OPT08 evidence may have a different name.
            # The caller stages that one under the canonical name.
            v,assets=release(m,True)
            req(name in assets,"Uploaded asset missing "+name)
        else:print("OPT08B_UPLOAD_REUSE",name,flush=True)
    v,assets=release(m)
    image=json.loads(cmd("docker","image","inspect",IMAGE))[0]
    req(image["Id"]==IMAGE,"Pinned SQL image")
    put(out,{"status":"PASS_RELEASE_ASSET_METADATA_NOT_RESTORE","release_id":v["id"],"tag":TAG,"url":v["html_url"],"target":TARGET,
             "assets":[{"name":e["name"],"id":e["id"],"bytes":e["size"],"digest":e.get("digest")} for e in assets.values()],
             "docker_repo_digests":image.get("RepoDigests",[]),"independent_restore_pass":False})
    print("OPT08B_RELEASE_METADATA_PASS",len(assets),flush=True)

def download_one(name,dest,entry):
    path=dest/name
    if path.exists():verify_file(path,entry);return
    with tempfile.TemporaryDirectory(prefix="download-",dir=dest) as tmp:
        gh("release","download",TAG,"--repo",REPO,"--pattern",name,"--dir",tmp)
        f=Path(tmp)/name;verify_file(f,entry);f.replace(path)
    print("OPT09_DOWNLOAD_PASS",name,flush=True)

def download(dest):
    private();dest.mkdir(parents=True,exist_ok=True)
    download_one("manifest.json",dest,{"name":"manifest.json","bytes":3257,"sha256":MANIFEST_SHA})
    m=manifest(dest/"manifest.json");v,assets=release(m)
    for e in entries(m):download_one(e["name"],dest,e)
    return m

def assemble(m,dest,output):
    if output.exists():
        verify_file(output,{"name":output.name,"bytes":m["backup"]["bytes"],"sha256":m["backup"]["sha256"]});return
    h=hashlib.sha256();n=0;temp=output.with_suffix(".partial")
    with temp.open("xb") as f:
        for e in m["backup"]["parts"]:
            source=dest/e["name"];verify_file(source,e)
            with source.open("rb") as s:
                while data:=s.read(BLOCK):
                    f.write(data);h.update(data);n+=len(data)
    req(n==m["backup"]["bytes"] and h.hexdigest()==m["backup"]["sha256"],"Reassembled backup pin")
    verify_file(temp,{"name":temp.name,"bytes":n,"sha256":h.hexdigest()})
    temp.replace(output)
    print("OPT09_REASSEMBLY_PASS",n,flush=True)

def qrows(c,sql):
    r=c.execute(sql);cols=[x[0] for x in r.description]
    return [dict(zip(cols,x)) for x in r.fetchall()]

def schema_snapshot(a,c):
    q={'objects':"SELECT name,type FROM sys.objects WHERE schema_id=SCHEMA_ID('wds') AND type IN ('U','V','FN','IF','TF','P') ORDER BY name",
       'modules':"SELECT o.name,m.definition FROM sys.sql_modules m JOIN sys.objects o ON o.object_id=m.object_id WHERE o.schema_id=SCHEMA_ID('wds') ORDER BY o.name",
       'columns':"SELECT o.name,c.column_id,c.name AS col,TYPE_NAME(c.user_type_id) AS t,c.max_length,c.precision,c.scale,c.is_nullable,c.is_identity,c.is_computed,c.collation_name FROM sys.columns c JOIN sys.objects o ON o.object_id=c.object_id WHERE o.schema_id=SCHEMA_ID('wds') AND o.type IN ('U','V') ORDER BY o.name,c.column_id",
       'keys':"SELECT OBJECT_NAME(i.object_id) AS table_name,i.name,i.is_unique,i.is_primary_key,i.is_unique_constraint,i.is_disabled,i.filter_definition,c.name AS column_name,ic.key_ordinal,ic.is_included_column FROM sys.indexes i JOIN sys.index_columns ic ON i.object_id=ic.object_id AND i.index_id=ic.index_id JOIN sys.columns c ON c.object_id=ic.object_id AND c.column_id=ic.column_id WHERE OBJECT_SCHEMA_NAME(i.object_id)='wds' ORDER BY table_name,i.name,ic.index_column_id",
       'checks':"SELECT OBJECT_NAME(parent_object_id) AS table_name,name,is_disabled,is_not_trusted,definition FROM sys.check_constraints WHERE OBJECT_SCHEMA_NAME(parent_object_id)='wds' ORDER BY table_name,name",
       'foreign_keys':"SELECT OBJECT_NAME(parent_object_id) AS table_name,name,OBJECT_NAME(referenced_object_id) AS referenced_table,is_disabled,is_not_trusted FROM sys.foreign_keys WHERE OBJECT_SCHEMA_NAME(parent_object_id)='wds' ORDER BY table_name,name",
       'foreign_key_columns':"SELECT OBJECT_NAME(f.parent_object_id) AS table_name,OBJECT_NAME(f.constraint_object_id) AS constraint_name,f.constraint_column_id,COL_NAME(f.parent_object_id,f.parent_column_id) AS parent_column,OBJECT_NAME(f.referenced_object_id) AS referenced_table,COL_NAME(f.referenced_object_id,f.referenced_column_id) AS referenced_column FROM sys.foreign_key_columns f WHERE OBJECT_SCHEMA_NAME(f.parent_object_id)='wds' ORDER BY table_name,constraint_name,f.constraint_column_id",
       'untrusted':"SELECT (SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)+(SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1) AS n"}
    return {k:json.loads(json.dumps(a.qrows(c,v),default=str)) for k,v in q.items()}


def sql_info(cid):
    v=json.loads(cmd("docker","inspect",cid))[0]
    req(v["Id"]==cid and v["Image"]==IMAGE,"SQL container identity")
    if not v["State"]["Running"]:
        cmd("docker","start",cid);v=json.loads(cmd("docker","inspect",cid))[0]
    ports=v["NetworkSettings"]["Ports"]["1433/tcp"]
    req(len(ports)==1 and ports[0]["HostIp"]=="127.0.0.1","SQL must bind loopback only")
    pwd=next(x.split("=",1)[1] for x in v["Config"]["Env"] if x.startswith("MSSQL_SA_PASSWORD="))
    return ports[0]["HostPort"],pwd

def own_instance(work,existing):
    f=work/"instance.json"
    if f.exists():
        s=a.read(f)
        req(s["profile"]=="analytical" and s["backup_sha256"]==BACKUP_SHA,"Restore state identity")
        req(not existing or existing==s["container_id"],"Restore container mismatch")
        if s["owned_container"]:
            v=json.loads(cmd("docker","inspect",s["container_id"]))[0]
            req(v["Name"]=="/"+s["container_name"] and v["Config"]["Labels"].get("org.wds.delivery")==s["token"] and any(x["Name"]==s["volume"] and x["Destination"]=="/var/opt/mssql" for x in v["Mounts"] if x["Type"]=="volume"),"Owned restore instance mismatch")
        return s
    token=secrets.token_hex(8)
    db="WDS_analytical_restore_"+token
    s={"profile":"analytical","backup_sha256":BACKUP_SHA,"token":token,"database":db,"phase":"CREATED","owned_container":not bool(existing)}
    if existing:
        s["container_id"]=json.loads(cmd("docker","inspect",existing))[0]["Id"]
        sql_info(s["container_id"])
    else:
        req(json.loads(cmd("docker","image","inspect",IMAGE))[0]["Id"]==IMAGE,"Manually pull the pinned image first")
        name="wds-delivery-"+token;volume=name+"-data"
        cmd("docker","volume","create","--label","org.wds.delivery="+token,volume)
        env=os.environ.copy();env["MSSQL_SA_PASSWORD"]="Wds!A9"+secrets.token_urlsafe(24)
        cid=cmd("docker","create","--name",name,"--label","org.wds.delivery="+token,
                "--mount","type=volume,source="+volume+",target=/var/opt/mssql",
                "-p","127.0.0.1::1433","-e","ACCEPT_EULA=Y","-e","MSSQL_PID=Developer","-e","MSSQL_SA_PASSWORD",IMAGE,env=env).decode().strip()
        s.update(container_id=cid,container_name=name,volume=volume)
    put(f,s);return s

def master_ready(connect,pyodbc,m):
    until=time.monotonic()+240
    while True:
        try:
            con=connect("master",True);break
        except pyodbc.Error as ex:
            if not p.transient_connect(ex) or time.monotonic()>=until:raise
            time.sleep(4)
    try:
        version=con.cursor().execute("SELECT CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(128),SERVERPROPERTY('Edition'))").fetchone()
        req(tuple(version)==(m["sql_server_version"],m["sql_server_edition"]),"SQL version/edition")
        return con
    except BaseException:con.close();raise

def restore(work,s,m,backup,connect,pyodbc):
    cid=s["container_id"];db=s["database"];req(re.fullmatch(r"WDS_analytical_restore_[0-9a-f]{16}",db),"Restore name")
    master=master_ready(connect,pyodbc,m)
    try:
        c=master.cursor()
        exists=c.execute("SELECT DB_ID(?)",db).fetchone()[0] is not None
        if s["phase"]=="RESTORED":
            req(exists,"Restored database missing");return
        req(not exists and s["phase"]=="CREATED","Existing/ambiguous target; never overwrite")
        free=int(cmd("docker","exec",cid,"df","-Pk","/var/opt/mssql/data").decode().splitlines()[-1].split()[3])*1024
        req(free>=m["backup"]["bytes"]+sum(x["allocated_bytes"] for x in m["logical_files"])+2*GIB,"Docker restore space")
        inside="/var/opt/mssql/data/"+db+".bak"
        data="/var/opt/mssql/data/"+db+".mdf";log="/var/opt/mssql/data/"+db+".ldf"
        for path in (inside,data,log):cmd("docker","exec",cid,"test","!","-e",path)
        cmd("docker","cp",backup,cid+":"+inside)
        cmd("docker","exec","-u","0",cid,"chmod","0644",inside)
        req(cmd("docker","exec",cid,"sha256sum",inside).decode().split()[0]==BACKUP_SHA,"Docker backup pin")
        a.drain(c,"RESTORE VERIFYONLY FROM DISK="+a.qlit(inside)+" WITH CHECKSUM")
        cur=c.execute("RESTORE FILELISTONLY FROM DISK="+a.qlit(inside));cols=[v[0] for v in cur.description]
        fl=[dict(zip(cols,v)) for v in cur.fetchall()]
        req(len(fl)==2 and {str(v["Type"]).strip() for v in fl}=={"D","L"} and {v["LogicalName"] for v in fl}=={v["logical_name"] for v in m["logical_files"]},"Restore file layout")
        moves=["MOVE "+a.qlit(v["LogicalName"])+" TO "+a.qlit(data if str(v["Type"]).strip()=="D" else log) for v in fl]
        print("OPT09_RESTORE_START",db,flush=True)
        a.drain(c,"RESTORE DATABASE "+a.ident(db)+" FROM DISK="+a.qlit(inside)+" WITH "+",".join(moves)+", CHECKSUM, RECOVERY, STATS=10")
        req(c.execute("SELECT state_desc FROM sys.databases WHERE name=?",db).fetchone()[0]=="ONLINE","Restored database not ONLINE")
        s["phase"]="RESTORED";put(work/"instance.json",s)
        cmd("docker","exec",cid,"rm","--",inside)
        print("OPT09_RESTORE_SQL_PASS",db,flush=True)
    finally:master.close()

def validate(work,s,m,package,connect,pyodbc):
    out=work/"validation";out.mkdir(exist_ok=True)
    with a.checked_zip(package/"OPT07A_R2_EVIDENCE.zip",b.A_SHA) as z:
        physical=json.loads(z.read("physical_census.json"));schema=json.loads(z.read("schema_snapshot.json"));source=json.loads(z.read("source_census.json"))
    with a.checked_zip(package/"OPT07B_EVIDENCE.zip","1646f86dbe1b171e64b5185641c1a57ddd3e6d6adbe3cd949f58767ac3607126") as z:
        expected={n:hashlib.sha256(z.read(n)).hexdigest() for n in ("national_monthly.csv","regional_monthly.csv","integration_smoke_panel.csv")}
        expected_panel=json.loads(z.read("integration_review.json"))
    prior,c5,loaders,baseline,global_summary,_=p.evidence(package/"OPT06B_R3_EVIDENCE.zip")
    native=b.native_maps(b.original_inventory(package/"OPT06B_R3_EVIDENCE.zip"))
    conn=p.wait_for_sql(connect,pyodbc.Error,s["database"],{"server_version":m["sql_server_version"],"edition":m["sql_server_edition"]},lambda:p.connection_state(s["container_id"]),lambda v:put(out/"sql_readiness.json",v))
    try:
        c=conn.cursor();c.execute("SET NOCOUNT ON; SET XACT_ABORT ON; SET LOCK_TIMEOUT 30000")
        current=schema_snapshot(SimpleNamespace(qrows=qrows),c)
        req(current==schema,"Restored schema mismatch")
        req(p.census(c,current,baseline)==physical["counts"],"Restored physical census")
        req(p.sources(c,current)==source,"Restored source census")
        r3.verify_live(c,prior);p.c5_live(c,c5,loaders)
        req(p.mimit_partitions(c,global_summary)==182,"Restored partitions")
        b.inventories_live(c,native)
        national,metrics=b.monthly(c,out);panel=b.integration(c,national,out)
        req({k:v for k,v in panel.items() if k!="seconds"}=={k:v for k,v in expected_panel.items() if k!="seconds"},"Restored panel metrics")
        req(all(a.sha(out/n)==h for n,h in expected.items()),"Restored semantic CSV byte equality")
        conn.rollback()
        # Copy the independently observed physical dictionary as delivery evidence.
        put(out/"schema_snapshot.json",current)
        put(out/"physical_census.json",{"database":s["database"],"counts":physical["counts"],"tables":107,"physical_rows":43069215})
        put(out/"source_census.json",source)
        put(out/"semantic_review.json",{"metrics":metrics,"panel":panel,"exact_csv_sha256":expected})
        print("OPT09_LOGICAL_REGRESSION_PASS",flush=True)
    finally:conn.close()

def selftest():
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);parts=[]
        for i,data in enumerate((b"abc",b"def"),1):
            name="part"+str(i);(root/name).write_bytes(data)
            parts.append({"name":name,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
        m={"backup":{"parts":parts,"bytes":6,"sha256":hashlib.sha256(b"abcdef").hexdigest()}}
        assemble(m,root,root/"test.bak")
        req((root/"test.bak").read_bytes()==b"abcdef","Assembly fixture")
        assemble(m,root,root/"test.bak")
        (root/"part1").write_bytes(b"bad")
        try:assemble(m,root,root/"bad.bak")
        except RuntimeError:pass
        else:raise AssertionError("Corruption accepted")
    print("DELIVERY_SELF_TEST_PASS",flush=True)

def main(argv=None):
    ap=argparse.ArgumentParser()
    ap.add_argument("--mode",choices=("analytical","full"),default="analytical")
    ap.add_argument("--work-dir",type=Path)
    ap.add_argument("--publish-package",type=Path)
    ap.add_argument("--opt08a-evidence",type=Path)
    ap.add_argument("--existing-container")
    ap.add_argument("--verify",action="store_true")
    ap.add_argument("--rebuild",action="store_true")
    ap.add_argument("--self-test",action="store_true")
    x=ap.parse_args(argv)
    if x.self_test:selftest();return
    req(x.mode=="analytical","Full release not certified; no analytical substitution")
    req(not x.rebuild,"Integrated source rebuild not yet delivered; use backup restore")
    req(x.work_dir is not None,"Specify a local --work-dir outside the repository")
    work=x.work_dir.resolve();root=Path(__file__).resolve().parents[2]
    req(not work.is_relative_to(root),"Work directory must be outside repository")
    work.mkdir(parents=True,exist_ok=True)
    if x.publish_package:
        req(x.opt08a_evidence is not None and not x.verify,"Publication requires OPT08A evidence")
        source=x.opt08a_evidence.resolve();stage=work/"OPT08A_EVIDENCE.zip"
        req(a.sha(source)==E08_SHA,"OPT08A evidence pin")
        if not stage.exists():shutil.copyfile(source,stage)
        publish(x.publish_package.resolve(),stage,work/"publication.json");return
    status="FAIL";start=time.perf_counter();s=None
    lock=work/"delivery.lock";lock.mkdir()
    try:
        package=work/"download"
        if x.verify:
            m=manifest(package/"manifest.json")
            for e in entries(m):verify_file(package/e["name"],e)
            req((work/"instance.json").is_file(),"No owned restore to verify")
            s=a.read(work/"instance.json");req(s["phase"]=="RESTORED","Restore not completed")
            s=own_instance(work,x.existing_container)
        else:
            req(shutil.disk_usage(work).free>=40*GIB,"Require 40 GiB free host space before download/restore")
            m=download(package)
            assemble(m,package,work/"analytical.bak")
            s=own_instance(work,x.existing_container)
        port,pwd=sql_info(s["container_id"])
        import pyodbc
        req(pyodbc.version=="5.5.0","Install pinned pyodbc 5.5.0 manually")
        pyodbc.pooling=False
        def connect(db,auto):return pyodbc.connect(r2.conn_string(port,pwd,db),autocommit=auto,timeout=10)
        if not x.verify:restore(work,s,m,work/"analytical.bak",connect,pyodbc)
        validate(work,s,m,package,connect,pyodbc)
        status="PASS_INDEPENDENT_RESTORE_REGRESSION"
        print("OPT09_RESTORE_REGRESSION_PASS",s["database"],"127.0.0.1,"+port,flush=True)
    except (Exception,KeyboardInterrupt) as ex:
        put(work/"error.json",{"type":type(ex).__name__,"error":str(ex),"traceback":traceback.format_exc()})
        print("OPT09_STOP",type(ex).__name__,str(ex),flush=True)
    finally:
        lock.rmdir()
        put(work/"summary.json",{"status":status,"seconds":round(time.perf_counter()-start,3),"database":s["database"] if s else None,
                                 "release_tag":TAG,"backup_sha256":BACKUP_SHA,"same_existing_container":bool(s and not s["owned_container"]),
                                 "full_db_modified":False,"independent_restore_pass":status=="PASS_INDEPENDENT_RESTORE_REGRESSION"})
        dest=work/("WDS_OPT09_EVIDENCE_"+str(time.time_ns())+".zip")
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for n in ("summary.json","error.json"):
                if (work/n).is_file():z.write(work/n,n)
            for f in sorted((work/"validation").glob("*")):
                if f.suffix in (".json",".csv"):z.write(f,"validation/"+f.name)
        print("OPT09_EVIDENCE",dest,a.sha(dest),flush=True)
    if status!="PASS_INDEPENDENT_RESTORE_REGRESSION":sys.exit(2)

if __name__=="__main__":main()
