#!/usr/bin/env python3
"""OPT07A: read-only live census, prior receipt reconciliation, mapping inventory.
Never import sources, run loaders, change schemas, or certify the final profile."""
import argparse
import collections
import csv
import hashlib
import io
import json
import re
import sys
import subprocess
import time
import traceback
import zipfile
from pathlib import Path

import finish_cat5_r3 as r3
import load_cat4_cat5_analytical as r2
import load_mimit_analytical as a

R3_SHA = "830d238e59e3c373e1dad850bb54477ac10a48bb640f30c3761f60826be43691"
R2_SHA = "1b3c0cf83d75f3a9564ff17af148bbb14e6ef91d20a530a750d1e63e3e3cc0e6"
A_SHA = "c7fe702d65339b39b253fab2062183840ef6881f44a2d41e3b6102ba7a67d0dc"
EXPECTED = {"province":1333, "fuel":69, "brand":354}
C5_KEYS = {"C5_policy-timeline_base","C5_eu-sanctions_base","C5_official-press_base",
           "C5_opec-decisions_base","C5_policy-timeline_add","C5_eu-sanctions_add"}
req = a.req
put = a.put

def inner(z, name, pin):
    raw = z.read(name)
    req(hashlib.sha256(raw).hexdigest() == pin, "Nested SHA " + name)
    x = zipfile.ZipFile(io.BytesIO(raw))
    req(x.testzip() is None and len(x.namelist()) == len(set(x.namelist())), "Nested ZIP " + name)
    return x

def inventories(z, summary):
    result = {}
    groups = {"province": ["province_state"], "fuel": ["fuel_family","price_unit"], "brand": []}
    for kind, expected in EXPECTED.items():
        name = kind + "_inventory"
        raw = z.read("final/" + name + ".csv")
        req(hashlib.sha256(raw).hexdigest() == summary["mapping_inventory"][name], "Inventory SHA " + name)
        rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
        req(len(rows) == expected, "Inventory row count " + name)
        keys = [k for k in rows[0] if k != "observations"]
        req(len({tuple(v[k] for k in keys) for v in rows}) == expected, "Duplicate mapping key " + name)
        req(all(int(v["observations"]) > 0 for v in rows), "Inventory positive counts")
        req(sum(int(v["observations"]) for v in rows) == a.TOTALS["observation_count"], "Inventory conservation " + name)
        buckets = collections.Counter()
        for v in rows:
            if groups[kind]:
                buckets[json.dumps([v[k] for k in groups[kind]], ensure_ascii=False)] += int(v["observations"])
        result[kind] = {"sha256":summary["mapping_inventory"][name], "rows":expected,
                        "observations":a.TOTALS["observation_count"], "groups":dict(buckets)}
    return result

def evidence(path):
    with a.checked_zip(path, R3_SHA) as z:
        s = json.loads(z.read("summary.json"))
        req(s["status"] == "PASS_C4_C5_SQL_CANDIDATE_NOT_FINAL" and not s["final_db_ready"], "R3 status")
        report = json.loads(z.read("report.json"))
        loader = json.loads(z.read("c5_loader_review.json"))
        eu = json.loads(z.read("eu_original_review.json"))
        req(eu["count"] == len(eu["originals"]) == 307, "EU census")
        req(set(report["c5"]) == C5_KEYS and len(loader) == 6, "C5 scope")
        nchecks = 0
        for v in report["c5"].values():
            req(v["exact_loader_repeat"] is True, "C5 idempotence")
            for checks in v["checks"].values():
                req(checks and all(q["result"] == "PASS" for q in checks), "C5 validator evidence")
                nchecks += len(checks)
        req(nchecks == 141, "C5 validator census")
        with inner(z, "prior_WDS_OPT06B_R2_EVIDENCE.zip", R2_SHA) as p:
            prior = json.loads(p.read("report.json"))
            req({k:v for k,v in report.items() if k != "c5"} == prior, "R2/R3 report identity")
            req(len(prior["migrations"]) + len(prior["hicp"]) + len(prior["native"]) + 2 == 46, "Prior receipt count")
            with inner(p, "prior_WDS_OPT06A_EVIDENCE.zip", A_SHA) as opta:
                baseline = json.loads(opta.read("restored_base.json"))["counts"]
                req(len(baseline) == 64 and sum(baseline.values()) == 13748528, "Baseline census")
                with inner(opta, "prior_WDS_OPT_GLOBAL_EVIDENCE.zip", a.GLOBAL_SHA) as g:
                    summary = json.loads(g.read("summary.json"))
                    req(summary["quarters"] == 47 and summary["totals"] == a.TOTALS, "MIMIT reference")
                    maps = inventories(g, summary)
    return prior, report["c5"], loader, baseline, summary, maps

