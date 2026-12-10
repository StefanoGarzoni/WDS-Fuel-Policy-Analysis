#!/usr/bin/env python3
"""OPT06B: coordinated fixed-PC C4/C5 integration. Resume by exact receipts.
Existing analytical MIMIT and partial Full DB are never reloaded or replaced.
No final distribution/restore certification or territory harmonization here."""
from __future__ import annotations
import argparse,csv,gzip,hashlib,importlib.util,io,json,os,re,subprocess,sys,tempfile,time,traceback,types,zipfile
from pathlib import Path
from decimal import Decimal
import load_mimit_analytical as a
import sql_json_batch as jb

REF=a.REF
ROOT="01-data-collection/"
CAT=ROOT+"socioeconomic-demand/"
GAP=ROOT+"gap-audit/"
C5=ROOT+"events-and-news/"
AN="02.5-database-engineering/analytical/"
CODE_REF="246fc8ebfe18e045bf47ac93fcdb8afead11e172"
EVIDENCE="c7fe702d65339b39b253fab2062183840ef6881f44a2d41e3b6102ba7a67d0dc"
R1_EVIDENCE="3bc7b2ae083de10d97ff1eb9a82feffe67be3e665911c08860323664a28d391f"
R1_STAGE="dc649a10e0629d70c52189636f0663c14d8798c5817e1b7a4c6c3fd527387224"
STAGER="723fec0dc1c77005c1c1892c4e490ba38803b5d5"
STAGE_MANIFEST="448d19bfcbc5acde8775b4ef822dac802a5ca10c"
PACK="8dc37ad4afb182188d832ee27afccb11729e65d1"
HDDL_PATH=Path(__file__).with_name("083_hicp_packed_candidate.sql")
MGEN="5db029ec9fc7af973ee4c1f22c469f6a0f329887"
MLOAD="aa3b9dbde8d4f0f5cc1ed13f492a7d4008e3b8f8"
C5PIN="eefad69a450f8e0db4f48dacab84a7b6e1eb12dd"
COUNTS={k:v[1] for k,v in a.GRAINS.items()}
req=a.req
read=a.read
put=a.put
sha=a.sha
blob=a.blob
count=a.count

def raw(repo,ref,path,pin=None):
    spec=ref+":"+path
    v=subprocess.check_output(["git","-C",str(repo),"cat-file","blob",spec])
    expected=pin or subprocess.check_output(["git","-C",str(repo),"rev-parse",spec]).decode().strip()
    req(blob(v)==expected,"Frozen input "+path);return v
def materialize(repo,ref,path,root,pin=None):
    v=raw(repo,ref,path,pin);dst=root/path
    dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.exists():req(dst.read_bytes()==v,"Existing staged file mismatch "+path)
    else:dst.write_bytes(v)
    return dst
def module(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s)
    s.loader.exec_module(m);return m
def batches(s):return [x for x in re.split(r"(?im)^\s*GO\s*(?:--[^\n]*)?$",s) if x.strip()]
def drain(c,s):
    reports=[]
    c.execute(s)
    while True:
        if c.description:
            cols=[x[0] for x in c.description]
            for r in c.fetchall():
                reports.append(dict(zip(cols,r)))
        if not c.nextset():break
    return reports
def validate(c,sql):
    rows=drain(c,sql)
    checks=[r for r in rows if "check_name" in r and "result" in r]
    req(checks and all(r["result"]=="PASS" for r in checks),"Validator failure or no check rows")
    return checks
def run_sql(c,s):return [r for q in batches(s) for r in drain(c,q)]
def execute_many(cur,sql,rows,chunk=1000,fast=True):
    cur.fast_executemany=fast
    try:
        for i in range(0,len(rows),chunk):cur.executemany(sql,rows[i:i+chunk])
    finally:cur.fast_executemany=False
def conn_string(port,pwd,db):
    return f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;UseFMTONLY=Yes;"
def check_mimit(c):
    for k,(table,n) in a.GRAINS.items():
        t="wds."+a.ident("fuel_prices_province_"+table)
        req(count(c,"SELECT COUNT_BIG(*) FROM "+t)==n,"Existing MIMIT groups "+k)
        r=c.execute("SELECT "+",".join("SUM(CONVERT(DECIMAL(38,0),"+v+"))" for v in a.TOTAL_NAMES)+" FROM "+t).fetchone()
        req(tuple(map(int,r))==tuple(a.TOTALS.values()),"Existing MIMIT moments "+k)
    req(count(c,"SELECT COUNT_BIG(*) FROM wds.opt_mimit_receipt")==182,"MIMIT receipt count")
def receipt(cur,key):
    r=cur.execute("SELECT input_sha256,report_json FROM wds.opt06b_receipt WHERE step_key=?",key).fetchone()
    return None if r is None else (r[0],json.loads(r[1]))
def mark(cur,key,pin,report):
    cur.execute("INSERT INTO wds.opt06b_receipt(step_key,input_sha256,report_json) VALUES(?,?,?)",key,pin,json.dumps(report,ensure_ascii=False,default=str))
