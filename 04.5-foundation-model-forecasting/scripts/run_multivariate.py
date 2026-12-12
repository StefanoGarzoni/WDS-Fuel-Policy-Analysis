#!/usr/bin/env python3
"""P45-S03: matched-window native multivariate and external XReg ablation."""
import argparse,io,json,os,subprocess,sys,time,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import run_foundation as f
import archive_univariate as au
sys.path.insert(0,str(f.ROOT/"03-statistical-ai-analysis/market-common"))
import archive_s06 as s06
req=f.req
FUELS=["petrol","diesel"]
WINDOW={"month":30,"week":156}
GROUPS={"market":["brent_eur","fx_eur_per_usd"],"fiscal":["petrol_excise","diesel_excise"],"supply":["emergency_stock"],"demand":["petrol_demand","diesel_demand"],"mobility":["bev_share","phev_share","registrations"]}
LAGS={"market_month":1,"market_week":0,"fiscal":1,"supply":3,"demand":2,"mobility":2}
SIX="08-advanced-discovery/"
KEY=["frequency","fuel","origin","target_date","horizon","split"]
def frame(z,n):
    return pd.read_csv(io.BytesIO(z[n]),parse_dates=["month"]).set_index("month")
def panels(p4,p3):
    src=f.read(p4,"source_panel",["period_start"])
    v=frame(p3,SIX+"A08.1/outputs/integrated_monthly_panel.csv")
    stock=frame(p3,SIX+"A08.3/outputs/supply_panel.csv")
    req(v.index.equals(pd.date_range("2019-01-01","2026-10-01",freq="MS")),"Integrated calendar")
    req(not stock.index.duplicated().any(),"Stock duplicate")
    result={}
    for freq in ["week","month"]:
        raw={}
        for fuel in FUELS:
            q=src.loc[(src.frequency==freq)&(src.fuel==fuel)].sort_values("period_start").set_index("period_start")
            req(not q.index.duplicated().any(),"Price duplicate")
            req(np.allclose(q.history,q.price.ffill(),equal_nan=True,atol=1e-12,rtol=0),"Price history")
            raw[fuel]=q
        p=raw["petrol"];d=raw["diesel"]
        req(p.index.equals(d.index),"Fuel calendar mismatch")
        z=pd.DataFrame({"petrol":p.history,"diesel":d.history})
        if freq=="week":
            req(np.allclose(p[["eur","fx"]],d[["eur","fx"]],equal_nan=True,atol=1e-12,rtol=0),"Weekly market identity")
            # P4 source_panel already uses the preceding completed oil/FX week.
            z["brent_eur"]=p.eur.ffill();z["fx_eur_per_usd"]=p.fx.ffill()
        else:
            for fuel in FUELS:
                req(np.allclose(raw[fuel].price.reindex(v.index),v[fuel+"_mase_retail_price_eur_l"],rtol=0,atol=1e-9),"MASE identity "+fuel)
            z["brent_eur"]=v.eur.shift(1);z["fx_eur_per_usd"]=v.fx.shift(1)
            for fuel in FUELS:
                z[fuel+"_excise"]=v[fuel+"_mase_excise_eur_l"].shift(1)
                z[fuel+"_demand"]=v[fuel+"_consumption_tonnes"].shift(2)
            req(stock.index.equals(pd.date_range(stock.index.min(),stock.index.max(),freq="MS")),"Stock calendar")
            z["emergency_stock"]=stock.emergency_stock.shift(3).reindex(z.index)
            # Shift on a complete calendar including the later months with missing raw stocks.
            z["emergency_stock"]=stock.emergency_stock.reindex(pd.date_range(stock.index.min(),z.index.max(),freq="MS")).shift(3).reindex(z.index)
            for col,source in [("bev_share","bev_share_pct"),("phev_share","phev_share_pct"),("registrations","all_registrations")]:
                z[col]=v[source].shift(2)
        z.index.name="period_start";result[freq]=z
    return result
def configurations(freq):
    if freq=="week":return [("matched_univariate",[]),("joint",[]),("market",["market"])]
    return [("matched_univariate",[]),("joint",[]),("market",["market"]),("full",list(GROUPS))]+[("without_"+g,[k for k in GROUPS if k!=g]) for g in GROUPS]
def window(p,origin,freq):
    q=p.loc[:origin].tail(WINDOW[freq])
    req(len(q)==WINDOW[freq] and q.index[-1]==origin,"Matched window")
    req(np.isfinite(q.to_numpy(float)).all(),"Missing context "+freq+" "+str(origin))
    return q
