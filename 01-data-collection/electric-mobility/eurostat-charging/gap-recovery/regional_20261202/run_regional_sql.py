#!/usr/bin/env python3
"""Frozen Eurostat regional source replay and disposable SQL Server 2022 gate."""
import argparse, csv, datetime as dt, decimal, hashlib, itertools, json, math, os, secrets, subprocess, time, zipfile
from collections import Counter
from pathlib import Path
D=decimal.Decimal
SID="ELECTRIC_MOBILITY__EUROSTAT_CHARGING"
BASE="6dce5a0464c1f8642404c4c6a7a18dec07f0f117"
ROOT="01-data-collection/electric-mobility/eurostat-charging"
TAG="eurostat-charging-regional-20261202"
RAW="WDS_EUROSTAT_CHARGING_POST_S09_20261202-182006.zip"
ARCHIVE="0efe53691c5d45652e3c4b3b00eb3b85b081362b6e83275631186f0b03a16964"
PINS={
 "road_if_rchtot":"dbae67ba6d4791ddf4172f39430d364f6511e23298efa222a89e2e1c6784704b",
 "road_if_rchcat":"f8f96058347f0586b20e83a98f7e97a41318aee4c4f2df8cb91512077b2c98af",
 "road_if_rchden":"2ce4ae4d544e606aca18448dbda5935b015e0dcf666fa8c9fd6de286f2804f04",
 "tran_r_vehst":"92fc027ac3a8d0ffda806c73a8d3d28d591e58cadb7755e6810affebd421b905",
 "tran_r_elvehst":"9f042087a766ab2f28bbc0fc1c345e16634cb732c05394c7ce79aaebf51d9bb4"}
EXPECTED={"road_if_rchtot":(17532,16803,0,625),"road_if_rchcat":(136152,131280,0,47750),"road_if_rchden":(15444,15369,0,84),"tran_r_vehst":(375840,142665,296,257),"tran_r_elvehst":(51840,16673,200,1351)}
NATIONAL={"road_if_rchev":"61135b3a8d88e933603fcb83d6c99a6a691f5b0e16076599ab859f6e53fe241b","road_if_rchevpow":"839db49392fabe2ae3cd4d84b7c54ad6f3d3cb5ae8bfa80482bf34e74da377dc"}
AXES={"road_if_rchtot":{"freq","unit","geo","time","acs"},"road_if_rchcat":{"freq","power","unit","geo","time","acs"},"road_if_rchden":{"freq","acs","unit","geo","time"},"tran_r_vehst":{"freq","vehicle","unit","geo","time"},"tran_r_elvehst":{"freq","vehicle","unit","geo","time"}}
FIELDS="source_id source_snapshot_sha256 dataset_code flat_index frequency geo observation_year unit access_code power_code vehicle_code original_value source_flag cell_state value".split()
NFIELDS="source_id source_snapshot_sha256 dataset_code flat_index frequency dimension_code member_code geo observation_year unit original_value source_flag cell_state value".split()
SFIELDS="source_id snapshot_sha256 raw_file_path retrieved_at published_at".split()
TYPES=dict(source_id="varchar(64)",source_snapshot_sha256="char(64)",dataset_code="varchar(32)",flat_index="int",frequency="varchar(8)",geo="varchar(32)",observation_year="int",unit="varchar(16)",access_code="varchar(32)",power_code="varchar(32)",vehicle_code="varchar(32)",original_value="varchar(64)",source_flag="varchar(16)",cell_state="varchar(32)",value="decimal(38,12)",dimension_code="varchar(16)",member_code="varchar(64)",snapshot_sha256="char(64)",raw_file_path="nvarchar(500)",retrieved_at="datetime2(0)",published_at="datetime2(0)")
DDL_PINS={"001_provenance.sql":"d8f7917a8c18a14b456273b6415e251076daae023ea291641eed1089be7f64e7","042_eurostat_charging.sql":"7c0c0f762ac79cc12c92749f01680f491692f38f59c5801092a4e6a85cefbbc4"}
def require(ok,msg):
 if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def write_json(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8",newline="\n")
def utc(s):return dt.datetime.fromisoformat(s).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat()
def original(archive):
 require(digest(archive)==ARCHIVE,"original archive pin")
 with zipfile.ZipFile(archive) as z:
  require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),"archive CRC/names")
  m=json.loads(z.read("manifest.json")); records={r["label"]:r for r in m["requests"]}
  require(len(records)==17 and Counter(r["status"] for r in records.values())=={"retrieved":8,"same_baseline_payload":2,"failed":7},"request census")
  paths={r["path"] for r in records.values() if "path" in r}
  require(set(z.namelist())==paths|{"manifest.json"} and len(paths)==8,"archive inventory")
  for r in records.values():
   if "path" in r:
    b=z.read(r["path"]);require(len(b)==r["bytes"] and sha(b)==r["sha256"]==r["decoded_sha256"],"object hash")
  for c,h in NATIONAL.items():require(records[c]["status"]=="same_baseline_payload" and records[c]["sha256"]==h,"national refresh")
  cubes={}
  for c,h in PINS.items():
   r=records[c];require(r["sha256"]==h and r["status"]=="retrieved","regional pin "+c)
   cubes[c]=json.loads(z.read(r["path"]),parse_float=D)
 return m,records,cubes