def step(conn,key,pin,fn,verify=None):
    cur=conn.cursor();old=receipt(cur,key)
    if old:
        req(old[0]==pin,"Step input changed "+key)
        if verify:verify(cur,old[1])
        conn.commit();print("OPT06B_RESUME_PASS",key,flush=True);return old[1]
    conn.commit()
    try:
        report=fn(cur)
        mark(cur,key,pin,report);conn.commit()
        print("OPT06B_STEP_PASS",key,flush=True);return report
    except BaseException:conn.rollback();raise
def source_count(c,table,sid):return count(c,"SELECT COUNT_BIG(*) FROM wds."+a.ident(table)+" WHERE source_id=?",sid)
def stage_c4(x,work,accepted_stage):
    st=materialize(x.repo,REF,GAP+"stage_cat4_remote.py",work,STAGER)
    mf=materialize(x.repo,REF,GAP+"CAT4_REMOTE_STAGE_MANIFEST_20261208.json",work,STAGE_MANIFEST)
    m=read(mf);root=x.build/"cat4-stage"
    # R1 completed the entire remote stage. Bind local results to the independently
    # reviewed R1 ZIP instead of rebuilding/downloading unchanged data.
    stage_report=root/"stage_report.json"
    req(sha(stage_report)==R1_STAGE and read(stage_report)==accepted_stage,"R1 stage receipt changed")
    for v in m["assets"]:
        f=root/"assets"/v["name"]
        req(f.stat().st_size==v["bytes"] and sha(f)==v["sha256"],"Staged asset pin "+v["name"])
    for n,pin in m["helpers"].items():
        req(blob((root/"helpers"/n).read_bytes())==pin,"Staged helper pin "+n)
    for v in m["proofs"]:
        req(sha(root/"proofs"/v["name"])==v["sha256"],"Staged proof pin")
    r=read(stage_report);req(r["status"]=="CAT4_REMOTE_STAGE_PASS_NO_SQL" and len(r["native"])==30 and r["documents"]["total"]==88604 and r["oil"]["revisions"]==151522,"C4 staged scope")
    for n,v in r["canonical_files"].items():
        f=root/"canonical"/n;req(f.stat().st_size==v["bytes"] and sha(f)==v["sha256"],"Canonical stage pin")
    print("OPT06B_R1_STAGE_REUSE_PASS",len(m["assets"]),flush=True)
    return root,r
def outer_transaction(c):
    count(c,"SELECT COUNT_BIG(*) FROM wds.opt06b_receipt")
    n=count(c,"SELECT @@TRANCOUNT")
    if n==0:c.execute("BEGIN TRANSACTION")
    req(count(c,"SELECT @@TRANCOUNT")==1,"Outer transaction boundary")
def migration(conn,x,j,work):
    results={}
    for m in j["ordered_migrations"][68:]:
        p=m["path"];b=raw(x.repo,REF,p,m["git_blob"]);req(len(b)==m["bytes"],"Migration size")
        key="migration_"+Path(p).name
        def apply(c,b=b):
            outer_transaction(c)
            run_sql(c,b.decode("utf-8-sig"))
            req(count(c,"SELECT @@TRANCOUNT")==1,"Migration transaction boundary")
            return {"path":p,"git_blob":m["git_blob"]}
        results[key]=step(conn,key,hashlib.sha256(b).hexdigest(),apply)
    b=HDDL_PATH.read_bytes()
    req(blob(b)==x.hddl_blob,"Packed DDL pin")
    def packed(c):
        outer_transaction(c)
        run_sql(c,b.decode("utf-8-sig"))
        req(count(c,"SELECT @@TRANCOUNT")==1,"Packed DDL transaction boundary")
        return {"git_blob":x.hddl_blob}
    results["083"]=step(conn,"migration_083_packed",hashlib.sha256(b).hexdigest(),packed)
    return results

def packed_rows(path,pack):
    with gzip.open(path,"rt",encoding="utf-8",newline="") as f:
        h=json.loads(f.readline());width=len(h["axis_native"]);d=hashlib.sha256(pack.header_bytes(h));rows=[]
        for i,line in enumerate(f,2):
            rid,key,geo,nn,mm,runs=json.loads(line)
            req(rid==i and len(key.encode("utf-16le"))<=1024 and len(geo.encode("ascii"))<=32,"HICP key width")
            cells=[];n=m=0
            for k,token,proj in runs:
                numeric,v=pack.classify(token);req(v==proj and type(k) is int and k>0 and len(cells)+k<=width,"HICP run")
                cells.extend([token]*k)
                if numeric:n+=k
                else:m+=k
            req(len(cells)==width and (n,m)==(nn,mm),"HICP series count")
            d.update(("\t".join([key]+cells)+"\n").encode())
            payload=pack.js(runs).encode("utf-16le")
            rows.append((rid,key,geo,nn,mm,gzip.compress(payload,compresslevel=3,mtime=0),hashlib.sha256(payload).digest()))
    return h,rows,d.hexdigest()