def census(c, schema, baseline):
    # sys.objects.type is CHAR(2): do not compare a padded value to a Python 'U'.
    names = [str(v[0]) for v in c.execute("SELECT t.name FROM sys.tables t JOIN sys.schemas s ON s.schema_id=t.schema_id WHERE s.name=N'wds' ORDER BY t.name").fetchall()]
    req(len(names) > 64 and len(set(names)) == len(names), "Nonempty complete table census")
    catalog = {v["name"] for v in schema["objects"] if str(v["type"]).strip() == "U"}
    req(set(names) == catalog and set(baseline) <= catalog, "Independent schema table set")
    counts = {}
    for table in names:
        counts[table] = a.count(c, "SELECT COUNT_BIG(*) FROM [wds]." + a.ident(table))
    req(sum(counts.values()) >= 13748528 + sum(v[1] for v in a.GRAINS.values()), "Physical census floor")
    req(all(counts[k] >= n for k,n in baseline.items()), "Baseline loss detected")
    for k in ("station_fuel_prices","station_registry_snapshots","stations",
              "aci_source_rows","aci_stock_matrix_rows","unrae_registration_observations","ev_registrations"):
        req(counts[k] == baseline[k], "Unexpected baseline count change " + k)
    return counts

def mimit_partitions(c, summary):
    r2.check_mimit(c)
    receipts = c.execute("SELECT grain,relative_path,partition_sha256,source_rows,observation_count FROM wds.opt_mimit_receipt").fetchall()
    got = {(str(v[0]).strip(), str(v[1])):(bytes(v[2]).hex(),int(v[3]),int(v[4])) for v in receipts}
    req(len(got) == len(receipts) == 182, "Unique partition receipts")
    want = {(grain,v["path"]):(v["sha256"],v["rows"]) for grain,scope in summary["outputs"].items() for v in scope["files"]}
    req(set(got)==set(want) and all(got[k][:2]==v for k,v in want.items()), "Partition reference mismatch")
    for grain,(table,n) in a.GRAINS.items():
        q = "SELECT partition_sha256,COUNT_BIG(*),SUM(CONVERT(BIGINT,observation_count)) FROM wds."+a.ident("fuel_prices_province_"+table)+" GROUP BY partition_sha256"
        actual = {bytes(v[0]).hex():(int(v[1]),int(v[2])) for v in c.execute(q).fetchall()}
        expected = {v[0]:v[1:] for k,v in got.items() if k[0]==grain}
        req(actual==expected, "Live partition census " + grain)
    return len(got)

def c5_live(c, report, loader):
    for key,v in report.items():
        name,kind = key[3:].rsplit("_",1)
        pin = loader[name+("_add" if kind=="add" else "")]["sha256"]
        old = r2.receipt(c,key)
        req(old is not None and old[0]==pin and old[1]==v, "C5 receipt " + key)
        req(all(r2.source_count(c,t,v["source"])==n for t,n in v["counts"].items()), "C5 live source census " + key)
    req(a.count(c,"SELECT COUNT_BIG(*) FROM wds.opt06b_receipt")==52, "Cumulative OPT06B receipts")

def sources(c, schema):
    tables = sorted({v["name"] for v in schema["columns"] if v["col"]=="source_id"
                     and v["name"] in {o["name"] for o in schema["objects"] if str(o["type"]).strip()=="U"}})
    result = {}
    for table in tables:
        q = "SELECT source_id,COUNT_BIG(*) FROM wds."+a.ident(table)+" GROUP BY source_id ORDER BY source_id"
        result[table] = [{"source_id":v[0],"rows":int(v[1])} for v in c.execute(q).fetchall()]
    req("data_sources" in result and result["data_sources"], "Source registry unavailable")
    return result

def connection_state(container_id):
    # Only State; never export Config.Env (contains the local SA password).
    try:
        p = subprocess.run(["docker","inspect","--format","{{json .State}}",container_id],
                           capture_output=True,text=True,timeout=10,check=True)
        state = json.loads(p.stdout)
        return {k:state.get(k) for k in ("Status","Running","Restarting","OOMKilled","Dead","ExitCode","StartedAt","FinishedAt")}
    except (OSError,ValueError,subprocess.SubprocessError) as ex:
        return {"diagnostic_error":type(ex).__name__}

