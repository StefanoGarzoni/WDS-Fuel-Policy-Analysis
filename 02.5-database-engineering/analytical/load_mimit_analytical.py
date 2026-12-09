#!/usr/bin/env python3
"""OPT06A: verify accepted aggregate inputs; restore B03E2 separately; bulk-load
all MIMIT source-label summaries with exact SQL partition readback. No Full DB
writes, no destructive recovery, no final global-DB claim."""
import argparse, csv, hashlib, json, os, re, subprocess, sys, time, traceback, types, uuid, zipfile
from pathlib import Path
from decimal import Decimal
from datetime import date, datetime, timezone

DB="01-data-collection/database/"
REF="e85cda202976db76ccf9fabd025a7d8edf4eac9d"
DB02REF="523d64c9d45f9ab64f92a4477da09c9aba681821"
DB02BLOB="a3eb077ee7f27990405ea5b97ae0f2226cf86905"
F1REF="23fed00c74ba057ba1fcf7178bd1cef382204c58"
F1BLOB="ec7c6c6580ddfbd1bb1d909e21ba4edfbfacf7cf"
E2REF="9178f01bf55142bf3ba3a0c9e8d32b54d54d3c26"
E2BLOB="af988209284764897f38b6e77f700db4cb5705f0"
GLOBAL_SHA="b7b8acb588454595e5b8a2c7152f9cd9fe741c4b4ca0ddf7533fefbd8f46955c"
FIXED_SHA="4e5382d9954136459bb190d4cca8301d208064379a2193559677431b1a4a3f62"
CHECKPOINT_SHA="a50f0f902793db3a27bbbbb9e25e069a3d58713f0c53fb8570aca44e3022e4ac"
CHECKPOINT_BYTES=1289535488
PINS="01-data-collection/gap-audit/M4_MIMIT_REPLAY_PINS_20261208.json"
PINS_BLOB="943a967cd96633b6758314723d1f932447ed92c2"
INDEX="01-data-collection/gap-audit/PHASE1_GLOBAL_HANDOFF_INDEX_20261208.json"
INDEX_BLOB="f78b6b303c07bccf396e42f0ac4efadbc359254a"
GRAINS={"daily":("daily",12750038),"weekly":("weekly_brand",6418780),"monthly":("monthly",423402)}
KEYS="period_start province_state province_source fuel_family fuel_label price_unit is_self".split()
METRICS="observation_count eligible_count anomaly_count matched_count station_count eligible_station_count days_covered eligible_days raw_sum_milli raw_square_sum eligible_sum_milli eligible_square_sum min_milli max_milli p25_milli median_milli p75_milli".split()
TOTAL_NAMES="observation_count eligible_count anomaly_count matched_count raw_sum_milli raw_square_sum eligible_sum_milli eligible_square_sum".split()
TOTALS=dict(zip(TOTAL_NAMES,(385935154,385738637,196517,385070142,631951527006,1077512261561218,631951181179,1077512259773445)))
STRINGS={"province_state":(9,False),"province_source":(10,True),"fuel_family":(32,False),"fuel_label":(100,True),"price_unit":(8,False),"brand_source":(160,True)}
GIB=1024**3

def req(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def put(p,x):
    t=p.with_name(p.name+".tmp");t.write_text(json.dumps(x,indent=2,default=str,ensure_ascii=False)+"\n",encoding="utf-8");t.replace(p)
def git(repo,ref,path,expected):
    b=subprocess.check_output(["git","-C",str(repo),"cat-file","blob",ref+":"+path])
    req(blob(b)==expected,"Git pin "+path);return b
def helper(repo,ref,name,pin):
    m=types.ModuleType(name[:-3]);exec(compile(git(repo,ref,DB+name,pin),name,"exec"),m.__dict__);return m
def qlit(s):return "N'"+str(s).replace("'","''")+"'"
def ident(s):return "["+s.replace("]","]]")+"]"
def checked_zip(path,expected):
    req(path.is_file() and sha(path)==expected,"Evidence ZIP SHA "+str(path))
    z=zipfile.ZipFile(path);req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),"Evidence ZIP CRC/names");return z
def exact_file(p,x):
    req(p.is_file() and p.stat().st_size==x["bytes"] and sha(p)==x["sha256"],"Parquet pin "+str(p))
