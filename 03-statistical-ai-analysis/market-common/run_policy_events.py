#!/usr/bin/env python3
"""P3-S03: policy/event baseline on pinned analytical extracts, no SQL access."""
import argparse,io,json,subprocess,sys,time,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm
import run_market as m
import run_econometrics as e
import run_extension_2026 as ext
import archive_s01 as s01
import archive_s02b as s02b

IDS=["A03.1","A03.2","A03.3"]
req=m.require
# Dates and amounts below are study/design anchors, not a reconstruction of a daily legal rate series.
# IT cuts also checked against the exact legal event rows in the archived policy ledger.
EVENTS=[
 ("IT_2022_cut","IT","2022-03-22","ST023","excise_cut",-.305,-.305,"IT:22G00032:1.1"),
 ("FR_2022_discount","FR","2022-04-01","ST023","discount",None,None,None),
 ("ES_2022_subsidy","ES","2022-04-01","ST042","subsidy",None,None,None),
 ("DE_2022_cut","DE","2022-06-01","ST020/ST023","excise_cut",None,None,None),
 ("DE_2022_end","DE","2022-09-01","ST020","restoration",None,None,None),
 ("FR_2022_change","FR","2022-09-01","ST020","discount_change",None,None,None),
 ("IT_2023_restore","IT","2023-01-01","Phase 2 SYNTHESIS; restoration boundary","restoration",None,None,None),
 ("ES_2023_end","ES","2023-01-01","ST042; subsidy end","restoration",None,None,None),
 ("IT_2026_cut","IT","2026-03-19","ST005","excise_cut",-.244,-.244,"IT:26G00052:2.1"),
]
COLS=["event_id","country","event_date","date_reference","event_type","petrol_reference_tax_delta_eur_l","diesel_reference_tax_delta_eur_l","legal_event_code"]

def events(data):
    a=pd.DataFrame(EVENTS,columns=COLS);a.event_date=pd.to_datetime(a.event_date)
    ledger=e.load(data,"policy_events")
    for col in ["legal_source_id","legal_snapshot_sha256","legal_url","public_known_date","effective_date"]:
        a[col]=None
    for i,r in a.loc[a.legal_event_code.notna()].iterrows():
        q=ledger.loc[(ledger.source_id=="EVENTS_AND_NEWS__POLICY_TIMELINE")&(ledger.event_code==r.legal_event_code)]
        req(len(q)==1,"Legal anchor not unique "+r.event_id)
        z=q.iloc[0];req(pd.Timestamp(z.effective_date)==r.event_date,"Legal effective-date mismatch "+r.event_id)
        for k,src in [("legal_source_id","source_id"),("legal_snapshot_sha256","source_snapshot_sha256"),("legal_url","event_url"),("public_known_date","public_known_date"),("effective_date","effective_date")]:a.at[i,k]=z[src]
    return a

def folders(out,id):
    p=out/"03-policy-and-events"/id
    for d in ("outputs","outputs/chart_data","figures"):(p/d).mkdir(parents=True,exist_ok=True)
    return p

def daily_data(data,b):
    d=e.load(data,"mimit_national_daily")
    new=pd.read_parquet(io.BytesIO(b["market-common/extensions/2026/outputs/mimit_daily_2026.parquet"]))
    d=pd.concat([d,new],ignore_index=True);d.period_start=pd.to_datetime(d.period_start)
    req(not d.duplicated(["period_start","fuel_family","is_self"]).any(),"Daily panel duplicate")
    return m.selfonly(m.derive(d))

def daily_window(d,event):
    dates=pd.date_range(event-pd.Timedelta(days=28),event+pd.Timedelta(days=27))
    q=d.set_index("period_start").reindex(dates).rename_axis("period_start").reset_index()
    q["relative_day"]=(q.period_start-event).dt.days
    pre=q.loc[q.relative_day.between(-15,-2),"mean_eur_l"]
    req(pre.count()>=12,"Insufficient daily pre-window")
    q["baseline_eur_l"]=pre.mean();q["delta_cent_l"]=(q.mean_eur_l-pre.mean())*100
    return q

