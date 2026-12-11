#!/usr/bin/env python3
"""P3-S04: chronological held-out explanatory price benchmark and grouped XAI."""
import argparse,io,json,math,subprocess,sys,time,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor,GradientBoostingRegressor
from sklearn.linear_model import LinearRegression,Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score
from threadpoolctl import threadpool_limits
import run_market as m
import run_econometrics as e
import archive_s02b as s02b
import archive_s03 as s03
SEED=42
IDS=["A06.3","A06.4"]
EVENT_COLS=["energy_acts_prior","first_increase_prior","first_decrease_prior"]
GRID={
 "linear":[{}],
 "ridge":[{"alpha":a} for a in [.1,1.,10.,100.]],
 "random_forest":[{"max_depth":d,"min_samples_leaf":l} for d in [2,4] for l in [3,6]],
 "gradient_boosting":[{"max_depth":d,"n_estimators":n} for d in [1,2] for n in [40,80]],
 "zero_change":[{}],"persistence":[{}]
}
LEARNED=["linear","ridge","random_forest","gradient_boosting"]
req=m.require

def folder(out,id):
    p=out/"06-machine-learning/market"/id
    for d in ("outputs","outputs/chart_data","figures"):(p/d).mkdir(parents=True,exist_ok=True)
    return p

def load_panel(b,c):
    v=pd.read_parquet(io.BytesIO(b["02-price-determinants/A02.1/extensions/2026/outputs/market_panel.parquet"]))
    v.period_start=pd.to_datetime(v.period_start)
    v=v.loc[(v.period_start>="2019-01-01")&(((v.frequency=="month")&(v.period_start<"2026-11-01"))|((v.frequency=="week")&(v.period_start<"2026-11-17")))].copy()
    a=pd.read_csv(io.BytesIO(c["03-policy-and-events/A03.3/outputs/monthly_event_panel.csv"]),parse_dates=["period_start"])
    a=a.rename(columns={"fuel_family":"fuel","net_price_eur_l":"event_net_price"})
    req(not a.duplicated(["period_start","fuel"]).any(),"Monthly event keys")
    mo=v.loc[v.frequency=="month"].merge(a[["period_start","fuel","event_net_price"]+EVENT_COLS],on=["period_start","fuel"],how="left",validate="one_to_one")
    match=mo.dropna(subset=["price","event_net_price"])
    req(len(match)==188 and np.allclose(match.price,match.event_net_price,rtol=0,atol=1e-10),"MASE event price identity")
    v=pd.concat([mo,v.loc[v.frequency=="week"]],ignore_index=True)
    req(not v.duplicated(["source","frequency","country","fuel","period_start"]).any(),"ML panel keys")
    return v

def groups(freq):
    k=3 if freq=="month" else 4
    g={"oil_usd":["d_usd_L"+str(i) for i in range(k+1)],
       "fx":["d_fx_L"+str(i) for i in range(k+1)],
       "price_dynamics":["d_price_L1"]}
    if freq=="month":g["prior_events"]=EVENT_COLS
    return g

def factory(name,cfg):
    if name=="linear":return make_pipeline(StandardScaler(),LinearRegression())
    if name=="ridge":return make_pipeline(StandardScaler(),Ridge(**cfg))
    if name=="random_forest":return RandomForestRegressor(n_estimators=100,random_state=SEED,n_jobs=1,**cfg)
    if name=="gradient_boosting":return GradientBoostingRegressor(learning_rate=.05,loss="squared_error",random_state=SEED,min_samples_leaf=3,**cfg)
    raise ValueError(name)

def predict_fit(name,cfg,train,test,features):
    if name=="zero_change":return np.zeros(len(test)),None
    if name=="persistence":return test.d_price_L1.to_numpy(float),None
    model=factory(name,cfg);model.fit(train[features],train.d_price)
    return model.predict(test[features]),model

