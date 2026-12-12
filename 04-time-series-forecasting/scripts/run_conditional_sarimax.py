#!/usr/bin/env python3
"""P4-S02: monthly conditional SARIMAX + accounting and forecast uncertainty."""
import argparse,io,json,subprocess,sys,time,warnings,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX
from threadpoolctl import threadpool_limits

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"03-statistical-ai-analysis/market-common"))
import archive_s06 as s06
import archive_forecast_s01 as s01
import run_market as m
import run_econometrics as e
req=m.require
H=[1,3,6]
CANDIDATES=["gross_naive","net_arima","market_sarimax","stock_sarimax"]
FEATURES={"net_arima":[],"market_sarimax":["oil"],"stock_sarimax":["oil","stock"]}
LAG={"oil":2,"stock":3}
AVAILABLE={"oil":1,"stock":3}
VAT=.22
PREFIX="01-forecast-benchmark/outputs/"
SIX="08-advanced-discovery/"
def csv(z,n,dates=()):
    return pd.read_csv(io.BytesIO(z[n]),parse_dates=list(dates))
def folders(p):
    for d in ["outputs","outputs/chart_data","figures"]:(p/d).mkdir(parents=True,exist_ok=True)
def gross(net,excise):
    return (net+excise)*(1+VAT)

def panels(a,b):
    v=csv(b,SIX+"A08.1/outputs/integrated_monthly_panel.csv",["month"]).set_index("month")
    stock=csv(b,SIX+"A08.3/outputs/supply_panel.csv",["month"]).set_index("month")
    q=csv(a,PREFIX+"source_panel.csv",["period_start"])
    req(v.index.equals(pd.date_range("2019-01-01","2026-10-01",freq="MS")),"Integrated monthly calendar")
    req(not stock.index.duplicated().any(),"Stock calendar duplicate")
    result={}
    for fuel in ["petrol","diesel"]:
        z=pd.DataFrame(index=v.index)
        for k,c in [("gross","retail_price_eur_l"),("net","net_price_eur_l"),("excise","excise_eur_l"),("vat","vat_eur_l")]:
            z[k]=v[fuel+"_mase_"+c]
        z["oil"]=v.eur;z["stock"]=stock.emergency_stock.reindex(v.index)
        z["stock_ref_l3"]=stock.emergency_stock.shift(3).reindex(v.index)
        z["oil_ref_l2"]=z.oil.shift(2)
        req((z[["gross","net","excise","oil"]]>0).all().all(),"Price/market positivity")
        req((stock.emergency_stock.dropna()>0).all(),"Stock positivity")
        req((z.gross-z.net-z.excise-z.vat).abs().max()<=.000101,"Fiscal accounting identity")
        req((gross(z.net,z.excise)-z.gross).abs().max()<=.000101,"VAT reconstruction")
        prior=q.loc[(q.frequency=="month")&(q.fuel==fuel)].set_index("period_start").price.reindex(z.index)
        req(np.allclose(prior,z.gross,rtol=0,atol=1e-9),"P4-S01 price identity")
        result[fuel]=z
    return result,stock.emergency_stock

def inputs(z,stock):
    return {"oil":z.oil,"stock":stock}
def path(raw,origin,features,steps,oil_factor=1.,stock_factor=1.):
    # All actual values after the assumed availability cutoff are inaccessible to this routine.
    vals=[];dates=pd.date_range(origin+pd.offsets.MonthBegin(1),periods=steps,freq="MS")
    for f in features:
        cutoff=origin-pd.offsets.MonthBegin(AVAILABLE[f])
        known=raw[f].loc[:cutoff].dropna()
        req(len(known)>0 and known.index[-1]==cutoff,"Missing assumed last available "+f)
        arr=[]
        for t in dates:
            ref=t-pd.offsets.MonthBegin(LAG[f])
            if ref<=cutoff:
                value=known.get(ref,np.nan)
            else:
                value=known.iloc[-1]*(oil_factor if f=="oil" else stock_factor)
            req(np.isfinite(value) and value>0,"Invalid scenario value "+f)
            arr.append(np.log(value))
        vals.append(arr)
    return np.array(vals).T if vals else None

