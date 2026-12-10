#!/usr/bin/env python3
"""OPT06B R3: C5-only continuation from accepted R2. Never reload C4 or MIMIT."""
import argparse,csv,hashlib,io,json,os,re,subprocess,sys,time,traceback,zipfile
from pathlib import Path,PurePosixPath
import load_cat4_cat5_analytical as r2
import load_mimit_analytical as a

R2_SHA="1b3c0cf83d75f3a9564ff17af148bbb14e6ef91d20a530a750d1e63e3e3cc0e6"
EU=r2.C5+"eu-sanctions/"
req=a.req
put=a.put
read=a.read
sha=a.sha
count=a.count

def choose_originals(events,provs,regimes,manifests):
    shas={e[k] for e in events for k in ("source_snapshot_sha256","date_evidence_sha256","effective_evidence_sha256") if e[k]}
    shas.update(r["source_snapshot_sha256"] for r in provs+regimes)
    where={}
    for rows in manifests:
        for r in rows:
            if r["status"]=="ok":where[r["sha256"]]=r["snapshot_file"]
    req(shas<=where.keys(),"EU original missing from manifest")
    out={}
    for s in sorted(shas):
        path=where[s];q=PurePosixPath(path)
        req(re.fullmatch("[0-9a-f]{64}",s) and not q.is_absolute() and ".." not in q.parts and "\\" not in path and ":" not in path,"Unsafe EU original")
        out[EU+"raw/"+path]=s
    req(len(out)==len(shas),"Conflicting original path")
    return out

def stage_eu(x,work):
    m=json.loads(r2.raw(x.repo,r2.REF,r2.GAP+"M4_C5_EXACT_LOAD_ROUTES_20261208.json",r2.C5PIN))
    v=next(v for v in m["datasets"] if v["d"]=="eu-sanctions")
    csv.field_size_limit(10**9)
    for pin in v["raw_manifests"]+v["structured_csv_inventory"]:
        f=r2.materialize(x.repo,r2.REF,pin["path"],work,pin["git_blob"])
        req(f.stat().st_size==pin["bytes"] and sha(f)==pin["expected_sha256"],"EU input SHA "+pin["path"])
    def rows(p):
        with p.open(encoding="utf-8",newline="") as f:return list(csv.DictReader(f))
    proc=work/EU/"processed"
    events,provs,regimes=[rows(proc/n) for n in ("policy_events.csv","sanction_energy_provisions.csv","sanction_act_regimes.csv")]
    req(tuple(map(len,(events,provs,regimes)))==(307,466,310),"EU census")
    selected=choose_originals(events,provs,regimes,[rows(p) for p in sorted((work/EU/"raw").glob("SNAPSHOT_MANIFEST_*.csv"))])
    req(len(selected)==v["facts"]["source_snapshots"]==307,"EU exact source census")
    tree=subprocess.check_output(["git","-C",str(x.repo),"ls-tree","-r","-z",r2.REF,"--",EU+"raw/"])
    paths={}
    for item in tree.split(b"\0"):
        if not item:continue
        meta,path=item.split(b"\t",1);mode,kind,oid=meta.decode("ascii").split()
        if kind=="blob" and mode=="100644":paths[path.decode("utf-8")]=oid
    req(selected.keys()<=paths.keys(),"EU required original absent from frozen tree")
    pending=[]
    for path,digest in selected.items():
        dest=work/path
        if dest.exists():req(sha(dest)==digest,"Existing EU original differs "+path)
        else:pending.append((path,digest,paths[path]))
    # Partial clone: check local objects without lazy fetching; request missing
    # reachable blobs in bounded batches. If unsupported, normal cat-file can
    # still retrieve from the promisor remote. Never alter source working tree.
    ids=sorted({oid for _,_,oid in pending})
    if ids:
        env=dict(os.environ,GIT_NO_LAZY_FETCH="1")
        q=subprocess.run(["git","-C",str(x.repo),"cat-file","--batch-check"],input=("\n".join(ids)+"\n").encode(),stdout=subprocess.PIPE,env=env,check=True)
        missing=[l.split()[0] for l in q.stdout.decode("ascii").splitlines() if l.endswith(" missing")]
        for i in range(0,len(missing),64):
            v=missing[i:i+64]
            rc=subprocess.run(["git","-C",str(x.repo),"fetch","--no-tags","--no-write-fetch-head","origin",*v]).returncode
            if rc:print("OPT06B_R3_BULK_PREFETCH_FALLBACK",flush=True);break
        # Bounded batches avoid Windows command-line limits and excessive RAM.
        for i in range(0,len(pending),16):
            chunk=pending[i:i+16]
            b=subprocess.check_output(["git","-C",str(x.repo),"cat-file","--batch"],input=("\n".join(v[2] for v in chunk)+"\n").encode())
            f=io.BytesIO(b)
            for path,digest,oid in chunk:
                header=f.readline().decode("ascii").split()
                req(len(header)==3 and header[:2]==[oid,"blob"],"EU blob response "+path)
                data=f.read(int(header[2]));req(f.read(1)==b"\n" and a.blob(data)==oid and hashlib.sha256(data).hexdigest()==digest,"EU exact original "+path)
                dest=work/path;dest.parent.mkdir(parents=True,exist_ok=True)
                tmp=dest.with_name(dest.name+".r3.tmp");tmp.write_bytes(data);tmp.replace(dest)
            req(not f.read(),"Unexpected batch bytes")
            print("OPT06B_R3_EU_STAGE",min(i+16,len(pending)),len(pending),flush=True)
    for path,digest in selected.items():req(sha(work/path)==digest,"EU final original SHA "+path)
    print("OPT06B_R3_EU_ORIGINALS_PASS",len(selected),"new",len(pending),flush=True)
    return {"count":len(selected),"new_files":len(pending),"bytes":sum((work/k).stat().st_size for k in selected),"originals":{k:{"sha256":v,"git_blob":paths[k]} for k,v in selected.items()}}

