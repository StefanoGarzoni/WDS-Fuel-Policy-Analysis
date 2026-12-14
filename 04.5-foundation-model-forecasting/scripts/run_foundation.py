#!/usr/bin/env python3
"""P45-S01/S02 local checkpoint preparation and frozen Phase 4 evaluation."""
import argparse,hashlib,io,json,os,platform,subprocess,sys,time,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"04-time-series-forecasting/scripts"))
import archive_forecast_s01 as s01
REG={
 "timesfm25":("google/timesfm-2.5-200m-pytorch","1d95242","timesfm","2.0.2","2025-10-02"),
 "timesfm30":("google/timesfm-3.0-pytorch","2f9d3c45d5de6fd2c4107c48aa65622e12d42ad9","timesfm","3.0.2","2026-08-31"),
 "chronos2":("amazon/chronos-2","29ec376","chronos-forecasting","2.3.2","2025-10-30")
}
PREFIX="01-forecast-benchmark/outputs/"
H={"month":6,"week":12}
def req(ok,msg):
    if not ok:raise RuntimeError(msg)
def dump(p,x):p.write_text(json.dumps(x,indent=2,default=str,allow_nan=False)+"\n",encoding="utf-8")
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def inventory(p):
    return [{"path":f.relative_to(p).as_posix(),"bytes":f.stat().st_size,"sha256":sha(f)} for f in sorted(p.rglob("*")) if f.is_file() and ".cache" not in f.relative_to(p).parts]
def read(z,n,dates=()):return pd.read_csv(io.BytesIO(z[PREFIX+n+".csv"]),parse_dates=list(dates))
def save(p,n,x):x.to_csv(p/(n+".csv"),index=False,date_format="%Y-%m-%d")
def rss():
    import psutil
    return psutil.Process().memory_info().rss
def env(model):
    import torch,importlib.metadata as md
    spec=REG[model];req(md.version(spec[2])==spec[3],"Package pin")
    req(torch.__version__.split("+")[0]=="2.8.0" and not torch.cuda.is_available(),"CPU Torch pin")
    torch.set_num_threads(8);torch.set_num_interop_threads(1);torch.manual_seed(42);np.random.seed(42)
    return dict(python=sys.version,platform=platform.platform(),logical_cpu=os.cpu_count(),torch=torch.__version__,model_package=spec[2],model_package_version=spec[3],torch_threads=torch.get_num_threads(),device="cpu")
def download(model,cache):
    from huggingface_hub import HfApi,snapshot_download
    repo,revision,*_=REG[model]
    info=HfApi().model_info(repo,revision=revision)
    req(len(info.sha)==40 and info.sha.startswith(revision),"Revision pin")
    p=cache/model/info.sha;p.mkdir(parents=True,exist_ok=True)
    snapshot_download(repo_id=repo,revision=info.sha,local_dir=str(p),allow_patterns=["*.safetensors","*.json","*.yaml","*.yml","README.md","LICENSE*","NOTICE*"])
    files=inventory(p)
    req(any(x["path"].endswith(".safetensors") for x in files),"Missing safetensors")
    req(any(x["path"]=="config.json" for x in files),"Missing config")
    req(not any(x["path"].endswith((".bin",".pt",".py",".pkl")) for x in files),"Unexpected file")
    return p,dict(model=model,repo_id=repo,revision=info.sha,files=files,snapshot_bytes=sum(x["bytes"] for x in files))
def load(model,p):
    import torch
    if model=="timesfm25":
        import timesfm
        obj=timesfm.TimesFM_2p5_200M_torch.from_pretrained(str(p),torch_compile=False,local_files_only=True)
        obj.compile(timesfm.ForecastConfig(max_context=1024,max_horizon=64,normalize_inputs=True,per_core_batch_size=1,use_continuous_quantile_head=True,force_flip_invariance=True,infer_is_positive=False,fix_quantile_crossing=True))
    elif model=="timesfm30":
        from timesfm3 import TimesFM3Evaluator,ModelConfig
        obj=TimesFM3Evaluator(ModelConfig(checkpoint_path=str(p),per_core_batch_size=1,device="cpu"))
    else:
        from chronos import Chronos2Pipeline
        obj=Chronos2Pipeline.from_pretrained(str(p),device_map="cpu",torch_dtype=torch.float32,local_files_only=True)
    return obj
