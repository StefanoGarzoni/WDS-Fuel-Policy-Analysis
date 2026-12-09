#!/usr/bin/env python3
"""OPT03/04 quarter pilot: pinned normalized MIMIT -> exact summary Parquet.

No SQL Server connection, no mutation of the existing database. Province and
brand are SOURCE labels until the separate historical mapping gate passes.
Weekly boundary observations are exported, not silently finalized per quarter.
"""
from __future__ import annotations
import argparse, concurrent.futures, csv, gzip, hashlib, json, os, re, shutil
import subprocess, sys, tempfile, time, traceback, zipfile
from pathlib import Path
from datetime import date

REPO = "StefanoGarzoni/WDS-Fuel-Policy-Analysis"
REF = "e85cda202976db76ccf9fabd025a7d8edf4eac9d"
BASE = "01-data-collection/"
PINS = BASE + "gap-audit/M4_MIMIT_REPLAY_PINS_20261208.json"
PINS_BLOB = "943a967cd96633b6758314723d1f932447ed92c2"
ENGINE = "1.4.3"
GIB = 1024**3
PRICE_SOURCE = "FUEL_MARKET__MIMIT_STATION_PRICES"
REG_SOURCE = "FUEL_MARKET__MIMIT_STATION_REGISTRY"
P_HEADER = ("source_id source_snapshot_sha256 archive_member snapshot_date station_id "
            "source_fuel_label fuel_type price_eur_per_unit price_unit is_self last_communicated_at "
            "price_anomaly original_daily_member_sha256 original_tar_entry_index "
            "original_physical_csv_line raw_original_price_text raw_original_communication_text "
            "original_communication_precision").split()
R_HEADER = ("source_id source_snapshot_sha256 archive_member snapshot_date station_id "
            "source_manager source_brand source_station_type source_station_name source_address "
            "source_municipality source_province source_latitude source_longitude latitude longitude "
            "coordinate_anomaly original_csv_line source_reconstruction_rule source_member_sha256").split()

def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)

def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def blob(b):
    return hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()

def read(p):
    return json.loads(p.read_text(encoding="utf-8"))

def put(p, obj):
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    tmp.replace(p)

def sqlstr(s):
    return "'" + str(s).replace("'", "''") + "'"

def bounds(q):
    require(re.fullmatch(r"20\d\dQ[1-4]", q) is not None, "Bad quarter")
    y, n = int(q[:4]), int(q[-1])
    return date(y, (n-1)*3+1, 1), date(y+1,1,1) if n==4 else date(y,n*3+1,1)

def git_file(repo, path, expected):
    b = subprocess.check_output(["git","-C",str(repo),"cat-file","blob",REF+":"+path])
    require(blob(b)==expected, "Frozen Git blob mismatch: "+path)
    return b

def prepare_pins(repo, stage):
    j=json.loads(git_file(repo,PINS,PINS_BLOB))
    require(len(j["quarters"])==47 and len({q["quarter"] for q in j["quarters"]})==47, "Quarter scope")
    for k,total in (("prices",385935154),("registry",94609790)):
        require(sum(q[k]["canonical_rows"] for q in j["quarters"])==total,"Scope total")
    for p in j["pins"]:
        b=git_file(repo,p["path"],p["git_blob"])
        if p["path"].endswith(".py"):
            dest=stage/p["path"]
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(b)
    return j

def fetch_raw(cache, raw):
    dest=cache/"releases"/raw["tag"]/raw["name"]
    dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            subprocess.run(["gh","release","download",raw["tag"],"--repo",REPO,
                            "--pattern",raw["name"],"--dir",tmp],check=True)
            p=Path(tmp)/raw["name"]
            require(p.is_file() and p.stat().st_size==raw["bytes"] and sha(p)==raw["sha256"],
                    "Downloaded original hash/size mismatch")
            os.replace(p,dest)
    require(dest.stat().st_size==raw["bytes"] and sha(dest)==raw["sha256"],
            "Cached original hash/size mismatch: "+dest.name)
    return dest

