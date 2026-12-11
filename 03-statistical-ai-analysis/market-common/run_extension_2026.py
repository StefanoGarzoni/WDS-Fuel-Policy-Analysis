#!/usr/bin/env python3
"""P3-S02B: source-specific 2026 extension and calendar-aware robustness.
Preserve S01/S02; extract only missing MIMIT YTD and matched brand weeks."""
import argparse,getpass,io,json,subprocess,sys,time,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import t as student_t
from statsmodels.tsa.stattools import adfuller,coint
import run_market as m
import run_econometrics as e
import archive_s01 as s01
import archive_s02 as s02

IDS=["A00"]+["A01."+str(i) for i in range(1,6)]+["A02."+str(i) for i in range(1,4)]
KEY=["period_start","fuel_family","is_self"]
MOM=m.MOM
END="2026-10-01"
req=m.require

def folder(out,id):
    rel="market-common" if id=="A00" else ("01-market-eda/" if id.startswith("A01") else "02-price-determinants/")+id
    p=out/rel/"extensions/2026"
    for d in ("queries","outputs","outputs/chart_data","figures"):(p/d).mkdir(parents=True,exist_ok=True)
    return p

def fromzip(data,name):return e.load(data,name)

def read_only(work):
    import pyodbc
    pyodbc.pooling=False
    s=json.loads((work/"instance.json").read_text(encoding="utf-8"))
    q=json.loads((work/"summary.json").read_text(encoding="utf-8"))
    req(s["database"]==m.DB and s["phase"]=="RESTORED" and s["backup_sha256"]==m.BACKUP and q["independent_restore_pass"] and q["database"]==m.DB,"Restore identity")
    cid=s["container_id"]
    req(json.loads(subprocess.check_output(["docker","inspect","--format","{{json .Image}}",cid]))==m.IMAGE,"SQL image")
    req(json.loads(subprocess.check_output(["docker","inspect","--format","{{json .State.Running}}",cid])) is True,"Start existing SQL container first")
    ports=json.loads(subprocess.check_output(["docker","inspect","--format","{{json .NetworkSettings.Ports}}",cid]))["1433/tcp"]
    req(len(ports)==1 and ports[0]["HostIp"]=="127.0.0.1","Local SQL binding")
    conn=None
    for attempt in range(1,4):
        pwd=getpass.getpass("Existing wds_research_reader password (attempt "+str(attempt)+"/3): ")
        cs="DRIVER={ODBC Driver 18 for SQL Server};SERVER="+m.quote("127.0.0.1,"+ports[0]["HostPort"])+";DATABASE="+m.quote(m.DB)+";UID="+m.quote(m.LOGIN)+";PWD="+m.quote(pwd)+";Encrypt=yes;TrustServerCertificate=yes;"
        try:
            conn=pyodbc.connect(cs,autocommit=True,timeout=15)
            break
        except pyodbc.Error as ex:
            detail=m.safe_sql_codes(ex)
            # Retry authentication only; no reset, privilege escalation or raw error text.
            if detail.startswith("SQLSTATE=28000 ") and "18456" in detail.split("native_codes=",1)[-1].split(",") and attempt<3:
                print("P3_READER_LOGIN_REJECTED "+detail+"; re-enter existing password",flush=True)
            else:
                raise RuntimeError("READER_CONNECT "+detail) from None
        finally:
            del cs,pwd
    req(conn is not None,"Reader connection unavailable")
    try:
        c=conn.cursor()
        req(tuple(c.execute("SELECT DB_NAME(),USER_NAME(),IS_SRVROLEMEMBER('sysadmin')").fetchone())==(m.DB,m.LOGIN,0),"Reader identity")
        for perm,val in [("SELECT",1),("INSERT",0),("UPDATE",0),("DELETE",0),("ALTER",0),("CONTROL",0)]:
            req(c.execute("SELECT HAS_PERMS_BY_NAME('wds.fuel_prices_province_monthly','OBJECT',?)",perm).fetchone()[0]==val,"Reader permission "+perm)
        req(c.execute("SELECT COUNT_BIG(*) FROM wds.fuel_prices_province_monthly").fetchone()[0]==423402,"Census drift")
        print("P3_S02B_READ_ONLY_PASS",flush=True);return conn
    except BaseException:conn.close();raise

def ytd(d):
    return d.loc[d.period_start.dt.year.isin([2025,2026]) & (d.period_start.dt.month<=9)].copy()

RECOVERY_PIN="e73dda61c9b6448336d0b3161250317744e4a673c1824a265d2595beee0af1c5"
RECOVERY_COMMIT="a1a257724eaa40aa500e3f2f0266498dca97136d"