def fit_model(z,origin,name):
    fs=FEATURES[name]
    # Identical training calendar for all three fitted models; 2019-03 onwards.
    a=z.loc["2019-03-01":origin].copy()
    req(len(a)>=32 and a[["net","oil_ref_l2","stock_ref_l3"]].notna().all().all(),"Model training coverage")
    y=np.log(a.net.to_numpy(float))
    X=np.column_stack([np.log(a[f+"_ref_l"+str(LAG[f])].to_numpy(float)) for f in fs]) if fs else None
    attempts=[]
    for method in ["lbfgs","powell"]:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            try:
                fit=SARIMAX(y,exog=X,order=(1,1,0),trend="n",enforce_stationarity=True).fit(method=method,maxiter=200,disp=False)
                flags=sorted(set(type(x.message).__name__ for x in w))
                ok=bool(fit.mle_retvals.get("converged",False)) and "ConvergenceWarning" not in flags and np.isfinite(fit.params).all()
                attempts.append(method+":"+("converged" if ok else "not_converged")+":"+(";".join(flags)))
                if ok:return fit,len(a),";".join(attempts)
            except Exception as ex:
                attempts.append(method+":"+type(ex).__name__)
    raise RuntimeError("Both optimizers failed "+str(attempts))

def forecast(fit,raw,origin,name,steps=6,oil_factor=1.,stock_factor=1.):
    X=path(raw,origin,FEATURES[name],steps,oil_factor,stock_factor)
    mu=np.asarray(fit.get_forecast(steps=steps,exog=X).predicted_mean,float)
    pred=np.exp(mu)
    req(np.isfinite(pred).all() and (pred>0).all(),"Invalid net forecast")
    return pred

def volatility(z,origin):
    return max(.01,float(z.loc[:origin,"gross"].tail(13).diff().abs().dropna().median()))

def backtest(p,pan,stock,a):
    base=csv(a,PREFIX+"rolling_predictions.csv",["origin","target_date"])
    selected=csv(a,PREFIX+"model_selection.csv")
    base=base.loc[(base.frequency=="month")&(base.split!="boundary_excluded")]
    sel=selected.loc[selected.frequency=="month",["fuel","horizon","selected_model"]]
    cmp=base.merge(sel,on=["fuel","horizon"],validate="many_to_one")
    cmp=cmp.loc[cmp.model==cmp.selected_model]
    req(not cmp.duplicated(["fuel","origin","horizon"]).any(),"Prior comparison keys")
    rows=[];fails=[]
    for fuel,z in pan.items():
        raw=inputs(z,stock)
        q=cmp.loc[cmp.fuel==fuel]
        for origin,g in q.groupby("origin"):
            ex=float(z.at[origin,"excise"]);scale=volatility(z,origin)
            fits={}
            for name in FEATURES:
                try:
                    fit,n,attempts=fit_model(z,origin,name)
                    pred=forecast(fit,raw,origin,name)
                    fits[name]=(pred,n,attempts)
                except Exception as err:
                    fails.append(dict(fuel=fuel,origin=origin,model=name,reason=str(err)[:500]))
            for r in g.itertuples():
                target=r.target_date
                req(target==origin+pd.offsets.MonthBegin(r.horizon) and target in z.index,"Prior target alignment")
                actual=float(z.at[target,"gross"])
                req(abs(actual-r.actual_eur_l)<1e-9,"Prior actual mismatch")
                meta=dict(fuel=fuel,origin=origin,target_date=target,horizon=int(r.horizon),split=r.split,actual_gross_eur_l=actual,actual_net_eur_l=float(z.at[target,"net"]),actual_excise_eur_l=float(z.at[target,"excise"]),origin_excise_eur_l=ex,volatility_scale_eur_l=scale)
                rows.append({**meta,"model":"s01_selected","original_model":r.model,"prediction_gross_eur_l":r.prediction_eur_l,"prediction_net_eur_l":np.nan,"n_train":r.n_train,"optimizer":""})
                rows.append({**meta,"model":"gross_naive","original_model":"gross_naive","prediction_gross_eur_l":float(z.at[origin,"gross"]),"prediction_net_eur_l":np.nan,"n_train":0,"optimizer":""})
                for name,(pred,n,attempts) in fits.items():
                    net=float(pred[r.horizon-1])
                    rows.append({**meta,"model":name,"original_model":name,"prediction_gross_eur_l":float(gross(net,ex)),"prediction_net_eur_l":net,"n_train":n,"optimizer":attempts})
        print("P4_S02_BACKTEST_PASS",fuel,len(q.origin.unique()),flush=True)
    d=pd.DataFrame(rows);req(not d.duplicated(["fuel","origin","horizon","model"]).any(),"Backtest prediction keys")
    m.save(p,"rolling_predictions",d);m.save(p,"fit_failures",pd.DataFrame(fails) if fails else pd.DataFrame(columns=["fuel","origin","model","reason"]))
    return d,fails