def cols(groups):return [c for g in groups for c in GROUPS[g]]
def native(model,obj,q,groups,h):
    import torch
    y=q[FUELS].to_numpy(dtype=np.float32).T
    c=cols(groups)
    with torch.inference_mode():
        if model=="timesfm30":
            kw={"past_only_covariates":[q[c].to_numpy(dtype=np.float32).T]} if c else {}
            res=list(obj.predict_batch([y],horizon=h,return_quantiles=True,use_symmetric_averaging=False,**kw))
            req(len(res)==1,"TimesFM3 joint output count")
            a=np.asarray(res[0].quantiles)
            req(a.shape==(2,h,9),"TimesFM3 joint shape "+str(a.shape))
            a=a[:,:,[0,4,8]]
        else:
            item={"target":y}
            if c:item["past_covariates"]={k:q[k].to_numpy(dtype=np.float32) for k in c}
            res,_=obj.predict_quantiles([item],prediction_length=h,quantile_levels=[.1,.5,.9],batch_size=32)
            req(len(res)==1,"Chronos joint count");a=res[0].detach().cpu().numpy()
    req(a.shape==(2,h,3) and np.isfinite(a).all(),"Native joint output")
    return a.astype(float)
def configure_xreg(obj):
    import timesfm
    obj.compile(timesfm.ForecastConfig(max_context=1024,max_horizon=64,normalize_inputs=True,per_core_batch_size=1,use_continuous_quantile_head=True,force_flip_invariance=True,infer_is_positive=False,fix_quantile_crossing=True,return_backcast=True))
def xreg(obj,q,groups,h):
    # Separate regressions per fuel; other fuel is an external regressor, not native joint attention.
    # All unknown future covariates are persisted at the last available context value.
    import torch
    out=[]
    for fuel in FUELS:
        c=[x for x in FUELS if x!=fuel]+cols(groups)
        cov={}
        for k in c:
            v=q[k].to_numpy(float)
            scale=float(v.std());v=(v-v.mean())/(scale if scale>1e-12 else 1.)
            cov[k]=[np.r_[v,np.repeat(v[-1],h)]]
        with torch.inference_mode():
            _,a=obj.forecast_with_covariates(inputs=[q[fuel].to_numpy(float)],dynamic_numerical_covariates=cov,xreg_mode="xreg + timesfm",ridge=1.,force_on_cpu=True)
        a=np.asarray(a)
        req(a.shape==(1,h,10),"XReg quantile shape "+str(a.shape))
        out.append(a[0][:,[1,5,9]])
    a=np.stack(out)
    req(a.shape==(2,h,3) and np.isfinite(a).all(),"XReg output")
    return a.astype(float)
def call(model,obj,q,name,groups,h):
    if name=="matched_univariate":
        return np.stack([f.predict(model,obj,q[k].to_numpy(float),h) for k in FUELS])
    return xreg(obj,q,groups,h) if model=="timesfm25" else native(model,obj,q,groups,h)
def package_map(s):
    d={}
    for line in s.splitlines():
        if "==" in line:
            k,v=line.split("==",1);d[k.lower().replace("_","-")]=v
        elif line.strip():raise RuntimeError("Unexpected pip freeze line "+line[:80])
    return d
def verify_env(model,evidence,out):
    old=package_map(evidence["01-local-model-setup/outputs/"+model+"/pip-freeze.txt"].decode())
    current=subprocess.check_output([sys.executable,"-m","pip","freeze"],text=True)
    (out/"pip-freeze.txt").write_text(current,encoding="utf-8")
    new=package_map(current)
    req(all(new.get(k)==v for k,v in old.items()),"Original dependency versions changed")
    if model!="timesfm25":req(new==old,"Unexpected native environment change")
    else:
        for k,v in {"jax":"0.4.38","jaxlib":"0.4.38","scipy":"1.15.3","scikit-learn":"1.6.1"}.items():req(new.get(k)==v,"XReg dependency pin "+k)
    return {k:v for k,v in new.items() if k not in old}
def data_check(pan,ev):
    for (freq,origin),_ in ev.groupby(["frequency","origin"]):
        q=window(pan[freq],origin,freq)
        # Later rows must have no effect on the input window.
        altered=pan[freq].copy();altered.loc[altered.index>origin]=99999.
        req(q.equals(window(altered,origin,freq)),"Future mutation failed")