def hicp_readback(c,sid,h,rows,pin,pack):
    axis=[(i+1,v) for i,v in enumerate(h["axis_native"])]
    req([tuple(v) for v in c.execute("SELECT pos,raw_period FROM wds.hicp_packed_axis WHERE scope_id=? ORDER BY pos",sid)]==axis,"HICP axis readback")
    q=c.execute("SELECT row_id,native_key,geo,numeric_count,missing_count,runs_payload,payload_sha256,DECOMPRESS(runs_payload) FROM wds.hicp_packed_series WHERE scope_id=? ORDER BY row_id",sid)
    fp=hashlib.sha256(pack.header_bytes(h));n=m=0
    for want in rows:
        got=q.fetchone();req(got is not None,"HICP SQL row absent")
        req(tuple(got[:5])==want[:5] and bytes(got[5])==want[5] and bytes(got[6])==want[6] and hashlib.sha256(bytes(got[7])).digest()==want[6],"HICP payload SQL readback")
        runs=json.loads(bytes(got[7]).decode("utf-16le"))
        cells=[token for k,token,_ in runs for _ in range(k)]
        req(len(cells)==len(axis),"HICP readback width")
        fp.update(("\t".join([got[1]]+cells)+"\n").encode());n+=got[3];m+=got[4]
    req(q.fetchone() is None and fp.hexdigest()==pin and n==sum(v[3] for v in rows) and m==sum(v[4] for v in rows),"HICP reconstructed SQL matrix")
def hicp_scope(conn,inp,source,path,report,native,pack):
    h,rows,pin=packed_rows(path,pack)
    req(h==inp["header"] and pin==inp["qa"]["matrix_sha256"]==report["matrix_sha256"] and len(rows)==report["series"] and sum(v[3] for v in rows)==report["numeric"] and sum(v[4] for v in rows)==report["missing"],"HICP native parity")
    cur=conn.cursor();native.ensure_registry(cur,inp,source)
    fields=(inp["source"],inp["code"],inp["pin"],pin,pack.js(h),len(rows),report["numeric"],report["missing"])
    got=cur.execute("SELECT scope_id,source_id,scope_code,export_sha256,matrix_sha256,header_json,expected_series,expected_numeric,expected_missing,complete FROM wds.hicp_packed_scope WHERE scope_code=?",inp["code"]).fetchone()
    if got is None:
        sid=cur.execute("INSERT INTO wds.hicp_packed_scope(source_id,scope_code,export_sha256,matrix_sha256,header_json,expected_series,expected_numeric,expected_missing) OUTPUT INSERTED.scope_id VALUES(?,?,?,?,?,?,?,?)",*fields).fetchone()[0]
        execute_many(cur,"INSERT INTO wds.hicp_packed_original VALUES(?,?,?,?)",[(sid,inp["source"],v,r) for v,r in inp["refs"]])
        execute_many(cur,"INSERT INTO wds.hicp_packed_axis VALUES(?,?,?)",[(sid,i+1,v) for i,v in enumerate(h["axis_native"])])
        # gzip payloads bounded per series; ordinary parameterized executemany
        # avoids fixed-size fast_executemany binding for variable MAX payloads.
        execute_many(cur,"INSERT INTO wds.hicp_packed_series VALUES(?,?,?,?,?,?,?,?)",[(sid,*r) for r in rows],chunk=1000,fast=False)
        inserted=len(rows)
    else:
        req(tuple(got[1:9])==fields and got[9],"HICP existing scope conflict");sid=got[0];inserted=0
    req(sorted(tuple(v) for v in cur.execute("SELECT original_sha256,role FROM wds.hicp_packed_original WHERE scope_id=?",sid))==sorted(tuple(v) for v in inp["refs"]),"HICP original refs")
    hicp_readback(cur,sid,h,rows,pin,pack)
    cur.execute("UPDATE wds.hicp_packed_scope SET complete=1 WHERE scope_id=?",sid)
    # Check actual expansion before committing visibility.
    sample=next((v for v in rows if v[2]=="IT"),rows[0]);runs=json.loads(gzip.decompress(sample[5]).decode("utf-16le"))
    wanted=[(i+1,h["axis_native"][i],token,None if proj is None else Decimal(proj)) for i,(token,proj) in enumerate([(t,p) for k,t,p in runs for _ in range(k)])]
    actual=[tuple(v) for v in cur.execute("SELECT pos,raw_period,raw_token,projected FROM wds.fn_hicp_packed_positions(?,?) WHERE row_id=? ORDER BY pos",inp["code"],sample[2],sample[0])]
    req(actual==wanted,"HICP actual filtered SQL expansion")
    conn.commit()
    hicp_readback(cur,sid,h,rows,pin,pack)
    conn.commit()
    return {"series":len(rows),"numeric":report["numeric"],"missing":report["missing"],"inserted":inserted,"matrix_sha256":pin,"sql_double_readback":True,"sql_expansion_pass":True}

def native_scope(conn,inp,source,work,native,guard):
    with tempfile.TemporaryDirectory(dir=work,prefix="native-") as td:
        parts=native.plan(inp,Path(td),"FULL");meta=native.scope_meta(inp,parts,"FULL")
        first=[]
        for no,p in enumerate(parts,1):
            first.append(native.load_batch(conn,inp,source,meta,no,p,guard))
            print("OPT06B_NATIVE_BATCH",inp["code"],no,len(parts),flush=True)
        native.finish(conn,meta,parts[0]["first"])
        for no,p in enumerate(parts,1):req(native.load_batch(conn,inp,source,meta,no,p,guard)["inserted"]==0,"Committed native replay nonzero")
        return {"scope":inp["code"],"provider":inp["provider"],"scope_key":meta[0],"batches":len(parts),"series":meta[8],"numeric":meta[9],"missing":meta[10],"repeat_zero":True,"first":first}
