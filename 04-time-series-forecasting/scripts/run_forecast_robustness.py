#!/usr/bin/env python3
"""P4-S03: frozen forecast combination, settled-residual intervals, dynamic oil scenarios."""
import argparse,io,json,sys,subprocess,time,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"03-statistical-ai-analysis/market-common"))
import run_market as m
import run_econometrics as e
import archive_forecast_s01 as s01
import archive_forecast_s02 as s02
req=m.require
P1="01-forecast-benchmark/outputs/"
P2="02-conditional-sarimax/outputs/"
VAT=.22
def csv(z,p):return pd.read_csv(io.BytesIO(z[p+".csv"]))
def dated(d,cols):
    for c in cols:d[c]=pd.to_datetime(d[c])
    return d
def folders(p):
    for d in ["outputs","outputs/chart_data","figures"]:(p/d).mkdir(parents=True,exist_ok=True)
def metrics(g):
    a=100*(g.prediction_eur_l-g.actual_eur_l)
    return dict(n=len(a),mae_cent_l=float(a.abs().mean()),rmse_cent_l=float(np.sqrt((a*a).mean())),bias_cent_l=float(a.mean()))
def radii(history,origin):
    # Strictly earlier reference target dates, no unresolved same/future period targets.
    q=history.loc[history.target_date<origin]
    req(len(q)>=8,"Insufficient settled residuals")
    err=(q.prediction_eur_l-q.actual_eur_l).abs()
    return len(q),float(np.quantile(err,.8,method="higher")),float(np.quantile(err,.9,method="higher"))
def combination(p,a):
    d=dated(csv(a,P1+"rolling_predictions"),["origin","target_date"])
    sel=csv(a,P1+"model_selection")
    vintage=dated(csv(a,P1+"vintage_forecasts"),["origin","target_date"])
    source=dated(csv(a,P1+"source_panel"),["period_start"])
    req(len(sel)==12,"S01 selections")
    keys=["frequency","fuel","horizon"]
    rows=[];scores=[];iv=[];future=[];year_scores=[]
    for r in sel.itertuples():
        meta={k:getattr(r,k) for k in keys};g=d.loc[(d.frequency==r.frequency)&(d.fuel==r.fuel)&(d.horizon==r.horizon)]
        eligible=r.eligible_models.split(";")
        req(not g.duplicated(["origin","model"]).any(),"Prediction keys")
        pieces=[]
        for split,n in [("validation",r.validation_common_origins),("test",r.test_common_origins)]:
            q=g.loc[g.split==split]
            dates=set.intersection(*[set(q.loc[q.model==name,"origin"]) for name in eligible])
            req(len(dates)==n,"Reproduce original common dates")
            q=q.loc[q.origin.isin(dates)]
            for origin,h in q.groupby("origin"):
                req(h.target_date.nunique()==h.actual_eur_l.nunique()==1,"Actual alignment")
                z=h.set_index("model").prediction_eur_l
                for name,val in [("naive",z["naive"]),("s01_champion",z[r.selected_model]),("equal_blend",.5*(z["naive"]+z[r.selected_model]))]:
                    pieces.append({**meta,"s01_selected_model":r.selected_model,"model":name,"origin":origin,"target_date":h.target_date.iloc[0],"actual_eur_l":h.actual_eur_l.iloc[0],"prediction_eur_l":val,"split":split})
        x=pd.DataFrame(pieces);rows.extend(pieces)
        for (split,name),q in x.groupby(["split","model"]):scores.append({**meta,"split":split,"model":name,**metrics(q)})
        for (year,name),q in x.loc[x.split=="test"].groupby([x.loc[x.split=="test","origin"].dt.year,"model"]):year_scores.append({**meta,"origin_year":int(year),"model":name,**metrics(q)})
        qv=vintage.loc[(vintage.frequency==r.frequency)&(vintage.fuel==r.fuel)&(vintage.horizon==r.horizon)]
        req(len(qv)==1,"Vintage row");v=qv.iloc[0]
        src=source.loc[(source.frequency==r.frequency)&(source.fuel==r.fuel)&(source.period_start==v.origin)]
        req(len(src)==1 and pd.notna(src.price.iloc[0]),"Vintage naive origin")
        nprice=float(src.price.iloc[0]);ch=float(v.prediction_eur_l)
        for name,price in [("naive",nprice),("s01_champion",ch),("equal_blend",.5*(nprice+ch))]:
            h=x.loc[x.model==name].sort_values("origin")
            val=h.loc[h.split=="validation"];fixed=float(np.quantile((val.prediction_eur_l-val.actual_eur_l).abs(),.8,method="higher"))
            if name=="s01_champion":req(abs(fixed-r.interval_radius_eur_l)<1e-10,"Original radius")
            for t in h.loc[h.split=="test"].itertuples():
                n,r80,r90=radii(h,t.origin)
                for kind,rad,nominal in [("validation_fixed80",fixed,.8),("settled_expanding80",r80,.8),("settled_expanding90",r90,.9)]:
                    lo=max(0,t.prediction_eur_l-rad);hi=t.prediction_eur_l+rad
                    iv.append({**meta,"model":name,"origin":t.origin,"target_date":t.target_date,"actual_eur_l":t.actual_eur_l,"prediction_eur_l":t.prediction_eur_l,"method":kind,"nominal":nominal,"calibration_n":len(val) if kind=="validation_fixed80" else n,"lower_eur_l":lo,"upper_eur_l":hi,"covered":lo<=t.actual_eur_l<=hi,"width_eur_l":hi-lo})
            n,r80,r90=radii(h,v.origin)
            for kind,rad,nominal in [("validation_fixed80",fixed,.8),("settled_expanding80",r80,.8),("settled_expanding90",r90,.9)]:
                future.append({**meta,"model":name,"s01_selected_model":r.selected_model,"origin":v.origin,"target_date":v.target_date,"prediction_eur_l":price,"method":kind,"nominal":nominal,"calibration_n":len(val) if kind=="validation_fixed80" else n,"lower_eur_l":max(0,price-rad),"upper_eur_l":price+rad,"forecast_type":"archived_vintage_origin_not_live"})
    x=pd.DataFrame(rows);s=pd.DataFrame(scores);iv=pd.DataFrame(iv);v=pd.DataFrame(future)
    req(len(s)==72 and len(v)==108,"Combination inventory")
    m.save(p,"paired_predictions",x);m.save(p,"model_metrics",s);m.save(p,"year_stress_metrics",pd.DataFrame(year_scores));m.save(p,"test_intervals",iv);m.save(p,"archived_vintage_options",v)
    cov=iv.groupby(keys+["model","method","nominal"],as_index=False).agg(n=("covered","size"),coverage=("covered","mean"),mean_width_eur_l=("width_eur_l","mean"))
    m.save(p,"interval_coverage",cov)
    for (freq,fuel),g in s.loc[s.split=="test"].groupby(["frequency","fuel"]):
        m.plot(p,"P4_S03_combination_"+freq+"_"+fuel,g,"horizon","mae_cent_l","model","Frozen forecast combination — "+freq+" "+fuel,"MAE cent/L")
    for (freq,fuel),g in cov.loc[cov.model=="s01_champion"].groupby(["frequency","fuel"]):
        m.plot(p,"P4_S03_interval_"+freq+"_"+fuel,g,"horizon","coverage","method","Champion interval sensitivity — "+freq+" "+fuel,"fraction")
    return {"series_horizons":len(sel),"metric_rows":len(s),"paired_prediction_rows":len(x),"interval_rows":len(iv),"vintage_option_rows":len(v)}
