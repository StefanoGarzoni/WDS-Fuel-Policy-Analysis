#!/usr/bin/env python3
"""P3-S05: focused market extensions; no mutation, no new source acquisition."""
import argparse,hashlib,io,json,subprocess,sys,time,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import classification_report,confusion_matrix
from threadpoolctl import threadpool_limits
import run_market as m
import run_econometrics as e
import run_extension_2026 as ext
import archive_s01 as s01
import archive_s03 as s03
import archive_s04 as s04
req=m.require
SEED=42
PATHS={
 "A02.4":"02-price-determinants/A02.4",
 "A03.1":"03-policy-and-events/A03.1/extensions/policy-robustness",
 "A03.2":"03-policy-and-events/A03.2/extensions/policy-robustness",
 "A03.3":"03-policy-and-events/A03.3/extensions/opec-event-windows",
 "A03.4":"03-policy-and-events/A03.4"
}
def folder(out,id):
    p=out/PATHS[id]
    for d in ("queries","outputs","outputs/chart_data","figures"):
        (p/d).mkdir(parents=True,exist_ok=True)
    return p
def csvzip(z,path):return pd.read_csv(io.BytesIO(z[path]))
def avg(s,min_n):
    return float(s.mean()) if s.count()>=min_n else np.nan

def daily_robust(p,z):
    d=csvzip(z,"03-policy-and-events/A03.1/outputs/daily_event_windows.csv")
    req(len(d)==336 and not d.duplicated(["event_id","fuel_family","relative_day"]).any(),"Daily input keys")
    rows=[]
    for (event,fuel),g in d.groupby(["event_id","fuel_family"]):
        for lo,hi in [(-28,-2),(-15,-2),(-8,-2)]:
            pre=g.loc[g.relative_day.between(lo,hi),"mean_eur_l"]
            for a,b in [(0,2),(0,6),(7,13),(14,27)]:
                post=g.loc[g.relative_day.between(a,b),"mean_eur_l"]
                ok=pre.count()>=int(np.ceil((hi-lo+1)*.8)) and post.count()>=int(np.ceil((b-a+1)*.8))
                for estimator in ["mean","median"]:
                    val=(getattr(post,estimator)()-getattr(pre,estimator)())*100 if ok else np.nan
                    rows.append(dict(event_id=event,fuel_family=fuel,pre_start=lo,pre_end=hi,post_start=a,post_end=b,pre_n=int(pre.count()),post_n=int(post.count()),estimator=estimator,delta_cent_l=val,coverage_pass=bool(ok)))
    a=pd.DataFrame(rows);m.save(p,"daily_window_sensitivity",a)
    q=a.loc[(a.post_start==0)&(a.post_end==6)&(a.estimator=="mean")].copy()
    for event,g in q.groupby("event_id"):
        m.plot(p,"A03_1_robust_"+event,g,"pre_start","delta_cent_l","fuel_family",event+" — first seven days, alternative baselines","cent/L")
    return {"rows":len(a),"coverage_pass":int(a.coverage_pass.sum()),"events":3,"causal_effect_estimated":False}

