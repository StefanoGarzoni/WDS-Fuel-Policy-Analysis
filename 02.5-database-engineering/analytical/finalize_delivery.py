#!/usr/bin/env python3
"""Archive accepted restore evidence, test least-privilege SQL access, promote private Release.
Uses the existing certified restore; no backup transfer, rebuild or new database."""
import argparse
import hashlib
import json
import re
import secrets
import shutil
import sys
import time
import zipfile
from pathlib import Path
import delivery as d
import load_mimit_analytical as a
import opt07a_live_census as p

REQ=d.req
DB="WDS_analytical_restore_a83b59ef93d66d1f"
SCHEMA_SHA="12f052627f6350fd433085f1aa6cf941afb4a5b67a0fe48cc424eaf081c92b09"
SOURCE_SHA="def1579a5a94dbe8ec4f4f7184682e80536413f22d2eaeac385ee0ee49399938"
EXPECTED={"national_monthly.csv":"ed858b0ee25e56e0ece2d2320d664ba17d28806364e433f17f4835ae7df1b3ef",
          "regional_monthly.csv":"ffb7381ac4cd55f932ac37d5e495f792e1fe30610b8fbb1453908a26b750fa01",
          "integration_smoke_panel.csv":"94b70a1b5fc9429d7aadaf20f7e13f1f917802eb9e0044530f77bbf5eba5c7b7"}
RELEASE_ID=477946296

def accepted_evidence(path):
    d.verify_file(path,d.RESTORE_EVIDENCE)
    with a.checked_zip(path,d.RESTORE_EVIDENCE["sha256"]) as z:
        s=json.loads(z.read("summary.json"))
        REQ(s["status"]=="PASS_INDEPENDENT_RESTORE_REGRESSION" and s["independent_restore_pass"] and s["database"]==DB and s["backup_sha256"]==d.BACKUP_SHA and s["same_existing_container"] and not s["full_db_modified"],"Restore acceptance")
        schema=z.read("validation/schema_snapshot.json");source=z.read("validation/source_census.json")
        REQ(hashlib.sha256(schema).hexdigest()==SCHEMA_SHA and hashlib.sha256(source).hexdigest()==SOURCE_SHA,"Schema/source pin")
        physical=json.loads(z.read("validation/physical_census.json"))
        REQ(len(physical["counts"])==107 and sum(physical["counts"].values())==43069215,"Physical census")
        for n,h in EXPECTED.items():REQ(hashlib.sha256(z.read("validation/"+n)).hexdigest()==h,"Semantic CSV pin "+n)
        return s, json.loads(schema),physical,json.loads(source)

def reader_test(work,m,expected):
    import pyodbc
    REQ(pyodbc.version=="5.5.0","ODBC pin")
    pyodbc.pooling=False
    s=a.read(work/"instance.json")
    REQ(s["database"]==DB and s["phase"]=="RESTORED" and s["backup_sha256"]==d.BACKUP_SHA,"Existing accepted restore identity")
    s=d.own_instance(work,s["container_id"])
    port,pwd=d.sql_info(s["container_id"])
    def admin_connect(db,auto):
        return pyodbc.connect("DRIVER={ODBC Driver 18 for SQL Server};SERVER=127.0.0.1,"+port+";DATABASE="+db+";UID=sa;PWD="+pwd+";Encrypt=yes;TrustServerCertificate=yes;",autocommit=auto,timeout=10)
    dbadmin=p.wait_for_sql(admin_connect,pyodbc.Error,DB,{"server_version":m["sql_server_version"],"edition":m["sql_server_edition"]},lambda:p.connection_state(s["container_id"]),lambda _:None)
    try:
        c=dbadmin.cursor()
        REQ(d.schema_snapshot(type("Adapter",(),{"qrows":staticmethod(d.qrows)})(),c)==expected,"Restored schema drift")
        dbadmin.rollback()
    finally:dbadmin.close()
    # Temporary least-privilege login, random secret never written or printed.
    name="wds_smoke_"+secrets.token_hex(8)
    secret="Wds!A9"+secrets.token_urlsafe(24)
    master=admin_connect("master",True);target=None;reader=None;login_created=user_created=False
    try:
        mc=master.cursor()
        REQ(mc.execute("SELECT COUNT(*) FROM sys.server_principals WHERE name=?",name).fetchone()[0]==0,"Login collision")
        mc.execute("CREATE LOGIN "+a.ident(name)+" WITH PASSWORD="+a.qlit(secret)+", CHECK_POLICY=ON, DEFAULT_DATABASE="+a.ident(DB))
        login_created=True
        target=admin_connect(DB,True);tc=target.cursor()
        REQ(tc.execute("SELECT COUNT(*) FROM sys.database_principals WHERE name=?",name).fetchone()[0]==0,"User collision")
        tc.execute("CREATE USER "+a.ident(name)+" FOR LOGIN "+a.ident(name));user_created=True
        tc.execute("GRANT SELECT ON SCHEMA::wds TO "+a.ident(name))
        reader=pyodbc.connect("DRIVER={ODBC Driver 18 for SQL Server};SERVER=127.0.0.1,"+port+";DATABASE="+DB+";UID="+name+";PWD="+secret+";Encrypt=yes;TrustServerCertificate=yes;",autocommit=False,timeout=10)
        rc=reader.cursor()
        REQ(tuple(rc.execute("SELECT DB_NAME(),USER_NAME(),IS_SRVROLEMEMBER('sysadmin')").fetchone())==(DB,name,0),"Reader identity")
        perms={}
        for perm in ("SELECT","INSERT","UPDATE","DELETE","ALTER","CONTROL"):
            v=rc.execute("SELECT HAS_PERMS_BY_NAME('wds.fuel_prices_province_monthly','OBJECT',?)",perm).fetchone()[0]
            perms[perm]=int(v) if v is not None else None
        REQ(perms=={"SELECT":1,"INSERT":0,"UPDATE":0,"DELETE":0,"ALTER":0,"CONTROL":0},"Reader permission scope")
        REQ(rc.execute("SELECT COUNT_BIG(*) FROM wds.fuel_prices_province_monthly").fetchone()[0]==423402,"Reader aggregate census")
        REQ(rc.execute("SELECT TOP (1) period_start,eligible_count FROM wds.fuel_prices_province_monthly ORDER BY period_start").fetchone() is not None,"Reader query")
        denied=False
        try:rc.execute("UPDATE wds.fuel_prices_province_monthly SET eligible_count=eligible_count WHERE 1=0")
        except pyodbc.Error as ex:
            denied="229" in str(ex)
        finally:reader.rollback()
        REQ(denied,"Expected explicit UPDATE permission denial (229)")
        result={"database":DB,"server":"127.0.0.1,"+port,"permissions":perms,"monthly_rows":423402,"select_pass":True,"update_denied":True}
    finally:
        if reader:reader.close()
        try:
            if user_created:target.cursor().execute("DROP USER "+a.ident(name))
        finally:
            if target:target.close()
            try:
                if login_created:master.cursor().execute("DROP LOGIN "+a.ident(name))
            finally:master.close()
    result["temporary_reader_removed"]=True
    print("OPT09_READ_ONLY_ACCESS_PASS",flush=True)
    return result