def verify_norm(q, folder):
    result={}
    for k in ("prices","registry"):
        p=folder/(k+".csv.gz")
        require(p.is_file() and sha(p)==q[k]["normalized_sha256"],
                "Certified normalized pin mismatch: "+str(p))
        result[k]=p
    return result

def normalize(q, cache, stage, reuse):
    if reuse is not None:
        return verify_norm(q,reuse)
    folder=cache/"normalized"/q["quarter"]
    folder.mkdir(parents=True,exist_ok=True)
    lock=folder/".opt_lock"
    lock.mkdir()  # fail closed on concurrent use; do not remove another worker's lock
    try:
        def one(k):
            x=q[k]; p=folder/(k+".csv.gz")
            if p.exists():
                require(sha(p)==x["normalized_sha256"], "Existing normalized hash mismatch: "+str(p))
                return
            raw=fetch_raw(cache,x["raw"])
            price=k=="prices"; stem="price" if price else "registry"
            script=stage/BASE/"fuel-market"/("mimit-station-prices" if price else "mimit-station-registry")/(
                "normalize_full_original_price_quarter.py" if price else "normalize_registry_quarter.py")
            subprocess.run([sys.executable,"-B",str(script),"--archive",str(raw),
                "--expected-sha256",x["raw"]["sha256"],"--out-csv",str(p),
                "--qa",str(folder/(stem+"_qa.json")),"--exceptions" if price else "--quarantine",
                str(folder/(stem+"_exceptions.jsonl.gz"))],check=True)
            require(sha(p)==x["normalized_sha256"],"New normalized output differs from certified pin: "+str(p))
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            jobs=[pool.submit(one,k) for k in ("prices","registry")]
            for f in jobs:f.result()
        return verify_norm(q,folder)
    finally:
        lock.rmdir()

def csv_relation(p, header):
    with gzip.open(p,"rt",encoding="utf-8",newline="") as f:
        require(next(csv.reader(f))==header, "Unexpected normalized CSV header: "+p.name)
    cols="{"+",".join(sqlstr(c)+": 'VARCHAR'" for c in header)+"}"
    return ("read_csv("+sqlstr(p)+", columns="+cols+", header=true, auto_detect=false,"
            " delim=',', quote='\"', escape='\"', strict_mode=true, parallel=false)")

def scalar(c,q):
    return c.execute(q).fetchone()[0]

def row(c,q):
    return tuple(c.execute(q).fetchone())

# Three mutually exclusive period grains. Weekly preview is explicitly partial
# at source-quarter boundaries; boundary rows contain sufficient detail to
# recompute exact cross-quarter quantiles and distinct station counts later.
GROUP_KEYS = "province_state, province_source, fuel_family, fuel_label, price_unit, is_self"
METRICS = """
count(*)::BIGINT AS observation_count,
count(*) FILTER (WHERE NOT anomaly)::BIGINT AS eligible_count,
count(*) FILTER (WHERE anomaly)::BIGINT AS anomaly_count,
count(*) FILTER (WHERE registry_matched)::BIGINT AS matched_count,
count(DISTINCT station_id)::BIGINT AS station_count,
count(DISTINCT station_id) FILTER (WHERE NOT anomaly)::BIGINT AS eligible_station_count,
count(DISTINCT snapshot_date)::BIGINT AS days_covered,
count(DISTINCT snapshot_date) FILTER (WHERE NOT anomaly)::BIGINT AS eligible_days,
sum(price_milli::HUGEINT)::DECIMAL(38,0) AS raw_sum_milli,
sum(price_milli::HUGEINT * price_milli::HUGEINT)::DECIMAL(38,0) AS raw_square_sum,
coalesce(sum(price_milli::HUGEINT) FILTER (WHERE NOT anomaly),0)::DECIMAL(38,0) AS eligible_sum_milli,
coalesce(sum(price_milli::HUGEINT * price_milli::HUGEINT) FILTER (WHERE NOT anomaly),0)::DECIMAL(38,0) AS eligible_square_sum,
min(price_milli) FILTER (WHERE NOT anomaly) AS min_milli,
max(price_milli) FILTER (WHERE NOT anomaly) AS max_milli,
CAST(quantile_cont(price_milli,0.25) FILTER (WHERE NOT anomaly) AS DECIMAL(20,2)) AS p25_milli,
CAST(quantile_cont(price_milli,0.5) FILTER (WHERE NOT anomaly) AS DECIMAL(20,2)) AS median_milli,
CAST(quantile_cont(price_milli,0.75) FILTER (WHERE NOT anomaly) AS DECIMAL(20,2)) AS p75_milli
"""
TOTALS = ("count(*)","count(*) FILTER(WHERE NOT anomaly)","count(*) FILTER(WHERE anomaly)",
          "count(*) FILTER(WHERE registry_matched)","sum(price_milli::HUGEINT)",
          "sum(price_milli::HUGEINT * price_milli::HUGEINT)",
          "coalesce(sum(price_milli::HUGEINT) FILTER(WHERE NOT anomaly),0)",
          "coalesce(sum(price_milli::HUGEINT * price_milli::HUGEINT) FILTER(WHERE NOT anomaly),0)")
