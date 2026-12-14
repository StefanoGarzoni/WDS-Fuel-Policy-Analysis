#!/usr/bin/env python3
"""P3-S02 A02.1–3: calendar-aligned descriptive and econometric baseline."""
import argparse,io,json,hashlib,subprocess,sys,time,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.diagnostic import acorr_ljungbox
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from archive_s01 import verify,PIN
ROOT=Path(__file__).resolve().parents[2]
BACKUP="c99e4b9c40880527672db86fe2a6bcccbca91ccbc955f7f2717287a3505993d1"
IDS=["A02.1","A02.2","A02.3"]
WINDOWS={"core":("2019-01-01","2026-01-01"),"historical":("2005-01-01","2019-01-01")}
def req(ok,msg):
    if not ok:raise RuntimeError(msg)
def dump(path,obj):path.write_text(json.dumps(obj,indent=2,default=str)+"\n",encoding="utf-8")
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def load(data,name):return pd.read_parquet(io.BytesIO(data["market-common/outputs/"+name+".parquet"]))
def folders(out,id):
    p=out/"02-price-determinants"/id
    for d in ("outputs","outputs/chart_data","figures"):(p/d).mkdir(parents=True,exist_ok=True)
    return p
def csv(p,name,d):d.to_csv(p/"outputs"/(name+".csv"),index=False,date_format="%Y-%m-%d")
def market(br,freq):
    b=br.copy();b["observation_date"]=pd.to_datetime(b.observation_date)
    b=b.dropna(subset=["brent_usd_per_barrel","usd_per_eur","brent_eur_per_barrel"])
    req((b[["brent_usd_per_barrel","usd_per_eur","brent_eur_per_barrel"]]>0).all().all(),"Nonpositive market quote")
    b["eur_per_usd"]=1/b.usd_per_eur
    if freq=="month":b["period_start"]=b.observation_date.dt.to_period("M").dt.to_timestamp()
    else:b["period_start"]=b.observation_date-pd.to_timedelta(b.observation_date.dt.weekday,unit="D")+pd.Timedelta(days=7)
    a=b.groupby("period_start").agg(usd=("brent_usd_per_barrel","mean"),fx=("eur_per_usd","mean"),eur=("brent_eur_per_barrel","mean"),quote_days=("observation_date","nunique"))
    a.loc[a.quote_days<(10 if freq=="month" else 2),["usd","fx","eur"]]=np.nan
    return a
def make_panel(data):
    br=load(data,"brent_fx_daily");m=load(data,"mase_prices");e=load(data,"eu_weekly")
    m=m.loc[m.frequency=="month"].copy()
    m["country"]="IT";m["fuel"]=m.fuel_type;m["price"]=m.net_price_eur_l;m["source"]="MASE";m["frequency"]="month"
    e=e.copy();e["country"]=e.geography_code;e["fuel"]=e.product_code.map({"euro95":"petrol","diesel":"diesel"});e["price"]=e.without_tax_eur_l;e["source"]="Oil Bulletin";e["frequency"]="week"
    a=pd.concat([m,e],ignore_index=True);a.period_start=pd.to_datetime(a.period_start)
    result=[]
    for (source,freq,country,fuel),g in a.groupby(["source","frequency","country","fuel"]):
        req(not g.period_start.duplicated().any(),"Duplicate source calendar")
        calendar=pd.date_range(g.period_start.min(),g.period_start.max(),freq="MS" if freq=="month" else "W-MON")
        v=g.set_index("period_start")[["price","source_snapshot_sha256"]].reindex(calendar).join(market(br,freq),how="left")
        for k in ("price","usd","fx","eur"):
            v["d_"+k]=np.log(v[k].where(v[k]>0)).diff()
        v["pos"]=v.d_eur.clip(lower=0);v["neg"]=v.d_eur.clip(upper=0)
        for k in ("d_usd","d_fx","d_eur","pos","neg"):
            for lag in range(9):v[k+"_L"+str(lag)]=v[k].shift(lag)
        v["d_price_L1"]=v.d_price.shift(1)
        v=v.rename_axis("period_start").reset_index()
        for key,val in zip(("source","frequency","country","fuel"),(source,freq,country,fuel)):v[key]=val
        result.append(v)
    p=pd.concat(result,ignore_index=True);req(len(result)==10,"Expected 2 monthly Italy + 8 weekly country/fuel series")
    return p