def accepted_report(x):
    with a.checked_zip(x.r2_evidence,R2_SHA) as z:
        s=json.loads(z.read("summary.json"));err=json.loads(z.read("error.json"));r=json.loads(z.read("report.json"))
        req(s["status"]=="PARTIAL" and "build_loader_eu_sanctions.py" in err["error"],"R2 failure identity")
        req(set(r)=={"migrations","hicp","native","docs_oil","mase"} and len(r["migrations"])==14 and len(r["hicp"])==5 and len(r["native"])==25,"R2 accepted report scope")
        for n,pin in (("prior_WDS_OPT06A_EVIDENCE.zip",r2.EVIDENCE),("prior_WDS_OPT06B_R1_EVIDENCE.zip",r2.R1_EVIDENCE)):
            data=z.read(n);req(hashlib.sha256(data).hexdigest()==pin,"Nested evidence "+n)
            with zipfile.ZipFile(io.BytesIO(data)) as inner:req(inner.testzip() is None,"Nested CRC "+n)
        req(r["docs_oil"]["documents"]==88604 and r["docs_oil"]["oil_revisions"]==151522 and all(n==0 for _,n in r["docs_oil"]["second"]),"R2 docs acceptance")
        m=r["mase"];expected={"sources.csv":3,"snapshots.csv":724,"facts.csv":983925,"evidence.csv":1074148,"decisions.csv":1023,"core_map.csv":1353}
        req({k:v["rows"] for k,v in m["expected"].items()}==expected and m["first"]["readback"]==m["second"]["readback"]==m["expected"] and not any(m["second"]["inserted"].values()) and all(m["rollback"].values()),"R2 MASE acceptance")
        return r