def predict(model,obj,context,h):
    import torch
    x=np.asarray(context,dtype=np.float32)
    req(x.ndim==1 and len(x)>=24 and np.isfinite(x).all(),"Context")
    with torch.inference_mode():
        if model=="timesfm25":
            _,q=obj.forecast(horizon=h,inputs=[x]);q=np.asarray(q)
            req(q.shape==(1,h,10),"TimesFM2.5 shape "+str(q.shape));q=q[0][:,[1,5,9]]
        elif model=="timesfm30":
            result=list(obj.predict_batch([x],horizon=h,return_quantiles=True,use_symmetric_averaging=False))
            req(len(result)==1,"TimesFM3 output count")
            q=np.asarray(result[0].quantiles);req(q.shape==(h,9),"TimesFM3 shape "+str(q.shape));q=q[:,[0,4,8]]
        else:
            q,_=obj.predict_quantiles([x],prediction_length=h,quantile_levels=[.1,.5,.9],batch_size=1)
            req(len(q)==1,"Chronos output count");q=q[0].detach().cpu().numpy()
            req(q.shape==(1,h,3),"Chronos shape "+str(q.shape));q=q[0]
    req(q.shape==(h,3) and np.isfinite(q).all(),"Nonfinite output")
    return q.astype(float)
def prepare(a,out,environment):
    p,r=download(a.model,a.cache)
    # Preserve downloaded pins even if API smoke fails.
    dump(out/"checkpoint_inventory.json",r)
    os.environ["HF_HUB_OFFLINE"]="1";os.environ["TRANSFORMERS_OFFLINE"]="1"
    t=time.perf_counter();obj=load(a.model,p);load_time=time.perf_counter()-t
    x=1.5+.01*np.arange(96)/96+.06*np.sin(np.arange(96)*2*np.pi/12)
    t=time.perf_counter();q=predict(a.model,obj,x,12);dt=time.perf_counter()-t
    q2=predict(a.model,obj,x,12)
    req(np.allclose(q,q2,rtol=1e-5,atol=1e-6),"Nonrepeatable smoke")
    r.update(environment=environment,status="PREPARE_PASS",model_load_seconds=load_time,smoke_seconds=dt,rss_bytes_after_smoke=rss(),smoke_repeat_max_difference=float(np.max(np.abs(q-q2))),smoke_quantiles=q.tolist())
    dump(out/"receipt.json",r)
    print("P45_PREPARE_PASS",a.model,r["revision"],flush=True)
def contexts(data):
    src=read(data,"source_panel",["period_start"])
    pred=read(data,"rolling_predictions",["origin","target_date"])
    sel=read(data,"model_selection");vintage=read(data,"vintage_forecasts",["origin","target_date"])
    req(len(sel)==12,"Phase4 selection count")
    ctx={};ev=[];comp=[]
    for r in sel.itertuples():
        f,k,h=r.frequency,r.fuel,int(r.horizon)
        g=pred.loc[(pred.frequency==f)&(pred.fuel==k)&(pred.horizon==h)]
        eligible=r.eligible_models.split(";")
        req(not g.duplicated(["origin","model"]).any(),"Duplicate Phase4 row")
        for split,n in [("validation",r.validation_common_origins),("test",r.test_common_origins)]:
            p=g.loc[g.split==split]
            dates=set.intersection(*[set(p.loc[p.model==name,"origin"]) for name in eligible])
            req(len(dates)==n,"Common origin count")
            for o,q in p.loc[p.origin.isin(dates)].groupby("origin"):
                req(q.target_date.nunique()==q.actual_eur_l.nunique()==1,"Actual alignment")
                meta=dict(frequency=f,fuel=k,horizon=h,origin=o,target_date=q.target_date.iloc[0],actual_eur_l=float(q.actual_eur_l.iloc[0]),split=split)
                ev.append(meta)
                for v in q.loc[q.model.isin(eligible)].itertuples():
                    comp.append({**meta,"phase4_model":v.model,"phase4_prediction":v.prediction_eur_l,"phase4_champion":v.model==r.selected_model})
        z=vintage.loc[(vintage.frequency==f)&(vintage.fuel==k)&(vintage.horizon==h)]
        req(len(z)==1,"Vintage row");v=z.iloc[0]
        ev.append(dict(frequency=f,fuel=k,horizon=h,origin=v.origin,target_date=v.target_date,actual_eur_l=np.nan,split="archived_origin"))
    ev=pd.DataFrame(ev)
    req(len(ev)==676 and not ev.duplicated(["frequency","fuel","origin","horizon"]).any(),"Exact evaluation inventory")
    for (f,k),g in src.groupby(["frequency","fuel"]):
        g=g.sort_values("period_start").set_index("period_start")
        req(g.index.equals(pd.date_range(g.index.min(),g.index.max(),freq="MS" if f=="month" else "W-MON")),"Source calendar")
        history=g.price.ffill()
        req(np.allclose(history,g.history,equal_nan=True,rtol=0,atol=1e-12),"Stored context mismatch")
        for o in ev.loc[(ev.frequency==f)&(ev.fuel==k),"origin"].unique():
            o=pd.Timestamp(o);req(o in g.index and pd.notna(g.at[o,"price"]),"Origin not observed")
            x=history.loc[:o].dropna();req(x.index[-1]==o and len(x)<=1024,"Context range")
            ctx[(f,k,o)]=x.to_numpy(float)
        q=ev.loc[(ev.frequency==f)&(ev.fuel==k)&(ev.split!="archived_origin")]
        req(np.allclose(g.price.reindex(q.target_date),q.actual_eur_l,rtol=0,atol=1e-9),"Target source mismatch")
    return ev,pd.DataFrame(comp),ctx