def a031(p,data,b,ev):
    d=daily_data(data,b);curves=[];rows=[]
    chosen=ev.loc[ev.event_id.isin(["IT_2022_cut","IT_2023_restore","IT_2026_cut"])]
    m.save(p,"event_registry",chosen)
    for r in chosen.itertuples():
        for fuel,g in d.groupby("fuel_family"):
            q=daily_window(g,r.event_date);q["fuel_family"]=fuel;q["event_id"]=r.event_id;q["event_date"]=r.event_date
            curves.append(q)
            baseline=q.loc[q.relative_day.between(-15,-2),"mean_eur_l"]
            tax=getattr(r,fuel+"_reference_tax_delta_eur_l")
            for lo,hi in [(0,2),(0,6),(7,13),(14,27)]:
                post=q.loc[q.relative_day.between(lo,hi),"mean_eur_l"];n=int(post.count())
                delta=post.mean()-baseline.mean() if n>=int(np.ceil((hi-lo+1)*.8)) else np.nan
                rows.append(dict(event_id=r.event_id,event_date=r.event_date,fuel_family=fuel,pre_from=-15,pre_to=-2,pre_days=int(baseline.count()),post_from=lo,post_to=hi,post_days=n,baseline_eur_l=baseline.mean(),post_eur_l=post.mean(),delta_cent_l=100*delta,reference_tax_delta_eur_l=tax,raw_response_over_reference_tax=delta/tax if pd.notna(tax) else np.nan,interpretation="descriptive before/after; not identified pass-through"))
    v=pd.concat(curves,ignore_index=True);a=pd.DataFrame(rows)
    m.save(p,"daily_event_windows",v);m.save(p,"daily_event_summary",a)
    for id,g in v.groupby("event_id"):
        m.plot(p,"A03_1_daily_"+id,g,"relative_day","delta_cent_l","fuel_family",id+" — relative to pre-period mean","cent/L")
    # Same-source official monthly accounting around the three boundaries.
    mase=e.load(data,"mase_prices");mase=mase.loc[mase.frequency=="month"].copy()
    a=[]
    for r in chosen.itertuples():
        start=r.event_date.to_period("M").to_timestamp();q=mase.loc[mase.period_start.between(start-pd.DateOffset(months=3),start+pd.DateOffset(months=3))].copy()
        q["event_id"]=r.event_id;q["relative_month"]=(q.period_start.dt.year-start.year)*12+q.period_start.dt.month-start.month
        a.append(q)
    m.save(p,"mase_event_components",pd.concat(a,ignore_index=True))
    req(len(rows)==24,"Daily event summary inventory")
    return {"events":3,"legal_cut_anchors_verified":2,"daily_window_rows":len(v),"summary_rows":len(rows),"causal_pass_through_estimated":False,"reference_denominators":"Phase 2 ST023/ST005, not independently reconstructed daily tax rates"}

def first_monday_after(day):
    return day+pd.Timedelta(days=7-day.weekday())

def weekly_gap(eu,r,control,product):
    anchor=first_monday_after(r.event_date);dates=pd.date_range(anchor-pd.Timedelta(weeks=9),anchor+pd.Timedelta(weeks=4),freq="W-MON")
    q=eu.loc[(eu.product_code==product)&eu.geography_code.isin([r.country,control])]
    req(not q.duplicated(["period_start","geography_code"]).any(),"Weekly comparison duplicate")
    q=q.pivot(index="period_start",columns="geography_code",values=["with_tax_eur_l","without_tax_eur_l"]).reindex(dates)
    v=pd.DataFrame({"period_start":dates,"relative_week":np.arange(-9,5)})
    for tag,col in [("gross","with_tax_eur_l"),("net","without_tax_eur_l")]:
        v[tag+"_treated_eur_l"]=q[(col,r.country)].to_numpy();v[tag+"_control_eur_l"]=q[(col,control)].to_numpy()
        v[tag+"_gap_cent_l"]=100*(v[tag+"_treated_eur_l"]-v[tag+"_control_eur_l"])
        pre=v.loc[v.relative_week.between(-9,-2),tag+"_gap_cent_l"];baseline=pre.mean() if pre.count()>=6 else np.nan
        v[tag+"_gap_change_cent_l"]=v[tag+"_gap_cent_l"]-baseline
    v["event_id"]=r.event_id;v["treated"]=r.country;v["control"]=control;v["product_code"]=product
    return v