def verify_live(c,r):
    expected={("migration_083_packed" if k=="083" else k):v for k,v in r["migrations"].items()}
    expected.update({"HICP_"+k:v for k,v in r["hicp"].items()})
    expected.update({"native_"+k:v for k,v in r["native"].items()})
    expected.update(C4_documents_oil=r["docs_oil"],C4_MASE=r["mase"])
    req(len(expected)==46,"C4 and migrations receipt scope")
    for key,v in expected.items():
        got=r2.receipt(c,key)
        req(got is not None and got[1]==v,"Prior live receipt "+key)
    for v in r["native"].values():r2.native_verify(c,v)
    for code,v in r["hicp"].items():
        got=c.execute("SELECT COUNT_BIG(*),SUM(CONVERT(BIGINT,s.numeric_count)),SUM(CONVERT(BIGINT,s.missing_count)) FROM wds.hicp_packed_series s JOIN wds.hicp_packed_scope f ON f.scope_id=s.scope_id WHERE f.scope_code=? AND f.complete=1",code).fetchone()
        req(tuple(got)==(v["series"],v["numeric"],v["missing"]),"HICP live scope "+code)
    for table,n in (("cat4_document_cells",88604),("cat4_oil_revisions",151522),("cat4_oil_revision_pairs",2),("fuel_demand",983925),("fuel_demand_evidence",1074148),("fuel_demand_decisions",1023),("fuel_demand_core_map",1353)):
        req(count(c,"SELECT COUNT_BIG(*) FROM wds."+a.ident(table))==n,"C4 live census "+table)
    req(count(c,"SELECT COUNT_BIG(*) FROM wds.hicp_packed_scope WHERE complete=1")==5 and count(c,"SELECT COUNT_BIG(*) FROM wds.cat4_native_scopes WHERE mode='FULL' AND complete=1")==25,"C4 complete scope census")
    r2.check_mimit(c)
    print("OPT06B_R3_PRIOR_46_RECEIPTS_PASS",flush=True)

def selftest():
    e=[{"source_snapshot_sha256":"a"*64,"date_evidence_sha256":"a"*64,"effective_evidence_sha256":""}]
    m=[[{"status":"ok","sha256":"a"*64,"snapshot_file":"old/file.xhtml"}],[{"status":"ok","sha256":"a"*64,"snapshot_file":"new/file.xhtml"}]]
    req(choose_originals(e,[],[],m)=={EU+"raw/new/file.xhtml":"a"*64},"Manifest latest-copy fixture")
    try:choose_originals(e,[],[],[[{"status":"ok","sha256":"a"*64,"snapshot_file":"../bad"}]])
    except RuntimeError:pass
    else:raise AssertionError("Unsafe path accepted")
    print("OPT06B_R3_SELF_TEST_PASS",flush=True)