def weekly_robust(p,z):
    d=csvzip(z,"03-policy-and-events/A03.2/outputs/weekly_event_windows.csv")
    keys=["event_id","treated","control","product_code"]
    req(len(d)==672 and not d.duplicated(keys+["relative_week"]).any(),"Weekly input keys")
    rows=[];curves=[]
    for kk,g in d.groupby(keys):
        meta=dict(zip(keys,kk));flag=g.known_control_transitions.iloc[0]
        g=g.copy().sort_values("relative_week")
        # Use the same observed dates for all components.
        valid=g[["gross_gap_cent_l","net_gap_cent_l"]].notna().all(axis=1)
        g.loc[~valid,["gross_gap_cent_l","net_gap_cent_l"]]=np.nan
        g["tax_gap_cent_l"]=g.gross_gap_cent_l-g.net_gap_cent_l
        for lo,hi in [(-9,-2),(-5,-2)]:
            pre=g.loc[g.relative_week.between(lo,hi)].dropna(subset=["gross_gap_cent_l","net_gap_cent_l"])
            post=g.loc[g.relative_week.between(0,3)].dropna(subset=["gross_gap_cent_l","net_gap_cent_l"])
            ok=len(pre)>=int(np.ceil(.75*(hi-lo+1))) and len(post)>=3
            vals={}
            for basis in ["gross","net","tax"]:
                col=basis+"_gap_cent_l"
                raw=post[col].mean()-pre[col].mean() if ok else np.nan
                slope,intercept=np.polyfit(pre.relative_week,pre[col],1) if ok else (np.nan,np.nan)
                adj=float((post[col]-(intercept+slope*post.relative_week)).mean()) if ok else np.nan
                vals[basis]=(raw,adj)
                rows.append({**meta,"known_control_transitions":flag,"pre_start":lo,"pre_end":hi,"pre_n":len(pre),"post_n":len(post),"basis":basis,"raw_delta_cent_l":raw,"pretrend_slope_cent_l_week":slope,"trend_extrapolated_residual_cent_l":adj,"coverage_pass":bool(ok),"interpretation":"descriptive; pretrend extrapolation not causal"})
                if lo==-9:
                    q=g[["period_start","relative_week",col]].copy().rename(columns={col:"gap_cent_l"})
                    q["baseline_centered_cent_l"]=q.gap_cent_l-pre[col].mean() if ok else np.nan
                    q["trend_residual_cent_l"]=q.gap_cent_l-(intercept+slope*q.relative_week)
                    q["basis"]=basis
                    for k,v in meta.items():q[k]=v
                    q["known_control_transitions"]=flag;curves.append(q)
            if ok:
                req(abs(vals["gross"][0]-vals["net"][0]-vals["tax"][0])<1e-8,"Tax accounting")
                req(abs(vals["gross"][1]-vals["net"][1]-vals["tax"][1])<1e-8,"Trend accounting")
    a=pd.DataFrame(rows);v=pd.concat(curves,ignore_index=True);m.save(p,"weekly_gap_sensitivity",a);m.save(p,"weekly_gap_components",v)
    for (event,product),g in v.loc[(v.treated=="IT")&(v.basis=="gross")].groupby(["event_id","product_code"]):
        m.plot(p,"A03_2_robust_"+event+"_"+product,g,"relative_week","trend_residual_cent_l","control",event+" "+product+" — gap relative to extrapolated pretrend","cent/L")
    return {"rows":len(a),"curves":len(curves),"coverage_pass":int(a.coverage_pass.sum()),"accounting_identity_checked":True,"causal_effect_estimated":False}