def recover_extract(path,p,data):
    req(m.sha(path)==RECOVERY_PIN,"R2 archive SHA mismatch")
    prefix="market-common/extensions/2026/"
    names=["mimit_daily_2026","mimit_province_monthly_2026"]
    expected={"summary.json","error.json"}|{prefix+k for name in names for k in ["outputs/"+name+".parquet","outputs/"+name+"_qa.json","queries/"+name+".sql"]}
    with zipfile.ZipFile(path) as z:
        req(set(z.namelist())==expected and len(z.namelist())==len(expected) and z.testzip() is None,"R2 inventory/CRC")
        summary=json.loads(z.read("summary.json"));error=json.loads(z.read("error.json"))
        req(summary["commit"]==RECOVERY_COMMIT and summary["backup_sha256"]==m.BACKUP and summary["s01_archive_sha256"]==s01.PIN and summary["s02_archive_sha256"]==s02.PIN and summary["status"]=="PARTIAL" and error["detail"]=="2026 national date calendar","R2 identity")
        inputs=p/"inputs";inputs.mkdir(exist_ok=True)
        for k in ["summary.json","error.json"]:(inputs/("r2_"+k)).write_bytes(z.read(k))
        frames=[]
        for name,grain,keys,count in [(names[0],"daily",KEY,1088),(names[1],"monthly",KEY+["province_state","province_source"],3888)]:
            query=z.read(prefix+"queries/"+name+".sql")
            want=m.moments_sql(grain,keys,"period_start >= '20260101' AND period_start < '20261001'")
            req(query.decode().strip()==want.strip(),"R2 SQL differs "+name)
            raw=z.read(prefix+"outputs/"+name+".parquet");qa=z.read(prefix+"outputs/"+name+"_qa.json")
            d=pd.read_parquet(io.BytesIO(raw));q=json.loads(qa)
            req(len(d)==count==q["rows"] and q["keys"]==keys and not d.duplicated(keys).any(),"Recovered keys/count "+name)
            req(d[KEY+MOM].notna().all().all() and (d[MOM]>=0).all().all(),"Recovered null/negative moment "+name)
            req((d.observation_count==d.eligible_count+d.anomaly_count).all(),"Recovered count identity")
            req(((d.period_start>="2026-01-01")&(d.period_start<END)).all(),"Recovered date bounds")
            (inputs/(name+".parquet")).write_bytes(raw)
            (p/"outputs"/(name+".parquet")).write_bytes(raw)
            (p/"outputs"/(name+"_qa.json")).write_bytes(qa)
            (p/"queries"/(name+".sql")).write_bytes(query)
            frames.append(d)
    print("P3_S02B_R2_EXTRACT_REUSE_PASS",1088,3888,flush=True)
    return tuple(frames)

def coverage(daily):
    q=ytd(daily);days={}
    expected_modes={("petrol",0),("petrol",1),("diesel",0),("diesel",1)}
    req(not q.duplicated(KEY).any(),"Duplicate national daily key")
    rows=[]
    for year in (2025,2026):
        part=q.loc[q.period_start.dt.year==year]
        expected=pd.date_range(str(year)+"-01-01",str(year)+"-09-30")
        observed=set()
        for day,g in part.groupby("period_start"):
            req(set(zip(g.fuel_family,g.is_self.astype(int)))==expected_modes,"Incomplete fuel/service day "+str(day))
            req((g.eligible_count>0).all(),"Empty eligible day "+str(day))
            observed.add(day)
        missing=sorted(set(expected)-observed)
        req(missing==[pd.Timestamp("2025-01-11" if year==2025 else "2026-09-05")],"Unexpected daily coverage "+str(missing))
        days[year]=observed
        for day in expected:rows.append({"year":year,"period_start":day,"observed":day in observed,"month_day":day.strftime("%m-%d"),"iso_week":int(day.isocalendar().week)})
    common=set.intersection(*[{x.strftime("%m-%d") for x in days[y]} for y in (2025,2026)])
    weeks={}
    for year in (2025,2026):
        weeks[year]={int(day.isocalendar().week):day for day in sorted(days[year]) if day.weekday()==0 and 2<=day.isocalendar().week<=39 and all(day+pd.Timedelta(days=i) in days[year] for i in range(7))}
    common_weeks=sorted(set(weeks[2025])&set(weeks[2026]))
    req(len(common)==271 and len(common_weeks)==36 and set(range(2,40))-set(common_weeks)=={2,36},"Matched coverage")
    return pd.DataFrame(rows),common,common_weeks,weeks