def main():
    ap=argparse.ArgumentParser()
    for n in ("repo","cache","build","out","r2-evidence","b02","b03e2"):ap.add_argument("--"+n,type=Path)
    ap.add_argument("--self-test",action="store_true");x=ap.parse_args();selftest()
    if x.self_test:return
    keys=("repo","cache","build","out","r2_evidence","b02","b03e2")
    req(all(getattr(x,k) for k in keys),"Paths required")
    for k in keys:setattr(x,k,getattr(x,k).resolve())
    req(x.build.is_dir() and x.cache.is_dir() and not x.out.exists() and not x.build.is_relative_to(x.repo),"Existing build paths")
    x.out.mkdir(parents=True);lock=x.cache/"b03_lock";locked=False;conn=None;status="PARTIAL";t0=time.perf_counter();report={}
    try:
        import pyodbc
        pyodbc.pooling=False;req(pyodbc.version=="5.5.0","ODBC pin")
        lock.mkdir();locked=True
        prior=accepted_report(x);report=dict(prior)
        identity=read(x.build/"identity.json");req(identity["database"]=="WDS_analytical_"+a.CHECKPOINT_SHA[:12] and identity["global_zip_sha256"]==a.GLOBAL_SHA,"Analytical identity")
        f1=a.helper(x.repo,a.F1REF,"build_integrated_f1.py",a.F1BLOB);p=f1.pinned(x.repo,f1.PREF,"b03f_capacity_pilot.py",f1.PBLOB)
        aa=p.helper(x.repo,p.AREF,"build_integrated_a.py",p.ABLOB);dd=p.helper(x.repo,p.DREF,"build_integrated_d.py",p.DBLOB)
        db02=a.helper(x.repo,a.DB02REF,"db02_mimit_cumulative.py",a.DB02BLOB)
        old,st=p.evidence(x.b03e2);e,_,_=aa.load_evidence(x.b02)
        req(st==aa.read(x.cache/"b03_instance.json") and st["container_id"]==identity["container_id"] and st["database"]!=identity["database"],"Full/analytical identity")
        actual,port,pwd=aa.instance(x.cache,e);req(actual==st,"SQL instance changed")
        roots,_=db02.backing_disks(None)
        def guard():return db02.capacity(aa,x.cache,x.out,st,roots=roots,minimum=35*a.GIB)
        guard()
        work=x.build/"opt06b-code";req(work.is_dir(),"Missing R2 code")
        stage=stage_eu(x,work);put(x.out/"eu_original_review.json",stage)
        # Reconstruct and verify all certified C5 SQL bytes before any write.
        m,ds,loaders=r2.c5_prepare(x,work)
        req(len(loaders)==6,"C5 loader count")
        put(x.out/"c5_loader_review.json",{k:{"sha256":sha(v),"bytes":v.stat().st_size} for k,v in loaders.items()})
        print("OPT06B_R3_ALL_C5_LOADERS_PASS",len(loaders),flush=True)
        conn=pyodbc.connect(r2.conn_string(port,pwd,identity["database"]),autocommit=False,timeout=10)
        c=conn.cursor();c.execute("SET XACT_ABORT ON; SET ANSI_NULLS ON; SET ANSI_PADDING ON; SET ANSI_WARNINGS ON; SET ARITHABORT ON; SET CONCAT_NULL_YIELDS_NULL ON; SET QUOTED_IDENTIFIER ON; SET NUMERIC_ROUNDABORT OFF; SET NOCOUNT ON")
        req(c.execute("SELECT DB_NAME()").fetchone()[0]==identity["database"],"SQL target")
        verify_live(c,prior)
        for t,s,n in (("oil_market_prices","FUEL_MARKET__BRENT_CRUDE",9132),("oil_production_series","FUEL_MARKET__OPEC_PRODUCTION",522),("oil_production","FUEL_MARKET__OPEC_PRODUCTION",117527)):
            req(r2.source_count(c,t,s)==n,"C5 certified partner "+t)
        req(count(c,"SELECT COUNT_BIG(*) FROM wds.fuel_prices WHERE source_id='MASE_MONTHLY_FUEL_PRICES' AND frequency='month'")==740,"C5 MASE partner")
        conn.commit();guard()
        report["c5"]=r2.c5_load(conn,work,m,ds,loaders)
        c=conn.cursor()
        verify_live(c,prior)
        req(len(report["c5"])==6 and all(v["exact_loader_repeat"] for v in report["c5"].values()),"C5 acceptance census")
        schema=dd.schema_snapshot(aa,c);req(schema["untrusted"][0]["n"]==0,"SQL constraint trust")
        tables=[v["name"] for v in schema["objects"] if v["type"]=="U"]
        census=dd.totals(c,tables)
        put(x.out/"final_census.json",{"database":identity["database"],"counts":census,"physical_rows":sum(census.values()),"trusted":True,"mimit_groups":r2.COUNTS,"hicp_scopes":5,"native_scopes":25,"full_db_modified":False,"global_certification":False,"capacity":guard()})
        conn.commit();status="PASS_C4_C5_SQL_CANDIDATE_NOT_FINAL"
        print("OPT06B_C4_C5_SQL_PASS",len(tables),sum(census.values()),flush=True)
    except (Exception,KeyboardInterrupt) as ex:
        if conn:conn.rollback()
        put(x.out/"error.json",{"type":type(ex).__name__,"error":str(ex),"traceback":traceback.format_exc()})
        print("OPT06B_R3_STOP",type(ex).__name__,str(ex),flush=True)
    finally:
        if conn:conn.close()
        if locked:lock.rmdir()
        put(x.out/"report.json",report)
        put(x.out/"summary.json",{"status":status,"seconds":round(time.perf_counter()-t0,3),"final_db_ready":False})
        dest=x.out/"WDS_OPT06B_EVIDENCE.zip"
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(x.out.glob("*.json")):z.write(f,f.name)
            if x.r2_evidence.is_file() and sha(x.r2_evidence)==R2_SHA:z.write(x.r2_evidence,"prior_WDS_OPT06B_R2_EVIDENCE.zip")
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("OPT06B_EVIDENCE",dest,sha(dest),flush=True)
    if status!="PASS_C4_C5_SQL_CANDIDATE_NOT_FINAL":sys.exit(2)
if __name__=="__main__":main()