def summarize(p,d):
    scores=[];selections=[];intervals=[]
    for (fuel,h),g in d.groupby(["fuel","horizon"]):
        val=g.loc[g.split=="validation"];test=g.loc[g.split=="test"]
        meta={"fuel":fuel,"horizon":int(h)}
        baseline=set(val.loc[val.model=="gross_naive","origin"])
        candidates=[name for name in CANDIDATES if val.loc[val.model==name,"origin"].nunique()>=max(8,int(np.ceil(.85*len(baseline))))]
        req("gross_naive" in candidates,"Baseline coverage")
        common=set.intersection(*[set(val.loc[val.model==name,"origin"]) for name in candidates+["s01_selected"]])
        req(len(common)>=max(8,int(np.ceil(.65*len(baseline)))),"Validation common coverage")
        v=val.loc[val.origin.isin(common)&val.model.isin(candidates+["s01_selected"])]
        err=(v.prediction_gross_eur_l-v.actual_gross_eur_l).abs()
        ma=v.assign(err=err).groupby("model").err.mean()
        best=min(candidates,key=lambda k:(ma[k],CANDIDATES.index(k)))
        train=v.loc[v.model==best]
        errors=(train.prediction_gross_eur_l-train.actual_gross_eur_l).abs()
        # Two pre-specified empirical intervals, no choice using test coverage.
        fixed=float(np.quantile(errors,.8,method="higher"))
        multiplier=float(np.quantile(errors/train.volatility_scale_eur_l,.8,method="higher"))
        tc=set.intersection(*[set(test.loc[test.model==name,"origin"]) for name in candidates+["s01_selected"]])
        req(len(tc)>=8,"Test common coverage")
        t=test.loc[test.origin.isin(tc)&test.model.isin(candidates+["s01_selected"])]
        for split,subset in [("validation_common",v),("test_common",t),("validation_all",val),("test_all",test)]:
            for name,x in subset.groupby("model"):
                delta=100*(x.prediction_gross_eur_l-x.actual_gross_eur_l)
                net=100*(x.prediction_net_eur_l-x.actual_net_eur_l)
                scores.append({**meta,"split":split,"model":name,"n":len(x),"selected_s02":name==best,"mae_cent_l":float(delta.abs().mean()),"rmse_cent_l":float(np.sqrt((delta**2).mean())),"bias_cent_l":float(delta.mean()),"net_mae_cent_l":float(net.abs().mean()) if net.notna().any() else np.nan})
        selections.append({**meta,"selected_s02":best,"eligible_candidates":";".join(candidates),"validation_n":len(common),"test_n":len(tc),"fixed_radius_eur_l":fixed,"adaptive_multiplier":multiplier})
        x=t.loc[t.model==best].copy()
        for kind,radius in [("fixed",fixed),("adaptive",multiplier*x.volatility_scale_eur_l)]:
            y=x.copy();y["interval_type"]=kind;y["lower_eur_l"]=(y.prediction_gross_eur_l-radius).clip(lower=0);y["upper_eur_l"]=y.prediction_gross_eur_l+radius;y["covered"]=y.actual_gross_eur_l.between(y.lower_eur_l,y.upper_eur_l);y["width_eur_l"]=y.upper_eur_l-y.lower_eur_l;intervals.append(y)
    s=pd.DataFrame(scores);sel=pd.DataFrame(selections);i=pd.concat(intervals,ignore_index=True)
    req(len(sel)==6,"Selection inventory")
    m.save(p,"model_metrics",s);m.save(p,"model_selection",sel);m.save(p,"test_intervals",i)
    cov=i.groupby(["fuel","horizon","model","interval_type"],as_index=False).agg(n=("covered","size"),coverage=("covered","mean"),mean_width_eur_l=("width_eur_l","mean"))
    m.save(p,"interval_coverage",cov)
    for fuel,g in s.loc[s.split=="test_common"].groupby("fuel"):
        m.plot(p,"P4_S02_mae_"+fuel,g,"horizon","mae_cent_l","model","Monthly conditional benchmark — "+fuel,"MAE cent/L")
        a=cov.loc[cov.fuel==fuel]
        m.plot(p,"P4_S02_coverage_"+fuel,a,"horizon","coverage","interval_type","Empirical interval coverage — "+fuel,"fraction")
    return sel,s,cov

