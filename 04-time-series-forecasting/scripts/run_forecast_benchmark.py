#!/usr/bin/env python3
"""P4-S01: retrospective rolling-origin level forecasts; no future regressors."""
import argparse,io,json,sys,subprocess,time,warnings,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.arima.model import ARIMA
from sklearn.linear_model import Ridge
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"03-statistical-ai-analysis/market-common"))
import archive_s01 as s01
import run_econometrics as e
import run_market as m
SEED=42
MODELS=["naive","seasonal_naive","ets","arima","ridge","ridge_market","boost","boost_market"]
HORIZONS={"month":[1,3,6],"week":[1,4,12]}
def req(ok,msg):
    if not ok:raise RuntimeError(msg)
def folders(out):
    for d in ["outputs","outputs/chart_data","figures"]:(out/d).mkdir(parents=True,exist_ok=True)
def source_panels(data):
    mase=e.load(data,"mase_prices");eu=e.load(data,"eu_weekly");br=e.load(data,"brent_fx_daily")
    results={}
    for freq,a,datecol,fuelcol,pricecol in [
        ("month",mase.loc[mase.frequency=="month"],"period_start","fuel_type","retail_price_eur_l"),
        ("week",eu.loc[eu.geography_code=="IT"],"period_start","product_code","with_tax_eur_l")]:
        a=a.copy();a[datecol]=pd.to_datetime(a[datecol]);a=a.loc[(a[datecol]>="2015-01-01")&(a[datecol]<=("2026-10-01" if freq=="month" else "2026-11-16"))]
        market=e.market(br,freq)[["eur","fx"]]
        # Monthly prior completed reference month; weekly e.market already shifts to next Monday.
        if freq=="month":
            market=market.copy();market.index=market.index+pd.offsets.MonthBegin(1)
        for label,g in a.groupby(fuelcol):
            fuel="petrol" if label=="euro95" else label
            req(fuel in ["petrol","diesel"] and not g[datecol].duplicated().any(),"Price keys")
            q=g.set_index(datecol)[[pricecol,"source_snapshot_sha256"]].rename(columns={pricecol:"price"})
            calendar=pd.date_range(q.index.min(),q.index.max(),freq="MS" if freq=="month" else "W-MON")
            req(q.index.isin(calendar).all(),"Off-calendar prices")
            q=q.reindex(calendar).join(market,how="left");q.index.name="period_start"
            req((q.price.dropna()>0).all(),"Positive prices")
            q["observed"]=q.price.notna()
            # Causal forward fill of past input only; targets always original observed values.
            q["history"]=q.price.ffill()
            q["oil_change"]=np.log(q.eur.where(q.eur>0)).diff()
            q["fx_change"]=np.log(q.fx.where(q.fx>0)).diff()
            q["frequency"]=freq;q["fuel"]=fuel
            results[(freq,fuel)]=q
    req(set(results)=={(f,k) for f in HORIZONS for k in ["petrol","diesel"]},"Four target series")
    return results

def design(q,freq,h):
    season=12 if freq=="month" else 52
    a=pd.DataFrame(index=q.index)
    for lag in sorted({0,1,2,4,season}):
        a["price_l"+str(lag)]=q.history.shift(lag)
    a["delta1"]=q.history.diff();a["delta_season"]=q.history.diff(season)
    future=q.index+(pd.offsets.MonthBegin(h) if freq=="month" else pd.Timedelta(weeks=h))
    phase=(future.month-1)/12 if freq=="month" else (future.dayofyear-1)/365.25
    a["season_sin"]=np.sin(2*np.pi*phase);a["season_cos"]=np.cos(2*np.pi*phase)
    plain=list(a.columns)
    for c in ["oil_change","fx_change"]:
        for lag in [0,1]:a[c+"_l"+str(lag)]=q[c].shift(lag)
    rich=list(a.columns)
    a["future_price"]=q.price.shift(-h)
    a["target_delta"]=a.future_price-q.history
    a["target_date"]=future
    return a,plain,rich

def ml_forecast(a,plain,rich,q,origin,name):
    fs=rich if name.endswith("_market") else plain
    # Compare both ML variants using identical complete cases, incl. market features.
    tr=a.loc[(a.index<=origin)&(a.target_date<=origin)].dropna(subset=rich+["target_delta"])
    req(len(tr)>=36,"ML training sample")
    row=a.loc[[origin],fs]
    req(row.notna().all().all(),"Missing origin features")
    model=make_pipeline(StandardScaler(),Ridge(alpha=10.)) if name.startswith("ridge") else GradientBoostingRegressor(n_estimators=80,max_depth=2,min_samples_leaf=6,learning_rate=.04,random_state=SEED)
    model.fit(tr[fs],tr.target_delta)
    return float(q.at[origin,"history"]+model.predict(row)[0]),len(tr)