def extract_new(conn,p,data,recovery):
    d,v=recover_extract(recovery,p,data)
    # Reconcile all eight additive moments at month/fuel/service, not only grand total.
    dd=d.copy();dd["period_start"]=dd.period_start.dt.to_period("M").dt.to_timestamp()
    left=m.grouped(dd,KEY).sort_values(KEY).reset_index(drop=True)
    right=m.grouped(v,KEY).sort_values(KEY).reset_index(drop=True)
    pd.testing.assert_frame_equal(left,right,check_dtype=False,check_exact=True)
    req(len(right)==36 and right.period_start.nunique()==9,"2026 monthly coverage")
    cal,common,common_weeks,weeks=coverage(pd.concat([fromzip(data,"mimit_national_daily"),d],ignore_index=True))
    m.save(p,"daily_calendar_coverage",cal)
    print("P3_S02B_CALENDAR_PASS",len(common),len(common_weeks),flush=True)
    v["region_code"]=[m.REGION.get(x,"UNRESOLVED") if st=="MATCHED" else "UNRESOLVED" for st,x in zip(v.province_state,v.province_source)]
    v["region_name"]=v.region_code.map(m.RNAME).fillna("UNRESOLVED")
    v.to_parquet(p/"outputs"/"mimit_province_monthly_2026.parquet",index=False)
    n=m.derive(m.grouped(v,KEY));r=m.derive(m.grouped(v,KEY+["region_code","region_name"]))
    req((n[MOM].sum()==r[MOM].sum()).all(),"Region conservation")
    n.to_parquet(p/"outputs"/"mimit_national_monthly_2026.parquet",index=False);r.to_parquet(p/"outputs"/"mimit_regional_monthly_2026.parquet",index=False)
    # Match only complete observed ISO weeks in both years.
    sql=data["market-common/queries/brand_peer_annual.sql"].decode()
    old="period_start >= '20190107' AND period_start < '20251229'"
    req(sql.count(old)==1,"Brand SQL template")
    mondays=[weeks[y][w].strftime("%Y%m%d") for y in (2025,2026) for w in common_weeks]
    sql=sql.replace(old,"period_start IN ("+",".join("'"+d+"'" for d in mondays)+")")
    b=m.extract(conn,p,"brand_peer_ytd",sql,["year","fuel_family","is_self","brand_source"])
    req(set(b.year)=={2025,2026},"Brand comparison years")
    # Keep one provenance record matching the accepted source run.
    ar=m.extract(conn,p,"aggregation_run",data["market-common/queries/aggregation_run.sql"].decode(),["aggregation_run_id"])
    old_ar=fromzip(data,"aggregation_run")
    req(ar.equals(old_ar),"Aggregation lineage changed")
    qa={"comparable_observations":int(d.observation_count.sum()),"eligible":int(d.eligible_count.sum()),"unresolved_geography":int(v.loc[v.region_code=="UNRESOLVED","observation_count"].sum()),"daily_rows":len(d),"province_monthly_rows":len(v),"national_monthly_rows":len(n),"regional_monthly_rows":len(r),"brand_rows":len(b),"brand_iso_weeks":common_weeks,"brand_excluded_iso_weeks":[2,36],"missing_dates":{"2025":["2025-01-11"],"2026":["2026-09-05"]},"common_month_days":len(common),"recovered_archive_sha256":RECOVERY_PIN,"moments_exact_by_month_fuel_mode":True,"window":["2026-01-01",END]}
    return d,v,n,r,b,qa

def combine(data,name,new):
    a=fromzip(data,name)
    return pd.concat([a,new],ignore_index=True).sort_values("period_start")

def agg(d,keys):
    q=d.copy();q["year"]=q.period_start.dt.year
    return m.derive(m.grouped(q,["year"]+keys))

def paired(d,keys,value):
    a=d.loc[d.year==2025].drop(columns="year");b=d.loc[d.year==2026].drop(columns="year")
    req(not a.duplicated(keys).any() and not b.duplicated(keys).any(),"Duplicate comparison key")
    x=a.merge(b,on=keys,how="outer",suffixes=("_2025","_2026"),indicator="coverage",validate="one_to_one")
    x["delta"]=x[value+"_2026"]-x[value+"_2025"]
    return x

def plots_ytd(p,d,keys,value,prefix,title,unit):
    v=d.copy();v["series"]=m.series(v,keys)
    m.plot(p,prefix,v,"year",value,"series",title,unit)