def metrics(y,p):
    y=np.asarray(y,float);p=np.asarray(p,float)
    req(np.isfinite(p).all(),"Nonfinite prediction")
    return {"mae_log_pp":100*mean_absolute_error(y,p),"rmse_log_pp":100*np.sqrt(mean_squared_error(y,p)),
            "r2":r2_score(y,p) if len(y)>1 and np.var(y)>0 else None,
            "direction_accuracy":float(np.mean(np.sign(y)==np.sign(p))),"mean_error_log_pp":float(100*np.mean(p-y))}

def split(g):
    train=g.loc[g.period_start<"2025-01-01"].copy()
    test=g.loc[g.period_start>="2025-01-01"].copy()
    folds=[]
    for year in [2022,2023,2024]:
        start=pd.Timestamp(str(year)+"-01-01");end=pd.Timestamp(str(year+1)+"-01-01")
        a=train.loc[train.period_start<start];b=train.loc[train.period_start.between(start,end,inclusive="left")]
        req(len(a)>=25 and len(b)>=8 and a.period_start.max()<b.period_start.min(),"Insufficient chronological fold")
        folds.append((year,a,b))
    req(len(test)>=15 and train.period_start.max()<test.period_start.min(),"Holdout coverage")
    return train,test,folds

def benchmark(p,v):
    scores=[];cv=[];preds=[];samples=[];splits=[];winners=[];bundles=[]
    for keys,q in v.groupby(["source","frequency","country","fuel"],sort=True):
        key=dict(zip(["source","frequency","country","fuel"],keys));sid="_".join([key["country"],key["frequency"],key["fuel"]]);key["series_id"]=sid
        gr=groups(key["frequency"]);fs=sum(gr.values(),[])
        q=q.sort_values("period_start").reset_index(drop=True)
        g=q.dropna(subset=["d_price"]+fs).copy()
        req(np.isfinite(g[["d_price"]+fs].to_numpy(float)).all(),"Nonfinite complete cases")
        train,test,folds=split(g)
        splits.append({**key,"calendar_rows":len(q),"complete_rows":len(g),"excluded_rows":len(q)-len(g),
                       "train_start":str(train.period_start.min().date()),"train_end":str(train.period_start.max().date()),
                       "test_start":str(test.period_start.min().date()),"test_end":str(test.period_start.max().date()),
                       "n_train":len(train),"n_test":len(test),"feature_groups":gr,
                       "folds":[{"year":y,"n_train":len(a),"n_validation":len(b),"train_end":str(a.period_start.max().date()),"validation_start":str(b.period_start.min().date()),"validation_end":str(b.period_start.max().date())} for y,a,b in folds]})
        g["split"]=np.where(g.period_start<"2025-01-01","train","test")
        samples.append(g[["period_start","source","frequency","country","fuel","source_snapshot_sha256","split","d_price"]+fs])
        selected=[]
        for name,configs in GRID.items():
            ranks=[]
            for j,cfg in enumerate(configs):
                errs=[]
                for year,a,b in folds:
                    z,_=predict_fit(name,cfg,a,b,fs);r=metrics(b.d_price,z)
                    cv.append({**key,"model":name,"config_index":j,"config":json.dumps(cfg,sort_keys=True),"validation_year":year,"n_train":len(a),"n_validation":len(b),**r})
                    errs.append(r["mae_log_pp"])
                ranks.append((float(np.mean(errs)),j,cfg))
            val,j,cfg=min(ranks,key=lambda x:(x[0],x[1]));selected.append((val,name,j,cfg))
        best=min(selected,key=lambda x:(x[0],x[1]))
        learned=min([x for x in selected if x[1] in LEARNED],key=lambda x:(x[0],x[1]))
        for val,name,j,cfg in selected:
            z,fit=predict_fit(name,cfg,train,test,fs);r=metrics(test.d_price,z)
            scores.append({**key,"model":name,"config_index":j,"config":json.dumps(cfg,sort_keys=True),"validation_mae_log_pp":val,"n_train":len(train),"n_test":len(test),"selected_overall_by_validation":name==best[1],"selected_learned_by_validation":name==learned[1],**r})
            for day,y,yhat in zip(test.period_start,test.d_price,z):
                preds.append({**key,"period_start":day,"model":name,"actual_log_change":y,"prediction_log_change":yhat,"error_log_change":yhat-y,"selected_overall_by_validation":name==best[1],"selected_learned_by_validation":name==learned[1]})
            if name==learned[1]:bundles.append((key,gr,fs,train,test,name,cfg,fit,z,r))
        winners.append({**key,"best_overall_validation":best[1],"best_learned_validation":learned[1],"best_overall_validation_mae":best[0],"best_learned_validation_mae":learned[0]})
    a=pd.DataFrame(scores);b=pd.DataFrame(preds)
    req(len(splits)==10 and len(a)==60 and len(bundles)==10 and len(cv)==450,"Benchmark inventory")
    m.save(p,"metrics",a);m.save(p,"validation_scores",pd.DataFrame(cv));m.save(p,"test_predictions",b);m.save(p,"selected_models",pd.DataFrame(winners))
    pd.concat(samples,ignore_index=True).to_parquet(p/"outputs"/"complete_model_sample.parquet",index=False)
    m.dump(p/"outputs"/"split_manifest.json",{"test_cutoff":"2025-01-01","validation_years":[2022,2023,2024],"seed":SEED,"selection":"equal-year validation MAE only","series":splits})
    for sid,g in a.loc[a.country=="IT"].groupby("series_id"):
        m.plot(p,"A06_3_metrics_"+sid,g,"model","mae_log_pp",None,sid+" — holdout MAE","100 × absolute log error","bar")
        q=b.loc[(b.series_id==sid)&b.selected_learned_by_validation].copy()
        actual=q[["period_start","actual_log_change"]].rename(columns={"actual_log_change":"value"});actual["line"]="actual"
        fitted=q[["period_start","prediction_log_change"]].rename(columns={"prediction_log_change":"value"});fitted["line"]="selected learned"
        d=pd.concat([actual,fitted],ignore_index=True)
        m.plot(p,"A06_3_holdout_"+sid,d,"period_start","value","line",sid+" — test observations vs explanatory fit","log change")
    return bundles,{"series":len(splits),"benchmark_models":len(a),"validation_evaluations":len(cv),"holdout_predictions":len(b),"selection_uses_test":False,"forecast_claim":False,"test_window":"2025–available 2026"}

