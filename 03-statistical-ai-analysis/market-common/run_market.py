#!/usr/bin/env python3
"""P3-S01: read-only scientific foundation and five market EDA analyses."""
import argparse
import getpass
import hashlib
import json
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BACKUP="c99e4b9c40880527672db86fe2a6bcccbca91ccbc955f7f2717287a3505993d1"
DB="WDS_analytical_restore_a83b59ef93d66d1f"
IMAGE="sha256:548ecf4a83632020d95dfc744bac431f91e31458c2a785b61275941abae7c2bf"
LOGIN="wds_research_reader"
START="2019-01-01"
END="2026-01-01"
MOM=["observation_count","eligible_count","anomaly_count","matched_count","raw_sum_milli","raw_square_sum","eligible_sum_milli","eligible_square_sum"]
FUEL="((fuel_family='petrol' AND fuel_label=N'Benzina') OR (fuel_family='diesel' AND fuel_label=N'Gasolio')) AND price_unit='L'"
REGIONS={"01":"AL AT BI CN NO TO VB VC","02":"AO","03":"BG BS CO CR LC LO MB MI MN PV SO VA","04":"BZ TN","05":"BL PD RO TV VE VI VR","06":"GO PN TS UD","07":"GE IM SP SV","08":"BO FC FE MO PC PR RA RE RN","09":"AR FI GR LI LU MS PI PO PT SI","10":"PG TR","11":"AN AP FM MC PU","12":"FR LT RI RM VT","13":"AQ CH PE TE","14":"CB IS","15":"AV BN CE NA SA","16":"BA BR BT FG LE TA","17":"MT PZ","18":"CS CZ KR RC VV","19":"AG CL CT EN ME PA RG SR TP","20":"CA CI NU OG OR OT SS SU VS"}
RNAME=dict(zip(REGIONS,["Piemonte","Valle d'Aosta","Lombardia","Trentino-Alto Adige","Veneto","Friuli-Venezia Giulia","Liguria","Emilia-Romagna","Toscana","Umbria","Marche","Lazio","Abruzzo","Molise","Campania","Puglia","Basilicata","Calabria","Sicilia","Sardegna"]))
REGION={p:r for r,ps in REGIONS.items() for p in ps.split()}
ROOT=Path(__file__).resolve().parents[2]
PHASE=ROOT/"03-statistical-ai-analysis"
IDS=[f"A01.{i}" for i in range(1,6)]

def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,default=str,ensure_ascii=False)+"\n",encoding="utf-8")

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def quote(s):return "{"+str(s).replace("}","}}")+"}"
def literal(s):return "N'"+s.replace("'","''")+"'"

def reader_password():
    for _ in range(5):
        pw=getpass.getpass("Choose NEW reader password (16+ chars, upper/lower/digit/symbol): ")
        missing=[]
        if not 16<=len(pw)<=128:missing.append("length 16-128")
        for label,check in (("uppercase",str.isupper),("lowercase",str.islower),("digit",str.isdigit),("symbol",lambda c:not c.isalnum() and not c.isspace())):
            if not any(check(ch) for ch in pw):missing.append(label)
        if "\0" in pw:missing.append("no NUL")
        if missing:
            print("READER_PASSWORD_INVALID: "+", ".join(missing)+"; retry",flush=True);continue
        if pw!=getpass.getpass("Confirm NEW reader password: "):
            print("READER_PASSWORD_MISMATCH: retry",flush=True);continue
        return pw
    raise RuntimeError("READER_PASSWORD_ATTEMPTS_EXHAUSTED")

def safe_sql_codes(ex):
    # Only SQLSTATE and numeric native codes, never a SQL error string or SQL text.
    state=str(ex.args[0]) if ex.args else ""
    if not re.fullmatch(r"[A-Z0-9]{5}",state):state="UNKNOWN"
    native=sorted(set(re.findall(r"\((-?\d+)\)(?=\s|;|$)", " ".join(map(str,ex.args)))))
    return "SQLSTATE="+state+" native_codes="+",".join(native)