def statistical(q,origin,freq,model,maxh):
    y=q.loc[:origin,"history"].dropna().to_numpy(float)
    req(len(y)>=(36 if freq=="month" else 104),"Statistical training sample")
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        if model=="ets":
            fit=ExponentialSmoothing(y,trend="add",damped_trend=True,seasonal="add" if freq=="month" else None,seasonal_periods=12 if freq=="month" else None,initialization_method="estimated").fit(optimized=True)
        else:
            fit=ARIMA(y,order=(1,1,0) if freq=="month" else (1,1,1),seasonal_order=(1,0,0,12) if freq=="month" else (0,0,0,0),enforce_stationarity=True,enforce_invertibility=True).fit(method_kwargs={"maxiter":100})
        flags=[type(x.message).__name__ for x in w]
        converged=bool(getattr(fit,"mle_retvals",{}).get("converged",getattr(fit,"mle_retvals",{}).get("success",True))) if getattr(fit,"mle_retvals",None) is not None else True
        req(converged and "ConvergenceWarning" not in flags,"Nonconverged statistical fit")
        pred=np.asarray(fit.forecast(maxh),float)
    req(np.isfinite(pred).all() and (pred>0).all(),"Invalid statistical price forecast")
    return pred,len(y),";".join(sorted(set(flags)))

def one_origin(q,freq,fuel,origin,designs,models=None):
    rows=[];fails=[];horizons=HORIZONS[freq]
    models=MODELS if models is None else models
    def failure(name,h,ex):
        fails.append({"frequency":freq,"fuel":fuel,"origin":origin,"model":name,"horizon":h,"reason":str(ex)[:250]})
    for name in models:
        stat=None
        if name in ["ets","arima"]:
            try:stat=statistical(q,origin,freq,name,max(horizons))
            except Exception as ex:
                for h in horizons:failure(name,h,ex)
                continue
        for h in horizons:
            a,plain,rich=designs[h];target=a.at[origin,"target_date"]
            try:
                warn="";n=0
                if name=="naive":pred=q.at[origin,"history"]
                elif name=="seasonal_naive":
                    season=12 if freq=="month" else 52
                    prev=target-(pd.offsets.MonthBegin(season) if freq=="month" else pd.Timedelta(weeks=season))
                    req(prev<=origin and prev in q.index,"Seasonal reference")
                    pred=q.at[prev,"history"]
                elif stat is not None:pred=stat[0][h-1];n=stat[1];warn=stat[2]
                else:pred,n=ml_forecast(a,plain,rich,q,origin,name)
                req(np.isfinite(pred) and pred>0,"Invalid price forecast")
                actual=q.at[target,"price"] if target in q.index else np.nan
                rows.append(dict(frequency=freq,fuel=fuel,origin=origin,target_date=target,horizon=h,model=name,prediction_eur_l=float(pred),actual_eur_l=float(actual),n_train=n,warnings=warn,origin_forward_filled_history=int(q.loc[:origin,"price"].isna().sum())))
            except Exception as ex:failure(name,h,ex)
    return rows,fails

def metrics(g):
    err=g.prediction_eur_l-g.actual_eur_l
    return {"n":len(g),"mae_cent_l":float(100*err.abs().mean()),"rmse_cent_l":float(100*np.sqrt((err**2).mean())),"bias_cent_l":float(100*err.mean())}