def fit_arx(q,origin):
    # Fit only reference months strictly before origin (oil observed through origin-1).
    a=q.loc[q.index<origin,["net","oil"]].copy()
    y=np.log(a.net).diff();x=np.log(a.oil).diff()
    d=pd.DataFrame({"y":y,"ar":y.shift(1),"oil0":x,"oil1":x.shift(1),"oil2":x.shift(2)}).dropna()
    X=np.column_stack([np.ones(len(d)),d[["ar","oil0","oil1","oil2"]].to_numpy(float)])
    req(len(d)>=30 and np.linalg.matrix_rank(X)==5,"ARX training coverage/rank")
    b=np.linalg.lstsq(X,d.y.to_numpy(float),rcond=None)[0]
    req(np.isfinite(b).all() and abs(b[1])<1,"Unstable ARX")
    return b,len(d),d.index[-1]
def dynamic_path(q,origin,b,steps=6,oil_factor=1.,excise_delta=0.):
    # Restrict actual Brent to origin-1; origin oil assumed flat, hypothetical shock starts origin+1.
    known=q.loc[q.index<origin,"oil"]
    req(known.index[-1]==origin-pd.offsets.MonthBegin(1) and known.notna().all(),"Oil cutoff")
    oil=np.log(known).diff().dropna().to_dict()
    oil[origin]=0.
    net=float(np.log(q.at[origin,"net"]));dy=net-float(np.log(q.at[origin-pd.offsets.MonthBegin(1),"net"]))
    excise=float(q.at[origin,"excise"]+excise_delta);req(excise>=0,"Negative excise")
    result=[]
    for h in range(1,steps+1):
        t=origin+pd.offsets.MonthBegin(h);oil[t]=float(np.log(oil_factor)) if h==1 else 0.
        dy=float(b[0]+b[1]*dy+b[2]*oil[t]+b[3]*oil[t-pd.offsets.MonthBegin(1)]+b[4]*oil[t-pd.offsets.MonthBegin(2)])
        net+=dy;level=float(np.exp(net));gross=(level+excise)*(1+VAT)
        req(np.isfinite(gross) and gross>0,"Invalid dynamic forecast")
        result.append(dict(horizon=h,target_date=t,net_eur_l=level,excise_eur_l=excise,vat_eur_l=VAT*(level+excise),gross_eur_l=gross,assumed_brent_eur=known.iloc[-1]*oil_factor))
    return result