QUOTE_SQL="""
SELECT observation_id,source_id,source_snapshot_sha256,source_archive_sha256,
 dataset,series,product,market,service,network,measure_basis,delivery_basis,
 frequency,period_start,period_end,unit,value,source_url,publication_vintage,pdf_page,locator,corpus
FROM wds.v_fuel_market_all_reported
WHERE frequency='M' AND unit='EUR/L' AND product IN ('petrol','diesel')
 AND series IN ('MIMIT_MONTHLY_CIF_MED','MIMIT_QUARTERLY_CIF_MED','FIGISC_MONTHLY_CIF_MED_COMPONENT',
 'MIMIT_MONTHLY_THEORETICAL_MARGIN','MIMIT_QUARTERLY_THEORETICAL_MARGIN','FIGISC_MONTHLY_GROSS_MARGIN')
 AND period_start >= '20190101' AND period_start < '20261101'
ORDER BY source_id,series,product,period_start,observation_id
"""
DIMS=["source_id","dataset","series","product","market","service","network","measure_basis","delivery_basis","frequency","unit"]
def quote_analysis(p,conn,data):
    r=m.extract(conn,p,"reported_monthly_cells",QUOTE_SQL,["observation_id"])
    r.period_end=pd.to_datetime(r.period_end);r.period_start=pd.to_datetime(r.period_start)
    req(set(r.dataset)=={"wholesale","margin"} and set(r["product"])=={"petrol","diesel"},"Reported components scope")
    req((r.period_start.dt.to_period("M")==r.period_end.dt.to_period("M")).all(),"Monthly cell crosses month boundary")
    req((r.period_start.dt.day==1).all(),"Monthly start not first day")
    req(r[DIMS+["value"]].notna().all().all(),"Missing semantic dimension")
    # Keep all native dimensions; do not merge sources or service/market definitions.
    k=DIMS+["period_start","period_end"]
    v=r.groupby(k,dropna=False,as_index=False).agg(evidence_count=("value","size"),minimum=("value","min"),maximum=("value","max"))
    v["agreed_value"]=v.minimum.where(v.minimum==v.maximum)
    v["series_key"]=v[DIMS].apply(lambda x:hashlib.sha256(json.dumps(x.tolist(),ensure_ascii=False).encode()).hexdigest()[:16],axis=1)
    req(not v.duplicated(["series_key","period_start","period_end"]).any(),"Series keys")
    m.save(p,"native_monthly_agreement",v)
    inventory=v.groupby(DIMS+["series_key"],as_index=False).agg(months=("period_start","nunique"),agreed_months=("agreed_value","count"),first=("period_start","min"),last=("period_start","max"),source_cells=("evidence_count","sum"))
    m.save(p,"series_inventory",inventory)
    mase=e.load(data,"mase_prices");mase=mase.loc[mase.frequency=="month"].copy()
    br=e.market(e.load(data,"brent_fx_daily"),"month")
    dates=pd.date_range("2019-01-01","2026-10-01",freq="MS")
    coeff=[];diag=[];skip=[];panels=[]
    for key,g in v.loc[v.dataset=="wholesale"].groupby("series_key"):
        info={x:g[x].iloc[0] for x in DIMS+["series_key"]}
        if g.period_start.duplicated().any():
            skip.append({**info,"reason":"multiple source month-end definitions"});continue
        fuel=info["product"]
        price=mase.loc[mase.fuel_type==fuel,["period_start","net_price_eur_l"]].set_index("period_start").reindex(dates)
        q=price.join(br[["eur"]]).join(g.set_index("period_start")[["agreed_value"]])
        for col,new in [("net_price_eur_l","d_net"),("eur","d_oil"),("agreed_value","d_quote")]:
            q[new]=np.log(q[col].where(q[col]>0)).diff()
        q["d_net_l1"]=q.d_net.shift(1)
        q=q.rename_axis("period_start").reset_index()
        for x,y in info.items():q[x]=y
        panels.append(q)
        f0=["d_oil","d_net_l1"];f1=f0+["d_quote"]
        s=q[["period_start","d_net"]+f1].dropna()
        if len(s)<36:skip.append({**info,"reason":"fewer than 36 common complete months","n_obs":len(s)});continue
        for name,features in [("brent_base",f0),("brent_plus_refined",f1)]:
            X=sm.add_constant(s[features],has_constant="add").to_numpy(float)
            if np.linalg.matrix_rank(X)!=X.shape[1]:
                skip.append({**info,"reason":"rank deficiency","model_id":name});continue
            fit=sm.OLS(s.d_net.to_numpy(float),X).fit();labels=["const"]+features
            cov=ext.calendar_cov(X,np.asarray(fit.resid),s.index.to_numpy(int),len(q),3)
            meta={**info,"analysis_id":"A02.4","model_id":name,"target":"monthly MASE pre-tax log change","n_obs":len(s),"method":"OLS calendar HAC(3)","unit":"log-point/log-point","window":"2019–2026-10","status":"associative"}
            for term in labels:
                coeff.append({**meta,"term":term,**ext.contrast(np.asarray(fit.params),cov,len(s),labels,{term:1})})
            diag.append({**meta,"r_squared":fit.rsquared,"adjusted_r_squared":fit.rsquared_adj,"condition_number":fit.condition_number,"sample_start":s.period_start.min(),"sample_end":s.period_start.max()})
    m.save(p,"coefficients",pd.DataFrame(coeff) if coeff else pd.DataFrame(columns=["status"]))
    m.save(p,"diagnostics",pd.DataFrame(diag) if diag else pd.DataFrame(columns=["status"]))
    m.save(p,"skipped_models",pd.DataFrame(skip) if skip else pd.DataFrame(columns=["reason"]))
    if panels:pd.concat(panels,ignore_index=True).to_parquet(p/"outputs"/"monthly_quote_panels.parquet",index=False)
    if diag:
        d=pd.DataFrame(diag)
        comp=d.pivot(index=["series_key","product","series"],columns="model_id",values="adjusted_r_squared").reset_index()
        if {"brent_base","brent_plus_refined"}<=set(comp.columns):
            comp["delta_adjusted_r2"]=comp.brent_plus_refined-comp.brent_base
            m.save(p,"incremental_fit",comp)
    keep=inventory.loc[inventory.agreed_months>=18,"series_key"]
    for (kind,fuel),g in v.loc[v.series_key.isin(keep)].groupby(["dataset","product"]):
        g=g.copy();g["label"]=g.series+" "+g["service"]+" "+g.series_key.str[:6]
        m.plot(p,"A02_4_"+kind+"_"+fuel,g,"period_start","agreed_value","label",kind+" — native EUR/L series, "+fuel,"EUR/L")
    return {"source_cells":len(r),"native_series":len(inventory),"conflict_month_groups":int(v.agreed_value.isna().sum()),"model_count":len(diag),"skipped_model_attempts":len(skip),"same_sample_within_model_pair":True,"margin_not_independent_predictor":True,"supply_regression_not_included":True}