def connect(work):
    import pyodbc
    pyodbc.pooling=False
    s=json.loads((work/"instance.json").read_text(encoding="utf-8"))
    summary=json.loads((work/"summary.json").read_text(encoding="utf-8"))
    require(s["database"]==DB and s["phase"]=="RESTORED" and s["backup_sha256"]==BACKUP and summary["independent_restore_pass"] is True and summary["database"]==DB,"Wrong fixed-PC restore identity")
    v=json.loads(subprocess.check_output(["docker","inspect",s["container_id"]]))[0]
    require(v["Id"]==s["container_id"] and v["Image"]==IMAGE and v["State"]["Running"],"Start the accepted SQL container; wrong image or stopped container")
    ports=v["NetworkSettings"]["Ports"]["1433/tcp"]
    require(len(ports)==1 and ports[0]["HostIp"]=="127.0.0.1","Local SQL binding")
    server="127.0.0.1,"+ports[0]["HostPort"]
    def op(db,user,pwd):
        cs="DRIVER={ODBC Driver 18 for SQL Server};SERVER="+quote(server)+";DATABASE="+quote(db)+";UID="+quote(user)+";PWD="+quote(pwd)+";Encrypt=yes;TrustServerCertificate=yes;"
        return pyodbc.connect(cs,autocommit=True,timeout=15)
    admin_pwd=next(x.split("=",1)[1] for x in v["Config"]["Env"] if x.startswith("MSSQL_SA_PASSWORD="))
    del v
    master=target=reader=None;created_login=created_user=False
    stage="ADMIN_CONNECT"
    try:
        master=op("master","sa",admin_pwd);target=op(DB,"sa",admin_pwd)
        del admin_pwd
        print("P3_ADMIN_CONNECTION_PASS",flush=True)
        stage="PRINCIPAL_INVENTORY"
        mc,tc=master.cursor(),target.cursor()
        exists=mc.execute("SELECT COUNT(*) FROM sys.server_principals WHERE name=?",LOGIN).fetchone()[0]
        user_exists=tc.execute("SELECT COUNT(*) FROM sys.database_principals WHERE name=?",LOGIN).fetchone()[0]
        require(exists==user_exists and exists in (0,1),"Existing reader login/user mismatch; no change")
        if not exists:
            stage="PASSWORD_VALIDATION"
            pw=reader_password()
            print("P3_READER_PASSWORD_VALIDATION_PASS",flush=True)
            stage="CREATE_LOGIN"
            mc.execute("CREATE LOGIN ["+LOGIN+"] WITH PASSWORD="+literal(pw)+", CHECK_POLICY=ON, DEFAULT_DATABASE=["+DB+"]");created_login=True
            print("P3_READER_LOGIN_CREATED",flush=True)
            stage="CREATE_USER"
            tc.execute("CREATE USER ["+LOGIN+"] FOR LOGIN ["+LOGIN+"]");created_user=True
            stage="GRANT_SELECT"
            tc.execute("GRANT SELECT ON SCHEMA::wds TO ["+LOGIN+"]")
            print("P3_READER_GRANT_PASS",flush=True)
        else:
            stage="EXISTING_PASSWORD"
            print("P3_READER_REUSE_EXISTING",flush=True)
            pw=getpass.getpass("Existing research reader password: ")
        stage="READER_CONNECT"
        reader=op(DB,LOGIN,pw);del pw
        print("P3_READER_CONNECTION_PASS",flush=True)
        stage="READER_IDENTITY"
        rc=reader.cursor()
        require(tuple(rc.execute("SELECT DB_NAME(),USER_NAME(),IS_SRVROLEMEMBER('sysadmin')").fetchone())==(DB,LOGIN,0),"Reader identity")
        for perm,expected in [("SELECT",1),("INSERT",0),("UPDATE",0),("DELETE",0),("ALTER",0),("CONTROL",0)]:
            stage="READER_PERMISSION_"+perm
            require(rc.execute("SELECT HAS_PERMS_BY_NAME('wds.fuel_prices_province_monthly','OBJECT',?)",perm).fetchone()[0]==expected,"Reader permission "+perm)
        stage="CENSUS"
        require(rc.execute("SELECT COUNT_BIG(*) FROM wds.fuel_prices_province_monthly").fetchone()[0]==423402,"Restored census drift")
        return reader,server
    except BaseException as ex:
        # Cleanup only principals created by this invocation, in reverse order.
        if reader:reader.close()
        cleanup=[]
        if created_user:
            try:target.cursor().execute("DROP USER ["+LOGIN+"]")
            except Exception:cleanup.append("USER")
        if created_login:
            try:master.cursor().execute("DROP LOGIN ["+LOGIN+"]")
            except Exception:cleanup.append("LOGIN")
        detail=safe_sql_codes(ex) if isinstance(ex,pyodbc.Error) else type(ex).__name__
        msg="P3_READER_STOP stage="+stage+" "+detail+" cleanup="+(",".join(cleanup) if cleanup else "OK")
        print(msg,flush=True)
        if isinstance(ex,(KeyboardInterrupt,SystemExit)):raise
        raise RuntimeError(msg) from None
    finally:
        if target:target.close()
        if master:master.close()


def path_for(stage,id):
    p=stage/("market-common" if id=="A00" else "01-market-eda/"+id)
    for d in ("queries","outputs","outputs/chart_data","figures"):
        (p/d).mkdir(parents=True,exist_ok=True)
    return p