def a011(p,daily,monthly):
    y=m.service(agg(ytd(monthly),["fuel_family","is_self"]))
    m.save(p,"national_ytd",y);x=paired(y,["fuel_family","is_self","service"],"mean_eur_l");x["delta_cent_l"]=x.delta*100;x["delta_pct"]=100*x.delta/x.mean_eur_l_2025
    m.save(p,"national_ytd_comparison",x)
    plots_ytd(p,y,["fuel_family","service"],"mean_eur_l","A01_1_2026_ytd","Jan–Sep observation-weighted prices","EUR/L")
    cal,common,_,_=coverage(daily)
    matched=ytd(daily);matched=matched.loc[matched.period_start.dt.strftime("%m-%d").isin(common)]
    z=m.service(agg(matched,["fuel_family","is_self"]));m.save(p,"national_common_days",z)
    zz=paired(z,["fuel_family","is_self","service"],"mean_eur_l");zz["delta_cent_l"]=zz.delta*100;zz["delta_pct"]=100*zz.delta/zz.mean_eur_l_2025;m.save(p,"national_common_days_comparison",zz)
    plots_ytd(p,z,["fuel_family","service"],"mean_eur_l","A01_1_2026_common_days","271 common month-days, observation-weighted","EUR/L")
    v=m.service(monthly.loc[monthly.period_start>="2025-01-01"]);v["series"]=m.series(v,["fuel_family","service"])
    m.plot(p,"A01_1_2026_monthly",v,"period_start","mean_eur_l","series","Monthly MIMIT 2025–Sep 2026","EUR/L")
    v=m.selfonly(m.derive(daily));pieces=[]
    for fuel,g in v.groupby("fuel_family"):
        q=g.set_index("period_start").reindex(pd.date_range("2019-01-01","2026-09-30"));q["fuel_family"]=fuel;q["change_cent_l"]=q.mean_eur_l.diff()*100;q["volatility_30d_cent_l"]=q.change_cent_l.rolling(30,min_periods=20).std();pieces.append(q.rename_axis("period_start").reset_index())
    vol=pd.concat(pieces);vol=vol.loc[vol.period_start>="2025-01-01"];m.save(p,"daily_volatility",vol)
    m.plot(p,"A01_1_2026_volatility",vol,"period_start","volatility_30d_cent_l","fuel_family","30-day daily-change volatility","cent/L SD")
    return {"ytd_rows":len(y),"comparison_rows":len(x),"volatility_rows":len(vol),"period":"Jan–Sep observed months; separate 271 common month-days sensitivity"}

def a012(p,prov,reg):
    a=agg(m.selfonly(ytd(reg)),["region_code","region_name","fuel_family","is_self"]);m.save(p,"regional_ytd",a)
    b=paired(a,["region_code","region_name","fuel_family","is_self"],"mean_eur_l");b["delta_cent_l"]=b.delta*100;m.save(p,"regional_ytd_comparison",b)
    q=m.selfonly(ytd(prov));q=q.loc[(q.province_state=="MATCHED")&(q.region_code!="UNRESOLVED")]
    pa=agg(q,["province_source","region_code","fuel_family","is_self"]);m.save(p,"native_province_ytd",pa)
    pc=paired(pa,["province_source","region_code","fuel_family","is_self"],"mean_eur_l");pc["delta_cent_l"]=pc.delta*100;m.save(p,"province_ytd_comparison",pc)
    for fuel,g in b.loc[(b.coverage=="both")&(b.region_code!="UNRESOLVED")].groupby("fuel_family"):
        m.plot(p,"A01_2_2026_region_"+fuel,g,"region_name","delta_cent_l",None,"Jan–Sep regional price change — "+fuel,"cent/L","bar")
    return {"regional_rows":len(a),"province_rows":len(pa),"matched_province_keys":int((pc.coverage=="both").sum()),"unresolved_retained":True}

def a013(p,monthly,brand):
    v=m.service(ytd(monthly));w=v.pivot(index=["period_start","fuel_family"],columns="service",values="mean_eur_l").reset_index()
    w["premium_cent_l"]=(w.served-w.self)*100;w["year"]=w.period_start.dt.year;m.save(p,"monthly_service_premium",w)
    a=w.groupby(["year","fuel_family"],as_index=False).agg(premium_cent_l=("premium_cent_l","mean"),months=("premium_cent_l","count"));m.save(p,"service_ytd",a)
    plots_ytd(p,a,["fuel_family"],"premium_cent_l","A01_3_2026_service","Jan–Sep served premium (equal-month)","cent/L")
    m.save(p,"brand_peer_ytd",brand)
    b=paired(brand,["fuel_family","is_self","brand_source"],"peer_gap_cent_l");m.save(p,"brand_peer_ytd_comparison",b)
    for fuel,g in b.loc[(b.is_self==1)&(b.coverage=="both")].groupby("fuel_family"):
        m.plot(p,"A01_3_2026_brand_"+fuel,g,"brand_source","delta",None,"Peer-gap change, 36 common complete ISO weeks — "+fuel,"cent/L","bar")
    return {"brand_rows":len(brand),"matched_brand_keys":int((b.coverage=="both").sum()),"iso_weeks":sorted(set(range(2,40))-{2,36}),"ranking":"top 12 on pooled screened YTD cells, not sales shares"}