def normalize(archive,out):
 out.mkdir(parents=True,exist_ok=False)
 m,records,cubes=original(archive)
 quality={}; dimensions={}; lookup={}; snapshots=[]
 with (out/"regional_cells.csv").open("w",encoding="utf-8",newline="") as f:
  writer=csv.writer(f,lineterminator="\n");writer.writerow(FIELDS)
  for code in sorted(cubes):
   j=cubes[code];dims=j["id"];sizes=j["size"];require(j["class"]=="dataset" and j["extension"]["id"].lower()==code and set(dims)==AXES[code] and len(dims)==len(set(dims))==len(sizes),"cube axes")
   axes=[];labels={};n=math.prod(sizes)
   for d,size in zip(dims,sizes):
    cat=j["dimension"][d]["category"];idx=cat["index"];require(isinstance(idx,dict) and set(idx.values())==set(range(size)) and len(idx)==size,"axis index")
    axes.append(sorted(idx,key=idx.get));labels[d]=cat.get("label",{})
   vals=j["value"];flags=j.get("status",{})
   require(isinstance(vals,dict) and isinstance(flags,dict),"expected sparse format")
   for vector in (vals,flags):require(all(k.isdecimal() and str(int(k))==k and int(k)<n for k in vector),"position bounds")
   q=Counter();flag_counts=Counter();focus=Counter();scale=0;native=set();mp={}
   for i,coords in enumerate(itertools.product(*axes)):
    a=dict(zip(dims,coords));v=vals.get(str(i));flag=flags.get(str(i),"")
    require(isinstance(flag,str) and len(flag)<=16,"flag")
    if flag:flag_counts[flag]+=1
    state="numeric" if v is not None else "flagged_missing" if flag else "absent";q[state]+=1
    key=(a["freq"],a["geo"],int(a["time"]),a["unit"],a.get("acs",""),a.get("power",""),a.get("vehicle",""))
    require(key not in native,"duplicate native key");native.add(key)
    require(a["freq"]=="A" and 1970<=key[2]<=9999,"frequency/year")
    if v is not None:
     require(type(v) in (int,D) and D(v).is_finite() and v>=0,"numeric")
     scale=max(scale,max(0,-D(v).as_tuple().exponent));require(scale<=12 and D(v)<D(10)**26,"decimal overflow")
     if v==0:q["zeros"]+=1
     if a["geo"][:2] in ("IT","DE","FR","ES"):focus[a["geo"][:2]]+=1
     mp[key]=D(v)
    token=str(v) if v is not None else ""
    writer.writerow([SID,PINS[code],code,i,*key,token,flag,state,token])
   require((n,q["numeric"],q["flagged_missing"],q["zeros"])==EXPECTED[code],"census "+code)
   quality[code]={"positions":n,"numeric":q["numeric"],"absent":q["absent"],"flagged_missing":q["flagged_missing"],"zeros":q["zeros"],"flags":dict(flag_counts),"focus_numeric":dict(focus),"max_decimal_scale":scale,"years":axes[dims.index("time")],"geo_codes":len(axes[dims.index("geo")]),"native_duplicates":0}
   dimensions[code]={"id":dims,"size":sizes,"dimension":j["dimension"],"updated":j["updated"],"datastructure":j["extension"]["datastructure"],"label":j["label"]}
   lookup[code]=mp
   r=records[code];snapshots.append(dict(zip(SFIELDS,[SID,PINS[code],"github-release:"+TAG+"/"+RAW+"#"+r["path"],utc(r["retrieved_utc"]),""])))
 # Exact code/period comparisons; no NUTS harmonization or causal equivalence claim.
 def slim(code,idx):
  return {tuple(k[i] for i in idx):v for k,v in lookup[code].items()}
 t=slim("road_if_rchtot",(1,2,4));p=slim("road_if_rchcat",(1,2,4,5))
 v=slim("tran_r_vehst",(1,2,6,3));e=slim("tran_r_elvehst",(1,2,6,3))
 power=list(cubes["road_if_rchcat"]["dimension"]["power"]["category"]["index"])
 ac=[(x,t[g,y,"PUB_NRSTR"]+t[g,y,"PUB_RSTR"]) for (g,y,a),x in t.items() if a=="PUB" and (g,y,"PUB_NRSTR") in t and (g,y,"PUB_RSTR") in t]
 pc=[(x,sum(p[g,y,a,k] for k in power)) for (g,y,a),x in t.items() if all((g,y,a,k) in p for k in power)]
 share=[(e[g,y,"CAR","PC"],x,v[g,y,"CAR","NR"]) for (g,y,c,u),x in e.items() if c=="CAR" and u=="NR" and (g,y,c,"PC") in e and v.get((g,y,c,"NR"),0)>0]
 bounds=[(x,v[g,y,c,"NR"]) for (g,y,c,u),x in e.items() if u=="NR" and c in ("CAR","VG_LE3P5") and (g,y,c,"NR") in v]
 checks={"access_pairs":len(ac),"access_residuals":sum(a!=b for a,b in ac),"power_pairs":len(pc),"power_residuals":sum(a!=b for a,b in pc),"car_share_pairs":len(share),"car_share_outside_0_005_pp":sum(abs(a*c-100*b)>D(".005")*c for a,b,c in share),"stock_bound_pairs":len(bounds),"stock_bound_violations":sum(a>b for a,b in bounds)}
 require(tuple(checks[k] for k in ("access_pairs","access_residuals","power_pairs","power_residuals","car_share_pairs","car_share_outside_0_005_pp","stock_bound_violations"))==(5601,0,16410,0,3038,0,0),"reconciliation")
 with (out/"regional_snapshots.csv").open("w",encoding="utf-8",newline="") as f:
  wr=csv.DictWriter(f,fieldnames=SFIELDS,lineterminator="\n");wr.writeheader();wr.writerows(snapshots)
 write_json(out/"regional_dimensions.json",dimensions)
 write_json(out/"regional_qa.json",{"status":"candidate_no_real_sql","archive_sha256":ARCHIVE,"baseline":BASE,"national_refresh_unchanged":True,"sources":quality,"checks":checks,"limits":["No national backfill; regional indicators experimental.","Native geo codes and labels retained; NUTS vintage harmonization not asserted.","No aggregation of geographic levels, units or overlapping access classes.","2011 absent from EV stock time axis; no fabricated year.","Travel time 404 in both representations; historically 2021 only BE/NL/SK, deferred.","Dataset updates not first-publication dates."]})
 files={p.name:digest(p) for p in sorted(out.iterdir())}
 write_json(out/"candidate_manifest.json",{"archive_sha256":ARCHIVE,"baseline":BASE,"files":files,"source_pins":PINS})
 print("EUROSTAT_REGIONAL_NORMALIZATION_PASS",sum(x["positions"] for x in quality.values()),sum(x["numeric"] for x in quality.values()),checks,flush=True)
 return checks