def score(p,rows):
    a=pd.DataFrame(rows);a=a.loc[a.actual_eur_l.notna()].copy()
    a["split"]=np.where((a.origin<"2025-01-01")&(a.target_date<"2025-01-01"),"validation",np.where(a.origin>="2025-01-01","test","boundary_excluded"))
    m.save(p,"rolling_predictions",a)
    scores=[];selection=[];intervals=[]
    for (freq,fuel,h),g in a.loc[a.split!="boundary_excluded"].groupby(["frequency","fuel","horizon"]):
        keys={"frequency":freq,"fuel":fuel,"horizon":int(h)}
        val=g.loc[g.split=="validation"];test=g.loc[g.split=="test"]
        nbase=val.loc[val.model=="naive","origin"].nunique()
        candidates=[name for name in MODELS if val.loc[val.model==name,"origin"].nunique()>=max(8,int(np.ceil(.85*nbase)))]
        req("naive" in candidates and "seasonal_naive" in candidates,"Missing baseline coverage")
        common=set.intersection(*[set(val.loc[val.model==name,"origin"]) for name in candidates])
        req(len(common)>=max(8,int(np.ceil(.65*nbase))),"Validation common coverage")
        v=val.loc[val.model.isin(candidates)&val.origin.isin(common)]
        vv={name:metrics(k) for name,k in v.groupby("model")}
        best=min(vv,key=lambda k:(vv[k]["mae_cent_l"],MODELS.index(k)))
        # Nominal 80% empirical residual interval, calibrated only on validation.
        residual=(v.loc[v.model==best,"prediction_eur_l"]-v.loc[v.model==best,"actual_eur_l"]).abs().to_numpy()
        radius=float(np.quantile(residual,.8,method="higher"))
        testcommon=set.intersection(*[set(test.loc[test.model==name,"origin"]) for name in candidates])
        req(len(testcommon)>=6,"Test common coverage")
        selection.append({**keys,"selected_model":best,"eligible_models":";".join(candidates),"validation_common_origins":len(common),"test_common_origins":len(testcommon),"validation_naive_origins":nbase,"interval_radius_eur_l":radius,"selection_metric":"validation MAE common dates"})
        for split,subset in [("validation_common",v),("test_common",test.loc[test.origin.isin(testcommon)&test.model.isin(candidates)]),("validation_all",val),("test_all",test)]:
            for name,k in subset.groupby("model"):scores.append({**keys,"split":split,"model":name,"selected":name==best,**metrics(k)})
        t=test.loc[(test.model==best)&test.origin.isin(testcommon)].copy()
        t["lower_eur_l"]=(t.prediction_eur_l-radius).clip(lower=0);t["upper_eur_l"]=t.prediction_eur_l+radius
        t["covered"]=t.actual_eur_l.between(t.lower_eur_l,t.upper_eur_l)
        intervals.extend(t.to_dict("records"))
    s=pd.DataFrame(scores);sel=pd.DataFrame(selection);iv=pd.DataFrame(intervals)
    req(len(sel)==12,"Selection inventory")
    m.save(p,"model_metrics",s);m.save(p,"model_selection",sel);m.save(p,"test_intervals",iv)
    cov=iv.groupby(["frequency","fuel","horizon","model"],as_index=False).agg(n=("covered","size"),empirical_coverage=("covered","mean"),mean_lower=("lower_eur_l","mean"),mean_upper=("upper_eur_l","mean"))
    m.save(p,"interval_coverage",cov)
    for (freq,fuel),g in s.loc[s.split=="test_common"].groupby(["frequency","fuel"]):
        m.plot(p,"P4_S01_mae_"+freq+"_"+fuel,g,"horizon","mae_cent_l","model","Common test dates — "+freq+" "+fuel,"MAE cent/L")
        t=iv.loc[(iv.frequency==freq)&(iv.fuel==fuel)&(iv.horizon==min(HORIZONS[freq]))].copy()
        v=t.melt(id_vars=["target_date"],value_vars=["actual_eur_l","prediction_eur_l","lower_eur_l","upper_eur_l"],var_name="series",value_name="value")
        m.plot(p,"P4_S01_test_"+freq+"_"+fuel,v,"target_date","value","series","Selected model — shortest horizon, "+freq+" "+fuel,"EUR/L")
    return sel,s,iv