OPEC_SQL="""
SELECT d.source_id,d.release_key,d.decision_index,d.decision_type,d.published_date,d.available_from_date,
 d.quantity_value,d.unit_text,d.effective_from,e.source_snapshot_sha256,e.url,e.attribution
FROM wds.v_opec_decisions_first_publication d
JOIN wds.market_events e ON e.source_id=d.source_id AND e.release_key=d.release_key
WHERE d.certifiable=1 AND d.is_first_publication=1
 AND d.available_from_date >= '20190101' AND d.available_from_date < '20261201'
ORDER BY d.available_from_date,d.release_key,d.decision_index
"""
def opec_windows(p,conn,data):
    r=m.extract(conn,p,"certified_first_decisions",OPEC_SQL,["source_id","release_key","decision_index"])
    r.published_date=pd.to_datetime(r.published_date)
    req((r.available_from_date==r.published_date+pd.Timedelta(days=1)).all(),"OPEC availability date")
    q=e.load(data,"brent_fx_daily").dropna(subset=["brent_usd_per_barrel"]).sort_values("observation_date")
    req(not q.observation_date.duplicated().any() and (q.brent_usd_per_barrel>0).all(),"Brent observation keys")
    dates=pd.DatetimeIndex(q.observation_date);price=q.brent_usd_per_barrel.to_numpy(float)
    rr=r.copy();rr["anchor_index"]=dates.searchsorted(rr.available_from_date)
    events=[];curves=[];summary=[]
    for ix,g in rr.groupby("anchor_index"):
        ix=int(ix);typ=set(g.decision_type);direction="mixed" if {"increase","decrease"}<=typ else "increase" if "increase" in typ else "decrease" if "decrease" in typ else "other"
        covered=ix>=5 and ix+5<len(dates) and (dates[ix]-g.available_from_date.min()).days<=5 if ix<len(dates) else False
        overlap=bool(((rr.anchor_index-ix).abs().between(1,10)).any())
        rec={"anchor_index":ix,"anchor_quote_date":dates[ix] if ix<len(dates) else pd.NaT,"direction":direction,"decision_count":len(g),"release_count":g.release_key.nunique(),"first_available_date":g.available_from_date.min(),"last_available_date":g.available_from_date.max(),"has_other_decision_types":bool(typ-{"increase","decrease"}),"overlapping_window":overlap,"coverage_pass":bool(covered),"included_directional_isolated":bool(covered and not overlap and direction in ["increase","decrease"])}
        events.append(rec)
        if not covered:continue
        for lag in range(-5,6):
            curves.append({**rec,"relative_quote":lag,"quote_date":dates[ix+lag],"return_from_pre_event_log_pp":100*np.log(price[ix+lag]/price[ix-1])})
    a=pd.DataFrame(events);m.save(p,"event_anchor_registry",a)
    v=pd.DataFrame(curves);req(not v.empty,"No covered OPEC windows");m.save(p,"all_event_windows",v)
    # Exclude overlapping +/-5 quote-session windows and mixed directions.
    eligible=v.loc[v.included_directional_isolated]
    if len(eligible):
        g=eligible.groupby(["direction","relative_quote"],as_index=False).agg(mean_log_pp=("return_from_pre_event_log_pp","mean"),median_log_pp=("return_from_pre_event_log_pp","median"),n_events=("anchor_index","nunique"))
        m.save(p,"isolated_directional_returns",g)
        m.plot(p,"A03_3_opec_isolated",g,"relative_quote","mean_log_pp","direction","OPEC first decisions — isolated observed quote windows","100 × log return")
    else:m.save(p,"isolated_directional_returns",pd.DataFrame(columns=["direction","relative_quote","mean_log_pp","median_log_pp","n_events"]))
    return {"certified_first_decisions":len(r),"quote_anchors":len(a),"covered_anchors":int(a.coverage_pass.sum()),"overlap_flagged_anchors":int(a.overlapping_window.sum()),"isolated_directional_anchors":int(a.included_directional_isolated.sum()),"coverage_is_snapshot_only":True,"event_returns_not_abnormal_or_causal":True}