def extract(conn,p,name,sql,keys=None):
    (p/"queries"/(name+".sql")).write_text(sql.strip()+"\n",encoding="utf-8")
    print("EXTRACT_START",name,flush=True)
    t=time.perf_counter();cur=conn.cursor()
    try:cur.execute(sql)
    except Exception as ex:raise RuntimeError("EXTRACT_STOP "+name+" "+safe_sql_codes(ex)) from None
    cols=[x[0] for x in cur.description]
    d=pd.DataFrame.from_records([tuple(r) for r in cur.fetchall()],columns=cols)
    require(not d.empty,"Empty "+name)
    for col in d.columns:
        if col in MOM:
            require(d[col].notna().all(),"NULL moment "+name)
            d[col]=d[col].map(int).astype("int64")
        elif col in ("period_start","observation_date","available_month","effective_date","public_known_date","source_report_date","available_from_date"):
            d[col]=pd.to_datetime(d[col])
        elif len(d[col]) and str(d[col].dtype)=="object":
            from decimal import Decimal
            if any(isinstance(v,Decimal) for v in d[col].head(100)):
                d[col]=pd.to_numeric(d[col],errors="raise")
    if keys:require(not d.duplicated(keys).any(),"Duplicate key "+name)
    d.to_parquet(p/"outputs"/(name+".parquet"),index=False)
    qa={"rows":len(d),"keys":keys,"missing":{k:int(v) for k,v in d.isna().sum().items()},"seconds":round(time.perf_counter()-t,3)}
    for k in ("period_start","observation_date","available_month","public_known_date"):
        if k in d:qa["min_"+k]=str(d[k].min());qa["max_"+k]=str(d[k].max())
    dump(p/"outputs"/(name+"_qa.json"),qa)
    print("EXTRACT_PASS",name,len(d),flush=True)
    return d

def grouped(d,keys):
    return d.groupby(keys,dropna=False,as_index=False)[MOM].sum()

def derive(d):
    d=d.copy();n=d.eligible_count.replace(0,np.nan)
    mean=d.eligible_sum_milli/n
    var=d.eligible_square_sum/n-mean**2
    require(not (var.dropna() < -0.001).any(),"Invalid variance")
    d["mean_eur_l"]=mean/1000;d["std_population_eur_l"]=np.sqrt(var.clip(lower=0))/1000
    d["eligible_fraction"]=n/d.observation_count.replace(0,np.nan)
    return d

def moments_sql(grain,keys,where):
    sums=",".join("SUM(CONVERT(decimal(38,0),"+v+")) AS "+v for v in MOM)
    key=",".join(keys)
    return "SELECT "+key+","+sums+" FROM wds.fuel_prices_province_"+grain+" WHERE "+where+" AND "+FUEL+" GROUP BY "+key+" ORDER BY "+key