def selftest():
    idx=pd.date_range("2015-01-01",periods=100,freq="MS")
    q=pd.DataFrame(index=idx);q["price"]=1+np.arange(len(q))*.002;q["history"]=q.price;q["oil_change"]=.01;q["fx_change"]=.001
    a,b,c=design(q,"month",3);origin=idx[80]
    req(a.at[origin,"target_date"]==idx[83],"Horizon fixture")
    z,n=ml_forecast(a,b,c,q,origin,"ridge")
    q2=q.copy();q2.loc[q2.index>origin,["price","history","oil_change","fx_change"]]=999.
    aa,bb,cc=design(q2,"month",3);zz,nn=ml_forecast(aa,bb,cc,q2,origin,"ridge")
    req(abs(z-zz)<1e-12 and n==nn,"Future-mutation leakage test")
    rows,fails=one_origin(q,"month","petrol",origin,{h:design(q,"month",h) for h in HORIZONS["month"]},["naive","seasonal_naive"])
    req(len(rows)==6 and not fails,"Baseline fixture")
    print("P4_S01_SELF_TEST_PASS",flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--s01",type=Path);ap.add_argument("--out",type=Path);ap.add_argument("--self-test",action="store_true");x=ap.parse_args()
    with threadpool_limits(limits=1):
        selftest()
        if x.self_test:return
        req(x.s01 and x.out,"Required paths")
        out=x.out.resolve();req(not out.exists() and not out.is_relative_to(ROOT),"New external output");out.mkdir(parents=True);p=out/"01-forecast-benchmark";folders(p)
        start=time.perf_counter();status="PARTIAL";qa={}
        import importlib.metadata as md
        meta={"commit":subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip(),"backup_sha256":m.BACKUP,"s01_archive_sha256":s01.PIN,"seed":SEED,"packages":{k:md.version(k) for k in ["pandas","numpy","pyarrow","matplotlib","statsmodels","scipy","scikit-learn"]},"scientific_review_pending":True}
        try:
            panels=source_panels(s01.verify(x.s01));allrows=[];fails=[];source=[]
            for (freq,fuel),q in panels.items():
                source.append(q.reset_index())
                des={h:design(q,freq,h) for h in HORIZONS[freq]}
                # Fixed four-week cadence for weekly backtesting, monthly for monthly.
                origins=pd.date_range("2022-01-03",q.index.max(),freq="4W-MON") if freq=="week" else pd.date_range("2022-01-01",q.index.max(),freq="MS")
                origins=[o for o in origins if o in q.index and q.at[o,"observed"]]
                for o in origins:
                    r,f=one_origin(q,freq,fuel,o,des);allrows.extend(r);fails.extend(f)
                print("P4_SERIES_BACKTEST_PASS",freq,fuel,len(origins),flush=True)
            panel=pd.concat(source,ignore_index=True);panel.to_parquet(p/"outputs"/"source_panel.parquet",index=False);m.save(p,"source_panel",panel)
            m.save(p,"fit_failures",pd.DataFrame(fails) if fails else pd.DataFrame(columns=["reason"]))
            sel,s,iv=score(p,allrows)
            future=[]
            for (freq,fuel),q in panels.items():
                o=q.index[q.observed][-1];des={h:design(q,freq,h) for h in HORIZONS[freq]}
                selected=sel.loc[(sel.frequency==freq)&(sel.fuel==fuel)]
                r,f=one_origin(q,freq,fuel,o,des,selected.selected_model.unique().tolist())
                for row in r:
                    match=selected.loc[(selected.horizon==row["horizon"])&(selected.selected_model==row["model"])]
                    if len(match):
                        radius=float(match.interval_radius_eur_l.iloc[0]);future.append({**row,"lower_eur_l":max(0,row["prediction_eur_l"]-radius),"upper_eur_l":row["prediction_eur_l"]+radius,"forecast_type":"archived_vintage_origin_not_live"})
                for row in f:row["stage"]="final_vintage_forecast"
                fails.extend(f)
            m.save(p,"fit_failures",pd.DataFrame(fails) if fails else pd.DataFrame(columns=["reason"]))
            m.save(p,"vintage_forecasts",pd.DataFrame(future))
            req(len(future)==12,"Final forecast coverage")
            qa={"series":len(panels),"selection_rows":len(sel),"observed_prediction_rows":int(sum(pd.notna(r["actual_eur_l"]) for r in allrows)),"failure_rows":len(fails),"vintage_forecasts":len(future),"interval_nominal_coverage":.8,"point_in_time_certified":False,"future_covariates_used":False,"sql_access":False}
            status="RUN_PASS";print("P4_S01_RUN_PASS",qa,flush=True)
        except Exception as ex:
            qa={"error":type(ex).__name__,"detail":str(ex)[:1000]};e.dump(out/"error.json",qa);print("P4_S01_STOP",qa,flush=True)
        finally:
            e.manifest(p,"P4-S01",qa,meta,status)
            e.dump(out/"summary.json",{**meta,"status":status,"qa":qa,"seconds":round(time.perf_counter()-start,3),"png_figures":len(list(out.rglob("*.png"))),"chart_csv":len(list(out.glob("**/chart_data/*.csv")))})
            dest=out.parent/(out.name+"_EVIDENCE.zip")
            with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
                for f in sorted(out.rglob("*")):
                    if f.is_file():z.write(f,f.relative_to(out).as_posix())
            with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
            print("P4_S01_EVIDENCE",dest,m.sha(dest),flush=True)
        if status!="RUN_PASS":sys.exit(2)
if __name__=="__main__":main()