def dynamic(p,a):
    c=dated(csv(a,P2+"monthly_components"),["month"])
    d=dated(csv(a,P2+"rolling_predictions"),["origin","target_date"])
    d=d.loc[d.model.isin(["gross_naive","s01_selected","market_sarimax","stock_sarimax","net_arima"])].copy()
    rows=[];coeff=[];scenarios=[];fail=[]
    for fuel,g in c.groupby("fuel"):
        q=g.set_index("month").sort_index();req(q.index.equals(pd.date_range("2019-01-01","2026-10-01",freq="MS")),"Monthly calendar")
        for origin,x in d.loc[(d.fuel==fuel)&(d.model=="gross_naive")].groupby("origin"):
            try:
                b,n,last=fit_arx(q,origin);path=dynamic_path(q,origin,b)
                coeff.append(dict(fuel=fuel,origin=origin,n_train=n,last_training_month=last,intercept=b[0],ar1=b[1],oil0=b[2],oil1=b[3],oil2=b[4],oil_sum=b[2:].sum()))
                for r in x.itertuples():
                    f=path[r.horizon-1];req(f["target_date"]==r.target_date,"ARX target key")
                    rows.append(dict(fuel=fuel,origin=origin,target_date=r.target_date,horizon=r.horizon,split=r.split,model="dynamic_arx",prediction_eur_l=f["gross_eur_l"],actual_eur_l=r.actual_gross_eur_l,net_prediction_eur_l=f["net_eur_l"],actual_net_eur_l=r.actual_net_eur_l))
            except Exception as ex:fail.append(dict(fuel=fuel,origin=origin,reason=str(ex)[:250]))
        origin=q.index[-1];b,n,last=fit_arx(q,origin);ref=dynamic_path(q,origin,b)
        coeff.append(dict(fuel=fuel,origin=origin,n_train=n,last_training_month=last,intercept=b[0],ar1=b[1],oil0=b[2],oil1=b[3],oil2=b[4],oil_sum=b[2:].sum()))
        for label,oil,tax in [("unchanged",1.,0.),("oil_down_20pct",.8,0.),("oil_up_20pct",1.2,0.),("excise_down_10cent",1.,-.1),("excise_up_10cent",1.,.1),("oil_up_excise_down",1.2,-.1)]:
            for z in dynamic_path(q,origin,b,oil_factor=oil,excise_delta=tax):
                scenarios.append(dict(fuel=fuel,origin=origin,scenario=label,oil_factor=oil,excise_delta_eur_l=tax,**z,delta_vs_unchanged_cent_l=100*(z["gross_eur_l"]-ref[z["horizon"]-1]["gross_eur_l"]),forecast_type="conditional_archived_origin_not_live"))
    a=pd.DataFrame(rows);req(not a.empty,"No dynamic predictions")
    old=d.rename(columns={"prediction_gross_eur_l":"prediction_eur_l","actual_gross_eur_l":"actual_eur_l","prediction_net_eur_l":"net_prediction_eur_l"})
    keep=["fuel","origin","target_date","horizon","split","model","prediction_eur_l","actual_eur_l","net_prediction_eur_l","actual_net_eur_l"]
    v=pd.concat([a[keep],old[keep]],ignore_index=True);scores=[]
    req(not v.duplicated(["fuel","origin","horizon","model"]).any(),"Dynamic comparison keys")
    for (fuel,h,split),g in v.groupby(["fuel","horizon","split"]):
        common=set.intersection(*[set(g.loc[g.model==name,"origin"]) for name in ["gross_naive","s01_selected","market_sarimax","stock_sarimax","net_arima","dynamic_arx"]])
        req(len(common)>=8,"ARX common dates")
        g=g.loc[g.origin.isin(common)]
        for name,x in g.groupby("model"):scores.append(dict(fuel=fuel,horizon=h,split=split,model=name,**metrics(x)))
    s=pd.DataFrame(scores);z=pd.DataFrame(scenarios)
    req(len(s)==72 and len(z)==72,"ARX inventory")
    req(np.allclose(z.gross_eur_l,z.net_eur_l+z.excise_eur_l+z.vat_eur_l,atol=1e-10,rtol=0),"Tax accounting")
    req(np.allclose(z.loc[z.scenario=="excise_down_10cent","delta_vs_unchanged_cent_l"],-12.2,atol=1e-8,rtol=0),"Tax sensitivity")
    m.save(p,"paired_predictions",v);m.save(p,"model_metrics",s);m.save(p,"coefficients",pd.DataFrame(coeff));m.save(p,"fit_failures",pd.DataFrame(fail) if fail else pd.DataFrame(columns=["fuel","origin","reason"]));m.save(p,"conditional_scenarios",z)
    for fuel,g in z.groupby("fuel"):m.plot(p,"P4_S03_dynamic_scenarios_"+fuel,g,"target_date","gross_eur_l","scenario","Dynamic ARX scenarios — "+fuel,"EUR/L")
    for fuel,g in s.loc[s.split=="test"].groupby("fuel"):m.plot(p,"P4_S03_dynamic_mae_"+fuel,g,"horizon","mae_cent_l","model","Dynamic model comparison — "+fuel,"MAE cent/L")
    return {"new_predictions":len(a),"score_rows":len(s),"scenarios":len(z),"failed_fits":len(fail),"coefficient_rows":len(coeff),"future_actual_covariates_used":False,"direction_not_constrained":True}