def samples(panel):
    for (source,freq,country,fuel),g in panel.groupby(["source","frequency","country","fuel"],sort=True):
        for win,(start,end) in WINDOWS.items():
            yield {"source":source,"frequency":freq,"country":country,"fuel":fuel,"window":win},g.loc[(g.period_start>=start)&(g.period_start<end)].copy()
def chart(p,id,df,x,y,group,title,ylabel,ci=None):
    req(not df.empty and df[y].notna().any(),"Empty chart "+id)
    d=df.copy().sort_values([group,x]);d["chart_value_unit"]=ylabel
    d.to_csv(p/"outputs/chart_data"/(id+".csv"),index=False)
    fig,ax=plt.subplots(figsize=(10.5,5.4),layout="constrained")
    for label,v in d.groupby(group):
        ax.plot(v[x],v[y],marker="o",ms=3,label=str(label))
        if ci:ax.fill_between(v[x].to_numpy(dtype=float),v[ci[0]].to_numpy(dtype=float),v[ci[1]].to_numpy(dtype=float),alpha=.12)
    ax.axhline(0,color="grey",lw=.8);ax.set(title=title,xlabel=x,ylabel=ylabel);ax.grid(alpha=.2);ax.legend(fontsize=8)
    for ext in ("png","svg"):fig.savefig(p/"figures"/(id+"."+ext),dpi=250)
    plt.close(fig)
def correlation(panel,p):
    rows=[]
    for key,g in samples(panel):
        for feature in ("d_usd","d_fx","d_eur"):
            for lag in range(9 if key["frequency"]=="week" else 7):
                s=g[["d_price",feature+"_L"+str(lag)]].dropna()
                rows.append({**key,"feature":feature,"lag":lag,"n_obs":len(s),"pearson_r":s.corr().iloc[0,1] if len(s)>=20 else np.nan})
    d=pd.DataFrame(rows);csv(p,"lag_correlations",d)
    for (freq,fuel),g in d.loc[(d.country=="IT")&(d.window=="core")].groupby(["frequency","fuel"]):
        chart(p,"A02_1_"+freq+"_"+fuel,g,"lag","pearson_r","feature","IT "+freq+" "+fuel+" — log-change correlations","Pearson r")
    panel.to_parquet(p/"outputs"/"market_panel.parquet",index=False)
    return {"series":10,"correlation_rows":len(d),"min_n":int(d.n_obs.min()),"max_n":int(d.n_obs.max()),"missing_calendar_retained":True}
def contrast(fit,weights):
    w=np.zeros(len(fit.params))
    for k,val in weights.items():w[list(fit.params.index).index(k)]=val
    test=fit.t_test(w);ci=np.asarray(test.conf_int()).ravel()
    return dict(estimate=float(np.asarray(test.effect).ravel()[0]),std_error=float(np.asarray(test.sd).ravel()[0]),ci_low=float(ci[0]),ci_high=float(ci[1]),p_value=float(np.asarray(test.pvalue).ravel()[0]))