def scenarios(p,pan,stock):
    # Changes are illustrative assumptions, not predictions of future oil, stock or law.
    specs=[("unchanged",1.,1.,0.),("oil_down_20pct",.8,1.,0.),("oil_up_20pct",1.2,1.,0.),("excise_down_10cent",1.,1.,-.10),("excise_up_10cent",1.,1.,.10),("oil_up_excise_down",1.2,1.,-.10),("stock_down_10pct",1.,.9,0.),("stock_up_10pct",1.,1.1,0.)]
    rows=[];fit_receipts=[]
    for fuel,z in pan.items():
        origin=z.index[-1];raw=inputs(z,stock)
        for name in ["market_sarimax","stock_sarimax"]:
            fit,n,attempts=fit_model(z,origin,name)
            fit_receipts.append({"fuel":fuel,"model":name,"origin":origin,"n_train":n,"optimizer":attempts,"param_names":fit.param_names,"params":np.asarray(fit.params).tolist()})
            base=forecast(fit,raw,origin,name)
            for label,oil_factor,stock_factor,excise_delta in specs:
                if stock_factor!=1 and name=="market_sarimax":continue
                pr=forecast(fit,raw,origin,name,oil_factor=oil_factor,stock_factor=stock_factor)
                ex=float(z.at[origin,"excise"]+excise_delta)
                req(ex>=0,"Negative scenario excise")
                for h,net in enumerate(pr,1):
                    predicted=float(gross(net,ex));ref=float(gross(base[h-1],z.at[origin,"excise"]))
                    rows.append(dict(fuel=fuel,model=name,scenario=label,origin=origin,target_date=origin+pd.offsets.MonthBegin(h),horizon=h,oil_factor=oil_factor,stock_factor=stock_factor,excise_delta_eur_l=excise_delta,net_eur_l=float(net),excise_eur_l=ex,vat_eur_l=VAT*(net+ex),gross_eur_l=predicted,delta_vs_unchanged_cent_l=100*(predicted-ref),forecast_type="conditional_archived_origin_not_live"))
    d=pd.DataFrame(rows);m.save(p,"conditional_scenarios",d);m.dump(p/"outputs"/"scenario_fit_receipts.json",fit_receipts)
    req(len(d)==168,"Scenario inventory")
    t=d.loc[d.scenario=="excise_down_10cent"];req(np.allclose(t.delta_vs_unchanged_cent_l,-12.2,atol=1e-8,rtol=0),"Tax-only sensitivity")
    req(np.allclose(d.gross_eur_l,d.net_eur_l+d.excise_eur_l+d.vat_eur_l,atol=1e-10,rtol=0),"Scenario accounting")
    for (fuel,name),g in d.loc[~d.scenario.str.startswith("stock_")].groupby(["fuel","model"]):
        m.plot(p,"P4_S02_scenarios_"+fuel+"_"+name,g,"target_date","gross_eur_l","scenario","Conditional scenarios — "+fuel+" "+name,"EUR/L")
    return d

