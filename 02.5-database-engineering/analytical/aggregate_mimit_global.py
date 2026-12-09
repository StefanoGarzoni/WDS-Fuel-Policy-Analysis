#!/usr/bin/env python3
"""OPT05 fixed-PC resumable MIMIT global aggregation, no SQL mutation.

Use the tested quarter aggregator unmodified. Keep immutable source/cache and
existing DB02 state. At most two future quarters normalize concurrently; only
one DuckDB quarter aggregation runs. Recompute boundary weeks from exact rows.
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, datetime as dt, json, os
import shutil, subprocess, sys, tempfile, time, traceback, zipfile
from pathlib import Path
import aggregate_mimit as m

EXPECTED_ENGINE_BLOB="5df7368f00f4a68e28b955913343d3a9ab987179"
FILES=("daily.parquet","weekly_preview.parquet","monthly.parquet","weekly_boundary_observations.parquet")
PRICE_TOTAL=385935154
REG_TOTAL=94609790
MIN_FREE=35*m.GIB
WEEK_KEYS="period_start,"+m.GROUP_KEYS+",brand_source"
def req(ok,msg):m.require(ok,msg)
def capacity(*paths):
    free=min(shutil.disk_usage(p).free for p in paths)
    req(free>=MIN_FREE,"Physical free disk below 35 GiB; preserve receipts and stop")
    return free
def parquet(paths):
    return "read_parquet(["+",".join(m.sqlstr(str(x)) for x in paths)+"])"
def totals(c,rel):
    return tuple(int(v or 0) for v in m.row(c,"SELECT "+",".join("sum("+n+")" for n in m.TOTAL_NAMES)+" FROM "+rel))
def raw_totals(c,rel):
    return tuple(int(v or 0) for v in m.row(c,"SELECT "+",".join(m.TOTALS)+" FROM "+rel))
def expected(r):
    return tuple(int(r["totals"][k]) for k in m.TOTAL_NAMES)
def artifact(p,n):
    return {"bytes":p.stat().st_size,"sha256":m.sha(p),"rows":int(n)}
def check_file(p,x):
    req(p.is_file() and p.stat().st_size==x["bytes"] and m.sha(p)==x["sha256"],"Artifact pin "+str(p))
def connect(path,threads,mem):
    import duckdb
    req(duckdb.__version__==m.ENGINE,"DuckDB engine version")
    c=duckdb.connect(str(path))
    c.execute("SET threads="+str(threads))
    c.execute("SET memory_limit="+m.sqlstr(str(mem)+"GiB"))
    c.execute("SET temp_directory="+m.sqlstr(path.parent/"spill"))
    return c
def copy_query(c,query,dest):
    c.execute("COPY ("+query+") TO "+m.sqlstr(dest)+" (FORMAT PARQUET, COMPRESSION ZSTD)")
def same(c,a,b):
    for x,y in ((a,b),(b,a)):
        req(m.scalar(c,"SELECT count(*) FROM (SELECT * FROM "+x+" EXCEPT ALL SELECT * FROM "+y+")")==0,"Exact relational readback mismatch")
def bounds_expr(qid):
    lo,hi=m.bounds(qid)
    return ("DATE "+m.sqlstr(lo),"DATE "+m.sqlstr(hi))
def boundary_condition(qid):
    lo,hi=bounds_expr(qid)
    return "(period_start<"+lo+" OR period_start+INTERVAL 7 DAY>"+hi+")"
def boundary_raw_condition(qid):
    return boundary_condition(qid).replace("period_start","CAST(date_trunc('week',snapshot_date) AS DATE)")
def sum_tuples(rows):
    a=[0]*len(m.TOTAL_NAMES)
    for r in rows:
        for i,v in enumerate(r):a[i]+=v
    return tuple(a)

def validate_quarter(q,folder,r,threads,mem,scratch=None):
    """Check receipt, every output hash, exact totals and boundary content.
    For freshly produced/reused pilot scratch, exact compare to joined source.
    Resumption rechecks accepted receipt hash and all artifacts.
    """
    qid=q["quarter"]
    req(r["quarter"]==qid and r["input_rows"]=={k:q[k]["canonical_rows"] for k in ("prices","registry")},"Quarter receipt identity")
    req(r["duckdb"]==m.ENGINE and r["sql_server_mutated"] is False,"Quarter engine/scope")
    req(set(r["artifacts"])==set(FILES),"Quarter artifact set")
    ex=expected(r);req(ex[0]==q["prices"]["canonical_rows"] and ex[0]==ex[1]+ex[2] and ex[3]<=ex[0],"Quarter source totals")
    for n in FILES:check_file(folder/n,r["artifacts"][n])
    # Read-only verification against existing output files; separate scratch DB.
    import duckdb
    c=duckdb.connect()
    try:
        c.execute("SET threads="+str(threads));c.execute("SET memory_limit="+m.sqlstr(str(mem)+"GiB"))
        c.execute("SET temp_directory="+m.sqlstr(folder/"verify_spill"))
        lo,hi=bounds_expr(qid)
        for n in FILES[:3]:
            rel=parquet([folder/n]);name=n[:-8]
            req(totals(c,rel)==ex,"Quarter aggregate totals "+n)
            req(m.scalar(c,"SELECT count(*) FROM "+rel)==r["artifacts"][n]["rows"]==r["summaries"][name]["groups"],"Quarter groups "+n)
            keys="period_start,"+m.GROUP_KEYS+(",brand_source" if n.startswith("weekly") else "")
            req(m.scalar(c,"SELECT count(*) FROM (SELECT "+keys+" FROM "+rel+" GROUP BY ALL HAVING count(*)<>1)")==0,"Duplicate group "+n)
            period="period_start"
            cond=(period+"<"+lo+" OR "+period+">="+hi) if not n.startswith("weekly") else (period+"+INTERVAL 7 DAY<="+lo+" OR "+period+">="+hi)
            req(m.scalar(c,"SELECT count(*) FROM "+rel+" WHERE "+cond)==0,"Outside period "+n)
        br=parquet([folder/FILES[3]])
        req(m.scalar(c,"SELECT count(*) FROM "+br)==r["artifacts"][FILES[3]]["rows"],"Boundary count")
        req(m.scalar(c,"SELECT count(*) FROM "+br+" WHERE snapshot_date<"+lo+" OR snapshot_date>="+hi+" OR NOT "+boundary_raw_condition(qid))==0,"Boundary scope")
        wp=parquet([folder/FILES[1]])
        req(raw_totals(c,br)==totals(c,"(SELECT * FROM "+wp+" WHERE "+boundary_condition(qid)+")"),"Boundary moments vs weekly preview")
        # No loss or duplication of station-day-price rows in the boundary.
        req(m.scalar(c,"SELECT count(*) FROM (SELECT snapshot_date,station_id,fuel_label,is_self FROM "+br+" GROUP BY ALL HAVING count(*)<>1)")==0,"Boundary duplicate original key")
    finally:c.close()
    if scratch is not None and scratch.is_file():
        c=duckdb.connect(str(scratch),read_only=True)
        try:
            br=parquet([folder/FILES[3]])
            same(c,br,"(SELECT * FROM joined WHERE "+boundary_raw_condition(qid)+")")
        finally:c.close()
    else:
        req(scratch is None,"Required source scratch unavailable")
    return ex

def find_reuse(q,cache,pilot):
    qid=q["quarter"]
    candidates=[cache/"db02_history_20261209"/"work"/qid,cache/"normalized"/qid]
    if qid=="2019Q1":
        candidates.insert(0,pilot.parent.parent/"WDS_B03F0_RESULT_20261208-170723"/"work")
    for folder in candidates:
        if all((folder/(k+".csv.gz")).is_file() for k in ("prices","registry")):
            try:return m.verify_norm(q,folder)
            except RuntimeError:print("OPT_REUSE_REJECTED",str(folder),flush=True)
    return None

def prepare(q,cache,stage,state,pilot):
    t=time.perf_counter();qid=q["quarter"]
    capacity(cache,state)
    reused=find_reuse(q,cache,pilot)
    if reused:return reused,False,round(time.perf_counter()-t,3)
    # Own work only. Never remove an existing DB02/cache path.
    folder=state/"normalizing"/qid;folder.mkdir(parents=True,exist_ok=True)
    def one(k):
        x=q[k];price=k=="prices";stem="price" if price else "registry"
        dest=folder/(k+".csv.gz")
        if dest.exists():
            req(m.sha(dest)==x["normalized_sha256"],"Owned normalized file mismatch "+str(dest))
            return
        raw=m.fetch_raw(cache,x["raw"])
        script=stage/m.BASE/"fuel-market"/("mimit-station-prices" if price else "mimit-station-registry")/(
            "normalize_full_original_price_quarter.py" if price else "normalize_registry_quarter.py")
        subprocess.run([sys.executable,"-B",str(script),"--archive",str(raw),"--expected-sha256",x["raw"]["sha256"],
                        "--out-csv",str(dest),"--qa",str(folder/(stem+"_qa.json")),
                        "--exceptions" if price else "--quarantine",str(folder/(stem+"_exceptions.jsonl.gz"))],check=True)
        req(m.sha(dest)==x["normalized_sha256"],"Normalized pin "+qid+" "+k)
    with cf.ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(one,k) for k in ("prices","registry")]
        for f in jobs:f.result()
    return m.verify_norm(q,folder),True,round(time.perf_counter()-t,3)

def accept(q,folder,r,threads,mem,scratch,origin,prep_seconds):
    validate_quarter(q,folder,r,threads,mem,scratch)
    r=dict(r,quarter_acceptance="PASS",quarter_input_pins=q,origin=origin,
           normalize_and_pin_seconds=prep_seconds,exact_boundary_readback=True,
           accepted_engine_blob=EXPECTED_ENGINE_BLOB)
    m.put(folder/"accepted.json",r)
    return r
def read_accepted(q,folder,threads,mem):
    r=m.read(folder/"accepted.json")
    req(r["quarter_acceptance"]=="PASS" and r["quarter_input_pins"]==q and r["accepted_engine_blob"]==EXPECTED_ENGINE_BLOB and r["exact_boundary_readback"],"Accepted identity")
    validate_quarter(q,folder,r,threads,mem)
    return r

def reuse_pilot(q,pilot,folder,threads,mem):
    r=m.read(pilot/"summary.json");env=m.read(pilot/"environment.json")
    req(r["status"]=="PASS_PILOT_NOT_FINAL_DB" and m.read(pilot/"input_pins.json")==q,"Pilot source receipt")
    req(env["source_commit"]==m.REF and env["pins_git_blob"]==m.PINS_BLOB and env["runner_sha256"]==m.sha(Path(m.__file__)),"Pilot engine/source identity")
    folder.mkdir()
    for n in FILES:
        check_file(pilot/n,r["artifacts"][n]);shutil.copy2(pilot/n,folder/n)
    return accept(q,folder,r,threads,mem,pilot/"scratch.duckdb","verified_2019Q1_pilot",r["normalize_and_pin_seconds"])

def work_quarter(q,folder,paths,own,prep_seconds,state,threads,mem):
    folder.mkdir()
    started=time.perf_counter()
    r=m.aggregate(q,paths,folder,threads,mem)
    r["aggregate_and_validation_seconds"]=round(time.perf_counter()-started,3)
    r=accept(q,folder,r,threads,mem,folder/"scratch.duckdb",
             "cached_normalized" if not own else "certified_normalization",prep_seconds)
    # Only remove files generated in our own new output directory after
    # accepted.json exists. No deletion of original source, prior DB02 or pilot.
    for n in ("scratch.duckdb","scratch.duckdb.wal"):
        (folder/n).unlink(missing_ok=True)
    for n in ("spill","verify_spill"):
        if (folder/n).exists():shutil.rmtree(folder/n)
    if own:
        # Keep normalization QA/exception ledgers; raw cache reproducible.
        for f in paths.values():f.unlink()
    return r

def finalize(state,quarters,receipts,threads,mem):
    dest=state/"final";dest.mkdir()
    c=connect(dest/"merge.duckdb",threads,mem)
    try:
        all_expected=sum_tuples(expected(receipts[q["quarter"]]) for q in quarters)
        req(all_expected[0]==PRICE_TOTAL,"Global source scope")
        root=state/"quarters"
        days=[];months=[];weeks=[];boundaries=[];calendar={}
        for q in quarters:
            qid=q["quarter"];folder=root/qid
            days.append(folder/FILES[0]);months.append(folder/FILES[2])
            br=folder/FILES[3];boundaries.append(br)
            lo,hi=m.bounds(qid)
            # Derive calendar membership from all dates, not observed day coverage.
            for d in (lo,hi-dt.timedelta(days=1)):
                w=d-dt.timedelta(days=d.weekday())
                if w<lo or w+dt.timedelta(days=7)>hi:calendar.setdefault(w,set()).add(qid)
            wp=parquet([folder/FILES[1]])
            n=dest/("weekly_inner_"+qid+".parquet")
            copy_query(c,"SELECT * FROM "+wp+" WHERE NOT "+boundary_condition(qid)+" ORDER BY "+WEEK_KEYS,n)
            same(c,parquet([n]),"(SELECT * FROM "+wp+" WHERE NOT "+boundary_condition(qid)+")")
            weeks.append(n)
        # One exact boundary week at a time: percentile and station distinct
        # counts recomputed using observations from BOTH source quarters.
        for w,qids in sorted(calendar.items()):
            # A week touching one quarter only at dataset edges is legal.
            lo="DATE "+m.sqlstr(w);hi="DATE "+m.sqlstr(w+dt.timedelta(days=7))
            src=parquet([root/qid/FILES[3] for qid in sorted(qids)])
            rel="(SELECT * FROM "+src+" WHERE snapshot_date>="+lo+" AND snapshot_date<"+hi+")"
            if m.scalar(c,"SELECT count(*) FROM "+rel)==0:continue
            req(m.scalar(c,"SELECT count(*) FROM (SELECT snapshot_date,station_id,fuel_label,is_self FROM "+rel+" GROUP BY ALL HAVING count(*)<>1)")==0,"Cross-quarter duplicate")
            c.execute("CREATE OR REPLACE TEMP TABLE merged_week AS SELECT "+lo+" AS period_start,"+m.GROUP_KEYS+",brand_source,"+m.METRICS+" FROM "+rel+" GROUP BY ALL")
            n=dest/("weekly_boundary_"+str(w)+".parquet")
            copy_query(c,"SELECT * FROM merged_week ORDER BY "+WEEK_KEYS,n)
            same(c,parquet([n]),"merged_week")
            req(totals(c,parquet([n]))==raw_totals(c,rel),"Cross-quarter conservation")
            weeks.append(n)
        outputs={}
        for name,paths,keys in (("daily",days,"period_start,"+m.GROUP_KEYS),("weekly",weeks,WEEK_KEYS),("monthly",months,"period_start,"+m.GROUP_KEYS)):
            rel=parquet(paths);count=m.scalar(c,"SELECT count(*) FROM "+rel)
            req(totals(c,rel)==all_expected,"Global totals "+name)
            req(m.scalar(c,"SELECT count(*) FROM (SELECT "+keys+" FROM "+rel+" GROUP BY ALL HAVING count(*)<>1)")==0,"Global duplicate group "+name)
            outputs[name]={"groups":count,"files":[{"path":x.relative_to(state).as_posix(),**artifact(x,m.scalar(c,"SELECT count(*) FROM "+parquet([x])))} for x in paths]}
            print("OPT_GLOBAL_GRAIN_PASS",name,count,all_expected[0],flush=True)
        # Mapping inventory only. Never invent historical codes or collapse
        # labels before testing the impact on distinct counts/quantiles.
        for name,rel,keys in (("province_inventory",parquet(days),"year(period_start) AS source_year,province_state,province_source"),
                              ("fuel_inventory",parquet(days),"fuel_family,fuel_label,price_unit"),
                              ("brand_inventory",parquet(weeks),"brand_source")):
            target=dest/(name+".csv")
            c.execute("COPY (SELECT "+keys+",sum(observation_count) AS observations FROM "+rel+" GROUP BY ALL ORDER BY ALL) TO "+m.sqlstr(target)+" (FORMAT CSV,HEADER)")
        return {"status":"PASS_GLOBAL_SOURCE_LABEL_AGGREGATES_NOT_SQL","quarters":len(quarters),
                "input_rows":{"prices":PRICE_TOTAL,"registry":REG_TOTAL},
                "totals":dict(zip(m.TOTAL_NAMES,all_expected)),"outputs":outputs,
                "boundary_weeks":len(calendar),"mapping_inventory":{n: m.sha(dest/(n+".csv")) for n in ("province_inventory","fuel_inventory","brand_inventory")},
                "source_commit":m.REF,"engine_blob":EXPECTED_ENGINE_BLOB,
                "sql_mutated":False,"final_territory_mapping_pass":False}
    finally:c.close()

def fixture():
    # Cross-quarter week: 2019Q2 starts Monday, use 2019Q3->Q4 instead.
    # Sept 30 and Oct 1 share Monday 2019-09-30; overlapping station 1
    # must count once. Median is recomputed, not mean of medians.
    import duckdb
    c=duckdb.connect()
    try:
        c.execute("""CREATE TABLE j AS SELECT * FROM (VALUES
          (DATE '2019-09-30',1,'petrol','Benzina','L',1,1000,false,true,'MATCHED','BS','X'),
          (DATE '2019-10-01',1,'petrol','Benzina','L',1,2000,false,true,'MATCHED','BS','X'),
          (DATE '2019-10-01',2,'petrol','Benzina','L',1,9000,false,true,'MATCHED','BS','X'))
          t(snapshot_date,station_id,fuel_family,fuel_label,price_unit,is_self,price_milli,anomaly,registry_matched,province_state,province_source,brand_source)""")
        v=c.execute("SELECT station_count,observation_count,eligible_sum_milli,median_milli FROM (SELECT CAST(date_trunc('week',snapshot_date) AS DATE) AS period_start,"+m.GROUP_KEYS+",brand_source,"+m.METRICS+" FROM j GROUP BY ALL)").fetchall()
        req(len(v)==1 and tuple(map(int,v[0]))==(2,3,12000,2000),"Cross-quarter median/distinct fixture")
        req(m.scalar(c,"SELECT count(*) FROM j WHERE snapshot_date<DATE '2019-10-01' AND "+boundary_raw_condition("2019Q3"))==1,"Left boundary")
        req(m.scalar(c,"SELECT count(*) FROM j WHERE snapshot_date>=DATE '2019-10-01' AND "+boundary_raw_condition("2019Q4"))==2,"Right boundary")
    finally:c.close()
    print("OPT_GLOBAL_SELF_TEST_PASS",flush=True)

def evidence(state,out):
    out.mkdir(parents=True,exist_ok=True)
    dest=out/"WDS_OPT_GLOBAL_EVIDENCE.zip"
    req(not dest.exists(),"Evidence destination already exists")
    with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
        for n in ("summary.json","progress.json","error.json","identity.json"):
            f=state/n
            if f.is_file():z.write(f,n)
        for f in sorted((state/"quarters").glob("*/accepted.json")):z.write(f,f.relative_to(state).as_posix())
        for f in sorted((state/"final").glob("*_inventory.csv")):z.write(f,"final/"+f.name)
    with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
    print("OPT_GLOBAL_EVIDENCE",dest,m.sha(dest),flush=True)

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--self-test",action="store_true")
    for k in ("repo","cache","state","pilot","out"):a.add_argument("--"+k,type=Path)
    a.add_argument("--threads",type=int,default=8);a.add_argument("--memory-gib",type=int,default=12)
    a.add_argument("--prefetch",type=int,default=2)
    x=a.parse_args()
    req(m.blob(Path(m.__file__).read_bytes())==EXPECTED_ENGINE_BLOB,"Quarter engine pin")
    if x.self_test:fixture();return
    req(all(getattr(x,k) is not None for k in ("repo","cache","state","pilot","out")),"Missing paths")
    req(1<=x.prefetch<=2 and 1<=x.threads<=16 and 1<=x.memory_gib<=16,"Resource settings")
    for k in ("repo","cache","state","pilot","out"):setattr(x,k,getattr(x,k).resolve())
    req(x.cache.is_dir() and x.pilot.is_dir() and not (x.cache/"b03_lock").exists(),"Cache/pilot/DB02 lock")
    x.state.mkdir(parents=True,exist_ok=True);(x.state/"quarters").mkdir(exist_ok=True)
    req(not x.out.exists(),"Evidence output must be new")
    lock=x.state/".run_lock";lock.mkdir()
    status=2;t0=time.perf_counter()
    try:
        capacity(x.cache,x.state)
        identity={"source_commit":m.REF,"pins_blob":m.PINS_BLOB,"engine_blob":EXPECTED_ENGINE_BLOB,
                  "global_runner_sha256":m.sha(Path(__file__))}
        ip=x.state/"identity.json"
        if ip.exists():req(m.read(ip)==identity,"Resume identity mismatch")
        else:m.put(ip,identity)
        for n in ("summary.json","error.json"):(x.state/n).unlink(missing_ok=True)
        # A previous unfinished finalization is preserved under a new name.
        if (x.state/"final").exists():
            (x.state/"final").rename(x.state/("previous_final_"+str(time.time_ns())))
        with tempfile.TemporaryDirectory(dir=x.state) as tmp:
            stage=Path(tmp);pins=m.prepare_pins(x.repo,stage)
            qs=sorted(pins["quarters"],key=lambda q:q["quarter"])
            req(len(qs)==47 and sum(q["registry"]["canonical_rows"] for q in qs)==REG_TOTAL,"Global registry scope")
            received={};pending=[]
            for q in qs:
                folder=x.state/"quarters"/q["quarter"]
                if (folder/"accepted.json").is_file():
                    received[q["quarter"]]=read_accepted(q,folder,x.threads,x.memory_gib)
                    print("OPT_GLOBAL_RESUME_PASS",q["quarter"],flush=True)
                else:
                    if folder.exists():folder.rename(folder.with_name(folder.name+"_partial_"+str(time.time_ns())))
                    if q["quarter"]=="2019Q1":
                        received[q["quarter"]]=reuse_pilot(q,x.pilot,folder,x.threads,x.memory_gib)
                        print("OPT_GLOBAL_REUSE_PILOT_PASS",flush=True)
                    else:pending.append(q)
            # Keep two normalizations in flight, start next only after the
            # current quarter's outputs are accepted and physical capacity checked.
            with cf.ThreadPoolExecutor(max_workers=x.prefetch) as pool:
                queue={}
                idx=0
                def enqueue():
                    nonlocal idx
                    while len(queue)<x.prefetch and idx<len(pending):
                        q=pending[idx];idx+=1
                        queue[q["quarter"]]=pool.submit(prepare,q,x.cache,stage,x.state,x.pilot)
                enqueue()
                for q in pending:
                    qid=q["quarter"];paths,own,seconds=queue.pop(qid).result()
                    free=capacity(x.cache,x.state)
                    print("OPT_GLOBAL_PREPARED",qid,seconds,"free_GiB",round(free/m.GIB,2),flush=True)
                    received[qid]=work_quarter(q,x.state/"quarters"/qid,paths,own,seconds,x.state,x.threads,x.memory_gib)
                    progress={"completed":sorted(received),"quarters":len(received),"price_rows":sum(r["input_rows"]["prices"] for r in received.values()),
                              "registry_rows":sum(r["input_rows"]["registry"] for r in received.values()),
                              "elapsed_seconds":round(time.perf_counter()-t0,3),
                              "free_bytes":capacity(x.cache,x.state)}
                    m.put(x.state/"progress.json",progress)
                    print("OPT_GLOBAL_QUARTER_PASS",len(received),47,qid,progress["price_rows"],progress["registry_rows"],flush=True)
                    enqueue()
            req(len(received)==47,"Global quarter census")
            result=finalize(x.state,qs,received,x.threads,x.memory_gib)
            result["elapsed_seconds"]=round(time.perf_counter()-t0,3)
            m.put(x.state/"summary.json",result);status=0
            print("OPT_GLOBAL_ALL_47_PASS",result["totals"],flush=True)
    except (Exception,KeyboardInterrupt) as exc:
        m.put(x.state/"error.json",{"error":str(exc) or type(exc).__name__,"traceback":traceback.format_exc()})
        print("OPT_GLOBAL_STOP",str(exc) or type(exc).__name__,flush=True)
    finally:
        lock.rmdir()
        evidence(x.state,x.out)
    if status:sys.exit(status)
if __name__=="__main__":main()