def archive_and_promote(m,proof,out):
    d.private()
    release,assets=d.release(m)
    REQ(release["id"]==RELEASE_ID,"Release ID")
    name=d.RESTORE_EVIDENCE["name"]
    dest=out/name
    if not dest.exists():shutil.copyfile(proof,dest)
    d.verify_file(dest,d.RESTORE_EVIDENCE)
    if name not in assets:
        REQ(release["prerelease"],"Final release missing evidence")
        d.gh("release","upload",d.TAG,dest,"--repo",d.REPO)
    release,assets=d.release(m)
    REQ(name in assets and assets[name].get("digest")=="sha256:"+d.RESTORE_EVIDENCE["sha256"] and len(assets)==16,"Restore evidence asset pin")
    if release["prerelease"]:
        d.gh("release","edit",d.TAG,"--repo",d.REPO,"--prerelease=false","--latest=false",
             "--title","WDS analytical database - verified restore 2026-12-11",
             "--notes","Analytical profile: clean-clone download and independent database restore verified on the fixed PC using the same SQL Server instance. 107 tables, 43,069,215 physical rows; exact schema/source census and three semantic CSVs. SQL read-only smoke test passed. See main README and 02.5-database-engineering/SETUP_DATABASE.md for setup. Original backup manifest and all asset hashes remain unchanged. Full/source rebuild and fresh-container/cross-host restore are not certified.")
    release,assets=d.release(m)
    REQ(release["id"]==RELEASE_ID and not release["prerelease"] and len(assets)==16,"Final release acceptance")
    return {"release_id":release["id"],"tag":d.TAG,"url":release["html_url"],"prerelease":False,"assets":len(assets),"restore_evidence_id":assets[name]["id"],"restore_evidence_sha256":d.RESTORE_EVIDENCE["sha256"]}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--restore-work",required=True,type=Path)
    ap.add_argument("--evidence",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    x=ap.parse_args();work=x.restore_work.resolve();proof=x.evidence.resolve();out=x.out.resolve()
    REQ(work.is_dir() and not out.exists() and not out.is_relative_to(Path(__file__).resolve().parents[2]),"Existing restore/new external output")
    out.mkdir(parents=True)
    start=time.perf_counter();status="FAIL";lock=work/"delivery.lock";locked=False
    try:
        s,schema,physical,source=accepted_evidence(proof)
        print("OPT09_ACCEPTED_EVIDENCE_PASS",flush=True)
        m=d.manifest(work/"download"/"manifest.json")
        lock.mkdir();locked=True
        reader=reader_test(work,m,schema);a.put(out/"reader_access.json",reader)
        final=archive_and_promote(m,proof,out);a.put(out/"final_release.json",final)
        status="PASS_ANALYTICAL_DELIVERY"
        print("OPT09_FINAL_RELEASE_PASS",final["url"],flush=True)
    except Exception as ex:
        # Never serialize SQL connection strings or randomly generated credentials.
        a.put(out/"error.json",{"type":type(ex).__name__,"stage":"reader_or_release"})
        print("OPT09_FINALIZE_STOP",type(ex).__name__,flush=True)
    finally:
        if locked:lock.rmdir()
        a.put(out/"summary.json",{"status":status,"seconds":round(time.perf_counter()-start,3),"independent_restore_pass":True,"full_certified":False,"fresh_container_certified":False,"research_tables_modified":False})
        dest=out/"WDS_DELIVERY_FINAL_EVIDENCE.zip"
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.glob("*.json")):z.write(f,f.name)
        print("OPT09_FINAL_EVIDENCE",dest,a.sha(dest),flush=True)
    if status!="PASS_ANALYTICAL_DELIVERY":sys.exit(2)

if __name__=="__main__":main()