def selftest():
    idx=pd.date_range("2020-01-01",periods=24,freq="MS");raw={"oil":pd.Series(np.arange(24.)+60,index=idx),"stock":pd.Series(np.arange(24.)+100,index=idx)}
    o=idx[16];x=path(raw,o,["oil","stock"],6)
    changed={k:v.copy() for k,v in raw.items()}
    for k in changed:changed[k].loc[changed[k].index>o-pd.offsets.MonthBegin(AVAILABLE[k])]=9999.
    req(np.array_equal(x,path(changed,o,["oil","stock"],6)),"Unknown-future mutation test")
    stressed=path(raw,o,["oil","stock"],6,oil_factor=1.2)
    req(x[0,0]==stressed[0,0] and np.allclose(stressed[1:,0]-x[1:,0],np.log(1.2)),"Oil scenario lag timing")
    req(abs(gross(1.,.6)-gross(1.,.5)-.122)<1e-12,"Fiscal fixture")
    print("P4_S02_SELF_TEST_PASS",flush=True)

def main():
    ap=argparse.ArgumentParser()
    for arg in ["p4-s01","p3-s06","out"]:ap.add_argument("--"+arg,type=Path)
    ap.add_argument("--self-test",action="store_true");x=ap.parse_args();selftest()
    if x.self_test:return
    req(all([x.p4_s01,x.p3_s06,x.out]),"Required paths")
    out=x.out.resolve();req(not out.exists() and not out.is_relative_to(ROOT),"New external output");out.mkdir(parents=True);p=out/"02-conditional-sarimax";folders(p)
    start=time.perf_counter();status="PARTIAL";qa={}
    import importlib.metadata as md
    meta={"commit":subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip(),"backup_sha256":m.BACKUP,"p4_s01_archive_sha256":s01.PIN,"p3_s06_archive_sha256":s06.PIN,"packages":{k:md.version(k) for k in ["pandas","numpy","statsmodels","scipy","matplotlib"]},"scientific_review_pending":True}
    try:
        with threadpool_limits(limits=1):
            a=s01.verify(x.p4_s01);b=s06.verify(x.p3_s06);pan,stock=panels(a,b)
            m.save(p,"monthly_components",pd.concat([z.assign(fuel=f).rename_axis("month").reset_index() for f,z in pan.items()],ignore_index=True))
            d,fails=backtest(p,pan,stock,a);sel,s,cov=summarize(p,d);v=scenarios(p,pan,stock)
            qa={"monthly_series":2,"observed_prediction_rows":len(d),"failed_fit_attempts_after_retry":len(fails),"selection_rows":len(sel),"scenario_rows":len(v),"scenario_origin":"2026-10","vat_assumption":VAT,"future_actual_covariates_used":False,"assumed_availability_lags_months":AVAILABLE,"reference_period_not_point_in_time_certified":True,"test_previously_explored":True,"sql_access":False}
            status="RUN_PASS";print("P4_S02_RUN_PASS",qa,flush=True)
    except Exception as ex:
        qa={"error":type(ex).__name__,"detail":str(ex)[:1000]};e.dump(out/"error.json",qa);print("P4_S02_STOP",qa,flush=True)
    finally:
        e.manifest(p,"P4-S02",qa,meta,status)
        e.dump(out/"summary.json",{**meta,"status":status,"qa":qa,"seconds":round(time.perf_counter()-start,3),"png_figures":len(list(out.rglob("*.png"))),"chart_csv":len(list(out.glob("**/chart_data/*.csv")))})
        dest=out.parent/(out.name+"_EVIDENCE.zip")
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.rglob("*")):
                if f.is_file():z.write(f,f.relative_to(out).as_posix())
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("P4_S02_EVIDENCE",dest,m.sha(dest),flush=True)
    if status!="RUN_PASS":sys.exit(2)
if __name__=="__main__":main()