def regress(panel,p,asym):
    coeff=[];cum=[];tests=[];diag=[];fitted=[];skipped=[]
    for key,g in samples(panel):
        freq=key["frequency"];K=4 if freq=="week" else 3
        variants=[("asymmetric_eur",["pos","neg"])] if asym else [("usd_fx",["d_usd","d_fx"]),("eur",["d_eur"])]
        for model,features in variants:
            terms=[f+"_L"+str(k) for f in features for k in range(K+1)]
            v=g[["period_start","d_price"]+terms].dropna()
            md={**key,"model_id":model,"analysis_id":"A02.3" if asym else "A02.2","target":"log_change_pre_tax_price","method":"OLS_HAC","n_obs":len(v),"unit":"log-point/log-point","lag_max":K}
            if len(v)<max(30,4*(len(terms)+1)):
                skipped.append({**md,"reason":"insufficient complete calendar rows"});continue
            X=sm.add_constant(v[terms],has_constant="add")
            if np.linalg.matrix_rank(X.to_numpy())<X.shape[1]:
                skipped.append({**md,"reason":"rank deficient"});continue
            fit=sm.OLS(v.d_price,X).fit(cov_type="HAC",cov_kwds={"maxlags":K,"use_correction":True},use_t=True)
            for term in fit.params.index:
                coeff.append({**md,"term":term,**contrast(fit,{term:1}),"status":"estimated"})
            for f in features:
                for h in range(K+1):
                    cum.append({**md,"feature":f,"horizon":h,**contrast(fit,{f+"_L"+str(i):1 for i in range(h+1)}),"status":"estimated"})
            if asym:
                for h in (0,K):
                    weights={f+"_L"+str(i):(1 if f=="pos" else -1) for f in features for i in range(h+1)}
                    tests.append({**md,"horizon":h,"test":"equal positive/negative slopes",**contrast(fit,weights)})
            # Ljung-Box on residuals in sample order; calendar gaps explicitly reported.
            lb=acorr_ljungbox(fit.resid,lags=[K],return_df=True)
            diag.append({**md,"r_squared":fit.rsquared,"condition_number":fit.condition_number,"ljung_box_p_sample_order":float(lb.lb_pvalue.iloc[0]),"sample_start":v.period_start.min(),"sample_end":v.period_start.max(),"calendar_rows":len(g),"dropped_rows":len(g)-len(v)})
            fitted.extend([{**md,"period_start":day,"observed_log_change":obs,"fitted_log_change":pred,"residual":obs-pred} for day,obs,pred in zip(v.period_start,v.d_price,fit.fittedvalues)])
    c=pd.DataFrame(coeff);u=pd.DataFrame(cum);d=pd.DataFrame(diag)
    req(not d.empty and set(d.loc[d.window=="core"].country)>={"IT"},"Italy core model missing")
    csv(p,"coefficients",c);csv(p,"cumulative_coefficients",u);csv(p,"diagnostics",d)
    csv(p,"skipped_models",pd.DataFrame(skipped,columns=None if skipped else ["reason"]))
    pd.DataFrame(fitted).to_parquet(p/"outputs"/"fitted_values.parquet",index=False)
    if asym:csv(p,"symmetry_tests",pd.DataFrame(tests))
    core=u.loc[(u.country=="IT")&(u.window=="core")&(u.model_id==("asymmetric_eur" if asym else "usd_fx"))]
    for (freq,fuel),v in core.groupby(["frequency","fuel"]):
        chart(p,("A02_3_" if asym else "A02_2_")+freq+"_"+fuel,v,"horizon","estimate","feature","IT "+freq+" "+fuel+" — finite distributed-lag slopes","Cumulative slope",("ci_low","ci_high"))
    return {"estimated_models":len(d),"skipped_models":len(skipped),"coefficient_rows":len(c),"cumulative_rows":len(u),"symmetry_tests":len(tests),"long_run_elasticity_estimated":False,"causal_effect_estimated":False}
def manifest(p,id,qa,meta,status):
    dump(p/"outputs/qa.json",qa)
    artifacts=[{"path":f.relative_to(p).as_posix(),"bytes":f.stat().st_size,"sha256":sha(f)} for f in sorted(p.rglob("*")) if f.is_file() and f.name!="run_manifest.json"]
    dump(p/"outputs/run_manifest.json",{**meta,"analysis_id":id,"status":status,"artifacts":artifacts})