PRESS_SQL="""
SELECT n.source_id,n.source_snapshot_sha256,n.item_url,n.title,n.body_text,n.published_date,n.available_from_date,
 r.rule_version,r.rule_file_sha256,r.relevance_class,r.owner_review
FROM wds.news_events n JOIN wds.news_event_relevance r
 ON r.source_id=n.source_id AND r.source_snapshot_sha256=n.source_snapshot_sha256 AND r.item_url=n.item_url
WHERE n.source_id='EVENTS_AND_NEWS__OFFICIAL_PRESS' AND n.modified_at_source IS NULL
 AND r.is_adopted_rule=1 AND r.rule_version='relevance_rules_v2'
ORDER BY n.published_date,n.item_url
"""
def press(p,conn):
    # Keep text transient: exact content fingerprints and source URLs are exported, not whole bodies.
    (p/"queries"/"press_certified.sql").write_text(PRESS_SQL.strip()+"\n",encoding="utf-8")
    cur=conn.cursor();cur.execute(PRESS_SQL);d=pd.DataFrame.from_records([tuple(r) for r in cur.fetchall()],columns=[c[0] for c in cur.description])
    expected={"fuel":62,"energy":38,"not_relevant":1669}
    req(len(d)==1769 and d.relevance_class.value_counts().to_dict()==expected and not d.item_url.duplicated().any(),"Certified press scope")
    d.published_date=pd.to_datetime(d.published_date);d.available_from_date=pd.to_datetime(d.available_from_date)
    req((d.available_from_date==d.published_date+pd.Timedelta(days=1)).all(),"Press timing")
    req(d[["title","body_text"]].notna().all().all(),"Text missing")
    d["body_sha256"]=d.body_text.map(lambda x:hashlib.sha256(x.encode("utf-8")).hexdigest())
    d["split"]=np.where(d.published_date<"2025-01-01","train","test")
    d["text"]=d.title+"\n"+d.body_text
    train=d.loc[d.split=="train"];test=d.loc[d.split=="test"].copy()
    labels=sorted(expected)
    req(set(train.relevance_class)==set(test.relevance_class)==set(labels),"Class split coverage")
    fit=make_pipeline(TfidfVectorizer(lowercase=True,strip_accents="unicode",ngram_range=(1,2),min_df=2,max_features=20000,sublinear_tf=True),LogisticRegression(C=1.,class_weight="balanced",max_iter=1500,random_state=SEED))
    fit.fit(train.text,train.relevance_class)
    pred=fit.predict(test.text);base=np.repeat(train.relevance_class.value_counts().idxmax(),len(test))
    reports=[];cms=[];preds=[]
    keep=["source_id","source_snapshot_sha256","item_url","title","published_date","available_from_date","rule_version","rule_file_sha256","relevance_class","owner_review","body_sha256","split"]
    m.save(p,"certified_item_index",d[keep])
    for name,yhat in [("majority_rule_label",base),("tfidf_logistic",pred)]:
        rep=classification_report(test.relevance_class,yhat,labels=labels,output_dict=True,zero_division=0)
        for label in labels+["macro avg","weighted avg"]:
            reports.append({"model":name,"class":label,**rep[label]})
        cm=confusion_matrix(test.relevance_class,yhat,labels=labels)
        for i,a in enumerate(labels):
            for j,b in enumerate(labels):cms.append({"model":name,"rule_label":a,"predicted_label":b,"count":int(cm[i,j])})
        q=test[keep].copy();q["model"]=name;q["prediction"]=yhat;q["agreement"]=q.relevance_class==q.prediction;preds.append(q)
    m.save(p,"classification_metrics",pd.DataFrame(reports));m.save(p,"confusion_matrix",pd.DataFrame(cms));m.save(p,"test_predictions",pd.concat(preds,ignore_index=True))
    test["prediction"]=pred
    # Fixed stratified sample for a subsequent independent reading; no human labels fabricated.
    review=pd.concat([g.sample(n=min(10,len(g)),random_state=SEED) for _,g in test.groupby("relevance_class")],ignore_index=True)
    review=review[keep+["prediction"]].copy();review["independent_review_label"]="";review["review_note"]=""
    m.save(p,"review_sample",review)
    d["month"]=d.published_date.dt.to_period("M").dt.to_timestamp()
    counts=d.groupby(["month","relevance_class"],as_index=False).size().rename(columns={"size":"count"})
    # Full covered archive months only; explicit observed zero for class with no items.
    months=pd.date_range(d.published_date.min().to_period("M").to_timestamp(),d.published_date.max().to_period("M").to_timestamp(),freq="MS")
    counts=counts.set_index(["month","relevance_class"]).reindex(pd.MultiIndex.from_product([months,labels],names=["month","relevance_class"]),fill_value=0).reset_index()
    counts["partial_boundary_month"]=counts.month.isin([months[0],months[-1]])
    m.save(p,"monthly_topic_counts",counts)
    m.plot(p,"A03_4_topics",counts.loc[(~counts.partial_boundary_month)&(counts.relevance_class!="not_relevant")],"month","count","relevance_class","MIMIT adopted rule topics — complete archive months","item count")
    mm=pd.DataFrame(reports);m.plot(p,"A03_4_macro_f1",mm.loc[mm["class"]=="macro avg"],"model","f1-score",None,"Rule-label agreement: held-out macro F1","F1","bar")
    return {"certified_items":len(d),"rule_counts":expected,"train_items":len(train),"test_items":len(test),"review_sample":len(review),"human_ground_truth":False,"independent_sample_review_pending":True,"metric_target":"agreement with adopted rule, not semantic validity"}