def command(*args,env=None):
 r=subprocess.run(args,capture_output=True,text=True,encoding="utf8",errors="replace",env=env);require(r.returncode==0,"command failed "+args[0]+": "+r.stderr);return r.stdout.strip()
def csv_rows(path,fields):
 with path.open(encoding="utf-8",newline="") as f:
  reader=csv.DictReader(f);require(reader.fieldnames==fields,"CSV header")
  for r in reader:
   vals=[]
   for k in fields:
    v=r[k];t=TYPES[k]
    if t=="int":v=int(v)
    elif t.startswith("decimal"):v=D(v) if v!="" else None
    elif t.startswith("datetime"):v=dt.datetime.fromisoformat(v) if v else None
    else:require(len(v)<=int(t.split("(")[1][:-1]),"field width "+k)
    vals.append(v)
   yield tuple(vals)
def readback(c,table,fields,rows,order):
 sql="SELECT "+",".join("["+k+"]" for k in fields)+" FROM "+table+" ORDER BY "+",".join("["+k+"]" for k in order)
 sentinel=object();n=0
 for a,b in itertools.zip_longest(rows,c.execute(sql),fillvalue=sentinel):
  require(a is not sentinel and b is not sentinel and a==tuple(b),"exact readback "+table+" at "+str(n));n+=1
 return n
