#!/usr/bin/env python3
"""OPT07B: nonmutating semantic and cross-source acceptance candidate.
Native historical geography, brands and unclassified fuels remain unchanged.
Derived CSVs are engineering test outputs, not Phase 3 findings."""
import argparse
import collections
import csv
import hashlib
import io
import json
import sys
import time
import traceback
import zipfile
from decimal import Decimal, localcontext
from pathlib import Path
import opt07a_live_census as p
import load_mimit_analytical as a
import load_cat4_cat5_analytical as r2

A_SHA="71568cf63db5217cac60c8988ab148639d30708ff0a28a850888d8eeef86e1e6"
REGIONS={
"01":"AL AT BI CN NO TO VB VC","02":"AO","03":"BG BS CO CR LC LO MB MI MN PV SO VA",
"04":"BZ TN","05":"BL PD RO TV VE VI VR","06":"GO PN TS UD","07":"GE IM SP SV",
"08":"BO FC FE MO PC PR RA RE RN","09":"AR FI GR LI LU MS PI PO PT SI","10":"PG TR",
"11":"AN AP FM MC PU","12":"FR LT RI RM VT","13":"AQ CH PE TE","14":"CB IS",
"15":"AV BN CE NA SA","16":"BA BR BT FG LE TA","17":"MT PZ","18":"CS CZ KR RC VV",
"19":"AG CL CT EN ME PA RG SR TP","20":"CA CI NU OG OR OT SS SU VS"}
REGION={k:r for r,ks in REGIONS.items() for k in ks.split()}
UNKNOWN="UNRESOLVED"
TOTAL=a.TOTALS["observation_count"]
req=a.req
put=a.put
PERIOD="period_start >= '20190101' AND period_start < '20260101'"
MOMENTS=("observation_count","eligible_count","anomaly_count","matched_count","raw_sum_milli","raw_square_sum","eligible_sum_milli","eligible_square_sum")

def region(state,province):
    # This is a region-only attribution of historical source codes, NOT a
    # harmonization of changing province boundaries or NUTS vintages.
    return REGION.get(province,UNKNOWN) if state=="MATCHED" else UNKNOWN

def csv_rows(z,name):
    return list(csv.DictReader(io.StringIO(z.read("final/"+name+"_inventory.csv").decode("utf-8-sig"))))

def original_inventory(path):
    with a.checked_zip(path,p.R3_SHA) as z:
        with p.inner(z,"prior_WDS_OPT06B_R2_EVIDENCE.zip",p.R2_SHA) as b:
            with p.inner(b,"prior_WDS_OPT06A_EVIDENCE.zip",p.A_SHA) as c:
                with p.inner(c,"prior_WDS_OPT_GLOBAL_EVIDENCE.zip",a.GLOBAL_SHA) as g:
                    return {k:csv_rows(g,k) for k in ("province","fuel","brand")}

def native_maps(rows):
    specs={"province":("source_year","province_state","province_source"),
           "fuel":("fuel_family","fuel_label","price_unit"),"brand":("brand_source",)}
    result={}
    for kind,keys in specs.items():
        result[kind]={tuple(v[k] for k in keys):int(v["observations"]) for v in rows[kind]}
        req(len(result[kind])==len(rows[kind]) and sum(result[kind].values())==TOTAL,"Inventory conservation "+kind)
    return result

def region_review(native):
    counts=collections.Counter()
    unmapped=[]
    for (year,state,province),n in native["province"].items():
        code=region(state,province)
        counts[code]+=n
        if code==UNKNOWN:unmapped.append({"source_year":year,"province_state":state,"province_source":province,"observations":n})
    req(len(REGION)==111 and len(counts)==21 and sum(counts.values())==TOTAL and counts[UNKNOWN]==881953,"Regional attribution conservation")
    return {"version":"IT_REGION_FROM_NATIVE_PROVINCE_V1","region_counts":dict(sorted(counts.items())),"unresolved":unmapped,"boundary_harmonized":False}

def rows(c,sql,*params):
    cur=c.execute(sql,*params)
    cols=[v[0] for v in cur.description]
    return [dict(zip(cols,r)) for r in cur.fetchall()]