def native_verify(c,r):
    got=c.execute("SELECT complete,expected_series,expected_numeric,expected_missing,expected_batches FROM wds.cat4_native_scopes WHERE scope_key=?",r["scope_key"]).fetchone()
    req(got is not None and tuple(got)==(True,r["series"],r["numeric"],r["missing"],r["batches"]),"Native resume metadata")
    sid=c.execute("SELECT scope_id FROM wds.cat4_native_scopes WHERE scope_key=?",r["scope_key"]).fetchone()[0]
    if r["provider"]=="Eurostat":
        series=count(c,"SELECT COUNT_BIG(*) FROM wds.cat4_euro_series WHERE scope_id=?",sid)
        numeric=count(c,"SELECT COUNT_BIG(*) FROM wds.cat4_euro_numeric WHERE scope_id=?",sid)
        missing=count(c,"SELECT COALESCE(SUM(CONVERT(BIGINT,last_pos)-first_pos+1),0) FROM wds.cat4_euro_missing WHERE scope_id=?",sid)
    else:
        series=count(c,"SELECT COUNT_BIG(*) FROM wds.cat4_istat_series WHERE scope_id=?",sid)
        numeric=count(c,"SELECT COUNT_BIG(*) FROM wds.cat4_istat_obs WHERE scope_id=? AND raw_value IS NOT NULL AND DATALENGTH(raw_value)>0",sid)
        missing=count(c,"SELECT COUNT_BIG(*) FROM wds.cat4_istat_obs WHERE scope_id=? AND (raw_value IS NULL OR DATALENGTH(raw_value)=0)",sid)
    req((series,numeric,missing)==(r["series"],r["numeric"],r["missing"]),"Native physical scope census")

def install_document_adapter(g):
    # Reuse the certified scoped merge and exact comparisons unchanged.
    # Only the parameter transport is replaced, for direct and staged tables.
    def safe_put(cur,table,rows,keycols,dec_cols=(),date_cols=(),guard=lambda:None):
        n=count(cur,"SELECT COUNT_BIG(*) FROM "+table)
        if n:
            req(n==len(rows),"Document replay census "+table)
            g.compare_rows(cur,table,rows,keycols,dec_cols,date_cols)
            return 0
        if not rows:return 0
        cur.execute("SELECT TOP (0) * FROM "+table)
        columns=[v[0] for v in cur.description]
        jb.insert(cur,table,columns,rows,guard)
        g.compare_rows(cur,table,rows,keycols,dec_cols,date_cols)
        return len(rows)
    g.put=safe_put

def docs_oil(conn,x,root,guard,catalog,g,road):
    install_document_adapter(g)
    d=root/"canonical";ds=read(d/"document_snapshots.json");os_=read(d/"document_objects.json")
    docs=[json.loads(l) for l in (d/"document_cells.jsonl").read_text(encoding="utf-8").splitlines()]
    oils=read(d/"oil_snapshots.json");pairs=read(d/"oil_pairs.json");revs=[json.loads(l) for l in (d/"oil_revisions.jsonl").read_text(encoding="utf-8").splitlines()]
    req(len(docs)==88604 and len(pairs)==2 and len(revs)==151522,"Doc/oil counts")
    ids={v[0] for v in ds+oils};sources=sorted(catalog[s] for s in ids)
    specs=[("wds.data_sources",sources,"source_id",()),("wds.source_snapshots",ds,"source_id,snapshot_sha256",()),("wds.source_snapshots",oils,"source_id,snapshot_sha256",()),("wds.cat4_document_objects",os_,"object_key",()),("wds.cat4_document_cells",docs,"cell_key",(9,))]
    def one():
        cur=conn.cursor();results=[]
        for t,r,k,dc in specs:
            n=road.scoped_put(cur,t,r,k,dc,guard);results.append((t,n))
            print("OPT06B_DOC_LOAD",t,n,flush=True)
        for t,r,k,dc,dates in [("wds.cat4_oil_revision_pairs",pairs,"pair_key",(),()),("wds.cat4_oil_revisions",revs,"revision_key",(6,),(3,))]:
            n=g.put(cur,t,r,k,dc,dates,guard);results.append((t,n))
            print("OPT06B_OIL_LOAD",t,n,flush=True)
        conn.commit();return results
    first=one();second=one();req(not any(n for _,n in second),"Doc/oil repeat")
    cur=conn.cursor()
    req(count(cur,"SELECT COUNT_BIG(*) FROM wds.cat4_document_cells")==88604 and count(cur,"SELECT COUNT_BIG(*) FROM wds.cat4_oil_revisions")==151522 and count(cur,"SELECT COUNT_BIG(*) FROM wds.cat4_oil_revision_pairs WHERE status='CANDIDATE'")==2,"Doc/oil SQL census")
    # Both original oil vintages must be anchored to the existing C1 data.
    req(count(cur,"SELECT COUNT_BIG(*) FROM wds.cat4_oil_revision_pairs p WHERE NOT EXISTS(SELECT 1 FROM wds.oil_supply_nonzero b WHERE b.source_id=p.source_id AND b.source_snapshot_sha256=p.old_sha AND b.dataset_code=p.dataset_code)")==0,"Oil candidate baseline missing")
    conn.commit();return {"first":first,"second":second,"documents":88604,"oil_revisions":151522,"oil_candidate_only":True}