def a014(p,eu):
    q=eu.loc[eu.period_start.dt.year.isin([2025,2026]) & (eu.period_start<"2026-11-17")].copy()
    iso=q.period_start.dt.isocalendar();q["year"]=iso.year.astype(int);q["iso_week"]=iso.week.astype(int)
    q=q.loc[q.year.isin([2025,2026])]
    valid=q.dropna(subset=["with_tax_eur_l","without_tax_eur_l"])
    req(not valid.duplicated(["year","iso_week","geography_code","product_code"]).any(),"EU duplicate week")
    weeks=valid.groupby(["year","iso_week"]).size().unstack(0,fill_value=0)
    common=weeks.index[(weeks[2025]==8)&(weeks[2026]==8)].tolist()
    req(len(common)>=35,"EU common weeks")
    q=valid.loc[valid.iso_week.isin(common)].copy();q["tax_eur_l"]=q.with_tax_eur_l-q.without_tax_eur_l
    m.save(p,"eu_matched_weeks",q)
    a=q.groupby(["year","geography_code","product_code"],as_index=False).agg(gross=("with_tax_eur_l","mean"),net=("without_tax_eur_l","mean"),tax=("tax_eur_l","mean"),weeks=("iso_week","nunique"))
    m.save(p,"eu_ytd",a)
    b=paired(a,["geography_code","product_code"],"gross");b["net_delta"]=b.net_2026-b.net_2025;b["tax_delta"]=b.tax_2026-b.tax_2025;m.save(p,"eu_ytd_comparison",b)
    for fuel,g in a.groupby("product_code"):
        plots_ytd(p,g,["geography_code"],"gross","A01_4_2026_gross_"+fuel,"Matched ISO weeks — "+fuel,"EUR/L")
        plots_ytd(p,g,["geography_code"],"net","A01_4_2026_net_"+fuel,"Matched ISO weeks pre-tax — "+fuel,"EUR/L")
    return {"common_iso_weeks":common,"rows":len(q),"annualized":False}

def a015(p,mase):
    q=mase.loc[(mase.frequency=="month")&mase.period_start.dt.year.isin([2025,2026])&(mase.period_start.dt.month<=10)].copy()
    q["year"]=q.period_start.dt.year;q["month"]=q.period_start.dt.month
    c=["retail_price_eur_l","net_price_eur_l","excise_eur_l","vat_eur_l"]
    q=q.dropna(subset=c);req(not q.duplicated(["year","month","fuel_type"]).any(),"MASE month keys")
    counts=q.groupby(["year","month"]).size().unstack(0,fill_value=0)
    common=counts.index[(counts[2025]==2)&(counts[2026]==2)].tolist();req(len(common)>=6,"MASE common months")
    q=q.loc[q.month.isin(common)].copy();req((q.retail_price_eur_l-q[c[1:]].sum(axis=1)).abs().max()<=.000101,"MASE fiscal identity")
    q["tax_share_pct"]=100*(q.excise_eur_l+q.vat_eur_l)/q.retail_price_eur_l;m.save(p,"mase_matched_months",q)
    a=q.groupby(["year","fuel_type"],as_index=False)[c].mean();a["tax_share_pct"]=100*(a.excise_eur_l+a.vat_eur_l)/a.retail_price_eur_l;m.save(p,"mase_ytd",a)
    b=paired(a,["fuel_type"],"retail_price_eur_l")
    for k in c[1:]+["tax_share_pct"]:b[k+"_delta"]=b[k+"_2026"]-b[k+"_2025"]
    m.save(p,"mase_ytd_comparison",b)
    plots_ytd(p,a,["fuel_type"],"tax_share_pct","A01_5_2026_tax","Matched monthly fiscal share","percent")
    for fuel,g in a.groupby("fuel_type"):
        long=g.melt(id_vars=["year","fuel_type"],value_vars=c[1:],var_name="component",value_name="value")
        plots_ytd(p,long,["component"],"value","A01_5_2026_components_"+fuel,"Matched months components — "+fuel,"EUR/L")
    return {"common_months":common,"rows":len(q),"max_identity_error":float((q.retail_price_eur_l-q[c[1:]].sum(axis=1)).abs().max())}

def panel(data):
    v=e.make_panel(data)
    # November monthly Brent is truncated; weekly target uses preceding completed week.
    v=v.loc[((v.frequency=="month")&(v.period_start<"2026-11-01"))|((v.frequency=="week")&(v.period_start<"2026-11-17"))].copy()
    return v