def a032(p,data,ev):
    eu=e.load(data,"eu_weekly");eu.period_start=pd.to_datetime(eu.period_start)
    req(set(eu.geography_code)=={"IT","DE","FR","ES"},"Country scope")
    curves=[];rows=[]
    chosen=ev.loc[ev.event_id!="FR_2022_change"].copy()
    m.save(p,"event_registry",ev)
    for r in chosen.itertuples():
        anchor=first_monday_after(r.event_date)
        for ctrl in sorted(set(eu.geography_code)-{r.country}):
            overlaps=ev.loc[(ev.country==ctrl)&ev.event_date.between(anchor-pd.Timedelta(weeks=9),anchor+pd.Timedelta(weeks=4))]
            flag=";".join(overlaps.event_id) if len(overlaps) else "none_in_selected_ledger_not_certified_untreated"
            for product in sorted(eu.product_code.unique()):
                v=weekly_gap(eu,r,ctrl,product);v["known_control_transitions"]=flag;curves.append(v)
                for tag in ["gross","net"]:
                    col=tag+"_gap_cent_l";delta_col=tag+"_gap_change_cent_l"
                    pre=v.loc[v.relative_week.between(-9,-2),["relative_week",col]].dropna();post=v.loc[v.relative_week.between(0,3),delta_col]
                    slope=float(np.polyfit(pre.relative_week,pre[col],1)[0]) if len(pre)>=6 else np.nan
                    delta=float(post.mean()) if len(pre)>=6 and post.count()>=3 else np.nan
                    fuel="petrol" if product=="euro95" else "diesel"
                    tax=getattr(r,fuel+"_reference_tax_delta_eur_l")
                    rows.append(dict(event_id=r.event_id,event_date=r.event_date,first_post_monday=anchor,treated=r.country,control=ctrl,product_code=product,price_basis=tag,pre_weeks=len(pre),post_weeks=int(post.count()),pretrend_cent_l_per_week=slope,mean_post_gap_change_cent_l=delta,known_control_transitions=flag,reference_ratio=delta/(100*tax) if tag=="gross" and pd.notna(tax) else np.nan,status="descriptive relative change; donor treatment/exposure unresolved",subsidy_price_basis="as published; no mechanical subsidy subtraction"))
    v=pd.concat(curves,ignore_index=True);a=pd.DataFrame(rows)
    m.save(p,"weekly_event_windows",v);m.save(p,"weekly_event_summary",a)
    for (id,product),g in v.groupby(["event_id","product_code"]):
        m.plot(p,"A03_2_"+id+"_"+product,g,"relative_week","gross_gap_change_cent_l","control",id+" — published gross price gap, "+product,"cent/L")
    req(len(rows)==len(chosen)*3*2*2,"European summary inventory")
    return {"events":len(chosen),"comparison_rows":len(a),"curves":len(curves),"known_overlapping_comparisons":int((a.known_control_transitions!="none_in_selected_ledger_not_certified_untreated").sum()),"causal_did_estimated":False,"synthetic_control_estimated":False,"spain_subsidy_adjusted":False}