def inventories_live(c,expected):
    # Compare exact source label bytes; GROUP BY text alone may collapse spaces/case.
    checks={
        "province":("YEAR(period_start),CONVERT(varbinary(40),province_state),CONVERT(varbinary(100),province_source)",
                    "fuel_prices_province_monthly",("year","ascii","utf16")),
        "fuel":("CONVERT(varbinary(64),fuel_family),CONVERT(varbinary(300),fuel_label),CONVERT(varbinary(32),price_unit)",
                "fuel_prices_province_monthly",("ascii","utf16","ascii")),
        "brand":("CONVERT(varbinary(400),brand_source)","fuel_prices_province_weekly_brand",("utf16",))}
    for kind,(expr,table,types) in checks.items():
        def decode(v,t):
            return str(v) if t=="year" else bytes(v).decode("utf-16le" if t=="utf16" else "ascii")
        got={tuple(decode(v,t) for v,t in zip(row[:-1],types)):int(row[-1]) for row in c.execute("SELECT "+expr+",SUM(CONVERT(bigint,observation_count)) FROM wds."+a.ident(table)+" GROUP BY "+expr).fetchall()}
        req(got==expected[kind],"Live exact inventory mismatch "+kind)
    print("OPT07B_NATIVE_INVENTORIES_PASS",flush=True)

def source_coverage(census,index,physical):
    active=[d for d in index["datasets"] if d["status"]=="S09_ACTIVE"]
    req(len(active)==42,"Frozen dataset count")
    result=[]
    actual={x["source_id"] for x in census["data_sources"]}
    historical={"mimit-station-prices","mimit-station-registry"}
    for d in active:
        name=d["dataset"]
        ids=[r["source_id"] for r in d["source_routes"]]
        present=sorted(set(ids)&actual)
        if name in historical:
            req(physical["aggregation_input"]==47 and physical["aggregation_run"]==1,"Historical lineage")
            state="AGGREGATED_HISTORICAL_ORIGINALS_EXTERNAL"
        elif name=="oil-stock-import-controls":
            req(physical["cat4_oil_revisions"]==151522 and physical["oil_supply_nonzero"]>0,"Oil shared route")
            state="SHARED_C1_BASE_AND_C4_OVERLAY"
        else:
            req(present,"Missing physical source route "+name)
            for sid in present:
                req(any(r["source_id"]==sid and r["rows"]>0 for t,rs in census.items() if t not in ("data_sources","source_snapshots") for r in rs),"Missing scoped fact/provenance "+sid)
            req(set(ids)-actual <= {"EVENTS_AND_NEWS__OFFICIAL_PRESS_GAP_RECOVERY"},"Unexpected absent catalog route "+name)
            state="PHYSICAL_SOURCE_ROUTE"
        result.append({"category":d["category"],"dataset":name,"status":state,"registered_source_ids":present,"unregistered_catalog_routes":sorted(set(ids)-actual)})
    req("EVENTS_AND_NEWS__GDELT_NEWS" not in actual,"Excluded GDELT registered")
    return result

def write_csv(path,columns,data):
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(columns)
        for v in data:w.writerow(v)

def add_moments(target,values):
    for i,v in enumerate(values):target[i]+=int(v)

def stats(m):
    n=m[1]
    if n==0:return (None,None)
    with localcontext() as ctx:
        ctx.prec=50
        mean=Decimal(m[6])/n
        variance=Decimal(m[7])/n-mean*mean
        req(variance>=0 or abs(variance)<Decimal("1e-30"),"Negative variance")
        return (format(mean/1000,".8f"),format(max(variance,Decimal(0)).sqrt()/1000,".8f"))