def foundation(conn,p):
    date="period_start >= '20190101' AND period_start < '20260101'"
    native=["period_start","fuel_family","is_self"]
    daily=extract(conn,p,"mimit_national_daily",moments_sql("daily",native,date),native)
    prov=extract(conn,p,"mimit_province_monthly",moments_sql("monthly",native+["province_state","province_source"],date),native+["province_state","province_source"])
    require((daily[MOM].sum()==prov[MOM].sum()).all(),"Daily/monthly exact population mismatch")
    prov["region_code"]=[REGION.get(x,"UNRESOLVED") if st=="MATCHED" else "UNRESOLVED" for st,x in zip(prov.province_state,prov.province_source)]
    prov["region_name"]=prov.region_code.map(RNAME).fillna("UNRESOLVED")
    prov.to_parquet(p/"outputs"/"mimit_province_monthly.parquet",index=False)
    monthly=derive(grouped(prov,native))
    regional=derive(grouped(prov,native+["region_code","region_name"]))
    require((monthly[MOM].sum()==regional[MOM].sum()).all(),"Regional conservation")
    monthly.to_parquet(p/"outputs"/"mimit_national_monthly.parquet",index=False)
    regional.to_parquet(p/"outputs"/"mimit_regional_monthly.parquet",index=False)
    weekly=daily.copy();weekly["period_start"]=weekly.period_start-pd.to_timedelta(weekly.period_start.dt.weekday,unit="D")
    weekly=derive(grouped(weekly,native))
    weekly["complete_calendar_week_in_window"]=(weekly.period_start>=pd.Timestamp("2019-01-07"))&(weekly.period_start<=pd.Timestamp("2025-12-22"))
    weekly.to_parquet(p/"outputs"/"mimit_national_weekly.parquet",index=False)
    mase=extract(conn,p,"mase_prices",r"""
SELECT source_id,source_snapshot_sha256,period_start,frequency,fuel_type,
       retail_price_eur_l,net_price_eur_l,vat_eur_l,excise_eur_l,source_report_date
FROM wds.fuel_prices
WHERE country_code='IT' AND service_mode='self_service' AND fuel_grade='source_defined'
  AND fuel_type IN ('petrol','diesel') AND period_start >= '19990101' AND period_start < '20270101'
  AND ((source_id='MASE_MONTHLY_FUEL_PRICES' AND frequency='month') OR
       (source_id='FUEL_MARKET__MASE_WEEKLY_PRICES' AND frequency='week'))
ORDER BY frequency,period_start,fuel_type
""",["frequency","period_start","fuel_type"])
    eu=extract(conn,p,"eu_weekly",r"""
SELECT source_id,source_snapshot_sha256,period_start,geography_code,product_code,
       with_tax_eur_l,without_tax_eur_l,tax_component_eur_l,observed_source_tax_rows
FROM wds.v_eu_oil_bulletin_road_fuels
WHERE source_id='FUEL_MARKET__EU_OIL_BULLETIN' AND geography_code IN ('IT','DE','FR','ES')
  AND period_start >= '20050101' AND period_start < '20270101'
ORDER BY period_start,geography_code,product_code
""",["period_start","geography_code","product_code"])
    require(set(eu.geography_code)=={"IT","DE","FR","ES"},"EU country scope")
    brent=extract(conn,p,"brent_fx_daily",r"""
SELECT source_id,source_snapshot_sha256,observation_date,ecb_snapshot_sha256,
       brent_usd_per_barrel,usd_per_eur,brent_eur_per_barrel
FROM wds.v_brent_eur_daily
WHERE observation_date >= '19990101' AND observation_date < '20270101'
ORDER BY observation_date
""",["observation_date"])
    events=extract(conn,p,"policy_events",r"""
SELECT source_id,source_snapshot_sha256,event_code,event_type,event_title,event_url,
       public_known_date,effective_date
FROM wds.policy_events
WHERE (public_known_date >= '20150101' AND public_known_date < '20270101')
   OR (effective_date >= '20150101' AND effective_date < '20270101')
ORDER BY source_id,event_code,source_snapshot_sha256
""",["source_id","source_snapshot_sha256","event_code"])
    for view,name,key in [("v_policy_timeline_monthly_excise","excise_features","period_start"),("v_sanction_monthly_mase","sanction_features","period_start"),("v_official_press_monthly_mase","press_features","period_start"),("v_opec_decisions_monthly","opec_features","available_month")]:
        extract(conn,p,name,"SELECT * FROM wds."+view+" WHERE "+key+" >= '20190101' AND "+key+" < '20270101'",[key] if key=="available_month" else [key,"fuel_type"])
    extract(conn,p,"source_snapshots","SELECT source_id,snapshot_sha256,retrieved_at,published_at FROM wds.source_snapshots ORDER BY source_id,snapshot_sha256",["source_id","snapshot_sha256"])
    extract(conn,p,"aggregation_run","SELECT CONVERT(varchar(36),aggregation_run_id) AS aggregation_run_id,profile,contract_version,source_index_sha256,scope_start,scope_end_exclusive FROM wds.aggregation_run",["aggregation_run_id"])
    # Full weeks only, native nonempty brand names. SQL aggregates exact sums first.
    # Ranking uses observation counts, never sales shares.
    brand_sql=r"""
WITH cells AS (
 SELECT period_start,province_source,fuel_family,is_self,
        CONVERT(varbinary(320),brand_source) AS brand_key,
        SUM(CONVERT(bigint,eligible_count)) AS n,
        SUM(CONVERT(decimal(38,0),eligible_sum_milli)) AS s
 FROM wds.fuel_prices_province_weekly_brand
 WHERE period_start >= '20190107' AND period_start < '20251229'
 AND province_state='MATCHED' AND province_source<>N'NULL'
 AND LEN(brand_source)>0 AND """+FUEL+r"""
 GROUP BY period_start,province_source,fuel_family,is_self,CONVERT(varbinary(320),brand_source)
 HAVING SUM(CONVERT(bigint,eligible_count))>=30
), ranks AS (
 SELECT TOP (12) brand_key,SUM(n) AS total_n
 FROM cells GROUP BY brand_key ORDER BY SUM(n) DESC,brand_key
), peers AS (
 SELECT *,SUM(n) OVER (PARTITION BY period_start,province_source,fuel_family,is_self) AS peer_n,
 SUM(s) OVER (PARTITION BY period_start,province_source,fuel_family,is_self) AS peer_s
 FROM cells
)
SELECT YEAR(p.period_start) AS year,p.fuel_family,p.is_self,CONVERT(nvarchar(160),p.brand_key) AS brand_source,
       COUNT_BIG(*) AS matched_cells,SUM(p.n) AS eligible_count,
       SUM(CONVERT(float,p.n)*(CONVERT(float,p.s)/p.n-CONVERT(float,p.peer_s-p.s)/NULLIF(p.peer_n-p.n,0)))/SUM(CONVERT(float,p.n))/10.0 AS peer_gap_cent_l,
       SUM(CONVERT(float,p.s))/SUM(CONVERT(float,p.n))/1000.0 AS mean_eur_l
FROM peers p JOIN ranks r ON r.brand_key=p.brand_key
WHERE p.peer_n-p.n>=30
GROUP BY YEAR(p.period_start),p.fuel_family,p.is_self,p.brand_key
ORDER BY year,fuel_family,is_self,brand_source
"""
    brand=extract(conn,p,"brand_peer_annual",brand_sql,["year","fuel_family","is_self","brand_source"])
    qa={"daily_monthly_moments_equal":True,"region_conservation":True,"study_window":[START,END],"comparable_observations":int(daily.observation_count.sum()),"eligible":int(daily.eligible_count.sum()),"unresolved_geography":int(prov.loc[prov.region_code=="UNRESOLVED","observation_count"].sum()),"brand_scope":"full weeks, matched native province, >=30 per own and other brand pool, top 12 by eligible rows among screened cells"}
    dump(p/"outputs"/"qa.json",qa)
    return daily,monthly,prov,regional,mase,eu,brand