def event_panel(data):
    mase=e.load(data,"mase_prices");oil=e.market(e.load(data,"brent_fx_daily"),"month").reset_index()
    s=e.load(data,"sanction_features");o=e.load(data,"opec_features").rename(columns={"available_month":"period_start"})
    base=pd.DataFrame({"period_start":pd.date_range("2019-01-01","2026-10-01",freq="MS")})
    oil=oil[["period_start","eur"]]
    o=o[["period_start","releases_available","first_increase","first_decrease","decisions_first_publication"]]
    req(not o.period_start.duplicated().any(),"OPEC monthly key")
    rows=[]
    for fuel,g in mase.loc[mase.frequency=="month"].groupby("fuel_type"):
        q=base.merge(g[["period_start","net_price_eur_l","source_snapshot_sha256"]],on="period_start",how="left",validate="one_to_one").merge(oil,on="period_start",how="left",validate="one_to_one").merge(o,on="period_start",how="left",validate="one_to_one")
        v=s.loc[s.fuel_type==fuel,["period_start","energy_acts_published_before_month","acts_published_in_month"]].copy()
        # Prior-month energy count is the difference of cumulative counts at adjacent month starts.
        v=v.sort_values("period_start").set_index("period_start").reindex(pd.date_range("2019-01-01","2026-10-01",freq="MS"))
        q=q.merge(v.rename_axis("period_start").reset_index(),on="period_start",how="left",validate="one_to_one")
        q["energy_acts_prior"]=q.energy_acts_published_before_month.diff()
        q["energy_acts_same"]=q.energy_acts_prior.shift(-1)
        req(not (q.energy_acts_prior.dropna()<0).any(),"Sanction cumulative count reversal")
        for c in ["first_increase","first_decrease"]:
            q[c+"_same"]=q[c];q[c+"_prior"]=q[c].shift(1)
        q["d_oil"]=np.log(q.eur.where(q.eur>0)).diff();q["d_net"]=np.log(q.net_price_eur_l.where(q.net_price_eur_l>0)).diff()
        q["fuel_family"]=fuel;rows.append(q)
    v=pd.concat(rows,ignore_index=True);req(len(v)==188,"Monthly event panel")
    return v

def a033(p,data):
    v=event_panel(data);m.save(p,"monthly_event_panel",v);v.to_parquet(p/"outputs"/"monthly_event_panel.parquet",index=False)
    rows=[];diag=[];skip=[]
    for fuel,g in v.groupby("fuel_family"):
        g=g.sort_values("period_start").reset_index(drop=True)
        for target in ["d_oil","d_net"]:
            for timing in ["same","prior"]:
                fs=["energy_acts_"+timing,"first_increase_"+timing,"first_decrease_"+timing]
                g["target_lag1"]=g[target].shift(1)
                terms=fs+["target_lag1"]+(["d_oil"] if target=="d_net" else [])
                q=g[[target]+terms].dropna();n=len(q);labels=["const"]+terms
                meta=dict(analysis_id="A03.3",model_id=target+"_"+timing,target=target,fuel_family=fuel,timing=timing,n_obs=n,method="OLS_calendar_HAC",window="2019–2026-10",unit="log-change per unit of regressor",status="exploratory association")
                X=sm.add_constant(q[terms],has_constant="add").to_numpy(float)
                if n<max(30,4*len(labels)) or np.linalg.matrix_rank(X)<len(labels):
                    skip.append({**meta,"reason":"insufficient sample or rank deficiency"});continue
                fit=sm.OLS(q[target].to_numpy(float),X).fit();cov=ext.calendar_cov(X,np.asarray(fit.resid),q.index.to_numpy(int),len(g),3)
                for term in labels:
                    rows.append({**meta,"term":term,**ext.contrast(np.asarray(fit.params),cov,n,labels,{term:1})})
                diag.append({**meta,"r_squared":fit.rsquared,"sample_start":g.loc[q.index,"period_start"].min(),"sample_end":g.loc[q.index,"period_start"].max(),"condition_number":fit.condition_number})
    # Brent target is the same series for both fuels: report once in coefficient and diagnostic tables.
    # Sanction feature counts must also coincide across fuel rows before deduplication.
    check=v.pivot(index="period_start",columns="fuel_family",values="energy_acts_published_before_month")
    req((check.iloc[:,0].eq(check.iloc[:,1])|(check.iloc[:,0].isna()&check.iloc[:,1].isna())).all(),"Sanction count differs by fuel")
    a=pd.DataFrame(rows);d=pd.DataFrame(diag)
    req(not d.empty,"No event models")
    for frame in [a,d]:
        frame.drop(frame.index[(frame.target=="d_oil")&(frame.fuel_family!="petrol")],inplace=True)
        frame.loc[frame.target=="d_oil","fuel_family"]="common"
    m.save(p,"coefficients",a);m.save(p,"diagnostics",d);m.save(p,"skipped_models",pd.DataFrame(skip) if skip else pd.DataFrame(columns=["reason"]))
    common=v.loc[v.fuel_family=="petrol"].copy()
    m.plot(p,"A03_3_brent",common,"period_start","d_oil",None,"Monthly Brent EUR log changes","log change")
    m.plot(p,"A03_3_sanctions",common,"period_start","energy_acts_prior",None,"Energy-related acts published in preceding month","act count")
    q=common.melt(id_vars=["period_start"],value_vars=["first_increase","first_decrease"],var_name="decision_type",value_name="count")
    m.plot(p,"A03_3_opec",q,"period_start","count","decision_type","OPEC first-publication increase/decrease decisions","decision count")
    m.plot(p,"A03_3_net_price",v,"period_start","d_net","fuel_family","Italian monthly pre-tax price log changes","log change")
    return {"panel_rows":len(v),"estimated_distinct_models":len(d),"skipped_model_attempts":len(skip),"monthly_features":True,"event_level_opec_windows":False,"energy_count_scope":"certified view base energy provision count; not all legal restrictions or by-reference provisions","same_month_explanatory_only":True,"causal_effect_estimated":False}