def metrics(out,d,evidence,model,comp):
    old=pd.read_csv(io.BytesIO(evidence["02-univariate-zero-shot/outputs/"+model+"/predictions.csv"]),parse_dates=["origin","target_date"])
    old=old[KEY+["actual_eur_l","q10","q50","q90"]].rename(columns={"q50":"s02_q50"})
    z=d.loc[d.split!="archived_origin"].copy()
    req(not z.duplicated(KEY+["variant"]).any(),"Duplicate prediction")
    z=z.merge(old[KEY+["actual_eur_l","s02_q50"]],on=KEY,validate="many_to_one",suffixes=("","_s02"))
    req(len(z)==len(d.loc[d.split!="archived_origin"]) and np.allclose(z.actual_eur_l,z.actual_eur_l_s02,atol=1e-12,rtol=0),"S02 key mismatch")
    ch=comp.loc[comp.phase4_champion,KEY+["phase4_prediction"]]
    expected=len(z)
    z=z.merge(ch,on=KEY,validate="many_to_one")
    req(len(z)==expected,"P4 champion key coverage")
    ctrl=z.loc[z.variant=="matched_univariate",KEY+["q50"]].rename(columns={"q50":"control_q50"})
    req(not ctrl.duplicated(KEY).any(),"Control keys")
    z=z.merge(ctrl,on=KEY,validate="many_to_one")
    req(len(z)==expected,"Matched control key coverage")
    joint=z.loc[z.variant=="joint",KEY+["q50"]].rename(columns={"q50":"joint_q50"})
    z=z.merge(joint,on=KEY,how="left",validate="many_to_one")
    full=z.loc[z.variant=="full",KEY+["q50"]].rename(columns={"q50":"full_q50"})
    z=z.merge(full,on=KEY,how="left",validate="many_to_one")
    scores=[]
    release=pd.Timestamp(f.REG[model][4])
    for (freq,fuel,h,split,variant),g in z.groupby(["frequency","fuel","horizon","split","variant"]):
        for cohort,p in [("all",g),("post_model_release",g.loc[g.origin>release]),("post_all_release",g.loc[g.origin>pd.Timestamp("2026-08-31")]),("2025_origin",g.loc[g.origin.dt.year==2025]),("2026_origin",g.loc[g.origin.dt.year==2026])]:
            if p.empty:continue
            y=p.actual_eur_l;err=100*(p.q50-y)
            mae=float(err.abs().mean())
            row=dict(model=model,frequency=freq,fuel=fuel,horizon=int(h),split=split,variant=variant,cohort=cohort,n=len(p),mae_cent_l=mae,rmse_cent_l=float(np.sqrt((err**2).mean())),bias_cent_l=float(err.mean()),coverage=float(y.between(p.q10,p.q90).mean()),width_eur_l=float((p.q90-p.q10).mean()),quantile_crossings=int(((p.q10>p.q50)|(p.q50>p.q90)).sum()))
            for k in ["s02_q50","phase4_prediction","control_q50","joint_q50","full_q50"]:
                if p[k].notna().all():
                    v=float(100*(p[k]-y).abs().mean());row[k+"_mae_cent_l"]=v;row["gain_vs_"+k+"_cent_l"]=v-mae
            for prob,c in [(.1,"q10"),(.5,"q50"),(.9,"q90")]:
                delta=y-p[c];row["pinball_"+c+"_cent_l"]=float(100*np.maximum(prob*delta,(prob-1)*delta).mean())
            scores.append(row)
    f.save(out,"matched_comparisons",z);f.save(out,"metrics",pd.DataFrame(scores))