def cols(grain):return KEYS+(["brand_source"] if grain=="weekly" else [])+METRICS
def keys(grain):return KEYS+(["brand_source"] if grain=="weekly" else [])
def keyhash(v):
    return hashlib.sha256(json.dumps(v,ensure_ascii=False,separators=(",",":"),default=str).encode("utf-8")).hexdigest()
def field(name,v):
    if name in STRINGS:
        req(isinstance(v,str),"NULL group label "+name)
        width,wide=STRINGS[name];b=v.encode("utf-16le" if wide else "ascii")
        req(len(b)<=width*(2 if wide else 1),"Group label width "+name)
        return "0x"+b.hex()
    if name=="period_start":req(type(v) is date,"period type");return v.isoformat()
    if v is None:
        req(name in METRICS[-5:],"Unexpected NULL "+name);return ""
    if name=="is_self":req(v in (0,1),"service");return str(int(v))
    d=Decimal(v);req(d.is_finite(),"non-finite "+name)
    if name not in METRICS[-3:]:req(d==int(d),"noninteger "+name);return str(int(d))
    req(d==d.quantize(Decimal("0.01")),"quantile precision");return format(d,".2f")
def prepare_stage(c,path,grain,dest):
    names=cols(grain);total={k:0 for k in TOTAL_NAMES};n=0
    q=c.execute("SELECT "+",".join(names)+" FROM read_parquet(?)",[str(path)])
    with dest.open("w",encoding="ascii",newline="\n") as f:
        while True:
            rows=q.fetchmany(8192)
            if not rows:break
            for r in rows:
                v=dict(zip(names,r));h=keyhash([grain]+[v[k] for k in keys(grain)])
                f.write("|".join(["0x"+h]+[field(k,v[k]) for k in names])+"\n")
                for k in total:total[k]+=int(v[k])
                n+=1
    return n,total
def stage_type(n):
    if n in STRINGS:return "VARCHAR("+str(2+STRINGS[n][0]*(4 if STRINGS[n][1] else 2))+") NOT NULL"
    if n=="period_start":return "DATE NOT NULL"
    if n=="is_self":return "BIT NOT NULL"
    if n in METRICS[-3:]:return "DECIMAL(20,2) NULL"
    if n in METRICS[8:12]:return "DECIMAL(38,0) NOT NULL"
    return "BIGINT "+("NULL" if n in METRICS[-5:] else "NOT NULL")
def projection(n):
    if n in STRINGS:
        w,wide=STRINGS[n];return "CONVERT("+("NVARCHAR" if wide else "VARCHAR")+"("+str(w)+"),CONVERT(VARBINARY(MAX),"+ident(n)+",1)) AS "+ident(n)
    return ident(n)
def comparison(n):
    return "CONVERT(VARBINARY(MAX),"+ident(n)+") AS "+ident(n) if n in STRINGS else ident(n)
def count(c,sql,*params):return int(c.execute(sql,*params).fetchone()[0])
def file_path(root,rel):
    req(isinstance(rel,str) and not Path(rel).is_absolute(),"Unsafe manifest path")
    p=(root/rel).resolve();req(p.is_relative_to(root.resolve()) and p.suffix==".parquet","Unsafe manifest file");return p