TOTAL_NAMES=("observation_count","eligible_count","anomaly_count","matched_count",
             "raw_sum_milli","raw_square_sum","eligible_sum_milli","eligible_square_sum")

def aggregate(q, paths, out, threads, memory_gib):
    import duckdb
    require(duckdb.__version__==ENGINE,"DuckDB version mismatch: "+duckdb.__version__)
    start,end=bounds(q["quarter"])
    lo,hi="DATE "+sqlstr(start),"DATE "+sqlstr(end)
    t0=time.perf_counter(); marks={}
    def mark(k):
        marks[k]=round(time.perf_counter()-t0,3)
        print("OPT_STAGE",k,marks[k],flush=True)
    c=duckdb.connect(str(out/"scratch.duckdb"))
    try:
        c.execute("SET threads="+str(threads))
        c.execute("SET memory_limit="+sqlstr(str(memory_gib)+"GiB"))
        c.execute("SET temp_directory="+sqlstr(out/"spill"))
        # Explicit cast, no tolerant parse or type inference.
        pr=csv_relation(paths["prices"],P_HEADER)
        rr=csv_relation(paths["registry"],R_HEADER)
        c.execute("""CREATE TABLE p AS SELECT CAST(snapshot_date AS DATE) AS snapshot_date,
            CAST(station_id AS BIGINT) AS station_id, source_id, source_snapshot_sha256,
            coalesce(fuel_type,'') AS fuel_family, source_fuel_label AS fuel_label,
            coalesce(price_unit,'') AS price_unit, CAST(is_self AS INTEGER) AS is_self,
            CAST(CAST(price_eur_per_unit AS DECIMAL(10,3))*1000 AS BIGINT) AS price_milli,
            CAST(price_anomaly AS INTEGER) AS anomaly_bit FROM """+pr)
        mark("price_read")
        c.execute("""CREATE TABLE r AS SELECT CAST(snapshot_date AS DATE) AS snapshot_date,
            CAST(station_id AS BIGINT) AS station_id, source_id, source_snapshot_sha256,
            coalesce(source_province,'') AS province_source,
            coalesce(source_brand,'') AS brand_source FROM """+rr)
        mark("registry_read")
        for table,k,sid in (("p","prices",PRICE_SOURCE),("r","registry",REG_SOURCE)):
            require(scalar(c,"SELECT count(*) FROM "+table)==q[k]["canonical_rows"],"Canonical row count "+k)
            bad=("SELECT count(*) FROM "+table+" WHERE snapshot_date IS NULL OR station_id IS NULL"
                 +" OR snapshot_date<"+lo+" OR snapshot_date>="+hi+
                 " OR source_id IS DISTINCT FROM "+sqlstr(sid)+
                 " OR source_snapshot_sha256 IS DISTINCT FROM "+sqlstr(q[k]["raw"]["sha256"]))
            require(scalar(c,bad)==0,"Invalid source/date/identity "+k)
        require(scalar(c,"SELECT count(*) FROM p WHERE price_milli IS NULL OR price_milli<0 OR fuel_label IS NULL OR is_self IS NULL OR is_self NOT IN (0,1) OR anomaly_bit IS NULL OR anomaly_bit NOT IN (0,1) OR ((price_milli<=10) <> (anomaly_bit=1)) OR ((fuel_family='') <> (price_unit=''))")==0,"Invalid canonical price fields")
        require(scalar(c,"SELECT count(*) FROM (SELECT snapshot_date,station_id FROM r GROUP BY ALL HAVING count(*)<>1)")==0,"Nonunique registry key")
        require(scalar(c,"SELECT count(*) FROM (SELECT snapshot_date,station_id,fuel_label,is_self FROM p GROUP BY ALL HAVING count(*)<>1)")==0,"Nonunique price key")
        c.execute("""CREATE TABLE joined AS SELECT p.snapshot_date,p.station_id,p.fuel_family,p.fuel_label,
            p.price_unit,p.is_self,p.price_milli,(p.anomaly_bit=1) AS anomaly,
            (r.station_id IS NOT NULL) AS registry_matched,
            CASE WHEN r.station_id IS NULL THEN 'UNMATCHED'
                 WHEN trim(r.province_source)='' THEN 'MISSING' ELSE 'MATCHED' END AS province_state,
            coalesce(r.province_source,'') AS province_source,
            coalesce(r.brand_source,'') AS brand_source
            FROM p LEFT JOIN r USING(snapshot_date,station_id)""")
        mark("join_and_input_qa")
        totals=row(c,"SELECT "+",".join(TOTALS)+" FROM joined")
        require(totals[0]==q["prices"]["canonical_rows"],"Join multiplication/loss")
        require(scalar(c,"SELECT count(DISTINCT snapshot_date) FROM joined")==q["prices"]["days"],"Price day count")
        # Independent joined count for the certified pilot.
        if q["quarter"]=="2019Q1" and q["prices"]["canonical_rows"]==8398152:
            require(totals[3]==8395992,"2019 Q1 certified join mismatch")
        artifacts={}; summary={}
        for name,period,brand in (("daily","snapshot_date",False),
                                  ("weekly_preview","CAST(date_trunc('week',snapshot_date) AS DATE)",True),
                                  ("monthly","CAST(date_trunc('month',snapshot_date) AS DATE)",False)):
            keys=GROUP_KEYS+(", brand_source" if brand else "")
            c.execute("CREATE TABLE "+name+" AS SELECT "+period+" AS period_start,"+keys+","+METRICS+
                      " FROM joined GROUP BY ALL")
            summed=row(c,"SELECT "+",".join("sum("+n+")" for n in TOTAL_NAMES)+" FROM "+name)
            require(summed==totals,"Summary conservation "+name)
            require(scalar(c,"SELECT count(*) FROM "+name+
                " WHERE observation_count<>eligible_count+anomaly_count OR matched_count>observation_count OR station_count>observation_count OR eligible_station_count>eligible_count OR eligible_days>days_covered OR (eligible_count=0 AND median_milli IS NOT NULL)") ==0,
                "Summary invariants "+name)
            dest=out/(name+".parquet")
            c.execute("COPY (SELECT * FROM "+name+" ORDER BY period_start,"+keys+") TO "+
                      sqlstr(dest)+" (FORMAT PARQUET, COMPRESSION ZSTD)")
            pq="read_parquet("+sqlstr(dest)+")"
            # Exact aggregate readback, not just file presence.
            for left,right in ((name,pq),(pq,name)):
                require(scalar(c,"SELECT count(*) FROM (SELECT * FROM "+left+
                    " EXCEPT ALL SELECT * FROM "+right+")")==0,"Parquet readback mismatch "+name)
            count=scalar(c,"SELECT count(*) FROM "+name)
            artifacts[dest.name]={"bytes":dest.stat().st_size,"sha256":sha(dest),"rows":count}
            summary[name]={"groups":count,"source_observations":int(summed[0])}
            mark(name+"_summary_readback")
        boundary = ("(CAST(date_trunc('week',snapshot_date) AS DATE)<"+lo+
                    " OR CAST(date_trunc('week',snapshot_date) AS DATE)+INTERVAL 7 DAY>"+hi+")")
        dest=out/"weekly_boundary_observations.parquet"
        c.execute("COPY (SELECT * FROM joined WHERE "+boundary+
                  " ORDER BY snapshot_date,station_id,fuel_label,is_self) TO "+sqlstr(dest)+
                  " (FORMAT PARQUET, COMPRESSION ZSTD)")
        bc=scalar(c,"SELECT count(*) FROM joined WHERE "+boundary)
        require(scalar(c,"SELECT count(*) FROM read_parquet("+sqlstr(dest)+")")==bc,"Boundary row count")
        artifacts[dest.name]={"bytes":dest.stat().st_size,"sha256":sha(dest),"rows":bc}
        mark("boundary_export")
        result={"quarter":q["quarter"],"start":str(start),"end_exclusive":str(end),
                "scope":"PILOT SOURCE LABELS; weekly_preview is NOT a globally finalized weekly table",
                "input_rows":{"prices":q["prices"]["canonical_rows"],"registry":q["registry"]["canonical_rows"]},
                "totals":dict(zip(TOTAL_NAMES,map(int,totals))),
                "unclassified_rows":scalar(c,"SELECT count(*) FROM joined WHERE fuel_family=''"),
                "unmatched_rows":int(totals[0]-totals[3]),
                "missing_province_rows":scalar(c,"SELECT count(*) FROM joined WHERE province_state='MISSING'"),
                "summaries":summary,"artifacts":artifacts,"elapsed_cumulative_seconds":marks,
                "duckdb":duckdb.__version__,"threads":threads,"memory_gib":memory_gib,
                "sql_server_mutated":False,"global_week_merge_pass":False,"final_territory_mapping_pass":False}
        return result
    finally:
        c.close()