def monthly(c,out):
    # Read source-label monthly moments; never aggregate medians or distinct counts.
    agg=",".join("SUM(CONVERT(decimal(38,0),"+v+"))" for v in MOMENTS)
    q="SELECT period_start,province_state,province_source,fuel_family,fuel_label,price_unit,is_self,"+agg+" FROM wds.fuel_prices_province_monthly GROUP BY period_start,province_state,province_source,fuel_family,fuel_label,price_unit,is_self"
    national=collections.defaultdict(lambda:[0]*len(MOMENTS))
    regional=collections.defaultdict(lambda:[0]*len(MOMENTS))
    total=[0]*len(MOMENTS)
    for row in c.execute(q):
        day,state,province,family,label,unit,selfmode=row[:7]
        vals=row[7:]
        add_moments(total,vals)
        # Only the two certified comparable native labels. Others remain in
        # original tables and exact inventories; no assumed unit conversion.
        if (family,label,unit) not in (("petrol","Benzina","L"),("diesel","Gasolio","L")):continue
        k=(day,family,int(selfmode))
        add_moments(national[k],vals)
        add_moments(regional[k+(region(state,province),)],vals)
    req(dict(zip(MOMENTS,total))==a.TOTALS,"Monthly physical moments")
    combined=collections.defaultdict(lambda:[0]*len(MOMENTS))
    for k,v in regional.items():add_moments(combined[k[:3]],v)
    req(dict(combined)==dict(national),"Regional/national exact moment conservation")
    req(sum(v[0] for v in national.values())==287541095,"Comparable population")
    fields=("period_start","fuel_family","is_self")
    for name,d,extra in (("national_monthly",national,()),("regional_monthly",regional,("region_code",))):
        write_csv(out/(name+".csv"),fields+extra+MOMENTS+("mean_eur_l","population_std_eur_l"),
                  (k+tuple(v)+stats(v) for k,v in sorted(d.items())))
    return national,{"national_groups":len(national),"regional_groups":len(regional),"comparable_observations":sum(v[0] for v in national.values()),"unknown_fuel_observations":TOTAL-sum(v[0] for v in national.values())}

def unique(data,keys,label):
    result={}
    for v in data:
        k=tuple(v[x] for x in keys)
        req(k not in result,"Duplicate analytical key "+label+" "+str(k))
        result[k]=v
    return result

def integration(c,national,out):
    t0=time.perf_counter()
    brent=unique(rows(c,"SELECT period_start,avg_brent_usd_per_barrel,observed_quote_days FROM wds.v_brent_monthly WHERE "+PERIOD),("period_start",),"Brent")
    fx=unique(rows(c,"SELECT period_start,avg_usd_per_eur FROM wds.v_exchange_rates_monthly WHERE "+PERIOD+" AND source_id='FUEL_MARKET__ECB_FX' AND base_currency='EUR' AND quote_currency='USD'"),("period_start",),"ECB")
    # Keep every Ember vintage independent; no last-vintage selection or fanout
    # within the (month, vintage) key, no mixing of source snapshots.
    ev=unique(rows(c,"SELECT period_start,source_snapshot_sha256,ev_registrations,total_registrations,ev_share_pct FROM wds.v_ember_monthly_ev_share WHERE "+PERIOD+" AND iso3='ITA'"),("period_start","source_snapshot_sha256"),"Ember Italy")
    demand=unique(rows(c,"SELECT [month],product,value_tonnes FROM wds.v_fuel_demand_core_monthly WHERE [month]>='20190101' AND [month]<'20260101' AND source_id='SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION' AND family='annual_consumption' AND product IN ('petrol_auto_total','diesel_motors')"),("month","product"),"Definitive MASE demand")
    # MASE official price rows: require a single row per month/fuel within
    # the explicit monthly source. Do not silently average duplicate series.
    price=unique(rows(c,"SELECT period_start,fuel_type,retail_price_eur_l,excise_eur_l FROM wds.fuel_prices WHERE "+PERIOD+" AND country_code='IT' AND frequency='month' AND source_id='MASE_MONTHLY_FUEL_PRICES' AND service_mode='self_service' AND fuel_grade='source_defined' AND fuel_type IN ('petrol','diesel')"),("period_start","fuel_type"),"MASE official price")
    req(all((brent,fx,ev,demand,price)),"Empty integrated source")
    req(len(price)==len(demand)==168,"Certified 2019–2025 MASE price/demand coverage")
    # Use already validated temporal semantics of the C5 joins.
    events={}
    for view,field in (("v_policy_timeline_monthly_excise","acts_published_before_month"),("v_sanction_monthly_mase","energy_acts_published_before_month"),("v_official_press_monthly_mase","fuel_items_prev_month")):
        v=unique(rows(c,"SELECT period_start,fuel_type,"+field+" FROM wds."+a.ident(view)+" WHERE "+PERIOD+" AND fuel_type IN ('petrol','diesel')"),("period_start","fuel_type"),view)
        req(set(v)==set(price),"C5/price join cardinality "+view)
        events[field]=v
    req(a.count(c,"SELECT COUNT_BIG(*) FROM wds.fuel_excise_rates_known_at('20220101') WHERE public_known_date>'20220101'")==0,"Policy lookahead")
    req(a.count(c,"SELECT COUNT_BIG(*) FROM wds.incentive_terms_known_at('20220101') WHERE public_known_date>'20220101'")==0,"Incentive lookahead")
    req(a.count(c,"SELECT COUNT_BIG(*) FROM wds.v_station_prices_with_registry")==0,"Historical microdata unexpectedly present")
    req(a.count(c,"SELECT COUNT_BIG(*) FROM wds.v_mimit_current_daily_price_registry")==92833,"Current feed")
    # Explicit separate EV vintage rows; never count repeated fuel/service
    # panel rows as independent EV observations. Missing joins stay NULL.
    panel=[]
    fields=("period_start","fuel_family","is_self","ember_snapshot","mimit_mean_eur_l","mimit_eligible_count","brent_usd_bbl","ecb_usd_eur","mase_retail_eur_l","mase_excise_eur_l","demand_tonnes","ev_registrations","all_registrations","ev_share_pct","excise_acts_known_before_month","energy_sanction_acts_known_before_month","fuel_press_items_previous_month")
    coverage=collections.Counter()
    ev_by_month=collections.defaultdict(list)
    for (day,vintage),v in ev.items():ev_by_month[day].append((vintage,v))
    for (day,fuel,mode),m in sorted(national.items()):
        if not 2019<=day.year<=2025 or mode!=1:continue
        k=(day,fuel)
        b=brent.get((day,),{});f=fx.get((day,),{});pr=price.get(k,{})
        dem=demand.get((day,"petrol_auto_total" if fuel=="petrol" else "diesel_motors"),{})
        for vintage,e in sorted(ev_by_month.get(day,[(None,{})])):
            row=(day,fuel,mode,vintage,stats(m)[0],m[1],b.get("avg_brent_usd_per_barrel"),f.get("avg_usd_per_eur"),pr.get("retail_price_eur_l"),pr.get("excise_eur_l"),dem.get("value_tonnes"),e.get("ev_registrations"),e.get("total_registrations"),e.get("ev_share_pct"))+tuple(events[x].get(k,{}).get(x) for x in events)
            panel.append(row)
            for name,val in zip(fields[4:],row[4:]):coverage[name]+=int(val is not None)
    req(panel and len({v[:4] for v in panel})==len(panel),"Integrated panel unique keys")
    req(len({v[0] for v in panel})==84,"Core monthly window coverage")
    req(all(coverage[k]>0 for k in ("brent_usd_bbl","ecb_usd_eur","mase_retail_eur_l","demand_tonnes","ev_registrations","excise_acts_known_before_month")),"Integrated join coverage")
    write_csv(out/"integration_smoke_panel.csv",fields,panel)
    return {"rows":len(panel),"distinct_months":len({v[0] for v in panel}),"coverage_nonnull":dict(coverage),"seconds":round(time.perf_counter()-t0,3),"forecast_ready":False}