def verify_inputs(x,out):
    global_path=x.global_zip;fixed_path=x.fixed_zip
    with checked_zip(global_path,GLOBAL_SHA) as z,checked_zip(fixed_path,FIXED_SHA) as fz:
        s=json.loads(z.read("summary.json"));req(s==read(x.aggregates/"summary.json"),"Global state/ZIP summary")
        req(s["status"]=="PASS_GLOBAL_SOURCE_LABEL_AGGREGATES_NOT_SQL" and s["quarters"]==47 and s["totals"]==TOTALS and s["input_rows"]=={"prices":385935154,"registry":94609790},"Global receipt")
        req(s["source_commit"]==REF and s["engine_blob"]=="5df7368f00f4a68e28b955913343d3a9ab987179","Global engine")
        pins=json.loads(git(x.repo,REF,PINS,PINS_BLOB));qs={q["quarter"]:q for q in pins["quarters"]}
        req(len(qs)==47 and set(z.namelist()).issuperset({"quarters/"+k+"/accepted.json" for k in qs}),"47 quarter receipts")
        receipts={}
        for k,q in qs.items():
            n="quarters/"+k+"/accepted.json";raw=z.read(n);r=json.loads(raw)
            req(raw==(x.aggregates/n).read_bytes() and r["quarter_acceptance"]=="PASS" and r["quarter_input_pins"]==q and r["exact_boundary_readback"],"Quarter proof "+k)
            receipts[k]=hashlib.sha256(raw).hexdigest()
        req(set(s["outputs"])==set(GRAINS),"Grains")
        seen=set();files=[]
        for grain,(table,n) in GRAINS.items():
            o=s["outputs"][grain];req(o["groups"]==n and sum(r["rows"] for r in o["files"])==n,"Grain census "+grain)
            for r in o["files"]:
                p=file_path(x.aggregates,r["path"]);req(p not in seen,"Duplicate partition");seen.add(p);exact_file(p,r);files.append((grain,r))
        for name,digest in s["mapping_inventory"].items():
            req(name in ("province_inventory","fuel_inventory","brand_inventory"),"inventory name")
            n="final/"+name+".csv";raw=z.read(n);req(hashlib.sha256(raw).hexdigest()==digest and raw==(x.aggregates/n).read_bytes(),"Inventory pin")
        # HICP file receipt is independently pinned; validate for next integration.
        hr=json.loads(fz.read("summary.json"))
        req(hr==read(x.hicp/"summary.json") and hr["status"]=="PASS_PACKED_FILES_NOT_SQL" and len(hr["reports"])==5,"HICP receipt")
        for r in hr["reports"]:
            p=x.hicp/(r["code"]+".packed.jsonl.gz");req(p.stat().st_size==r["packed_bytes"] and sha(p)==r["packed_sha256"],"HICP packed artifact")
        req(sum(r["series"] for r in hr["reports"])==182712 and sum(r["numeric"] for r in hr["reports"])==40810752 and sum(r["missing"] for r in hr["reports"])==25432592,"HICP census")
    put(out/"input_review.json",{"global_zip_sha256":GLOBAL_SHA,"fixed_zip_sha256":FIXED_SHA,"quarters":47,"partitions":len(files),"rows":{k:v[1] for k,v in GRAINS.items()},"hicp_series":182712,"territory_mapping_complete":False})
    print("OPT06_INPUTS_PASS",len(files),flush=True)
    return s,qs,receipts,files
def drain(c,sql):
    c.execute(sql)
    while c.nextset():pass