def mase_prepare(x,root,work):
    src=CAT+"fuel-consumption/";names=["normalize_mase_legacy.py","review_mase_r6.py","prepare_mase_r7.py","normalize_mase_delta_r8.py","assemble_mase_r8.py","build_istat_comparison.py","load_mase_r9.py","run_mase_r9_gate.py","test_mase_r9.py","legacy_r5_qa.json","r6_review_qa.json","r7_consolidation_qa.json","r8_delta_qa.json","sql/fuel_demand_draft.sql"]
    for n in names:materialize(x.repo,REF,src+n,work,MGEN if n=="run_mase_r9_gate.py" else MLOAD if n=="load_mase_r9.py" else None)
    folder=work/src;gate=module(folder/"run_mase_r9_gate.py","mase_gate")
    for n,pin in {**gate.R4,**gate.DELTA}.items():req(sha(root/"assets"/n)==pin,"MASE staged pin")
    originals,primary=[root/"assets"/n for n in gate.R4];delta,istat=[root/"assets"/n for n in gate.DELTA]
    loc=x.build/"mase-replay";loc.mkdir(exist_ok=True)
    legacy,r6,r7,r8=[loc/n for n in ("legacy","r6","r7","r8")]
    def rd(n):return read(folder/n)
    gate.step(folder/"normalize_mase_legacy.py",legacy,["--source-package",originals],rd("legacy_r5_qa.json")["exports"])
    gate.step(folder/"review_mase_r6.py",r6,["--primary",primary,"--originals",originals],{k:v for k,v in rd("r6_review_qa.json")["exports"].items() if k!="historical_comparison.csv"})
    gate.step(folder/"prepare_mase_r7.py",r7,["--primary",primary,"--originals",originals,"--legacy",legacy,"--r6",r6],rd("r7_consolidation_qa.json")["exports"])
    gate.step(folder/"normalize_mase_delta_r8.py",r8,["--delta",delta,"--primary",primary,"--originals",originals],rd("r8_delta_qa.json")["exports"])
    gate.run(sys.executable,"-B",folder/"build_istat_comparison.py","--verify-package",istat)
    combined=loc/"combined"
    if not (combined/"assembly_qa.json").is_file():
        if combined.exists():combined.rename(loc/("combined_partial_"+str(time.time_ns())))
        gate.run(sys.executable,"-B",folder/"assemble_mase_r8.py","--r7",r7,"--r8",r8,"--out",combined)
    loader=module(folder/"load_mase_r9.py","mase_loader")
    assembly=read(combined/"assembly_qa.json");req(assembly["status"]=="PINNED_ASSEMBLY_PASS","MASE assembly")
    for n,r in assembly["outputs"].items():req(sha(combined/n)==r["sha256"],"MASE assembled pin")
    return loader,combined,istat

def mase_stage_json(conn,loader,folder,istat,assembly,guard):
    import uuid
    cur=conn.cursor();stages={};expected={};token=uuid.uuid4().hex[:12]
    req(set(assembly["outputs"])==set(loader.R7R8_COUNTS),"MASE assembly report scope")
    for n,total in loader.R7R8_COUNTS.items():
        req(assembly["outputs"][n]["rows"]==total and sha(folder/n)==assembly["outputs"][n]["sha256"],"MASE assembly SHA "+n)
    for i,(n,(table,fs,_,total)) in enumerate(loader.TABLES.items()):
        fields=fs.split();t="#WDS_mase_stage_"+token+"_"+str(i);stages[n]=t
        cur.execute("SELECT TOP (0) "+loader.q(fields)+" INTO "+t+" FROM wds."+table)
        hashes=[]
        def typed_rows():
            for r in loader.input_rows(folder,istat,n):
                loader.verify_row(n,r);row=loader.typed(fields,r);hashes.append(loader.rowhash(row))
                if len(hashes)%100000==0:print("OPT06B_MASE_STAGE_PROGRESS",n,len(hashes),flush=True)
                yield row
        jb.insert(cur,t,fields,typed_rows(),guard)
        expected[n]=loader.fingerprint(hashes)
        req(expected[n]["rows"]==total and count(cur,"SELECT COUNT_BIG(*) FROM "+t)==total,"MASE stage census "+n)
        conn.commit();print("OPT06B_MASE_STAGED",n,total,flush=True)
    return stages,expected

def mase_load(conn,loader,combined,istat,guard):
    # Reuse the certified callable building blocks. The old run() assumes
    # a fresh DB; this version also accepts a previously committed exact load.
    cur=conn.cursor();cur.execute("SET XACT_ABORT ON; SET NOCOUNT ON; SET ANSI_NULLS ON; SET ANSI_PADDING ON; SET ANSI_WARNINGS ON; SET ARITHABORT ON; SET CONCAT_NULL_YIELDS_NULL ON; SET QUOTED_IDENTIFIER ON; SET NUMERIC_ROUNDABORT OFF;")
    stages,expected=mase_stage_json(conn,loader,combined,loader.verify_istat(istat),read(combined/"assembly_qa.json"),guard)
    first=loader.load_once(conn,stages,expected);second=loader.load_once(conn,stages,expected)
    req(not any(second["inserted"].values()),"MASE replay nonzero")
    checks=loader.validate_views(conn,stages);rollback=loader.rollback_probe(conn,stages,expected)
    for t in reversed(list(stages.values())):cur.execute("DROP TABLE "+t)
    conn.commit()
    return {"expected":expected,"first":first,"second":second,"checks":checks,"rollback":rollback}