def selftest():
    rng=np.random.default_rng(42);idx=pd.date_range("2019-01-01",periods=60,freq="MS")
    q=pd.DataFrame({"oil":np.exp(4+np.cumsum(rng.normal(0,.1,60))),"net":np.exp(np.cumsum(rng.normal(0,.03,60))),"excise":.6},index=idx)
    o=idx[50];b=np.array([0.,.2,.3,.1,.05])
    a=dynamic_path(q,o,b);x=q.copy();x.loc[x.index>=o,"oil"]=9999.;x.loc[x.index>o,["net","excise"]]=9999.
    req(a==dynamic_path(x,o,b),"Future covariate/target mutation")
    req(dynamic_path(q,o,b,oil_factor=1.2)[0]["gross_eur_l"]>a[0]["gross_eur_l"],"Positive coefficient fixture")
    h=pd.DataFrame({"target_date":idx,"prediction_eur_l":1.,"actual_eur_l":1.+np.arange(60)/100})
    r=radii(h,o);h.loc[h.target_date>=o,"actual_eur_l"]=9999.;req(r==radii(h,o),"Unsettled residual mutation")
    print("P4_S03_SELF_TEST_PASS",flush=True)
def main():
    ap=argparse.ArgumentParser()
    for arg in ["p4-s01","p4-s02","out"]:ap.add_argument("--"+arg,type=Path)
    ap.add_argument("--self-test",action="store_true");x=ap.parse_args();selftest()
    if x.self_test:return
    req(all([x.p4_s01,x.p4_s02,x.out]),"Required paths")
    out=x.out.resolve();req(not out.exists() and not out.is_relative_to(ROOT),"New external output");out.mkdir(parents=True)
    meta={"commit":subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip(),"backup_sha256":m.BACKUP,"p4_s01_archive_sha256":s01.PIN,"p4_s02_archive_sha256":s02.PIN,"scientific_review_pending":True,"test_previously_explored":True}
    import importlib.metadata as md
    meta["packages"]={k:md.version(k) for k in ["pandas","numpy","matplotlib","scipy"]}
    start=time.perf_counter();status={}
    try:
        a=s01.verify(x.p4_s01);b=s02.verify(x.p4_s02)
        with threadpool_limits(limits=1):
            for name,fn,z in [("03-forecast-robustness",combination,a),("04-dynamic-scenarios",dynamic,b)]:
                p=out/name;folders(p)
                try:
                    qa=fn(p,z);e.manifest(p,name,qa,meta,"RUN_PASS");status[name]="RUN_PASS";print("ANALYSIS_RUN_PASS",name,qa,flush=True)
                except Exception as ex:
                    qa={"error":type(ex).__name__,"detail":str(ex)[:1000]};e.manifest(p,name,qa,meta,"PARTIAL");status[name]="PARTIAL";print("ANALYSIS_PARTIAL",name,qa,flush=True)
    except Exception as ex:
        e.dump(out/"error.json",{"error":type(ex).__name__,"detail":str(ex)[:1000]});print("P4_S03_STOP",str(ex)[:300],flush=True)
    finally:
        ok=len(status)==2 and all(v=="RUN_PASS" for v in status.values())
        e.dump(out/"summary.json",{**meta,"status":"RUN_PASS" if ok else "PARTIAL","analyses":status,"seconds":round(time.perf_counter()-start,3),"png_figures":len(list(out.rglob("*.png"))),"chart_csv":len(list(out.glob("**/chart_data/*.csv"))),"sql_access":False})
        dest=out.parent/(out.name+"_EVIDENCE.zip")
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.rglob("*")):
                if f.is_file():z.write(f,f.relative_to(out).as_posix())
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("P4_S03_EVIDENCE",dest,m.sha(dest),flush=True)
    if not ok:sys.exit(2)
if __name__=="__main__":main()