def windows(p):
    for (source,freq,country,fuel),g in p.groupby(["source","frequency","country","fuel"]):
        g=g.sort_values("period_start")
        for window,end in [("core","2026-01-01"),("extended","2026-11-17")]:
            yield dict(source=source,frequency=freq,country=country,fuel=fuel,window=window),g.loc[(g.period_start>="2019-01-01")&(g.period_start<end)].copy()

def a021(p,v):
    rows=[]
    for key,g in windows(v):
        for feature in ["d_eur","d_usd","d_fx"]:
            for lag in range(9 if key["frequency"]=="week" else 7):
                x=g[["d_price",feature+"_L"+str(lag)]].dropna()
                rows.append({**key,"feature":feature,"lag":lag,"n_obs":len(x),"pearson_r":x.corr().iloc[0,1] if len(x)>=20 else np.nan,"last_pair_date":g.loc[x.index,"period_start"].max() if len(x) else None})
    a=pd.DataFrame(rows);m.save(p,"lag_correlations",a)
    for (freq,fuel),g in a.loc[(a.country=="IT")&(a.feature=="d_eur")].groupby(["frequency","fuel"]):
        e.chart(p,"A02_1_2026_"+freq+"_"+fuel,g,"lag","pearson_r","window","Brent EUR correlation: core vs extended","Pearson r")
    v.to_parquet(p/"outputs"/"market_panel.parquet",index=False)
    return {"rows":len(a),"series":10,"monthly_upper":"2026-10","weekly_upper":"2026-11-16"}

def calendar_cov(X,resid,idx,size,L):
    # Bartlett/Newey–West on calendar slots, zero score for excluded rows.
    # No fabricated observations; missing slots contribute no score products.
    n,k=X.shape;bread=np.linalg.inv(X.T@X);scores=np.zeros((size,k))
    scores[idx]=X*resid[:,None];meat=scores.T@scores
    for lag in range(1,L+1):
        a=scores[lag:].T@scores[:-lag];meat+=(1-lag/(L+1))*(a+a.T)
    cov=(n/(n-k))*bread@meat@bread
    return (cov+cov.T)/2

def contrast(beta,cov,n,terms,weights):
    w=np.array([weights.get(k,0.) for k in terms]);estimate=float(w@beta);var=float(w@cov@w)
    req(var>=-1e-10,"Negative contrast variance")
    se=np.sqrt(max(var,0));df=n-len(terms);crit=student_t.ppf(.975,df)
    return dict(estimate=estimate,std_error=float(se),ci_low=float(estimate-crit*se),ci_high=float(estimate+crit*se),p_value=float(2*student_t.sf(abs(estimate/se),df)) if se>0 else None)