def c5_prepare(x,work):
    m=json.loads(raw(x.repo,REF,GAP+"M4_C5_EXACT_LOAD_ROUTES_20261208.json",C5PIN))
    ds={v["d"]:v for v in m["datasets"]};loaders={}
    for d,v in ds.items():
        b=v["baseline_loader"]
        if b["role"]=="TRACKED_SQL":
            path=materialize(x.repo,REF,b["path"],work,b["git_blob"])
        else:
            gen=b["generator"];p=materialize(x.repo,REF,gen["path"],work,gen["git_blob"])
            for r in v["raw_manifests"]+v["structured_csv_inventory"]:
                materialize(x.repo,REF,r["path"],work,r["git_blob"])
            if d!="eu-sanctions":materialize(x.repo,REF,C5+d+"/processed/s06_quality_report.json",work)
            subprocess.run([sys.executable,"-I","-B",str(p)]+(["build"] if d=="opec-decisions" else []),cwd=p.parent,check=True)
            path=work/b["path"]
        req(sha(path)==b["expected_sha256"],"C5 generated SQL SHA "+d)
        loaders[d]=path
        if v["additive_loader"]:
            r=v["additive_loader"];p=materialize(x.repo,REF,r["path"],work,r["git_blob"]);req(sha(p)==r["expected_sha256"],"C5 additive SQL pin");loaders[d+"_add"]=p
        for r in v["validators"]:materialize(x.repo,REF,r["path"],work,r["git_blob"])
    return m,ds,loaders
def c5_load(conn,work,m,ds,loaders):
    result={};sid=lambda d:"EVENTS_AND_NEWS__"+d.upper().replace("-","_")
    plan=[(d,False) for d in m["baseline_order"]]+[(d,True) for d in m["additive_order"]]
    for d,add in plan:
        v=ds[d];path=loaders[d+("_add" if add else "")];key="C5_"+d+("_add" if add else "_base")
        facts=v["add"] if add else v["facts"];source=sid(d)+("_GAP_RECOVERY" if add and d=="policy-timeline" else "")
        def check(c,r=None):
            req(all(source_count(c,t,source)==n for t,n in facts.items()),"C5 exact scoped census "+key)
        def run(c):
            # Certified loaders do their own BEGIN/COMMIT and full comparison.
            # Outer transaction binds SQL receipt and checks to the loader.
            outer_transaction(c)
            s=path.read_text(encoding="utf-8-sig");run_sql(c,s);check(c);run_sql(c,s);check(c)
            req(count(c,"SELECT @@TRANCOUNT")==1,"C5 loader transaction boundary")
            vv=[r for r in v["validators"] if ("gap-recovery/" in r["path"])==add]
            checks={}
            for r in vv:
                checks[r["path"]]=validate(c,(work/r["path"]).read_text(encoding="utf-8-sig"))
            return {"source":source,"counts":facts,"checks":checks,"exact_loader_repeat":True}
        result[key]=step(conn,key,sha(path),run,check)
    return result

def selftest():
    jb.selftest()
    req(len(batches("SELECT 1\nGO\nSELECT 2\n"))==2,"GO fixture")
    req(sum(COUNTS.values())==19592220,"MIMIT count")
    q='[["x",1]]'.encode("utf-16le");req(gzip.decompress(gzip.compress(q,mtime=0))==q,"SQL gzip payload fixture")
    print("OPT06B_SELF_TEST_PASS",flush=True)