def summarize(out,d,comp,model):
    rows=[];comparisons=[]
    keys=["frequency","fuel","horizon","origin","target_date","split"]
    z=d.loc[d.split!="archived_origin"].copy()
    req(not z.duplicated(keys).any(),"Duplicate foundation key")
    release=pd.Timestamp(REG[model][4])
    z["error"]=z.q50-z.actual_eur_l
    for (f,k,h,s),g in z.groupby(["frequency","fuel","horizon","split"]):
        cohorts=[("all",g),("post_model_release",g.loc[g.origin>release]),("post_all_release",g.loc[g.origin>pd.Timestamp("2026-08-31")]),("2025_origin",g.loc[g.origin.dt.year==2025]),("2026_origin",g.loc[g.origin.dt.year==2026])]
        for cohort,p in cohorts:
            if p.empty:continue
            base=dict(frequency=f,fuel=k,horizon=int(h),split=s,cohort=cohort,n=len(p),model=model)
            err=p.error
            metrics=dict(mae_cent_l=float(100*err.abs().mean()),rmse_cent_l=float(100*np.sqrt((err**2).mean())),bias_cent_l=float(100*err.mean()),interval_coverage=float(((p.actual_eur_l>=p.q10)&(p.actual_eur_l<=p.q90)).mean()),interval_width_eur_l=float((p.q90-p.q10).mean()),quantile_crossings=int(((p.q10>p.q50)|(p.q50>p.q90)).sum()))
            for q,c in [(.1,"q10"),(.5,"q50"),(.9,"q90")]:
                delta=p.actual_eur_l-p[c];metrics["pinball_"+c+"_cent_l"]=float(100*np.maximum(q*delta,(q-1)*delta).mean())
            rows.append({**base,**metrics})
            joint=p.merge(comp,on=keys,validate="one_to_many",suffixes=("","_p4"))
            req(np.allclose(joint.actual_eur_l,joint.actual_eur_l_p4,rtol=0,atol=1e-12),"Comparator actual")
            for name,j in joint.groupby("phase4_model"):
                err1=100*(j.q50-j.actual_eur_l);err2=100*(j.phase4_prediction-j.actual_eur_l)
                comparisons.append({**base,"n":len(j),"phase4_model":name,"phase4_champion":bool(j.phase4_champion.all()),"foundation_mae_cent_l":float(err1.abs().mean()),"phase4_mae_cent_l":float(err2.abs().mean()),"mae_gain_cent_l":float(err2.abs().mean()-err1.abs().mean()),"foundation_rmse_cent_l":float(np.sqrt((err1**2).mean())),"phase4_rmse_cent_l":float(np.sqrt((err2**2).mean()))})
    save(out,"metrics",pd.DataFrame(rows));save(out,"phase4_comparisons",pd.DataFrame(comparisons))