def selftest():
    req(first_monday_after(pd.Timestamp("2022-03-22"))==pd.Timestamp("2022-03-28"),"Weekly alignment")
    req(first_monday_after(pd.Timestamp("2022-03-28"))==pd.Timestamp("2022-04-04"),"Strict post Monday")
    x=pd.DataFrame({"period_start":pd.date_range("2022-02-22","2022-04-18"),"mean_eur_l":[2.]*28+[1.7]*28})
    q=daily_window(x,pd.Timestamp("2022-03-22"));req(abs(q.loc[q.relative_day==0,"delta_cent_l"].iloc[0]+30)<1e-10,"Daily effect fixture")
    print("P3_S03_SELF_TEST_PASS",flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--s01",type=Path);ap.add_argument("--s02b",type=Path);ap.add_argument("--out",type=Path);ap.add_argument("--self-test",action="store_true");x=ap.parse_args();selftest()
    if x.self_test:return
    req(x.s01 and x.s02b and x.out,"Required paths")
    out=x.out.resolve();req(not out.exists() and not out.is_relative_to(m.ROOT),"New external output");out.mkdir(parents=True)
    import importlib.metadata as md
    meta={"commit":subprocess.check_output(["git","-C",str(m.ROOT),"rev-parse","HEAD"],text=True).strip(),"backup_sha256":m.BACKUP,"s01_archive_sha256":s01.PIN,"s02b_archive_sha256":s02b.PIN,"packages":{k:md.version(k) for k in ["pandas","numpy","pyarrow","matplotlib","statsmodels","scipy"]},"scientific_review_pending":True}
    status={};start=time.perf_counter()
    try:
        data=s01.verify(x.s01);b=s02b.verify(x.s02b);ev=events(data)
        for id,fn,args in [("A03.1",a031,(data,b,ev)),("A03.2",a032,(data,ev)),("A03.3",a033,(data,))]:
            p=folders(out,id)
            try:
                qa=fn(p,*args);e.manifest(p,id,qa,meta,"RUN_PASS");status[id]="RUN_PASS";print("ANALYSIS_RUN_PASS",id,qa,flush=True)
            except Exception as ex:
                e.manifest(p,id,{"error":type(ex).__name__,"detail":str(ex)[:1000]},meta,"PARTIAL");status[id]="PARTIAL";print("ANALYSIS_PARTIAL",id,str(ex)[:300],flush=True)
    except Exception as ex:
        e.dump(out/"error.json",{"type":type(ex).__name__,"detail":str(ex)[:1500]});print("P3_S03_STOP",type(ex).__name__,str(ex)[:300],flush=True)
    finally:
        ok=all(status.get(k)=="RUN_PASS" for k in IDS)
        e.dump(out/"summary.json",{**meta,"status":"RUN_PASS" if ok else "PARTIAL","analyses":status,"seconds":round(time.perf_counter()-start,3),"png_figures":len(list(out.rglob("*.png"))),"chart_csv":len(list(out.glob("**/chart_data/*.csv"))),"research_tables_modified":False})
        dest=out.parent/(out.name+"_EVIDENCE.zip")
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.rglob("*")):
                if f.is_file():z.write(f,f.relative_to(out).as_posix())
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("P3_S03_EVIDENCE",dest,m.sha(dest),flush=True)
    if not ok:sys.exit(2)
if __name__=="__main__":main()