def main():
    ap=argparse.ArgumentParser()
    for n in ("repo","cache","build","out","previous","hicp","b02","b03e2","resume-evidence"):ap.add_argument("--"+n,type=Path)
    ap.add_argument("--hddl-blob")
    ap.add_argument("--self-test",action="store_true");x=ap.parse_args();selftest()
    if x.self_test:return
    req(all(getattr(x,k) for k in ("repo","cache","build","out","previous","hicp","b02","b03e2","resume_evidence")),"Paths required")
    req(x.hddl_blob and re.fullmatch("[0-9a-f]{40}",x.hddl_blob) and blob(HDDL_PATH.read_bytes())==x.hddl_blob,"DDL integrity")
    for k in ("repo","cache","build","out","previous","hicp","b02","b03e2","resume_evidence"):setattr(x,k,getattr(x,k).resolve())
    req(x.build.is_dir() and x.cache.is_dir() and not x.out.exists() and not x.build.is_relative_to(x.repo),"Existing build paths")
    x.out.mkdir(parents=True);lock=x.cache/"b03_lock";locked=False;conn=None;status="PARTIAL";t0=time.perf_counter();report={}
    try:
        import pyodbc
        pyodbc.pooling=False;req(pyodbc.version=="5.5.0","ODBC pin")
        lock.mkdir();locked=True
        with a.checked_zip(x.previous,EVIDENCE) as z:
            prev=json.loads(z.read("final_census.json"));summary=json.loads(z.read("summary.json"))
            req(summary["status"]=="PASS_MIMIT_SQL_NOT_GLOBAL_DB" and prev["mimit_groups"]==COUNTS and prev["partitions"]==182 and prev["global_totals"]==a.TOTALS,"OPT06A evidence")
        with a.checked_zip(x.resume_evidence,R1_EVIDENCE) as z:
            r1=json.loads(z.read("summary.json"))
            err=json.loads(z.read("error.json"))
            accepted_stage=json.loads(z.read("cat4_stage_review.json"))
            accepted_stat=json.loads(z.read("statistical_review.json"))
            req(r1["status"]=="PARTIAL" and "right truncation" in err["error"] and len(accepted_stat["hicp"])==5 and len(accepted_stat["native"])==25,"R1 recovery evidence")
            req(hashlib.sha256(z.read("prior_WDS_OPT06A_EVIDENCE.zip")).hexdigest()==EVIDENCE,"R1 nested prior")
        identity=read(x.build/"identity.json");req(identity["database"]==prev["database"]=="WDS_analytical_"+a.CHECKPOINT_SHA[:12] and identity["global_zip_sha256"]==a.GLOBAL_SHA,"Analytical identity")
        f1=a.helper(x.repo,a.F1REF,"build_integrated_f1.py",a.F1BLOB);p=f1.pinned(x.repo,f1.PREF,"b03f_capacity_pilot.py",f1.PBLOB)
        aa=p.helper(x.repo,p.AREF,"build_integrated_a.py",p.ABLOB);dd=p.helper(x.repo,p.DREF,"build_integrated_d.py",p.DBLOB)
        db02=a.helper(x.repo,a.DB02REF,"db02_mimit_cumulative.py",a.DB02BLOB)
        old,st=p.evidence(x.b03e2);e,_,_=aa.load_evidence(x.b02)
        req(st==aa.read(x.cache/"b03_instance.json") and st["container_id"]==identity["container_id"] and st["database"]!=identity["database"],"Full/analytical identity")
        actual,port,pwd=aa.instance(x.cache,e);req(actual==st,"SQL instance changed")
        roots,_=db02.backing_disks(None)
        def guard():return db02.capacity(aa,x.cache,x.out,st,roots=roots,minimum=35*a.GIB)
        guard()
        conn=pyodbc.connect(conn_string(port,pwd,identity["database"]),autocommit=False,timeout=10)
        c=conn.cursor();c.execute("SET XACT_ABORT ON; SET ANSI_NULLS ON; SET ANSI_PADDING ON; SET ANSI_WARNINGS ON; SET ARITHABORT ON; SET CONCAT_NULL_YIELDS_NULL ON; SET QUOTED_IDENTIFIER ON; SET NUMERIC_ROUNDABORT OFF; SET NOCOUNT ON")
        req(c.execute("SELECT DB_NAME()").fetchone()[0]==identity["database"],"SQL target")
        check_mimit(c)
        if c.execute("SELECT OBJECT_ID('wds.opt06b_receipt')").fetchone()[0] is None:
            req(dd.schema_snapshot(aa,c)==read(x.build/"schema_after_082.json"),"Baseline 082 schema")
            c.execute("CREATE TABLE wds.opt06b_receipt(step_key VARCHAR(160) PRIMARY KEY,input_sha256 CHAR(64) NOT NULL,report_json NVARCHAR(MAX) NOT NULL CHECK(ISJSON(report_json)=1))")
        conn.commit();print("OPT06B_PRIOR_PASS",flush=True)
        jb.sql_fixture(conn)
        j=json.loads(raw(x.repo,REF,a.INDEX,a.INDEX_BLOB))
        work=x.build/"opt06b-code";work.mkdir(exist_ok=True)
        # Reuse exact private asset staging (also on reruns).
        root,sr=stage_c4(x,work,accepted_stage);put(x.out/"cat4_stage_review.json",sr)
        sys.path.insert(0,str(root/"helpers"))
        import run_cat4_canonical_native_gate as native
        import run_cat4_road_canonical_gate_r2 as road
        import run_cat4_doc_oil_gate as g
        inputs,sources=native.read_inputs(x.repo,root/"proofs",root/"native-euro",root/"native-istat")
        catalog={r["source_id"]:(r["source_id"],r["category"],r["dataset_slug"],r["official_url"]) for r in csv.DictReader(io.StringIO(raw(x.repo,REF,ROOT+"database/source_catalog.csv").decode("utf-8-sig")))}
        req(len(inputs)==30 and all(catalog[s]==v for s,v in sources.items() if s in {i["source"] for i in inputs}),"Native catalog identity")
        report["migrations"]=migration(conn,x,j,work)
        hp=materialize(x.repo,CODE_REF,AN+"pack_hicp.py",work,PACK);pack=module(hp,"opt_pack")
        hr=read(x.hicp/"summary.json");reports={r["code"]:r for r in hr["reports"]}
        req(len(reports)==5 and hr["status"]=="PASS_PACKED_FILES_NOT_SQL","HICP file receipt")
        hresults={};nresults={}
        for inp in inputs:
            code=inp["code"]
            category="hicp" if code in reports else "native"
            key=("HICP_" if code in reports else "native_")+code
            prior_receipt=receipt(conn.cursor(),key)
            req(prior_receipt is not None and prior_receipt[1]==accepted_stat[category][code],"R1 statistical receipt "+code)
            conn.commit()
            if code in reports:
                r=reports[code];path=x.hicp/(code+".packed.jsonl.gz")
                req(sha(path)==r["packed_sha256"] and r["export_sha256"]==inp["pin"],"Packed asset pin")
                hresults[code]=step(conn,"HICP_"+code,r["packed_sha256"],lambda c:hicp_scope(conn,inp,sources[inp["source"]],path,r,native,pack),lambda c,rr:req(count(c,"SELECT COUNT_BIG(*) FROM wds.hicp_packed_series s JOIN wds.hicp_packed_scope f ON f.scope_id=s.scope_id WHERE f.scope_code=? AND f.complete=1",code)==rr["series"],"Packed resume count"))
            else:
                guard()
                nresults[code]=step(conn,"native_"+code,inp["pin"],lambda c:native_scope(conn,inp,sources[inp["source"]],x.build,native,guard),native_verify)
            print("OPT06B_STAT_SCOPE_PASS",len(hresults)+len(nresults),30,code,flush=True)
        req(len(hresults)==5 and len(nresults)==25 and sum(r["numeric"] for r in list(hresults.values())+list(nresults.values()))==47522741 and sum(r["missing"] for r in list(hresults.values())+list(nresults.values()))==27360381,"Global native position census")
        for rr in nresults.values():native_verify(conn.cursor(),rr)
        conn.commit()
        req(hresults==accepted_stat["hicp"] and nresults==accepted_stat["native"],"R1 accepted statistical parity")
        report["hicp"]=hresults;report["native"]=nresults;put(x.out/"statistical_review.json",{"hicp":hresults,"native":nresults})
        docpin=hashlib.sha256(json.dumps(sr["canonical_files"],sort_keys=True).encode()).hexdigest()
        report["docs_oil"]=step(conn,"C4_documents_oil",docpin,lambda c:docs_oil(conn,x,root,guard,catalog,g,road),lambda c,r:req(count(c,"SELECT COUNT_BIG(*) FROM wds.cat4_document_cells")==88604 and count(c,"SELECT COUNT_BIG(*) FROM wds.cat4_oil_revisions")==151522,"Doc/oil resume"))
        guard()
        loader,combined,istat=mase_prepare(x,root,work)
        report["mase"]=step(conn,"C4_MASE",sha(combined/"assembly_qa.json"),lambda c:mase_load(conn,loader,combined,istat,guard),lambda c,r:req(loader.readback(c)==r["expected"],"MASE resume fingerprint"))
        m,ds,loaders=c5_prepare(x,work)
        report["c5"]=c5_load(conn,work,m,ds,loaders)
        c=conn.cursor();check_mimit(c)
        req(count(c,"SELECT COUNT_BIG(*) FROM wds.hicp_packed_scope WHERE complete=1")==5 and count(c,"SELECT COUNT_BIG(*) FROM wds.cat4_native_scopes WHERE mode='FULL' AND complete=1")==25,"Native final scope count")
        schema=dd.schema_snapshot(aa,c);req(schema["untrusted"][0]["n"]==0,"SQL constraint trust")
        tables=[v["name"] for v in schema["objects"] if v["type"]=="U"]
        census=dd.totals(c,tables)
        put(x.out/"final_census.json",{"database":identity["database"],"counts":census,"physical_rows":sum(census.values()),"trusted":True,"mimit_groups":COUNTS,"hicp_scopes":5,"native_scopes":25,"full_db_modified":False,"global_certification":False,"capacity":guard()})
        conn.commit();status="PASS_C4_C5_SQL_CANDIDATE_NOT_FINAL"
        print("OPT06B_C4_C5_SQL_PASS",len(tables),sum(census.values()),flush=True)
    except (Exception,KeyboardInterrupt) as ex:
        if conn:conn.rollback()
        put(x.out/"error.json",{"type":type(ex).__name__,"error":str(ex),"traceback":traceback.format_exc()})
        print("OPT06B_STOP",type(ex).__name__,str(ex),flush=True)
    finally:
        if conn:conn.close()
        if locked:lock.rmdir()
        put(x.out/"report.json",report)
        put(x.out/"summary.json",{"status":status,"seconds":round(time.perf_counter()-t0,3),"final_db_ready":False})
        dest=x.out/"WDS_OPT06B_EVIDENCE.zip"
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(x.out.glob("*.json")):z.write(f,f.name)
            if x.resume_evidence.is_file() and sha(x.resume_evidence)==R1_EVIDENCE:z.write(x.resume_evidence,"prior_WDS_OPT06B_R1_EVIDENCE.zip")
            if x.previous.is_file() and sha(x.previous)==EVIDENCE:z.write(x.previous,"prior_WDS_OPT06A_EVIDENCE.zip")
        print("OPT06B_EVIDENCE",dest,sha(dest),flush=True)
    if status!="PASS_C4_C5_SQL_CANDIDATE_NOT_FINAL":sys.exit(2)
if __name__=="__main__":main()