def core(d,col="period_start"):
    return d.loc[(d[col]>=START)&(d[col]<END)].copy()

def save(p,name,d):
    d.to_csv(p/"outputs"/(name+".csv"),index=False,date_format="%Y-%m-%d")
    return d

def series(d,cols):
    return d[cols].astype(str).agg(" | ".join,axis=1)

def plot(p,id,d,x,y,group,title,ylabel,kind="line"):
    require(len(d)>0 and d[y].notna().any(),"No plotted values "+id)
    # Chart CSV includes precisely the plotted rows and metadata.
    d=d.copy().sort_values([group,x] if group else [x])
    d["chart_value_unit"]=ylabel
    d.to_csv(p/"outputs"/"chart_data"/(id+".csv"),index=False,date_format="%Y-%m-%d")
    fig,ax=plt.subplots(figsize=(11,5.5),layout="constrained")
    groups=d.groupby(group,sort=True,dropna=False) if group else [("",d)]
    for label,v in groups:
        if kind=="line":ax.plot(v[x],v[y],label=str(label),lw=1.5)
        elif kind=="bar":ax.bar(v[x],v[y],label=str(label),alpha=.8)
        elif kind=="scatter":ax.scatter(v[x],v[y],label=str(label),s=16,alpha=.7)
    ax.set(title=title,xlabel=x.replace("_"," "),ylabel=ylabel)
    ax.grid(axis="y",alpha=.22)
    if group:ax.legend(fontsize=8,loc="best",ncol=2 if d[group].nunique()>6 else 1)
    if pd.api.types.is_datetime64_any_dtype(d[x]):fig.autofmt_xdate()
    elif d[x].dtype==object:ax.tick_params(axis="x",labelrotation=45)
    for ext in ("png","svg"):
        fig.savefig(p/"figures"/(id+"."+ext),dpi=250)
    plt.close(fig)

def service(d):
    d=d.copy();d["service"]=d.is_self.map({True:"self",False:"served",1:"self",0:"served"});return d

def selfonly(d):return d.loc[d.is_self==1].copy()

def annual_mimit(d,keys):
    v=d.copy();v["year"]=v.period_start.dt.year
    return derive(grouped(v,["year"]+keys))

def a011(p,daily,monthly,mase):
    m=service(monthly);m["series"]=series(m,["fuel_family","service"])
    save(p,"national_monthly",m)
    plot(p,"A01_1_01",m,"period_start","mean_eur_l","series","Italy: MIMIT monthly observation-weighted prices","EUR/L")
    a=service(annual_mimit(monthly,["fuel_family","is_self"]));a["series"]=series(a,["fuel_family","service"])
    save(p,"national_annual",a)
    plot(p,"A01_1_02",a,"year","mean_eur_l","series","Italy: annual prices","EUR/L")
    d=selfonly(derive(daily));d=d.sort_values(["fuel_family","period_start"])
    # Explicit daily calendar: missing days cannot silently become one-day changes.
    out=[]
    for fuel,g in d.groupby("fuel_family"):
        v=g.set_index("period_start").reindex(pd.date_range(START,"2025-12-31",freq="D"))
        v["fuel_family"]=fuel;v["change_cent_l"]=v.mean_eur_l.diff()*100
        v["volatility_30d_cent_l"]=v.change_cent_l.rolling(30,min_periods=20).std()
        out.append(v.rename_axis("period_start").reset_index())
    vol=pd.concat(out,ignore_index=True);save(p,"daily_volatility",vol)
    plot(p,"A01_1_03",vol,"period_start","volatility_30d_cent_l","fuel_family","Rolling 30-calendar-day volatility (self-service)","cent/L SD of daily change")
    # Within-year demeaning prevents cross-year nominal level changes dominating seasonality.
    s=selfonly(monthly);s["year"]=s.period_start.dt.year;s["month"]=s.period_start.dt.month
    s["within_year_cent_l"]=(s.mean_eur_l-s.groupby(["year","fuel_family"]).mean_eur_l.transform("mean"))*100
    seasonal=s.groupby(["month","fuel_family"],as_index=False).agg(mean_deviation_cent_l=("within_year_cent_l","mean"),years=("year","nunique"))
    save(p,"seasonality",seasonal)
    plot(p,"A01_1_04",seasonal,"month","mean_deviation_cent_l","fuel_family","Seasonality: deviations from within-year monthly mean","cent/L")
    official=core(mase.loc[mase.frequency=="month"])
    cmp=selfonly(monthly).merge(official,left_on=["period_start","fuel_family"],right_on=["period_start","fuel_type"],validate="one_to_one")
    cmp["mimit_minus_mase_cent_l"]=(cmp.mean_eur_l-cmp.retail_price_eur_l)*100
    save(p,"mimit_mase_comparison",cmp)
    plot(p,"A01_1_05",cmp,"period_start","mimit_minus_mase_cent_l","fuel_family","MIMIT minus MASE: source-method difference","cent/L")
    return {"annual_rows":len(a),"monthly_rows":len(m),"seasonal_rows":len(seasonal),"comparison_rows":len(cmp),"daily_calendar_rows":len(vol)}