def selftest():
    # Verify accounting and the no-overlap anchor rule on deterministic fixtures.
    a=np.array([1.,2.,3.,4.]);b=np.array([.5,1.,1.5,2.]);req(abs((a[2:].mean()-a[:2].mean())-(b[2:].mean()-b[:2].mean())-((a-b)[2:].mean()-(a-b)[:2].mean()))<1e-12,"Accounting fixture")
    ix=np.array([10,20,31]);req(((np.abs(ix-10)>=1)&(np.abs(ix-10)<=10)).any(),"Overlap fixture")
    print("P3_S05_SELF_TEST_PASS",flush=True)

def main():
    ap=argparse.ArgumentParser()
    for arg in ["s01","s03","s04","restore-work","out"]:ap.add_argument("--"+arg,type=Path)
    ap.add_argument("--self-test",action="store_true");x=ap.parse_args();selftest()
    if x.self_test:return
    req(all([x.s01,x.s03,x.s04,x.restore_work,x.out]),"Required paths")
    out=x.out.resolve();req(not out.exists() and not out.is_relative_to(m.ROOT),"New external output");out.mkdir(parents=True)
    import importlib.metadata as md
    meta={"commit":subprocess.check_output(["git","-C",str(m.ROOT),"rev-parse","HEAD"],text=True).strip(),"backup_sha256":m.BACKUP,"s01_archive_sha256":s01.PIN,"s03_archive_sha256":s03.PIN,"s04_archive_sha256":s04.PIN,"seed":SEED,"packages":{k:md.version(k) for k in ["pandas","numpy","pyarrow","matplotlib","statsmodels","scipy","scikit-learn","pyodbc"]},"scientific_review_pending":True}
    status={};start=time.perf_counter();conn=None
    def run(id,fn,*args):
        p=folder(out,id)
        try:
            qa=fn(p,*args);e.manifest(p,id,qa,meta,"RUN_PASS");status[id]="RUN_PASS";print("ANALYSIS_RUN_PASS",id,qa,flush=True)
        except Exception as ex:
            detail=m.safe_sql_codes(ex) if type(ex).__module__.startswith("pyodbc") else str(ex)[:800]
            e.manifest(p,id,{"error":type(ex).__name__,"detail":detail},meta,"PARTIAL");status[id]="PARTIAL";print("ANALYSIS_PARTIAL",id,detail,flush=True)
    try:
        data=s01.verify(x.s01);z=s03.verify(x.s03);s04.verify(x.s04)
        with threadpool_limits(limits=1):
            run("A03.1",daily_robust,z);run("A03.2",weekly_robust,z)
            conn=ext.read_only(x.restore_work)
            run("A02.4",quote_analysis,conn,data);run("A03.3",opec_windows,conn,data);run("A03.4",press,conn)
    except Exception as ex:
        detail=m.safe_sql_codes(ex) if type(ex).__module__.startswith("pyodbc") else str(ex)[:1000]
        e.dump(out/"error.json",{"type":type(ex).__name__,"detail":detail});print("P3_S05_STOP",type(ex).__name__,detail,flush=True)
    finally:
        if conn:conn.close()
        ok=all(status.get(k)=="RUN_PASS" for k in PATHS)
        e.dump(out/"summary.json",{**meta,"status":"RUN_PASS" if ok else "PARTIAL","analyses":status,"seconds":round(time.perf_counter()-start,3),"png_figures":len(list(out.rglob("*.png"))),"chart_csv":len(list(out.glob("**/chart_data/*.csv"))),"research_tables_modified":False})
        dest=out.parent/(out.name+"_EVIDENCE.zip")
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.rglob("*")):
                if f.is_file():z.write(f,f.relative_to(out).as_posix())
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("P3_S05_EVIDENCE",dest,m.sha(dest),flush=True)
    if not ok:sys.exit(2)
if __name__=="__main__":main()