def robust(p,v,asym):
    coeff=[];cum=[];tests=[];diags=[];skip=[];res=[];stationarity=[]
    for key,g in windows(v):
        K=4 if key["frequency"]=="week" else 3
        variants=[("asymmetric_eur",["pos","neg"])] if asym else [("eur",["d_eur"]),("usd_fx",["d_usd","d_fx"])]
        for spec,features in variants:
            terms=[f+"_L"+str(i) for f in features for i in range(K+1)]
            # Keep identical complete cases for static and dynamic variants.
            g=g.reset_index(drop=True);sample=g[["period_start","d_price","d_price_L1"]+terms].dropna()
            for model in ["dl_common_sample","adl1_common_sample"]:
                regressors=terms+(["d_price_L1"] if model.startswith("adl") else [])
                labels=["const"]+regressors;n=len(sample)
                meta={**key,"specification":spec,"analysis_id":"A02.3" if asym else "A02.2","model_id":model,"target":"log_change_pre_tax_price","n_obs":n,"method":"OLS_calendar_HAC","unit":"log-point/log-point","lag_max":K}
                if n<max(30,4*len(labels)):skip.append({**meta,"reason":"insufficient complete cases"});continue
                X=sm.add_constant(sample[regressors],has_constant="add").to_numpy(float)
                if np.linalg.matrix_rank(X)<len(labels):skip.append({**meta,"reason":"rank deficient"});continue
                y=sample.d_price.to_numpy(float);fit=sm.OLS(y,X).fit();beta=np.asarray(fit.params);err=np.asarray(fit.resid)
                idx=sample.index.to_numpy(int)
                cov=calendar_cov(X,err,idx,len(g),K)
                # Same-sample conventional row-order HAC as a diagnostic only.
                rowcov=np.asarray(fit.get_robustcov_results(cov_type="HAC",maxlags=K,use_correction=True).cov_params())
                for term in labels:
                    coeff.append({**meta,"term":term,**contrast(beta,cov,n,labels,{term:1}),"status":"estimated"})
                for f in features:
                    for h in range(K+1):
                        weights={f+"_L"+str(i):1 for i in range(h+1)}
                        z=contrast(beta,cov,n,labels,weights)
                        cum.append({**meta,"feature":f,"horizon":h,**z,"row_order_hac_se":contrast(beta,rowcov,n,labels,weights)["std_error"],"status":"estimated"})
                if asym:
                    for h in (0,K):
                        weights={f+"_L"+str(i):(1 if f=="pos" else -1) for f in features for i in range(h+1)}
                        tests.append({**meta,"horizon":h,"test":"equal conditional slopes",**contrast(beta,cov,n,labels,weights)})
                er=pd.Series(np.nan,index=g.index);er.loc[idx]=err
                phi=float(beta[-1]) if model.startswith("adl") else None
                diags.append({**meta,"sample_start":sample.period_start.min(),"sample_end":sample.period_start.max(),"calendar_rows":len(g),"dropped_rows":len(g)-n,"r_squared":fit.rsquared,"condition_number":fit.condition_number,"residual_calendar_lag1_r":er.corr(er.shift(1)),"residual_lag1_pairs":int((er.notna()&er.shift(1).notna()).sum()),"phi":phi,"stable_ar1":abs(phi)<1 if phi is not None else None,"hac_bandwidth":K,"long_run_claim":False})
                res.extend([{**meta,"period_start":day,"observed":obs,"fitted":pred,"residual":r} for day,obs,pred,r in zip(sample.period_start,y,fit.fittedvalues,err)])
        # Exploratory monthly tests; no automatic ECM or long-run conclusion.
        if not asym and key["frequency"]=="month":
            z=g[["price","eur"]].where(g[["price","eur"]]>0).dropna()
            if len(z)==len(g) and len(z)>=40:
                y=np.log(z.price);x=np.log(z.eur)
                try:
                    stationarity.append({**key,"n_obs":len(z),"adf_price_level_p":adfuller(y,autolag="AIC")[1],"adf_oil_level_p":adfuller(x,autolag="AIC")[1],"adf_price_diff_p":adfuller(y.diff().dropna(),autolag="AIC")[1],"adf_oil_diff_p":adfuller(x.diff().dropna(),autolag="AIC")[1],"engle_granger_p":coint(y,x,trend="c",autolag="aic")[1],"status":"exploratory; no ECM automatic"})
                except (ValueError,np.linalg.LinAlgError):stationarity.append({**key,"status":"diagnostic failed"})
    a=pd.DataFrame(coeff);b=pd.DataFrame(cum);d=pd.DataFrame(diags)
    req(len(d)>0 and set(d.loc[d.window=="extended"].country)=={"IT","DE","FR","ES"},"Extended model country coverage")
    m.save(p,"coefficients",a);m.save(p,"cumulative_coefficients",b);m.save(p,"diagnostics",d)
    m.save(p,"skipped_models",pd.DataFrame(skip) if skip else pd.DataFrame(columns=["reason"]))
    pd.DataFrame(res).to_parquet(p/"outputs"/"fitted_values.parquet",index=False)
    if asym:m.save(p,"symmetry_tests",pd.DataFrame(tests))
    else:m.save(p,"stationarity_exploratory",pd.DataFrame(stationarity))
    v=b.loc[(b.country=="IT")&(b.model_id=="adl1_common_sample")].copy()
    v["series"]=v.window+" | "+v.feature
    for (freq,fuel,spec),g in v.groupby(["frequency","fuel","specification"]):
        e.chart(p,("A02_3" if asym else "A02_2")+"_2026_"+freq+"_"+fuel+"_"+spec,g,"horizon","estimate","series","Conditional lag slopes: core vs extended","Finite sum of conditional slopes",("ci_low","ci_high"))
    return {"estimated_models":len(d),"skipped_models":len(skip),"coefficient_rows":len(a),"symmetry_tests":len(tests),"stationarity_tests":len(stationarity),"calendar_aware_hac":True,"same_sample_static_dynamic":True,"long_run_elasticity_estimated":False}