def a012(p,prov,regional,monthly):
    r=selfonly(regional);r=r.loc[r.region_code!="UNRESOLVED"].copy()
    a=annual_mimit(r,["region_code","region_name","fuel_family","is_self"]);save(p,"regional_annual",a)
    save(p,"regional_monthly",regional)
    v=a.loc[a.year==2025].sort_values("mean_eur_l")
    for fuel,g in v.groupby("fuel_family"):
        plot(p,"A01_2_01_"+fuel,g,"region_name","mean_eur_l",None,"2025 regional prices: "+fuel,"EUR/L","bar")
    nat=selfonly(monthly)[["period_start","fuel_family","mean_eur_l"]].rename(columns={"mean_eur_l":"national_mean"})
    gap=r.merge(nat,on=["period_start","fuel_family"],validate="many_to_one")
    gap["gap_cent_l"]=(gap.mean_eur_l-gap.national_mean)*100
    save(p,"regional_national_gap",gap)
    disp=gap.groupby(["period_start","fuel_family"],as_index=False).agg(regions=("region_code","nunique"),sd_region_means_cent_l=("gap_cent_l","std"),min_gap=("gap_cent_l","min"),max_gap=("gap_cent_l","max"))
    disp["range_cent_l"]=disp.max_gap-disp.min_gap;save(p,"regional_dispersion",disp)
    plot(p,"A01_2_02",disp,"period_start","sd_region_means_cent_l","fuel_family","Dispersion of regional means (equal region weight)","cent/L sample SD")
    q=selfonly(prov);q=q.loc[(q.province_state=="MATCHED")&(q.region_code!="UNRESOLVED")]
    pa=annual_mimit(q,["province_source","region_code","fuel_family","is_self"])
    save(p,"province_annual_native",pa)
    for fuel,g in pa.loc[pa.year==2025].groupby("fuel_family"):
        ranked=g.sort_values(["mean_eur_l","province_source"])
        tails=pd.concat([ranked.head(8),ranked.tail(8)]).drop_duplicates("province_source")
        plot(p,"A01_2_03_"+fuel,tails,"province_source","mean_eur_l",None,"2025 native province extremes: "+fuel,"EUR/L","bar")
    return {"regional_annual_rows":len(a),"native_province_annual_rows":len(pa),"region_counts_2025":v.groupby("fuel_family").region_code.nunique().to_dict(),"unresolved_retained_in_regional_monthly":True}

def a013(p,monthly,brand):
    m=service(monthly)
    wide=m.pivot(index=["period_start","fuel_family"],columns="service",values="mean_eur_l").reset_index()
    wide["served_premium_cent_l"]=(wide.served-wide.self)*100;save(p,"service_premium",wide)
    plot(p,"A01_3_01",wide,"period_start","served_premium_cent_l","fuel_family","Served minus self-service (unadjusted)","cent/L")
    save(p,"brand_peer_annual",brand)
    # The source contains historic brand labels; report latest complete-week year,
    # not inferred corporate groups or market share.
    latest=selfonly(brand.loc[brand.year==2025])
    for fuel,g in latest.groupby("fuel_family"):
        plot(p,"A01_3_02_"+fuel,g,"brand_source","peer_gap_cent_l",None,"2025 brand vs other brands in matched cells: "+fuel,"cent/L","bar")
    for fuel,g in selfonly(brand).groupby("fuel_family"):
        plot(p,"A01_3_03_"+fuel,g,"year","peer_gap_cent_l","brand_source","Native brand peer gaps: "+fuel,"cent/L")
    return {"brand_rows":len(brand),"native_brands":int(brand.brand_source.nunique()),"matched_cells":int(brand.matched_cells.sum()),"service_monthly_rows":len(wide)}