def restore_base(x,a,d,p,f1,e2,db02,out,old,st,port,pwd,mark,identity):
    import pyodbc
    db=identity["database"];cid=st["container_id"]
    def connect(name,auto=True):
        return pyodbc.connect(f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={name};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;",autocommit=auto,timeout=10)
    admin=connect("master")
    try:
        c=admin.cursor();got=c.execute("SELECT DB_ID(?)",db).fetchone()[0]
        sp=x.build/"identity.json"
        if sp.exists():req(read(sp)==identity,"Analytical target identity mismatch")
        else:
            req(got is None,"Existing unowned analytical target");put(sp,identity)
        if got is None:
            inside=mark["inside"]
            drain(c,"RESTORE VERIFYONLY FROM DISK="+qlit(inside)+" WITH CHECKSUM")
            r=c.execute("RESTORE FILELISTONLY FROM DISK="+qlit(inside));names=[i[0] for i in r.description];rows=[dict(zip(names,v)) for v in r.fetchall()]
            req(len(rows)==2 and {v["Type"] for v in rows}=={"D","L"},"Unexpected backup file layout")
            moves=[]
            for v in rows:
                dest="/var/opt/mssql/data/"+db+("_data.mdf" if v["Type"]=="D" else "_log.ldf")
                a.cmd("docker","exec",cid,"test","!","-e",dest);moves.append("MOVE "+qlit(v["LogicalName"])+" TO "+qlit(dest))
            print("OPT06_RESTORE_START",db,flush=True)
            drain(c,"RESTORE DATABASE "+ident(db)+" FROM DISK="+qlit(inside)+" WITH "+",".join(moves)+",CHECKSUM,RECOVERY,STATS=10")
        req(c.execute("SELECT state_desc FROM sys.databases WHERE name=?",db).fetchone()[0]=="ONLINE","Analytical database not online")
        con=connect(db)
        cur=con.cursor();cur.execute("SET XACT_ABORT ON")
        req(cur.execute("SELECT DB_NAME()").fetchone()[0]==db,"SQL target mismatch")
        schema=d.schema_snapshot(a,cur);new=cur.execute("SELECT OBJECT_ID('wds.aggregation_run')").fetchone()[0] is not None
        # Always verify pre-existing base content; source-label tables add no rows to baseline.
        req(d.totals(cur,old["counts"])==old["counts"],"Restored baseline census")
        req(f1.station_ids(cur)==set(mark["prior_station_ids"]),"Restored station IDs")
        db02.prior_check(f1,e2,d,cur,old,mark)
        if not new:req(schema==old["schema_after"],"Restored schema mismatch")
        else:
            saved=x.build/"schema_after_082.json"
            req(saved.is_file() and read(saved)==schema,"Unexpected existing analytical schema")
        put(out/"restored_base.json",{"database":db,"counts":old["counts"],"backup_sha256":CHECKPOINT_SHA,"actual_restore_verified":True,"schema_baseline_or_owned_082":True})
        print("OPT06_RESTORED_BASE_PASS",sum(old["counts"].values()),flush=True)
        return con,new
    finally:admin.close()

def load_partition(c,conn,a,cid,duck,grain,r,path,out,run,container_file):
    table="wds."+ident("fuel_prices_province_"+GRAINS[grain][0])
    names=cols(grain);src_cols=",".join(map(ident,names));h=bytes.fromhex(r["sha256"])
    receipt=c.execute("SELECT relative_path,source_rows,observation_count FROM wds.opt_mimit_receipt WHERE aggregation_run_id=? AND grain=? AND partition_sha256=?",run,grain,h).fetchone()
    local=out/"partition.pipe"
    n,total=prepare_stage(duck,path,grain,local);req(n==r["rows"],"Stage count "+r["path"])
    if receipt is not None:req(tuple(receipt)==(r["path"],n,total["observation_count"]),"SQL receipt mismatch")
    # ASCII pipe format with hex-encoded labels: no delimiter, NULL/empty, codepage or trailing-space ambiguity.
    # This file name is unique to this owner run, never overlaps the historical build.
    a.cmd("docker","exec",cid,"test","!","-e",container_file)
    a.cmd("docker","cp",str(local),cid+":"+container_file)
    a.cmd("docker","exec","-u","0",cid,"chmod","0644",container_file)
    req(a.cmd("docker","exec",cid,"sha256sum",container_file).decode().split()[0]==sha(local),"SQL stage transfer hash")
    try:
        c.execute("CREATE TABLE #raw (group_hex VARCHAR(66) NOT NULL,"+",".join(ident(k)+" "+stage_type(k) for k in names)+")")
        drain(c,"BULK INSERT #raw FROM "+qlit(container_file)+" WITH (DATAFILETYPE='char',FIELDTERMINATOR='|',ROWTERMINATOR='0x0a',KEEPNULLS,TABLOCK,MAXERRORS=0)")
        req(count(c,"SELECT COUNT_BIG(*) FROM #raw")==n,"SQL bulk count")
        c.execute("SELECT CONVERT(BINARY(32),group_hex,1) AS group_sha256,"+",".join(projection(k) for k in names)+" INTO #wanted FROM #raw")
        req(count(c,"SELECT COUNT_BIG(*) FROM (SELECT group_sha256 FROM #wanted GROUP BY group_sha256 HAVING COUNT_BIG(*)<>1) q")==0,"Group hash duplicate")
        # Compare decoded labels back to the exact source bytes before insert.
        for k,(w,wide) in STRINGS.items():
            if k in names:
                req(count(c,"SELECT COUNT_BIG(*) FROM #raw r JOIN #wanted w ON CONVERT(BINARY(32),r.group_hex,1)=w.group_sha256 WHERE CONVERT(VARBINARY(MAX),r."+ident(k)+",1)<>CONVERT(VARBINARY(MAX),w."+ident(k)+") OR DATALENGTH(CONVERT(VARBINARY(MAX),r."+ident(k)+",1))<>DATALENGTH(w."+ident(k)+")")==0,"SQL label roundtrip "+k)
        if receipt is None:
            c.execute("INSERT INTO "+table+" (aggregation_run_id,partition_sha256,group_sha256,"+src_cols+") SELECT ?,?,group_sha256,"+src_cols+" FROM #wanted",run,h)
        # Compare exact typed SQL rows in both directions, including exact binary label bytes.
        compare="group_sha256,"+",".join(comparison(k) for k in names)
        want="SELECT "+compare+" FROM #wanted"
        actual="SELECT "+compare+" FROM "+table+" WHERE aggregation_run_id=? AND partition_sha256=?"
        def verify():
            req(count(c,"SELECT COUNT_BIG(*) FROM "+table+" WHERE aggregation_run_id=? AND partition_sha256=?",run,h)==n,"SQL exact partition count")
            for left,right in ((want,actual),(actual,want)):
                req(count(c,"SELECT COUNT_BIG(*) FROM ("+left+" EXCEPT "+right+") q",run,h)==0,"SQL exact partition readback "+r["path"])
            sql="SELECT "+",".join("COALESCE(SUM(CONVERT(DECIMAL(38,0),"+ident(k)+")),0)" for k in TOTAL_NAMES)+" FROM "+table+" WHERE aggregation_run_id=? AND partition_sha256=?"
            req(tuple(map(int,c.execute(sql,run,h).fetchone()))==tuple(total.values()),"SQL partition conservation")
        verify()
        if receipt is None:
            c.execute("INSERT INTO wds.opt_mimit_receipt VALUES(?,?,?,?,?,?)",run,grain,h,r["path"],n,total["observation_count"])
        conn.commit();verify();conn.commit()
        c.execute("DROP TABLE #wanted; DROP TABLE #raw");conn.commit()
        return n,total,receipt is not None
    except BaseException:
        conn.rollback();raise
    finally:
        # Only the exact scratch generated by this call, not the database/cache.
        a.cmd("docker","exec","-u","0",cid,"rm","-f",container_file)
        local.unlink(missing_ok=True)

def self_test():
    req(keyhash(["daily",date(2020,1,1),"A","B"])!=keyhash(["daily",date(2020,1,1),"A ","B"]),"trailing whitespace key")
    req(field("province_source","")=="0x" and field("fuel_label","é|\\n")=="0x"+("é|\\n".encode("utf-16le").hex()),"hex encoding")
    req(field("median_milli",Decimal("1234.25"))=="1234.25" and field("median_milli",None)=="","decimal")
    req(sum(v[1] for v in GRAINS.values())==19592220,"expected groups")
    req(comparison("province_source").endswith(" AS [province_source]"),"Derived-table comparison alias")
    print("OPT06A_SELF_TEST_PASS",flush=True)

def main():
    ap=argparse.ArgumentParser()
    for n in ("repo","cache","aggregates","build","out","global-zip","fixed-zip","hicp","b02","b03e2","ddl"):ap.add_argument("--"+n,type=Path)
    ap.add_argument("--self-test",action="store_true");x=ap.parse_args();self_test()
    if x.self_test:return
    req(all(getattr(x,k) is not None for k in ("repo","cache","aggregates","build","out","global_zip","fixed_zip","hicp","b02","b03e2","ddl")),"Required paths")
    for k in ("repo","cache","aggregates","build","out","global_zip","fixed_zip","hicp","b02","b03e2","ddl"):setattr(x,k,getattr(x,k).resolve())
    req(x.cache.is_dir() and x.aggregates.is_dir() and not x.out.exists() and x.build!=x.aggregates and not x.build.is_relative_to(x.repo),"Safe paths")
    x.out.mkdir(parents=True);x.build.mkdir(parents=True,exist_ok=True)
    lock=x.cache/"b03_lock";locked=False;con=writer=duck=None;status="PARTIAL";t0=time.perf_counter()
    try:
        import pyodbc,duckdb
        pyodbc.pooling=False;req(pyodbc.version=="5.5.0" and duckdb.__version__=="1.4.3","Runtime pins")
        lock.mkdir();locked=True
        s,qs,receipts,files=verify_inputs(x,x.out)
        db02=helper(x.repo,DB02REF,"db02_mimit_cumulative.py",DB02BLOB)
        f1=helper(x.repo,F1REF,"build_integrated_f1.py",F1BLOB)
        p=f1.pinned(x.repo,f1.PREF,"b03f_capacity_pilot.py",f1.PBLOB)
        a=p.helper(x.repo,p.AREF,"build_integrated_a.py",p.ABLOB);d=p.helper(x.repo,p.DREF,"build_integrated_d.py",p.DBLOB)
        e2=helper(x.repo,E2REF,"build_integrated_e2.py",E2BLOB)
        old,st=p.evidence(x.b03e2);e,_,_=a.load_evidence(x.b02)
        req(st==a.read(x.cache/"b03_instance.json") and len(old["counts"])==64 and sum(old["counts"].values())==13748528,"Certified baseline")
        mark=read(x.cache/"b03f1_checkpoint.json");host=Path(mark["host_copy"])
        req(mark["status"]=="PASS" and mark["database"]==st["database"] and mark["container_id"]==st["container_id"] and mark["sha256"]==CHECKPOINT_SHA and mark["bytes"]==CHECKPOINT_BYTES and host.parent==x.cache/"checkpoints" and host.name==mark["inside"].rsplit("/",1)[-1] and re.fullmatch(r"/var/opt/mssql/data/wds_b03e2_checkpoint_[0-9a-f]{32}\.bak",mark["inside"]),"Checkpoint identity")
        req(host.stat().st_size==CHECKPOINT_BYTES and sha(host)==CHECKPOINT_SHA,"Host checkpoint bytes")
        actual,port,pwd=a.instance(x.cache,e);req(actual==st,"SQL instance identity")
        req(a.cmd("docker","exec",st["container_id"],"sha256sum",mark["inside"]).decode().split()[0]==CHECKPOINT_SHA,"Container checkpoint bytes")
        roots,_=db02.backing_disks(None)
        def cap():return db02.capacity(a,x.cache,x.out,st,roots=roots,minimum=35*GIB)
        cap()
        identity={"database":"WDS_analytical_"+CHECKPOINT_SHA[:12],"global_zip_sha256":GLOBAL_SHA,"checkpoint_sha256":CHECKPOINT_SHA,"ddl_sha256":sha(x.ddl),"container_id":st["container_id"]}
        req(identity["database"]!=st["database"],"Full target prohibited")
        con,new=restore_base(x,a,d,p,f1,e2,db02,x.out,old,st,port,pwd,mark,identity)
        c=con.cursor();run=str(uuid.uuid5(uuid.NAMESPACE_URL,GLOBAL_SHA))
        if not new:
            drain(c,x.ddl.read_text(encoding="utf-8"));schema=d.schema_snapshot(a,c);req(schema["untrusted"][0]["n"]==0,"Untrusted DDL")
            put(x.build/"schema_after_082.json",schema)
        index_sha=hashlib.sha256(git(x.repo,REF,INDEX,INDEX_BLOB)).hexdigest()
        writer=pyodbc.connect(f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={identity['database']};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;",autocommit=False,timeout=10)
        w=writer.cursor();w.execute("SET XACT_ABORT ON")
        req(w.execute("SELECT DB_NAME()").fetchone()[0]==identity["database"],"Write target mismatch")
        existing=w.execute("SELECT profile,contract_version,source_index_sha256 FROM wds.aggregation_run WHERE aggregation_run_id=?",run).fetchone()
        version="OPT06A-source-label-v1"
        if existing is None:
            req(count(w,"SELECT COUNT_BIG(*) FROM wds.aggregation_run")==0,"Unknown existing run")
            w.execute("INSERT INTO wds.aggregation_run VALUES(?,?,?,?,?,?,?)",run,"analytical",version,index_sha,datetime.now(timezone.utc).replace(tzinfo=None),date(2015,1,1),date(2026,10,1))
            for k,q in sorted(qs.items()):
                w.execute("INSERT INTO wds.aggregation_input VALUES(?,?,?,?,?,?,?,?,?)",run,k,q["prices"]["raw"]["sha256"],q["registry"]["raw"]["sha256"],q["prices"]["normalized_sha256"],q["registry"]["normalized_sha256"],receipts[k],q["prices"]["canonical_rows"],q["registry"]["canonical_rows"])
            for k,v in TOTALS.items():w.execute("INSERT INTO wds.aggregation_quality VALUES(?,?,?,?)",run,"GLOBAL",k,Decimal(v))
            writer.commit()
        else:req(tuple(existing)==("analytical",version,index_sha),"Aggregation run identity")
        req(count(w,"SELECT COUNT_BIG(*) FROM wds.aggregation_input WHERE aggregation_run_id=?",run)==47,"SQL input count")
        actual_inputs={str(v[0]):tuple(v[1:]) for v in w.execute("SELECT quarter,price_original_sha256,registry_original_sha256,price_normalized_sha256,registry_normalized_sha256,receipt_sha256,price_rows,registry_rows FROM wds.aggregation_input WHERE aggregation_run_id=?",run)}
        wanted_inputs={k:(q["prices"]["raw"]["sha256"],q["registry"]["raw"]["sha256"],q["prices"]["normalized_sha256"],q["registry"]["normalized_sha256"],receipts[k],q["prices"]["canonical_rows"],q["registry"]["canonical_rows"]) for k,q in qs.items()}
        req(actual_inputs==wanted_inputs,"SQL input lineage readback")
        req({v[0]:int(v[1]) for v in w.execute("SELECT metric,metric_value FROM wds.aggregation_quality WHERE aggregation_run_id=? AND scope_key='GLOBAL'",run)}==TOTALS,"SQL QA lineage readback")
        writer.commit()
        duck=duckdb.connect();duck.execute("SET threads=4");duck.execute("SET memory_limit='4GiB'")
        completed=0;loaded=0;resumed=0;seen=set()
        stage="/var/opt/mssql/data/opt06_"+uuid.uuid4().hex+".pipe"
        for grain,r in files:
            cap();path=file_path(x.aggregates,r["path"]);exact_file(path,r)
            req((grain,r["sha256"]) not in seen,"Repeated SQL partition digest");seen.add((grain,r["sha256"]))
            n,_,was=load_partition(w,writer,a,st["container_id"],duck,grain,r,path,x.out,run,stage)
            completed+=1;loaded+=n;resumed+=int(was)
            print("OPT06A_PARTITION_PASS",completed,len(files),grain,r["path"],n,"resume",was,flush=True)
            put(x.out/"progress.json",{"partitions":completed,"expected":len(files),"rows":loaded,"resumed":resumed,"seconds":round(time.perf_counter()-t0,3)})
        req(count(c,"SELECT COUNT_BIG(*) FROM wds.opt_mimit_receipt")==len(files),"SQL receipt census")
        final={}
        for grain,(name,n) in GRAINS.items():
            t="wds."+ident("fuel_prices_province_"+name)
            req(count(c,"SELECT COUNT_BIG(*) FROM "+t)==n,"SQL global group census")
            v=c.execute("SELECT "+",".join("SUM(CONVERT(DECIMAL(38,0),"+k+"))" for k in TOTAL_NAMES)+" FROM "+t).fetchone()
            req(tuple(map(int,v))==tuple(TOTALS.values()),"SQL global moments "+grain)
            final[grain]=n
        req(d.totals(c,old["counts"])==old["counts"] and d.schema_snapshot(a,c)["untrusted"][0]["n"]==0,"Baseline or constraint regression")
        db02.prior_check(f1,e2,d,c,old,mark)
        put(x.out/"final_census.json",{"database":identity["database"],"mimit_groups":final,"baseline_counts":old["counts"],"global_totals":TOTALS,"partitions":completed,"resumed_partitions":resumed,"capacity":cap(),"full_db_modified":False,"hicp_sql_loaded":False,"territory_mapping_complete":False})
        status="PASS_MIMIT_SQL_NOT_GLOBAL_DB"
        print("OPT06A_MIMIT_SQL_PASS",sum(final.values()),flush=True)
    except (Exception,KeyboardInterrupt) as exc:
        # No connection strings/passwords written to evidence.
        put(x.out/"error.json",{"error_type":type(exc).__name__,"error":str(exc),"traceback":traceback.format_exc()})
        print("OPT06A_STOP",type(exc).__name__,str(exc),flush=True)
    finally:
        for obj in (duck,writer,con):
            if obj is not None:obj.close()
        if locked:lock.rmdir()
        put(x.out/"summary.json",{"status":status,"seconds":round(time.perf_counter()-t0,3),"global_db_ready":False})
        dest=x.out/"WDS_OPT06A_EVIDENCE.zip"
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(x.out.glob("*.json")):z.write(f,f.name)
            if x.global_zip.is_file() and sha(x.global_zip)==GLOBAL_SHA:z.write(x.global_zip,"prior_WDS_OPT_GLOBAL_EVIDENCE.zip")
        print("OPT06A_EVIDENCE",dest,sha(dest),flush=True)
    if status!="PASS_MIMIT_SQL_NOT_GLOBAL_DB":sys.exit(2)
if __name__=="__main__":main()