def selftest():
    rng=np.random.default_rng(42);n=100;X=np.column_stack([np.ones(n),rng.normal(size=n)]);y=X@np.array([.3,1.4])+rng.normal(size=n)
    fit=sm.OLS(y,X).fit();cov=calendar_cov(X,fit.resid,np.arange(n),n,3)
    ref=fit.get_robustcov_results(cov_type="HAC",maxlags=3,use_correction=True).cov_params()
    req(np.allclose(cov,ref,rtol=1e-10,atol=1e-12),"Contiguous HAC equivalence")
    idx=np.arange(n)*2;gap=calendar_cov(X,fit.resid,idx,2*n,3)
    req(not np.allclose(gap,cov),"Calendar gap fixture")
    a=pd.DataFrame({"year":[2025,2026],"fuel":["diesel","diesel"],"price":[1.5,1.6]})
    req(abs(paired(a,["fuel"],"price").delta.iloc[0]-.1)<1e-12,"YTD comparison fixture")
    fixture=pd.DataFrame([{"period_start":d,"fuel_family":f,"is_self":s,"eligible_count":1} for year,missing in [(2025,"2025-01-11"),(2026,"2026-09-05")] for d in pd.date_range(str(year)+"-01-01",str(year)+"-09-30") if d!=pd.Timestamp(missing) for f in ["petrol","diesel"] for s in [0,1]])
    _,c,w,_=coverage(fixture);req(len(c)==271 and len(w)==36,"Calendar fixture")
    print("P3_S02B_R3_SELF_TEST_PASS",flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--s01",type=Path);ap.add_argument("--s02",type=Path);ap.add_argument("--restore-work",type=Path);ap.add_argument("--recovery",type=Path);ap.add_argument("--out",type=Path);ap.add_argument("--self-test",action="store_true");x=ap.parse_args();selftest()
    if x.self_test:return
    req(all([x.s01,x.s02,x.restore_work,x.recovery,x.out]),"Required paths")
    out=x.out.resolve();req(not out.exists() and not out.is_relative_to(m.ROOT),"New external output");out.mkdir(parents=True)
    import importlib.metadata as md
    meta={"commit":subprocess.check_output(["git","-C",str(m.ROOT),"rev-parse","HEAD"],text=True).strip(),"backup_sha256":m.BACKUP,"s01_archive_sha256":s01.PIN,"s02_archive_sha256":s02.PIN,"recovery_archive_sha256":RECOVERY_PIN,"packages":{k:md.version(k) for k in ["pandas","numpy","pyarrow","matplotlib","statsmodels","scipy","pyodbc"]},"scientific_review_pending":True}
    status={};start=time.perf_counter();conn=None
    def run(id,fn,*args):
        p=folder(out,id)
        try:
            qa=fn(p,*args);e.manifest(p,id,qa,meta,"RUN_PASS");status[id]="RUN_PASS";print("ANALYSIS_RUN_PASS",id,qa,flush=True)
        except Exception as ex:
            detail=m.safe_sql_codes(ex) if type(ex).__module__.startswith("pyodbc") else str(ex)[:800]
            e.manifest(p,id,{"error":type(ex).__name__,"detail":detail},meta,"PARTIAL");status[id]="PARTIAL";print("ANALYSIS_PARTIAL",id,detail,flush=True)
    try:
        data=s01.verify(x.s01);s02.verify(x.s02)
        p=folder(out,"A00");conn=read_only(x.restore_work)
        try:d,v,n,r,b,qa=extract_new(conn,p,data,x.recovery)
        finally:conn.close();conn=None
        e.manifest(p,"A00",qa,meta,"RUN_PASS");status["A00"]="RUN_PASS";print("P3_S02B_2026_MIMIT_PASS",qa,flush=True)
        daily=combine(data,"mimit_national_daily",d);prov=combine(data,"mimit_province_monthly",v);monthly=combine(data,"mimit_national_monthly",n);regional=combine(data,"mimit_regional_monthly",r)
        run("A01.1",a011,daily,monthly);run("A01.2",a012,prov,regional);run("A01.3",a013,monthly,b);run("A01.4",a014,fromzip(data,"eu_weekly"));run("A01.5",a015,fromzip(data,"mase_prices"))
        v=panel(data);run("A02.1",a021,v);run("A02.2",robust,v,False);run("A02.3",robust,v,True)
    except Exception as ex:
        detail=m.safe_sql_codes(ex) if type(ex).__module__.startswith("pyodbc") else str(ex)[:1000]
        e.dump(out/"error.json",{"type":type(ex).__name__,"detail":detail});print("P3_S02B_STOP",type(ex).__name__,detail,flush=True)
    finally:
        if conn:conn.close()
        ok=all(status.get(k)=="RUN_PASS" for k in IDS)
        e.dump(out/"summary.json",{**meta,"status":"RUN_PASS" if ok else "PARTIAL","analyses":status,"seconds":round(time.perf_counter()-start,3),"png_figures":len(list(out.rglob("*.png"))),"chart_csv":len(list(out.glob("**/chart_data/*.csv"))),"research_tables_modified":False})
        dest=out.parent/(out.name+"_EVIDENCE.zip")
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.rglob("*")):
                if f.is_file():z.write(f,f.relative_to(out).as_posix())
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("P3_S02B_EVIDENCE",dest,m.sha(dest),flush=True)
    if not ok:sys.exit(2)
if __name__=="__main__":main()