def insert(c,table,fields,keys,rows):
 cols=",".join("["+k+"]" for k in fields);types=",".join(f"[{k}] {TYPES[k]} '$.{k}'" for k in fields)
 join=" AND ".join(f"t.[{k}]=s.[{k}]" for k in keys)
 sql=f"INSERT INTO {table} ({cols}) SELECT {','.join('s.['+k+']' for k in fields)} FROM OPENJSON(CAST(? AS nvarchar(max))) WITH ({types}) s WHERE NOT EXISTS(SELECT 1 FROM {table} t WHERE {join})"
 while True:
  batch=list(itertools.islice(rows,1000))
  if not batch:break
  c.execute(sql,json.dumps([dict(zip(fields,r)) for r in batch],default=str,ensure_ascii=False))
def double_load(c,conn,table,fields,keys,order,factory,expected):
 counts=[]
 for i in (0,1):
  before=c.execute("SELECT COUNT_BIG(*) FROM "+table).fetchone()[0]
  insert(c,table,fields,keys,iter(factory()))
  n=readback(c,table,fields,factory(),order)
  require(n==expected and n-before==(expected if i==0 else 0),"idempotency "+table)
  conn.commit();counts.append(n-before)
 print("SQL_LOAD_PASS",table,counts,flush=True)
 return {"first_load":counts[0],"second_load":counts[1],"exact_all_fields_twice":True}