def run(a,out):
    evidence=au.verify(a.downloads)
    p4=f.s01.verify(a.s01);p3=s06.verify(a.s06)
    ev,comp,_=f.contexts(p4);pan=panels(p4,p3)
    data_check(pan,ev)
    for freq,p in pan.items():f.save(out,"context_panel_"+freq,p.reset_index())
    environment=f.env(a.model);added=verify_env(a.model,evidence,out)
    r=json.loads(evidence["01-local-model-setup/outputs/"+a.model+"/receipt.json"])
    path=a.cache/a.model/r["revision"];req(f.inventory(path)==r["files"],"Checkpoint bytes")
    t=time.perf_counter();obj=f.load(a.model,path);load_seconds=time.perf_counter()-t
    # Smoke each API using real but non-future context, before the larger run.
    q=window(pan["month"],pd.Timestamp("2022-01-01"),"month")
    smoke=f.predict(a.model,obj,q.petrol.to_numpy(float),6)
    if a.model=="timesfm25":
        configure_xreg(obj);test=xreg(obj,q,list(GROUPS),6)
        # Restore exact original S02 configuration for the matched univariate control.
        import timesfm
        obj.compile(timesfm.ForecastConfig(max_context=1024,max_horizon=64,normalize_inputs=True,per_core_batch_size=1,use_continuous_quantile_head=True,force_flip_invariance=True,infer_is_positive=False,fix_quantile_crossing=True))
    else:test=native(a.model,obj,q,list(GROUPS),6)
    f.dump(out/"smoke.json",{"model":a.model,"univariate_shape":list(smoke.shape),"full_shape":list(test.shape),"full_quantiles":test.tolist(),"source_future_mutation_pass":True})
    print("P45_S03_SMOKE_PASS",a.model,flush=True)
    rows=[];fails=[];expected=0;calls=0;peak=f.rss();total=0.
    # All matched controls first (unchanged S02 configuration), then XReg compile once.
    jobs=[]
    for freq in ["week","month"]:
        for variant,groups in configurations(freq):
            for origin,g in ev.loc[ev.frequency==freq].groupby("origin"):
                jobs.append((freq,variant,groups,origin,g))
                expected+=len(g)
    req(expected==3906 and len(jobs)==705,"Frozen S03 evaluation census")
    jobs.sort(key=lambda t:(t[1]!="matched_univariate",t[0],t[1],t[3]))
    configured=False
    for i,(freq,variant,groups,origin,g) in enumerate(jobs,1):
        try:
            if a.model=="timesfm25" and variant!="matched_univariate" and not configured:
                configure_xreg(obj);configured=True
            q=window(pan[freq],origin,freq)
            t=time.perf_counter();v=call(a.model,obj,q,variant,groups,f.H[freq]);dt=time.perf_counter()-t
            calls+=1;total+=dt;peak=max(peak,f.rss())
            for rec in g.to_dict("records"):
                arr=v[FUELS.index(rec["fuel"]),rec["horizon"]-1]
                rows.append({**rec,"model":a.model,"variant":variant,"groups":";".join(groups),"context_start":q.index[0],"context_n":len(q),"q10":arr[0],"q50":arr[1],"q90":arr[2],"context_call_seconds":dt,"quantile_crossing":bool(arr[0]>arr[1] or arr[1]>arr[2]),"mode":"univariate" if variant=="matched_univariate" else ("external_xreg_persistence" if a.model=="timesfm25" else "native_past_only")})
        except Exception as ex:
            fails.append(dict(frequency=freq,variant=variant,origin=origin,expected_rows=len(g),reason=type(ex).__name__+": "+str(ex)[:500]))
        if i%50==0 or i==len(jobs):print("P45_S03_PROGRESS",a.model,i,len(jobs),"failures",len(fails),flush=True)
    d=pd.DataFrame(rows);f.save(out,"predictions",d);f.save(out,"failures",pd.DataFrame(fails,columns=["frequency","variant","origin","expected_rows","reason"]))
    req(len(d)>0,"No predictions")
    req(not d.duplicated(KEY+["variant"]).any(),"Prediction keys")
    # Require complete matched variants; retain raw partial data before failing.
    if len(d)==expected and not fails:metrics(out,d,evidence,a.model,comp)
    f.dump(out/"receipt.json",dict(status="RUN_PASS" if len(d)==expected and not fails else "PARTIAL",model=a.model,revision=r["revision"],environment=environment,additional_dependencies=added,source_p4_sha256=f.s01.PIN,source_p3_sha256=s06.PIN,window=WINDOW,availability_reference_lags=LAGS,expected_rows=expected,prediction_rows=len(d),successful_calls=calls,failed_calls=len(fails),load_seconds=load_seconds,inference_seconds=total,rss_max_sampled_bytes=peak,neural_weights_updated=False,future_actual_covariates_used=False,xreg_future_assumption="last_available_value_persistence" if a.model=="timesfm25" else None,point_in_time_certified=False))
    req(len(d)==expected and not fails,"Incomplete S03 coverage")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",choices=f.REG,required=True)
    for k in ["downloads","s01","s06","cache","out"]:p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();req(not out.exists() and not out.is_relative_to(f.ROOT),"External new output");out.mkdir(parents=True)
    os.environ["HF_HUB_OFFLINE"]="1";os.environ["TRANSFORMERS_OFFLINE"]="1";os.environ["JAX_PLATFORMS"]="cpu"
    t=time.perf_counter();status="PARTIAL"
    try:
        run(a,out);status="RUN_PASS";print("P45_S03_RUN_PASS",a.model,flush=True)
    except Exception as ex:
        f.dump(out/"error.json",{"type":type(ex).__name__,"detail":str(ex)[:2000]});print("P45_S03_STOP",a.model,type(ex).__name__,str(ex)[:500],flush=True)
    finally:
        f.dump(out/"summary.json",dict(status=status,model=a.model,stage="multivariate",seconds=time.perf_counter()-t,code_commit=subprocess.check_output(["git","-C",str(f.ROOT),"rev-parse","HEAD"],text=True).strip()))
        f.dump(out/"manifest.json",{"artifacts":f.inventory(out)})
        dest=out.parent/(out.name+"_EVIDENCE.zip")
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for x in sorted(out.rglob("*")):
                if x.is_file():z.write(x,x.relative_to(out).as_posix())
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("P45_S03_EVIDENCE",dest,f.sha(dest),flush=True)
    if status!="RUN_PASS":sys.exit(2)
if __name__=="__main__":main()