def a014(p,eu):
    e=core(eu);save(p,"eu_weekly",e)
    require(set(e.geography_code)=={"IT","DE","FR","ES"},"Study countries")
    e["year"]=e.period_start.dt.year
    a=e.groupby(["year","geography_code","product_code"],as_index=False).agg(gross_eur_l=("with_tax_eur_l","mean"),net_eur_l=("without_tax_eur_l","mean"),gross_weeks=("with_tax_eur_l","count"),net_weeks=("without_tax_eur_l","count"))
    save(p,"eu_annual",a)
    for product,g in e.groupby("product_code"):
        plot(p,"A01_4_01_"+product,g,"period_start","with_tax_eur_l","geography_code","European weekly taxed prices: "+product,"EUR/L")
        plot(p,"A01_4_02_"+product,g,"period_start","without_tax_eur_l","geography_code","European weekly pre-tax prices: "+product,"EUR/L")
    it=e.loc[e.geography_code=="IT",["period_start","product_code","with_tax_eur_l"]].rename(columns={"with_tax_eur_l":"it_gross"})
    gap=e.loc[e.geography_code!="IT"].merge(it,on=["period_start","product_code"],how="left",validate="many_to_one")
    gap["it_minus_country_cent_l"]=(gap.it_gross-gap.with_tax_eur_l)*100
    save(p,"eu_weekly_it_gaps",gap)
    for product,g in gap.groupby("product_code"):
        plot(p,"A01_4_03_"+product,g,"period_start","it_minus_country_cent_l","geography_code","Italy minus comparator: "+product,"cent/L")
    return {"weekly_rows":len(e),"annual_rows":len(a),"gross_missing":int(e.with_tax_eur_l.isna().sum()),"net_missing":int(e.without_tax_eur_l.isna().sum()),"matched_gap_rows":int(gap.it_minus_country_cent_l.notna().sum())}

def a015(p,mase):
    m=core(mase.loc[mase.frequency=="month"])
    components=["net_price_eur_l","excise_eur_l","vat_eur_l"]
    require(len(m)==168 and m[components+["retail_price_eur_l"]].notna().all().all(),"MASE component scope")
    require((m.retail_price_eur_l-m[components].sum(axis=1)).abs().max()<=0.000101,"Price identity")
    m["tax_share_pct"]=(m.excise_eur_l+m.vat_eur_l)/m.retail_price_eur_l*100
    save(p,"mase_monthly_components",m)
    m["year"]=m.period_start.dt.year
    a=m.groupby(["year","fuel_type"],as_index=False)[components+["retail_price_eur_l"]].mean()
    a["tax_share_pct"]=(a.excise_eur_l+a.vat_eur_l)/a.retail_price_eur_l*100
    save(p,"mase_annual_components",a)
    for fuel,g in a.groupby("fuel_type"):
        g=g.copy();fid="A01_5_01_"+fuel
        g["chart_value_unit"]="EUR/L (equal-month annual mean)"
        g.to_csv(p/"outputs"/"chart_data"/(fid+".csv"),index=False)
        fig,ax=plt.subplots(figsize=(10,5.5),layout="constrained")
        bottom=np.zeros(len(g))
        for col,label in zip(components,["Net","Excise","VAT"]):
            ax.bar(g.year,g[col],bottom=bottom,label=label);bottom+=g[col].to_numpy()
        ax.set(title="Italy: annual price composition — "+fuel,ylabel="EUR/L",xlabel="Year");ax.legend()
        for ext in ("png","svg"):fig.savefig(p/"figures"/(fid+"."+ext),dpi=250)
        plt.close(fig)
    plot(p,"A01_5_02",m,"period_start","tax_share_pct","fuel_type","Fiscal share of pump price","percent")
    for fuel,g in m.groupby("fuel_type"):
        l=g.melt(id_vars=["period_start","fuel_type","source_id","source_snapshot_sha256"],value_vars=components,var_name="component",value_name="value")
        plot(p,"A01_5_03_"+fuel,l,"period_start","value","component","Price components — "+fuel,"EUR/L")
    return {"monthly_rows":len(m),"annual_rows":len(a),"max_identity_error":float((m.retail_price_eur_l-m[components].sum(axis=1)).abs().max())}

def manifest(p,id,meta,qa,status):
    dump(p/"outputs"/"qa.json",qa)
    fs=[{"path":str(f.relative_to(p)).replace("\\","/"),"bytes":f.stat().st_size,"sha256":sha(f)} for f in sorted(p.rglob("*")) if f.is_file() and f.name!="run_manifest.json"]
    dump(p/"outputs"/"run_manifest.json",{**meta,"analysis_id":id,"status":status,"artifacts":fs})