def transient_connect(ex):
    return bool(ex.args) and str(ex.args[0]) in {"08001","08006","08S01","HYT00","HYT01"}

def wait_for_sql(connect, error_type, database, expected, state, report, *,
                 timeout=240, sleep=time.sleep, clock=time.monotonic):
    deadline = clock() + timeout
    attempts = 0
    history = []
    while True:
        attempts += 1
        master = target = None
        stage = "master"
        try:
            master = connect("master", True)
            c = master.cursor()
            ver = c.execute("SELECT CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(128),SERVERPROPERTY('Edition'))").fetchone()
            req(tuple(ver)==(expected["server_version"],expected["edition"]), "SQL version/edition mismatch")
            row = c.execute("SELECT state_desc FROM sys.databases WHERE name=?",database).fetchone()
            req(row is not None, "Analytical database missing; no automatic restore")
            dbstate = str(row[0]).strip()
            if dbstate == "RECOVERING":
                history.append({"attempt":attempts,"stage":"database_recovery","state":dbstate})
            else:
                req(dbstate=="ONLINE", "Analytical database not ONLINE: "+dbstate)
                stage = "analytical"
                target = connect(database, False)
                req(target.cursor().execute("SELECT DB_NAME()").fetchone()[0]==database,"SQL target")
                target.rollback()
                report({"status":"PASS","attempts":attempts,"history":history,"container":state(),"database":database})
                print("OPT07A_SQL_READY",attempts,flush=True)
                ready = target
                target = None
                return ready
        except error_type as ex:
            if not transient_connect(ex):
                report({"status":"NONRETRYABLE","attempts":attempts,"stage":stage,"sqlstate":str(ex.args[0]) if ex.args else None,"history":history,"container":state()})
                raise
            history.append({"attempt":attempts,"stage":stage,"sqlstate":str(ex.args[0])})
        finally:
            if target is not None:target.close()
            if master is not None:master.close()
        snapshot=state()
        report({"status":"WAITING","attempts":attempts,"history":history,"container":snapshot})
        req(snapshot.get("Running") is not False and not snapshot.get("OOMKilled"),"SQL container stopped or OOM; inspect readiness evidence")
        if clock() >= deadline:
            report({"status":"TIMEOUT","attempts":attempts,"history":history,"container":snapshot})
            raise RuntimeError("SQL readiness timeout; inspect sql_readiness.json; no automatic restart or restore")
        print("OPT07A_SQL_WAIT",attempts,history[-1],flush=True)
        sleep(min(4,max(0,deadline-clock())))

def readiness_selftest():
    class FakeError(Exception):pass
    class Cursor:
        def execute(self,sql,*params):
            self.row=("16.0","Developer") if "SERVERPROPERTY" in sql else ("ONLINE",) if "sys.databases" in sql else ("analytical",)
            return self
        def fetchone(self):return self.row
    class Conn:
        def cursor(self):return Cursor()
        def rollback(self):pass
        def close(self):pass
    calls=[]
    reports=[]
    def connect(db,auto):
        calls.append((db,auto))
        if len(calls)==1:raise FakeError("08001")
        return Conn()
    settings={"server_version":"16.0","edition":"Developer"}
    c=wait_for_sql(connect,FakeError,"analytical",settings,lambda:{"Running":True},reports.append,sleep=lambda _:None)
    c.close()
    req(calls==[("master",True),("master",True),("analytical",False)] and reports[-1]["status"]=="PASS","Readiness retry fixture")
    req(not transient_connect(FakeError("28000")) and transient_connect(FakeError("08001")),"SQLSTATE fixture")

def selftest():
    readiness_selftest()
    req({str(v).strip() for v in ("U ","V ","FN")}=={"U","V","FN"}, "Object type fixture")
    req(len(C5_KEYS)==6 and sum(v[1] for v in a.GRAINS.values())==19592220, "Scope fixture")
    print("OPT07A_SELF_TEST_PASS",flush=True)