def fixture():
    # A true CSV -> join -> Parquet self-test using the same execution path.
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); p=root/"prices.csv.gz"; r=root/"registry.csv.gz"
        a,b="a"*64,"b"*64
        def emit(path,fields,rows):
            with gzip.open(path,"wt",encoding="utf-8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
                for x in rows:w.writerow(x)
        def price(d,i,label,family,unit,m,flag):
            return dict(source_id=PRICE_SOURCE,source_snapshot_sha256=a,snapshot_date=d,
                station_id=i,source_fuel_label=label,fuel_type=family,price_unit=unit,
                price_eur_per_unit=f"{m/1000:.3f}",is_self=1,price_anomaly=flag)
        def reg(d,i,prov,brand):
            return dict(source_id=REG_SOURCE,source_snapshot_sha256=b,snapshot_date=d,
                station_id=i,source_province=prov,source_brand=brand)
        emit(p,P_HEADER,[price("2019-01-01",1,"Benzina","petrol","L",1000,0),
            price("2019-01-01",2,"Benzina","petrol","L",2000,0),
            price("2019-01-02",1,"Benzina","petrol","L",3000,0),
            price("2019-01-02",2,"Benzina","petrol","L",10,1),
            price("2019-01-02",3,"Other","","",1500,0)])
        emit(r,R_HEADER,[reg("2019-01-01",1,"BS","X"),reg("2019-01-01",2,"BS","X"),
            reg("2019-01-02",1,"BS","X"),reg("2019-01-02",2,"BS","X")])
        q={"quarter":"2019Q1","prices":{"canonical_rows":5,"days":2,"raw":{"sha256":a}},
            "registry":{"canonical_rows":4,"raw":{"sha256":b}}}
        x=aggregate(q,{"prices":p,"registry":r},root,2,1)
        require(x["totals"]["observation_count"]==5 and x["totals"]["eligible_count"]==4
                and x["unmatched_rows"]==1 and x["unclassified_rows"]==1
                and x["artifacts"]["weekly_boundary_observations.parquet"]["rows"]==5,
                "Fixture global invariants")
        import duckdb
        c=duckdb.connect()
        try:
            v=c.execute("SELECT observation_count,eligible_count,eligible_sum_milli,median_milli,"
                "p25_milli,p75_milli,station_count,days_covered FROM read_parquet(?) WHERE fuel_label='Benzina'",
                [str(root/"weekly_preview.parquet")]).fetchone()
            require(tuple(map(int,v))==(4,3,6000,2000,1500,2500,2,2),"Fixture exact distribution")
        finally:c.close()
    print("OPT_MIMIT_SELF_TEST_PASS",flush=True)

def evidence(out):
    dest=out/"WDS_OPT_MIMIT_EVIDENCE.zip"
    with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.glob("*.json")):z.write(p,p.name)
    with zipfile.ZipFile(dest) as z:require(z.testzip() is None,"Evidence CRC")
    print("OPT_EVIDENCE",dest,sha(dest),flush=True)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--self-test",action="store_true")
    ap.add_argument("--repo",type=Path);ap.add_argument("--cache",type=Path)
    ap.add_argument("--out",type=Path);ap.add_argument("--normalized-dir",type=Path)
    ap.add_argument("--quarter",default="2019Q1");ap.add_argument("--threads",type=int,default=6)
    ap.add_argument("--memory-gib",type=int,default=8)
    a=ap.parse_args()
    if a.self_test:fixture();return
    require(a.repo and a.cache and a.out,"--repo --cache --out required")
    require(1<=a.threads<=32 and 1<=a.memory_gib<=64,"Invalid resource settings")
    a.repo=a.repo.resolve();a.cache=a.cache.resolve();a.out=a.out.resolve()
    a.cache.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=False)
    t0=time.perf_counter(); status=2
    try:
        require(min(shutil.disk_usage(p).free for p in (a.cache,a.out))>=20*GIB,
                "Pilot requires at least 20 GiB free on cache and output volumes")
        put(a.out/"environment.json",{"python":sys.version,"cpu_count":os.cpu_count(),
            "cache_free_bytes":shutil.disk_usage(a.cache).free,"out_free_bytes":shutil.disk_usage(a.out).free,
            "source_commit":REF,"pins_git_blob":PINS_BLOB,"runner_sha256":sha(Path(__file__)),
            "normalized_reuse":a.normalized_dir is not None})
        with tempfile.TemporaryDirectory(dir=a.out) as temp:
            pins=prepare_pins(a.repo,Path(temp))
            q=next(x for x in pins["quarters"] if x["quarter"]==a.quarter)
            paths=normalize(q,a.cache,Path(temp),a.normalized_dir)
        norm_seconds=round(time.perf_counter()-t0,3)
        print("OPT_NORMALIZED_PIN_PASS",a.quarter,norm_seconds,flush=True)
        put(a.out/"input_pins.json",q)
        result=aggregate(q,paths,a.out,a.threads,a.memory_gib)
        result.update(normalize_and_pin_seconds=norm_seconds,total_seconds=round(time.perf_counter()-t0,3),
            final_free_bytes=shutil.disk_usage(a.out).free)
        put(a.out/"summary.json",dict(result,status="PASS_PILOT_NOT_FINAL_DB"))
        status=0
        print("OPT_MIMIT_QUARTER_PILOT_PASS",a.quarter,result["summaries"],flush=True)
    except (Exception,KeyboardInterrupt) as exc:
        put(a.out/"error.json",{"error":str(exc),"traceback":traceback.format_exc()})
        put(a.out/"summary.json",{"status":"PARTIAL","quarter":a.quarter,"seconds":round(time.perf_counter()-t0,3)})
        print("OPT_MIMIT_PILOT_STOP",str(exc),flush=True)
    finally:
        evidence(a.out)
    if status:sys.exit(status)

if __name__=="__main__":
    main()