def selftest():
    import tempfile
    from unittest.mock import patch
    import io
    from contextlib import redirect_stdout
    with patch.object(getpass,"getpass",side_effect=["short","CorrectExample!123","mismatch","CorrectExample!123","CorrectExample!123"]),redirect_stdout(io.StringIO()) as log:
        require(reader_password()=="CorrectExample!123","Password validation retry fixture")
        require("READER_PASSWORD_INVALID" in log.getvalue() and "READER_PASSWORD_MISMATCH" in log.getvalue() and "CorrectExample" not in log.getvalue(),"No secret diagnostic fixture")
    require(safe_sql_codes(Exception("42000","Secret omitted (15118)"))=="SQLSTATE=42000 native_codes=15118","Safe SQL diagnostics fixture")
    require(len(REGION)==111,"Region mapping")
    d=pd.DataFrame([["2019-01-01","petrol",1,2,2,0,2,3000,5000000,3000,5000000],["2019-01-01","petrol",1,1,1,0,1,3000,9000000,3000,9000000]],columns=["period_start","fuel_family","is_self"]+MOM)
    r=derive(grouped(d,["period_start","fuel_family","is_self"]))
    require(r.eligible_count.iloc[0]==3 and abs(r.mean_eur_l.iloc[0]-2)<1e-12 and abs(r.std_population_eur_l.iloc[0]-np.sqrt(2/3))<1e-12,"Weighted moments")
    with tempfile.TemporaryDirectory() as t:
        p=path_for(Path(t),"A01.1");r.to_parquet(p/"outputs"/"fixture.parquet",index=False)
        require(pd.read_parquet(p/"outputs"/"fixture.parquet").equals(r),"Parquet roundtrip")
        plot(p,"fixture",r,"period_start","mean_eur_l","fuel_family","Synthetic fixture","EUR/L")
        require((p/"figures"/"fixture.png").stat().st_size>1000,"Plot fixture")
    print("P3_S01_SELF_TEST_PASS",flush=True)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--restore-work",type=Path);ap.add_argument("--out",type=Path);ap.add_argument("--self-test",action="store_true")
    x=ap.parse_args();selftest()
    if x.self_test:return
    require(x.restore_work and x.out,"Restore work and external output required")
    stage=x.out.resolve();require(not stage.exists() and not stage.is_relative_to(ROOT),"New external output required")
    stage.mkdir(parents=True)
    started=time.perf_counter();commit=subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip()
    require(not subprocess.check_output(["git","-C",str(ROOT),"diff","HEAD","--",str(PHASE)],text=True).strip(),"Modified Phase 3 tracked code")
    import importlib.metadata as md
    meta={"commit":commit,"backup_sha256":BACKUP,"database":DB,"study_start":START,"study_end_exclusive":END,"utc":datetime.now(timezone.utc).isoformat(),"packages":{k:md.version(k) for k in ("pandas","numpy","pyarrow","matplotlib","pyodbc")},"scientific_review_pending":True}
    status={};conn=None
    try:
        conn,server=connect(x.restore_work.resolve());print("P3_READ_ONLY_PASS",server,flush=True)
        p=path_for(stage,"A00");d,m,prov,reg,mase,eu,brand=foundation(conn,p)
        conn.close();conn=None
        qa=json.loads((p/"outputs"/"qa.json").read_text(encoding="utf-8"))
        manifest(p,"A00",meta,qa,"RUN_PASS");status["A00"]="RUN_PASS"
        for id,fn,args in zip(IDS,[a011,a012,a013,a014,a015],[(d,m,mase),(prov,reg,m),(m,brand),(eu,),(mase,)]):
            p=path_for(stage,id)
            try:
                qa=fn(p,*args);manifest(p,id,meta,qa,"RUN_PASS");status[id]="RUN_PASS"
                print("ANALYSIS_RUN_PASS",id,qa,flush=True)
            except Exception as ex:
                # Credentials are not in analysis exceptions.
                manifest(p,id,meta,{"error":type(ex).__name__,"detail":str(ex)[:1000]},"PARTIAL")
                status[id]="PARTIAL";print("ANALYSIS_PARTIAL",id,type(ex).__name__,str(ex)[:250],flush=True)
    except Exception as ex:
        # SQL ODBC messages are not emitted (credential setup redacts errors).
        status.setdefault("A00","PARTIAL")
        dump(stage/"error.json",{"type":type(ex).__name__,"detail":str(ex)[:1000] if not type(ex).__module__.startswith("pyodbc") else "ODBC extraction error; inspect last EXTRACT_PASS and saved SQL"})
        print("P3_S01_STOP",type(ex).__name__,flush=True)
    finally:
        if conn:conn.close()
        ok=all(status.get(k)=="RUN_PASS" for k in ["A00"]+IDS)
        dump(stage/"summary.json",{**meta,"status":"RUN_PASS" if ok else "PARTIAL","analyses":status,"seconds":round(time.perf_counter()-started,3),"png_figures":len(list(stage.rglob("*.png"))),"chart_csv":len(list(stage.glob("**/chart_data/*.csv"))),"research_tables_modified":False})
        dest=stage.parent/(stage.name+"_EVIDENCE.zip")
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(stage.rglob("*")):
                if f.is_file():z.write(f,str(f.relative_to(stage)).replace("\\","/"))
        with zipfile.ZipFile(dest) as z:require(z.testzip() is None,"Evidence CRC")
        print("P3_S01_EVIDENCE",dest,sha(dest),flush=True)
    if not ok:sys.exit(2)

if __name__=="__main__":main()