def selftest():
    from tempfile import TemporaryDirectory
    b=pd.DataFrame({"observation_date":pd.to_datetime(["2020-01-06","2020-01-07","2020-01-13","2020-01-14"]),"brent_usd_per_barrel":[60.,62.,70.,72.],"usd_per_eur":[1.2]*4,"brent_eur_per_barrel":[50.,62/1.2,70/1.2,60.]})
    a=market(b,"week");req(a.loc[pd.Timestamp("2020-01-13"),"usd"]==61,"Previous week alignment")
    rng=np.random.default_rng(42);x=rng.normal(size=100);y=2*x+rng.normal(scale=.01,size=100)
    f=sm.OLS(y,sm.add_constant(pd.DataFrame({"x":x}))).fit(cov_type="HAC",cov_kwds={"maxlags":3},use_t=True)
    req(abs(contrast(f,{"x":1})["estimate"]-2)<.01,"HAC contrast fixture")
    with TemporaryDirectory() as t:
        p=folders(Path(t),"A02.1")
        chart(p,"fixture",pd.DataFrame({"lag":[0,1],"r":[.2,.3],"label":["a","a"]}),"lag","r","label","Fixture","r")
        req((p/"figures/fixture.png").exists(),"Chart fixture")
    print("P3_S02_SELF_TEST_PASS",flush=True)
def main():
    a=argparse.ArgumentParser();a.add_argument("--archive",type=Path);a.add_argument("--out",type=Path);a.add_argument("--self-test",action="store_true");x=a.parse_args();selftest()
    if x.self_test:return
    req(x.archive and x.out,"Archive and new output path required")
    out=x.out.resolve();req(not out.exists() and not out.is_relative_to(ROOT),"New external output")
    out.mkdir(parents=True)
    import importlib.metadata as md
    meta={"commit":subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip(),"input_archive_sha256":PIN,"backup_sha256":BACKUP,"windows":WINDOWS,"packages":{k:md.version(k) for k in ["pandas","numpy","pyarrow","matplotlib","statsmodels","scipy"]},"scientific_review_pending":True}
    status={};start=time.perf_counter()
    try:
        data=verify(x.archive);panel=make_panel(data)
        print("P3_S02_PANEL_PASS",len(panel),flush=True)
        for id,fn in zip(IDS,[correlation,lambda d,p:regress(d,p,False),lambda d,p:regress(d,p,True)]):
            p=folders(out,id)
            try:
                qa=fn(panel,p);manifest(p,id,qa,meta,"RUN_PASS");status[id]="RUN_PASS";print("ANALYSIS_RUN_PASS",id,qa,flush=True)
            except Exception as ex:
                manifest(p,id,{"error":type(ex).__name__,"detail":str(ex)[:1000]},meta,"PARTIAL")
                status[id]="PARTIAL";print("ANALYSIS_PARTIAL",id,type(ex).__name__,str(ex)[:300],flush=True)
    except Exception as ex:
        dump(out/"error.json",{"type":type(ex).__name__,"detail":str(ex)[:1500]});print("P3_S02_STOP",type(ex).__name__,str(ex)[:300],flush=True)
    finally:
        ok=all(status.get(k)=="RUN_PASS" for k in IDS)
        dump(out/"summary.json",{**meta,"status":"RUN_PASS" if ok else "PARTIAL","analyses":status,"seconds":round(time.perf_counter()-start,3),"png_figures":len(list(out.rglob("*.png"))),"chart_csv":len(list(out.glob("**/chart_data/*.csv"))),"research_tables_modified":False})
        dest=out.parent/(out.name+"_EVIDENCE.zip")
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.rglob("*")):
                if f.is_file():z.write(f,f.relative_to(out).as_posix())
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("P3_S02_EVIDENCE",dest,sha(dest),flush=True)
    if not ok:sys.exit(2)
if __name__=="__main__":main()