def selftest():
    req(len(REGION)==111 and region("MATCHED","CI")=="20" and region("MATCHED","NULL")==UNKNOWN and region("MISSING","MI")==UNKNOWN,"Region fixture")
    req(stats([2,2,0,2,3000,5000000,3000,5000000])==("1.50000000","0.50000000"),"Moments fixture")
    req(stats([0]*8)==(None,None),"Empty eligible fixture")
    try:unique([{"k":1},{"k":1}],("k",),"fixture")
    except RuntimeError:pass
    else:raise AssertionError("Duplicate key accepted")
    print("OPT07B_SELF_TEST_PASS",flush=True)

def main():
    ap=argparse.ArgumentParser()
    for k in ("repo","cache","build","out","r3-evidence","opt07a-evidence","b02","b03e2"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--self-test",action="store_true")
    x=ap.parse_args();selftest()
    if x.self_test:return
    keys=("repo","cache","build","out","r3_evidence","opt07a_evidence","b02","b03e2")
    req(all(getattr(x,k) for k in keys),"Paths required")
    for k in keys:setattr(x,k,getattr(x,k).resolve())
    req(x.build.is_dir() and x.cache.is_dir() and not x.out.exists() and not x.out.is_relative_to(x.repo),"Existing build paths")
    x.out.mkdir(parents=True);lock=x.cache/"b03_lock";locked=False;conn=None;status="FAIL";start=time.perf_counter()
    try:
        with a.checked_zip(x.opt07a_evidence,A_SHA) as z:
            req(json.loads(z.read("summary.json"))["status"]=="PASS_LIVE_CENSUS_NOT_FINAL","OPT07A status")
            physical=json.loads(z.read("physical_census.json"));schema=json.loads(z.read("schema_snapshot.json"));source=json.loads(z.read("source_census.json"))
        req(physical["tables"]==107 and physical["physical_rows"]==43069215 and physical["constraints_trusted"],"Accepted census")
        native=native_maps(original_inventory(x.r3_evidence))
        review=region_review(native);put(x.out/"regional_mapping_review.json",review)
        write_csv(x.out/"province_region_crosswalk.csv",("source_year","province_state","province_source","region_code","observations"),
                  (k+(region(k[1],k[2]),n) for k,n in sorted(native["province"].items())))
        index=json.loads(a.git(x.repo,a.REF,a.INDEX,a.INDEX_BLOB))
        coverage=source_coverage(source,index,physical["counts"]);put(x.out/"dataset_coverage.json",coverage)
        print("OPT07B_42_DATASET_ROUTES_PASS",len(coverage),flush=True)
        import pyodbc
        pyodbc.pooling=False;req(pyodbc.version=="5.5.0","ODBC pin")
        lock.mkdir();locked=True
        identity=a.read(x.build/"identity.json")
        req(identity["database"]==physical["database"]=="WDS_analytical_"+a.CHECKPOINT_SHA[:12] and identity["global_zip_sha256"]==a.GLOBAL_SHA,"Analytical identity")
        f1=a.helper(x.repo,a.F1REF,"build_integrated_f1.py",a.F1BLOB);h=f1.pinned(x.repo,f1.PREF,"b03f_capacity_pilot.py",f1.PBLOB)
        aa=h.helper(x.repo,h.AREF,"build_integrated_a.py",h.ABLOB);dd=h.helper(x.repo,h.DREF,"build_integrated_d.py",h.DBLOB)
        old,st=h.evidence(x.b03e2);e,_,_=aa.load_evidence(x.b02)
        req(st==aa.read(x.cache/"b03_instance.json") and st["container_id"]==identity["container_id"] and st["database"]!=identity["database"],"Full/analytical identity")
        actual,port,pwd=aa.instance(x.cache,e);req(actual==st,"SQL instance changed")
        conn=p.wait_for_sql(lambda db,auto:pyodbc.connect(r2.conn_string(port,pwd,db),autocommit=auto,timeout=10),pyodbc.Error,identity["database"],e,lambda:p.connection_state(st["container_id"]),lambda v:put(x.out/"sql_readiness.json",v))
        c=conn.cursor();c.execute("SET XACT_ABORT ON; SET NOCOUNT ON; SET LOCK_TIMEOUT 30000")
        current=dd.schema_snapshot(aa,c);req(current==schema,"Schema drift from OPT07A")
        req(p.census(c,current,old["counts"])==physical["counts"],"Physical census drift")
        req(p.sources(c,current)==source,"Source census drift")
        print("OPT07B_OPT07A_LIVE_RECONCILIATION_PASS",flush=True)
        inventories_live(c,native)
        national,metrics=monthly(c,x.out);put(x.out/"monthly_reconciliation.json",metrics)
        print("OPT07B_MONTHLY_MOMENTS_PASS",metrics,flush=True)
        result=integration(c,national,x.out);put(x.out/"integration_review.json",result)
        print("OPT07B_CROSS_SOURCE_PASS",result["rows"],flush=True)
        conn.rollback();status="PASS_SEMANTIC_CORE_CANDIDATE_NOT_DELIVERED"
    except (Exception,KeyboardInterrupt) as ex:
        if conn:conn.rollback()
        put(x.out/"error.json",{"type":type(ex).__name__,"error":str(ex),"traceback":traceback.format_exc()})
        print("OPT07B_STOP",type(ex).__name__,str(ex),flush=True)
    finally:
        if conn:conn.close()
        if locked:lock.rmdir()
        put(x.out/"summary.json",{"status":status,"seconds":round(time.perf_counter()-start,3),"persistent_sql_writes":False,"final_db_ready":False,"full_db_modified":False,"historical_boundaries_harmonized":False})
        dest=x.out/"WDS_OPT07B_EVIDENCE.zip"
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(x.out.iterdir()):
                if f.suffix in (".json",".csv"):z.write(f,f.name)
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("OPT07B_EVIDENCE",dest,a.sha(dest),flush=True)
    if status!="PASS_SEMANTIC_CORE_CANDIDATE_NOT_DELIVERED":sys.exit(2)

if __name__=="__main__":main()