def shap_groups(model,test,train,gr,fs):
    # Exact interventional Shapley over feature groups with finite training background.
    bg=train[fs].iloc[np.unique(np.linspace(0,len(train)-1,min(32,len(train)),dtype=int))].to_numpy(float)
    obs=test[fs].to_numpy(float);n=len(obs);B=len(bg);G=len(gr);keys=list(gr);vals={}
    indices=[[fs.index(k) for k in gr[group]] for group in keys]
    for mask in range(1<<G):
        x=np.tile(bg,(n,1))
        cols=[j for i,inds in enumerate(indices) if mask&(1<<i) for j in inds]
        if cols:x[:,cols]=np.repeat(obs[:,cols],B,axis=0)
        vals[mask]=model.predict(pd.DataFrame(x,columns=fs)).reshape(n,B).mean(axis=1)
    phi=np.zeros((n,G));den=math.factorial(G);full=(1<<G)-1
    for i in range(G):
        for mask in range(1<<G):
            if mask&(1<<i):continue
            k=mask.bit_count();w=math.factorial(k)*math.factorial(G-k-1)/den
            phi[:,i]+=w*(vals[mask|(1<<i)]-vals[mask])
    pred=model.predict(test[fs]);err=float(np.max(np.abs(vals[0]+phi.sum(axis=1)-pred)))
    req(err<1e-9 and np.allclose(vals[full],pred,atol=1e-10,rtol=1e-10),"Shapley efficiency")
    return keys,phi,vals[0],pred,err,B