def main():
    ap = argparse.ArgumentParser()
    for name in ("repo","cache","build","out","r3-evidence","b02","b03e2"):
        ap.add_argument("--"+name,type=Path)
    ap.add_argument("--self-test",action="store_true")
    x=ap.parse_args();selftest()
    if x.self_test:return
    keys=("repo","cache","build","out","r3_evidence","b02","b03e2")
    req(all(getattr(x,k) for k in keys),"Paths required")
    for k in keys:setattr(x,k,getattr(x,k).resolve())
    req(x.build.is_dir() and x.cache.is_dir() and not x.out.exists() and not x.out.is_relative_to(x.repo),"Existing build paths")
    x.out.mkdir(parents=True)
    lock=x.cache/"b03_lock";locked=False;conn=None;status="FAIL";t0=time.perf_counter()
    try:
        prior,c5,loader,baseline,summary,maps=evidence(x.r3_evidence)
        put(x.out/"mapping_inventory_review.json",maps)
        print("OPT07A_R3_EVIDENCE_PASS",flush=True)
        import pyodbc
        pyodbc.pooling=False;req(pyodbc.version=="5.5.0","ODBC pin")
        lock.mkdir();locked=True
        identity=a.read(x.build/"identity.json")
        req(identity["database"]=="WDS_analytical_"+a.CHECKPOINT_SHA[:12] and identity["global_zip_sha256"]==a.GLOBAL_SHA,"Analytical identity")
        f1=a.helper(x.repo,a.F1REF,"build_integrated_f1.py",a.F1BLOB);p=f1.pinned(x.repo,f1.PREF,"b03f_capacity_pilot.py",f1.PBLOB)
        aa=p.helper(x.repo,p.AREF,"build_integrated_a.py",p.ABLOB);dd=p.helper(x.repo,p.DREF,"build_integrated_d.py",p.DBLOB)
        old,st=p.evidence(x.b03e2);e,_,_=aa.load_evidence(x.b02)
        req(st==aa.read(x.cache/"b03_instance.json") and st["container_id"]==identity["container_id"] and st["database"]!=identity["database"],"Full/analytical identity")
        actual,port,pwd=aa.instance(x.cache,e);req(actual==st,"SQL instance changed")
        req(old["counts"]==baseline,"Baseline evidence identity")
        def connect(database, auto):
            return pyodbc.connect(r2.conn_string(port,pwd,database),autocommit=auto,timeout=10)
        conn=wait_for_sql(connect,pyodbc.Error,identity["database"],e,
                          lambda:connection_state(st["container_id"]),
                          lambda report:put(x.out/"sql_readiness.json",report))
        c=conn.cursor()
        c.execute("SET XACT_ABORT ON; SET NOCOUNT ON; SET LOCK_TIMEOUT 30000")
        req(c.execute("SELECT DB_NAME()").fetchone()[0]==identity["database"],"SQL target")
        r3.verify_live(c,prior)
        c5_live(c,c5,loader)
        print("OPT07A_52_RECEIPTS_PASS",flush=True)
        n=mimit_partitions(c,summary)
        print("OPT07A_MIMIT_PARTITIONS_PASS",n,flush=True)
        schema=dd.schema_snapshot(aa,c)
        req(schema["untrusted"][0]["n"]==0,"Constraint trust")
        counts=census(c,schema,baseline)
        put(x.out/"schema_snapshot.json",schema)
        put(x.out/"physical_census.json",{"database":identity["database"],"tables":len(counts),"physical_rows":sum(counts.values()),"counts":counts,"baseline_deltas":{k:counts[k]-v for k,v in baseline.items()},"constraints_trusted":True})
        print("OPT07A_PHYSICAL_CENSUS_PASS",len(counts),sum(counts.values()),flush=True)
        put(x.out/"source_census.json",sources(c,schema))
        # No writes; rollback transaction instead of commit. No loaders or validators
        # with potentially persistent side effects are called here.
        conn.rollback()
        status="PASS_LIVE_CENSUS_NOT_FINAL"
    except (Exception,KeyboardInterrupt) as ex:
        if conn:conn.rollback()
        put(x.out/"error.json",{"type":type(ex).__name__,"error":str(ex),"traceback":traceback.format_exc()})
        print("OPT07A_STOP",type(ex).__name__,str(ex),flush=True)
    finally:
        if conn:conn.close()
        if locked:lock.rmdir()
        put(x.out/"summary.json",{"status":status,"seconds":round(time.perf_counter()-t0,3),"final_db_ready":False,"persistent_sql_writes":False,"full_db_modified":False,"semantic_mapping_complete":False})
        dest=x.out/"WDS_OPT07A_EVIDENCE.zip"
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(x.out.glob("*.json")):z.write(f,f.name)
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("OPT07A_EVIDENCE",dest,a.sha(dest),flush=True)
    if status!="PASS_LIVE_CENSUS_NOT_FINAL":sys.exit(2)

if __name__=="__main__":main()