def sql_gate(candidate,repo,ddl_path,output):
 import pyodbc
 require("ODBC Driver 18 for SQL Server" in pyodbc.drivers(),"ODBC 18 missing")
 require(command("docker","info","--format","{{.OSType}}")=="linux","Docker Linux required")
 # repo argument must be a clean checkout of immutable baseline; no dependence on user's working tree.
 require(command("git","-C",str(repo),"rev-parse","HEAD")==BASE,"baseline checkout pin")
 schema=repo/"01-data-collection/database/schema";ddl=[schema/k for k in DDL_PINS]+[ddl_path]
 for path in ddl[:2]:require(sha(path.read_bytes().replace(b"\r\n",b"\n"))==DDL_PINS[path.name],"baseline DDL pin")
 root=repo/ROOT;nat=root/"processed/eurostat_charging_all.csv"
 require(command("git","-C",str(repo),"hash-object","--path",ROOT+"/processed/eurostat_charging_all.csv",str(nat))=="d908d0e632e9e270cc8ff5ea708e48ce8bba83ee","national CSV blob")
 nrows=sorted(csv_rows(nat,NFIELDS),key=lambda r:(r[2],r[3]));require(len(nrows)==4270,"national census")
 for code,h in NATIONAL.items():require(digest(root/"raw"/(code+".json"))==h,"frozen raw pin")
 nr=json.loads((root/"raw/acquisition_manifest.json").read_bytes())["records"]
 snaps=[(SID,r["sha256"],ROOT+"/"+r["path"],dt.datetime.fromisoformat(utc(r["retrieved_utc"])),None) for r in nr if r["path"] in ["raw/"+k+".json" for k in NATIONAL]]
 snaps+=list(csv_rows(candidate/"regional_snapshots.csv",SFIELDS));snaps.sort(key=lambda r:r[1]);require(len(snaps)==7 and len({r[1] for r in snaps})==7,"seven snapshots")
 name="wds-eurostat-regional-"+secrets.token_hex(5);pwd="Wds!Regional9"+secrets.token_urlsafe(24);env=os.environ.copy();env["MSSQL_SA_PASSWORD"]=pwd
 image="mcr.microsoft.com/mssql/server:2022-latest";admin=conn=None;started=False
 try:
  command("docker","run","--rm","-d","--name",name,"-p","127.0.0.1::1433","-e","ACCEPT_EULA=Y","-e","MSSQL_PID=Developer","-e","MSSQL_SA_PASSWORD",image,env=env);started=True
  port=command("docker","port",name,"1433/tcp").splitlines()[0].rsplit(":",1)[1]
  def connect(db,auto):return pyodbc.connect(f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes",timeout=4,autocommit=auto)
  for _ in range(90):
   try:admin=connect("master",True);break
   except pyodbc.Error:time.sleep(2)
  require(admin is not None,"SQL startup")
  major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone()
  require(major==16 and "Developer" in edition,"SQL Server version")
  admin.cursor().execute("CREATE DATABASE WDS_EUROSTAT_REGIONAL_TEST");admin.close();admin=None;conn=connect("WDS_EUROSTAT_REGIONAL_TEST",False);c=conn.cursor()
  c.execute("SET XACT_ABORT ON");c.execute("SET NOCOUNT ON")
  # Apply twice to verify DDL idempotency before loading.
  for _ in range(2):
   for path in ddl:
    for batch in path.read_text(encoding="utf-8").replace("\r\n","\n").split("\nGO\n"):
     if batch.strip():c.execute(batch)
   conn.commit()
  c.execute("INSERT INTO wds.data_sources VALUES (?,?,?,?)",SID,"electric-mobility","eurostat-charging","https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchev");conn.commit()
  keys=["source_id","source_snapshot_sha256","dataset_code","flat_index"];order=["dataset_code","flat_index"];table="wds.eurostat_regional_transport";national="wds.eurostat_charging_observations"
  proof={}
  proof["snapshots"]=double_load(c,conn,"wds.source_snapshots",SFIELDS,["source_id","snapshot_sha256"],["snapshot_sha256"],lambda:iter(snaps),7)
  proof["national"]=double_load(c,conn,national,NFIELDS,keys,order,lambda:iter(nrows),4270)
  proof["regional"]=double_load(c,conn,table,FIELDS,keys,order,lambda:csv_rows(candidate/"regional_cells.csv",FIELDS),596808)
  require(readback(c,national,NFIELDS,iter(nrows),order)==4270,"national regression")
  counts={r[0]:(r[1],r[2]) for r in c.execute("SELECT dataset_code,COUNT_BIG(*),COUNT_BIG(value) FROM "+table+" GROUP BY dataset_code")}
  require(counts=={k:v[:2] for k,v in EXPECTED.items()},"per-source SQL counts")
  expected_view={(r[2],r[7],r[8],r[13],r[11],r[3],r[1]) for r in nrows if r[12]=="numeric" and r[9]=="NR" and (r[2],r[6]) in (("road_if_rchev","RCHRG_PNT"),("road_if_rchevpow","TOTAL"))}
  actual_view={tuple(r) for r in c.execute("SELECT dataset_code,geo,observation_year,value,source_flag,flat_index,source_snapshot_sha256 FROM wds.v_eurostat_charging_annual_points")}
  require(actual_view==expected_view and len(actual_view)==316,"national view regression")
  require(c.execute("SELECT COUNT_BIG(*) FROM wds.v_eurostat_regional_charging").fetchone()[0]==163452,"charging view")
  require(c.execute("SELECT COUNT_BIG(*) FROM wds.v_eurostat_regional_vehicle_stock").fetchone()[0]==159338,"stock view")
  # Query arithmetic independently from CSV normalization.
  ac=c.execute(f"""SELECT COUNT_BIG(*),SUM(CASE WHEN a.value<>b.value+d.value THEN 1 ELSE 0 END)
 FROM {table} a JOIN {table} b ON a.geo=b.geo AND a.observation_year=b.observation_year AND b.dataset_code=a.dataset_code AND b.access_code='PUB_NRSTR'
 JOIN {table} d ON a.geo=d.geo AND a.observation_year=d.observation_year AND d.dataset_code=a.dataset_code AND d.access_code='PUB_RSTR'
 WHERE a.dataset_code='road_if_rchtot' AND a.access_code='PUB' AND a.value IS NOT NULL AND b.value IS NOT NULL AND d.value IS NOT NULL""").fetchone()
  pc=c.execute(f"""WITH p AS (SELECT geo,observation_year,access_code,SUM(value) v FROM {table} WHERE dataset_code='road_if_rchcat' AND value IS NOT NULL GROUP BY geo,observation_year,access_code HAVING COUNT(*)=8)
 SELECT COUNT_BIG(*),SUM(CASE WHEN t.value<>p.v THEN 1 ELSE 0 END) FROM {table} t JOIN p ON t.geo=p.geo AND t.observation_year=p.observation_year AND t.access_code=p.access_code WHERE t.dataset_code='road_if_rchtot' AND t.value IS NOT NULL""").fetchone()
  share=c.execute(f"""SELECT COUNT_BIG(*),SUM(CASE WHEN ABS(CAST(p.value AS decimal(19,6))*CAST(v.value AS decimal(19,6))-100*CAST(e.value AS decimal(19,6)))>0.005*CAST(v.value AS decimal(19,6)) THEN 1 ELSE 0 END)
 FROM {table} e JOIN {table} p ON e.geo=p.geo AND e.observation_year=p.observation_year AND p.dataset_code=e.dataset_code AND p.vehicle_code=e.vehicle_code AND p.unit='PC'
 JOIN {table} v ON e.geo=v.geo AND e.observation_year=v.observation_year AND v.vehicle_code=e.vehicle_code AND v.dataset_code='tran_r_vehst' AND v.unit='NR'
 WHERE e.dataset_code='tran_r_elvehst' AND e.vehicle_code='CAR' AND e.unit='NR' AND e.value IS NOT NULL AND p.value IS NOT NULL AND v.value>0""").fetchone()
  require(tuple(ac)==(5601,0) and tuple(pc)==(16410,0) and tuple(share)==(3038,0),"SQL reconciliation")
  bound=c.execute(f"""SELECT COUNT_BIG(*),SUM(CASE WHEN e.value>v.value THEN 1 ELSE 0 END) FROM {table} e JOIN {table} v ON e.geo=v.geo AND e.observation_year=v.observation_year AND e.vehicle_code=v.vehicle_code AND v.dataset_code='tran_r_vehst' AND v.unit='NR' WHERE e.dataset_code='tran_r_elvehst' AND e.unit='NR' AND e.vehicle_code IN ('CAR','VG_LE3P5') AND e.value IS NOT NULL AND v.value IS NOT NULL""").fetchone()
  q=json.loads((candidate/"regional_qa.json").read_bytes())["checks"];require(tuple(bound)==(q["stock_bound_pairs"],0),"stock bounds")
  require(c.execute("SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1").fetchone()[0]==0,"foreign key trust")
  conn.commit()
  # Each deliberately invalid mutation must fail with its intended constraint; rollback and recheck all rows.
  target=c.execute(f"SELECT TOP(1) dataset_code,flat_index FROM {table} WHERE dataset_code='road_if_rchtot' AND value IS NOT NULL ORDER BY flat_index").fetchone()
  predicates=" WHERE dataset_code=? AND flat_index=?"
  negatives=[("value=-1,original_value='-1'","CK_eurostat_regional_sign"),("unit='BAD'","CK_eurostat_regional_axes"),("source_snapshot_sha256='"+("a"*64)+"'","FK_eurostat_regional_snapshot")]
  for mutation,constraint in negatives:
   rejected=False
   try:c.execute("UPDATE "+table+" SET "+mutation+predicates,*target)
   except pyodbc.Error as err:rejected=constraint in str(err)
   finally:conn.rollback()
   require(rejected,"negative gate "+constraint)
  require(readback(c,table,FIELDS,csv_rows(candidate/"regional_cells.csv",FIELDS),order)==596808,"post rollback exact readback")
  require(readback(c,national,NFIELDS,iter(nrows),order)==4270,"post rollback national")
  result={"stage":"real_sql_evidence_pending_S09_review","server_version":version,"server_edition":edition,"image_id":command("docker","image","inspect",image,"--format","{{.Id}}"),"tables":proof,"checks":{"national_view":316,"regional_charging_view":163452,"regional_stock_view":159338,"access_pairs":list(ac),"power_pairs":list(pc),"share_pairs":list(share),"stock_bounds":list(bound),"negative_rollbacks":3,"foreign_keys_trusted":True,"post_rollback_exact":True},"archive_sha256":ARCHIVE,"baseline":BASE,"candidate_manifest_sha256":digest(candidate/"candidate_manifest.json"),"ddl_sha256":{x.name:sha(x.read_bytes().replace(b"\r\n",b"\n")) for x in ddl},"runner_sha256":digest(Path(__file__)),"persistent_database":False}
  write_json(output,result);print("EUROSTAT_REGIONAL_SQL_PASS",json.dumps(result,sort_keys=True),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(["docker","rm","-f",name],capture_output=True)
def main():
 p=argparse.ArgumentParser();p.add_argument("--archive",required=True,type=Path);p.add_argument("--out",required=True,type=Path);p.add_argument("--expected",type=Path);p.add_argument("--sql",action="store_true");p.add_argument("--repo",type=Path);p.add_argument("--ddl",type=Path,default=Path(__file__).with_name("064_eurostat_regional_transport.sql"));a=p.parse_args()
 normalize(a.archive,a.out)
 if a.expected:require((a.out/"candidate_manifest.json").read_bytes()==a.expected.read_bytes(),"independent export replay mismatch")
 if a.sql:
  require(a.expected is not None and a.repo is not None,"SQL requires frozen manifest and baseline checkout")
  sql_gate(a.out,a.repo,a.ddl,a.out/"sql_evidence.json")
if __name__=="__main__":main()