def explain(p,bundles):
    local=[];importance=[];abl=[];perms=[];max_error=0.
    for key,gr,fs,train,test,name,cfg,model,pred,r in bundles:
        keys,phi,base,pred2,err,B=shap_groups(model,test,train,gr,fs);max_error=max(max_error,err)
        meta={**key,"model":name,"n_test":len(test),"n_train":len(train),"full_mae_log_pp":r["mae_log_pp"]}
        for j,group in enumerate(keys):
            importance.append({**meta,"feature_group":group,"mean_abs_shap_log_pp":float(100*np.mean(np.abs(phi[:,j]))),"mean_signed_shap_log_pp":float(100*np.mean(phi[:,j])),"background_rows":B,"efficiency_max_error":err})
            for day,y,p0,p1,v in zip(test.period_start,test.d_price,base,pred2,phi[:,j]):
                local.append({**meta,"period_start":day,"feature_group":group,"actual_log_change":y,"base_log_change":p0,"prediction_log_change":p1,"shap_log_change":v})
            remain=[f for f in fs if f not in gr[group]]
            z,_=predict_fit(name,cfg,train,test,remain);a=metrics(test.d_price,z)
            abl.append({**meta,"omitted_group":group,"ablated_mae_log_pp":a["mae_log_pp"],"delta_mae_log_pp":a["mae_log_pp"]-r["mae_log_pp"],"refit_same_config":True})
            offsets=sorted({1,2,max(1,len(test)//4),max(1,len(test)//2),max(1,3*len(test)//4)})
            for shift in offsets:
                xp=test[fs].copy();xp[gr[group]]=np.roll(xp[gr[group]].to_numpy(),shift,axis=0)
                v=metrics(test.d_price,model.predict(xp))["mae_log_pp"]
                perms.append({**meta,"feature_group":group,"shift_rows":shift,"permuted_mae_log_pp":v,"delta_mae_log_pp":v-r["mae_log_pp"]})
    a=pd.DataFrame(importance);b=pd.DataFrame(abl);c=pd.DataFrame(perms)
    req(len(a)==len(b)==32,"Group importance inventory")
    m.save(p,"group_shap_importance",a);m.save(p,"group_shap_local",pd.DataFrame(local));m.save(p,"ablation",b);m.save(p,"group_permutation",c)
    d=c.groupby(["series_id","country","frequency","fuel","model","feature_group"],as_index=False).agg(mean_delta_mae=("delta_mae_log_pp","mean"),min_delta_mae=("delta_mae_log_pp","min"),max_delta_mae=("delta_mae_log_pp","max"),shifts=("shift_rows","nunique"))
    m.save(p,"group_permutation_summary",d)
    for sid,g in a.loc[a.country=="IT"].groupby("series_id"):
        m.plot(p,"A06_4_shap_"+sid,g,"feature_group","mean_abs_shap_log_pp",None,sid+" — held-out grouped Shapley","100 × mean absolute contribution","bar")
        q=b.loc[b.series_id==sid]
        m.plot(p,"A06_4_ablation_"+sid,q,"omitted_group","delta_mae_log_pp",None,sid+" — refit after omitting group","change in holdout MAE (log pp)","bar")
    return {"explained_series":len(bundles),"group_importance_rows":len(a),"local_attributions":len(local),"ablation_refits":len(b),"permutation_evaluations":len(c),"max_shapley_efficiency_error":max_error,"conditional_shap":False,"causal_effect_estimated":False}

def selftest():
    rng=np.random.default_rng(SEED);n=94
    g=pd.DataFrame({"period_start":pd.date_range("2019-01-01",periods=n,freq="MS"),"a":rng.normal(size=n),"b":rng.normal(size=n)})
    g["d_price"]=2*g.a-.5*g.b;g["d_price_L1"]=g.d_price.shift().fillna(0)
    a,b,folds=split(g);req(len(folds)==3 and len(b)==22,"Split fixture")
    z,model=predict_fit("linear",{},a,b,["a","b"])
    req(np.max(np.abs(z-b.d_price.to_numpy()))<1e-10,"Linear fixture")
    keys,phi,base,pred,err,B=shap_groups(model,b,a,{"a":["a"],"b":["b"]},["a","b"])
    req(err<1e-10 and len(keys)==2 and B==32,"Grouped Shapley fixture")
    # Independent analytical linear fixture for the actual group contributions.
    bg=a[["a","b"]].iloc[np.linspace(0,len(a)-1,32,dtype=int)].mean()
    want=(b[["a","b"]].to_numpy()-bg.to_numpy())*np.array([2.,-.5])
    req(np.max(np.abs(phi-want))<1e-10,"Linear Shapley analytical reference")
    print("P3_S04_SELF_TEST_PASS",flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--s02b",type=Path);ap.add_argument("--s03",type=Path);ap.add_argument("--out",type=Path);ap.add_argument("--self-test",action="store_true");x=ap.parse_args()
    with threadpool_limits(limits=1):
        selftest()
        if x.self_test:return
        req(x.s02b and x.s03 and x.out,"Required paths")
        out=x.out.resolve();req(not out.exists() and not out.is_relative_to(m.ROOT),"New external output");out.mkdir(parents=True)
        import importlib.metadata as md
        meta={"commit":subprocess.check_output(["git","-C",str(m.ROOT),"rev-parse","HEAD"],text=True).strip(),"backup_sha256":m.BACKUP,"s02b_archive_sha256":s02b.PIN,"s03_archive_sha256":s03.PIN,"seed":SEED,"packages":{k:md.version(k) for k in ["pandas","numpy","pyarrow","matplotlib","scikit-learn","scipy","joblib","threadpoolctl"]},"scientific_review_pending":True}
        status={};start=time.perf_counter()
        try:
            v=load_panel(s02b.verify(x.s02b),s03.verify(x.s03));p=folder(out,"A06.3")
            bundles,qa=benchmark(p,v);e.manifest(p,"A06.3",qa,meta,"RUN_PASS");status["A06.3"]="RUN_PASS";print("ANALYSIS_RUN_PASS A06.3",qa,flush=True)
            p=folder(out,"A06.4");qa=explain(p,bundles);e.manifest(p,"A06.4",qa,meta,"RUN_PASS");status["A06.4"]="RUN_PASS";print("ANALYSIS_RUN_PASS A06.4",qa,flush=True)
        except Exception as ex:
            id="A06.4" if status.get("A06.3")=="RUN_PASS" else "A06.3"
            p=folder(out,id);e.manifest(p,id,{"error":type(ex).__name__,"detail":str(ex)[:1000]},meta,"PARTIAL");status[id]="PARTIAL"
            e.dump(out/"error.json",{"type":type(ex).__name__,"detail":str(ex)[:1500]});print("P3_S04_STOP",type(ex).__name__,str(ex)[:300],flush=True)
        finally:
            ok=all(status.get(k)=="RUN_PASS" for k in IDS)
            e.dump(out/"summary.json",{**meta,"status":"RUN_PASS" if ok else "PARTIAL","analyses":status,"seconds":round(time.perf_counter()-start,3),"png_figures":len(list(out.rglob("*.png"))),"chart_csv":len(list(out.glob("**/chart_data/*.csv"))),"research_tables_modified":False})
            dest=out.parent/(out.name+"_EVIDENCE.zip")
            with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
                for f in sorted(out.rglob("*")):
                    if f.is_file():z.write(f,f.relative_to(out).as_posix())
            with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
            print("P3_S04_EVIDENCE",dest,m.sha(dest),flush=True)
        if not ok:sys.exit(2)
if __name__=="__main__":main()