def benchmark(a,out,environment):
    r=json.loads(a.receipt.read_text(encoding="utf-8"));req(r["status"]=="PREPARE_PASS" and r["model"]==a.model,"Prepare receipt")
    req(r["revision"].startswith(REG[a.model][1]),"Checkpoint pin")
    req(r["environment"]["torch"]==environment["torch"] and r["environment"]["model_package_version"]==environment["model_package_version"],"Environment drift")
    p=a.cache/a.model/r["revision"];req(inventory(p)==r["files"],"Checkpoint bytes changed")
    ev,comp,ctx=contexts(s01.verify(a.s01))
    save(out,"evaluation_keys",ev);save(out,"phase4_comparator_rows",comp)
    t=time.perf_counter();obj=load(a.model,p);load_time=time.perf_counter()-t
    rows=[];fails=[];times=[];peak=rss()
    for i,((freq,fuel,origin),x) in enumerate(ctx.items(),1):
        try:
            t=time.perf_counter();q=predict(a.model,obj,x,H[freq]);dt=time.perf_counter()-t
            peak=max(peak,rss());times.append(dt)
            for v in ev.loc[(ev.frequency==freq)&(ev.fuel==fuel)&(ev.origin==origin)].to_dict("records"):
                z=q[v["horizon"]-1]
                rows.append({**v,"model":a.model,"q10":z[0],"q50":z[1],"q90":z[2],"context_n":len(x),"context_call_seconds":dt,"quantile_crossing":bool(z[0]>z[1] or z[1]>z[2])})
        except Exception as ex:
            fails.append(dict(frequency=freq,fuel=fuel,origin=origin,reason=type(ex).__name__+": "+str(ex)[:500]))
        if i%20==0 or i==len(ctx):print("P45_PROGRESS",a.model,i,len(ctx),"failures",len(fails),flush=True)
    d=pd.DataFrame(rows);save(out,"predictions",d);save(out,"failures",pd.DataFrame(fails,columns=["frequency","fuel","origin","reason"]))
    if not d.empty:summarize(out,d,comp,a.model)
    dump(out/"receipt.json",dict(status="RUN_PASS" if len(d)==len(ev) and not fails else "PARTIAL",model=a.model,revision=r["revision"],snapshot_bytes=r["snapshot_bytes"],checkpoint_files=r["files"],environment=environment,phase4_archive_sha256=s01.PIN,expected_rows=len(ev),prediction_rows=len(d),context_calls=len(ctx),failed_calls=len(fails),load_seconds=load_time,inference_seconds=sum(times),median_call_seconds=float(np.median(times)) if times else None,rss_max_sampled_bytes=peak,neural_weights_updated=False,future_actual_covariates_used=False,point_in_time_certified=False))
    req(len(d)==len(ev) and not fails,"Incomplete benchmark coverage")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--model",choices=REG,required=True);ap.add_argument("--stage",choices=["prepare","benchmark"],required=True)
    ap.add_argument("--cache",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);ap.add_argument("--s01",type=Path);ap.add_argument("--receipt",type=Path);a=ap.parse_args()
    out=a.out.resolve();a.cache=a.cache.resolve()
    req(not out.exists() and not out.is_relative_to(ROOT) and not a.cache.is_relative_to(ROOT),"External new output/cache")
    out.mkdir(parents=True);status="PARTIAL";t=time.perf_counter()
    try:
        if a.stage=="benchmark":
            req(a.s01 and a.receipt,"Benchmark inputs")
            os.environ["HF_HUB_OFFLINE"]="1";os.environ["TRANSFORMERS_OFFLINE"]="1"
        environment=env(a.model)
        (out/"pip-freeze.txt").write_text(subprocess.check_output([sys.executable,"-m","pip","freeze"],text=True),encoding="utf-8")
        if a.stage=="prepare":prepare(a,out,environment)
        else:benchmark(a,out,environment)
        status="RUN_PASS"
    except Exception as ex:
        dump(out/"error.json",dict(type=type(ex).__name__,detail=str(ex)[:2000]));print("P45_STOP",a.model,a.stage,type(ex).__name__,str(ex)[:500],flush=True)
    finally:
        dump(out/"summary.json",dict(status=status,model=a.model,stage=a.stage,seconds=time.perf_counter()-t,code_commit=subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip()))
        dump(out/"manifest.json",{"artifacts":inventory(out)})
        dest=out.parent/(out.name+"_EVIDENCE.zip")
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.rglob("*")):
                if f.is_file():z.write(f,f.relative_to(out).as_posix())
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("P45_EVIDENCE",dest,sha(dest),flush=True)
    if status!="RUN_PASS":sys.exit(2)
if __name__=="__main__":main()
