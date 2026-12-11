#!/usr/bin/env python3
"""P3-S06 cross-domain discovery, supply sensitivity and synthetic benchmarks."""
import argparse,hashlib,io,json,subprocess,sys,time,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.optimize import minimize
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest,GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import adjusted_rand_score,silhouette_score,mean_absolute_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
import run_market as m
import run_econometrics as e
import run_extension_2026 as ext
import archive_s01 as s01
import archive_s03 as s03
req=m.require
SEED=42
COLLEAGUE="58349f6aa37977519fee731491403b79ce1ad09d"
PANEL_HASHES={
 "demand_it_monthly":"a109734426cd4f72a4bd23f6ed86a4a98d4a87583fa7395286307025588fb528",
 "mobility_country_monthly":"486301fe46e8e9e6ee53ff4a2a5cd3d56ec8ab338e07ee936d938ff92c0f58d3",
 "demand_it_monthly_2026":"d3a4ffb9c579b06e4412e75d5a7263acfd31ddb3074273aaa6de08eff862b7a9",
 "mobility_country_monthly_2026":"0ccbb0b4a5009c51d11f2adcd3b3be6c243e05ad4b7029af137b5e7f053a3a0a"
}
IDS=["A08.1","A08.2","A08.3","A08.4"]
def folder(out,id):
    p=out/"08-advanced-discovery"/id
    for d in ("queries","outputs","outputs/chart_data","figures"):
        (p/d).mkdir(parents=True,exist_ok=True)
    return p
def git_show(path):
    return subprocess.check_output(["git","-C",str(m.ROOT),"show",COLLEAGUE+":"+path])
def colleague_panels():
    prefix="03-statistical-ai-analysis/colleague-common/"
    receipt=json.loads(git_show(prefix+"setup_receipt.json"))
    req(receipt["backup_sha256"]==m.BACKUP and receipt["independent_restore_pass"],"Colleague backup identity")
    core=json.loads(git_show(prefix+"outputs/source_manifest.json"))
    extended=json.loads(git_show(prefix+"outputs/source_manifest_2026.json"))
    req(core["backup_sha256"]==m.BACKUP and core["ember_main_vintage_sha256"]==extended["ember_vintage_sha256"],"Source vintage identity")
    frames={}
    for k,h in PANEL_HASHES.items():
        manifest=extended if k.endswith("_2026") else core
        req(manifest["panel_sha256"][k]==h,"Panel declaration "+k)
        b=git_show(prefix+"outputs/"+k+".parquet")
        req(hashlib.sha256(b).hexdigest()==h,"Panel SHA "+k)
        frames[k]=pd.read_parquet(io.BytesIO(b))
    d=pd.concat([frames["demand_it_monthly"],frames["demand_it_monthly_2026"]],ignore_index=True)
    v=pd.concat([frames["mobility_country_monthly"],frames["mobility_country_monthly_2026"]],ignore_index=True)
    d.month=pd.to_datetime(d.month);v.month=pd.to_datetime(v.month)
    req(len(d)==188 and not d.duplicated(["month","fuel"]).any(),"Demand keys")
    req(len(v)==376 and not v.duplicated(["month","iso3"]).any(),"Mobility keys")
    req(set(d.fuel)=={"petrol","diesel"} and set(v.iso3)=={"ITA","DEU","FRA","ESP"},"Panel scope")
    req(v.ember_snapshot_sha256.nunique()==1 and v.ember_snapshot_sha256.iloc[0]==core["ember_main_vintage_sha256"],"Ember single vintage")
    for mode in ["bev","phev"]:
        req(np.allclose(v[mode+"_share_pct"],100*v[mode+"_registrations"]/v.all_registrations,atol=1e-8,rtol=0),"Share reconciliation")
    req((v.all_registrations>0).all() and (d.consumption_tonnes>0).all(),"Positive counts")
    return d,v

def panel(data):
    d,v=colleague_panels()
    a=e.load(data,"mase_prices");a=a.loc[(a.frequency=="month")&(a.period_start>="2019-01-01")&(a.period_start<"2026-11-01")].copy()
    a=a.rename(columns={"period_start":"month","fuel_type":"fuel"})
    cmp=d.merge(a,on=["month","fuel"],validate="one_to_one")
    req(len(cmp)==188,"MASE matched rows")
    req(d.loc[d.month.dt.year==2026,"demand_series_role"].eq("preliminary_monthly_workbook").all(),"2026 preliminary role")
    req(d.loc[d.month.dt.year<2026,"demand_series_role"].ne("preliminary_monthly_workbook").all(),"Core demand role")

    for x in ["retail_price_eur_l","net_price_eur_l","vat_eur_l","excise_eur_l"]:
        req(np.allclose(cmp["mase_"+x],cmp[x],atol=1e-9,rtol=0),"Independent MASE match "+x)
    cols=["consumption_tonnes","mase_retail_price_eur_l","mase_net_price_eur_l","mase_excise_eur_l","mase_vat_eur_l"]
    z=d.pivot(index="month",columns="fuel",values=cols)
    z.columns=[f+"_"+c for c,f in z.columns]
    ita=v.loc[v.iso3=="ITA"].set_index("month")
    z=z.join(ita[["bev_share_pct","phev_share_pct","all_registrations"]],validate="one_to_one")
    z=z.join(e.market(e.load(data,"brent_fx_daily"),"month")[["eur","fx"]],validate="one_to_one")
    z=z.reindex(pd.date_range("2019-01-01","2026-10-01",freq="MS")).rename_axis("month")
    req(len(z)==94 and z.notna().all().all(),"Integrated panel calendar/coverage")
    z["demand_vintage"]=np.where(z.index.year==2026,"preliminary","definitive")
    # Annual changes remove most fixed calendar seasonality. All are retrospective observations.
    for fuel in ["petrol","diesel"]:
        for name,c in [("demand","consumption_tonnes"),("retail","mase_retail_price_eur_l"),("net","mase_net_price_eur_l")]:
            z[fuel+"_"+name+"_yoy"]=100*np.log(z[fuel+"_"+c]).diff(12)
        z[fuel+"_excise_yoy_cent"]=100*z[fuel+"_mase_excise_eur_l"].diff(12)
    z["brent_yoy"]=100*np.log(z.eur).diff(12)
    z["fx_yoy"]=100*np.log(z.fx).diff(12)
    z["bev_yoy_pp"]=z.bev_share_pct.diff(12);z["phev_yoy_pp"]=z.phev_share_pct.diff(12)
    z["registrations_yoy"]=100*np.log(z.all_registrations).diff(12)
    return z

FEATURES=["brent_yoy","fx_yoy","petrol_retail_yoy","diesel_retail_yoy","petrol_excise_yoy_cent","diesel_excise_yoy_cent","petrol_demand_yoy","diesel_demand_yoy","bev_yoy_pp","phev_yoy_pp","registrations_yoy"]
def regime(p,z):
    m.save(p,"integrated_monthly_panel",z.reset_index());z.reset_index().to_parquet(p/"outputs"/"integrated_monthly_panel.parquet",index=False)
    q=z[FEATURES].dropna();core=q.loc[q.index.year<2026]
    req(len(core)==72 and len(q)==82,"Regime sample")
    scale=StandardScaler().fit(core);x=scale.transform(q);xc=scale.transform(core)
    pca=PCA(n_components=2,random_state=SEED).fit(xc)
    scores=pca.transform(x)
    configs=[]
    for k in [2,3,4,5]:
        km=KMeans(n_clusters=k,n_init=30,random_state=SEED).fit(xc)
        if np.bincount(km.labels_,minlength=k).min()<6:
            configs.append({"k":k,"silhouette":None,"minimum_cluster":int(np.bincount(km.labels_,minlength=k).min()),"eligible":False});continue
        configs.append({"k":k,"silhouette":float(silhouette_score(xc,km.labels_)),"minimum_cluster":int(np.bincount(km.labels_,minlength=k).min()),"eligible":True})
    c=pd.DataFrame(configs);m.save(p,"cluster_selection",c);req(c.eligible.any(),"No supported cluster partition")
    k=int(c.loc[c.eligible].sort_values(["silhouette","k"],ascending=[False,True]).iloc[0].k)
    km=KMeans(n_clusters=k,n_init=30,random_state=SEED).fit(xc)
    labels=km.predict(x);iso=IsolationForest(n_estimators=300,contamination=.10,random_state=SEED,n_jobs=1).fit(xc)
    anomaly=-iso.score_samples(x);threshold=-iso.offset_
    out=pd.DataFrame({"month":q.index,"PC1":scores[:,0],"PC2":scores[:,1],"cluster":["C"+str(i) for i in labels],"isolation_score":anomaly,"above_core_threshold":anomaly>threshold,"sample":np.where(q.index.year<2026,"core_fit","2026_projection")})
    m.save(p,"monthly_regimes",out);m.save(p,"anomalies_ranked",out.sort_values("isolation_score",ascending=False))
    load=pd.DataFrame({"feature":FEATURES,"PC1":pca.components_[0],"PC2":pca.components_[1]});m.save(p,"pca_loadings",load)
    center=pd.DataFrame(km.cluster_centers_,columns=FEATURES).assign(cluster=["C"+str(i) for i in range(k)]);m.save(p,"cluster_centroids_standardized",center)
    raw=q.assign(cluster=out.cluster.to_numpy()).groupby("cluster").mean().reset_index();m.save(p,"cluster_means_native_units",raw)
    # Sensitivity: remove all 2020 from fitting, compare labels only on shared core observations.
    noncovid=core.loc[core.index.year!=2020];s2=StandardScaler().fit(noncovid);k2=KMeans(n_clusters=k,n_init=30,random_state=SEED).fit(s2.transform(noncovid))
    ari=adjusted_rand_score(km.predict(scale.transform(noncovid)),k2.predict(s2.transform(noncovid)))
    # Balance the five economic blocks: redundant fuel variables must not
    # automatically dominate simply because more columns describe them.
    blocks=[["brent_yoy","fx_yoy"],["petrol_retail_yoy","diesel_retail_yoy"],
            ["petrol_excise_yoy_cent","diesel_excise_yoy_cent"],
            ["petrol_demand_yoy","diesel_demand_yoy"],["bev_yoy_pp","phev_yoy_pp","registrations_yoy"]]
    block_weight={f:1/np.sqrt(len(group)) for group in blocks for f in group}
    bw=np.array([block_weight[f] for f in FEATURES])
    balanced=KMeans(n_clusters=k,n_init=30,random_state=SEED).fit(xc*bw)
    balanced_labels=balanced.predict(x*bw)
    block_ari=float(adjusted_rand_score(km.labels_,balanced.labels_))
    out["balanced_cluster"]=["B"+str(i) for i in balanced_labels]
    m.save(p,"monthly_regimes",out);m.save(p,"anomalies_ranked",out.sort_values("isolation_score",ascending=False))
    m.save(p,"balanced_feature_weights",pd.DataFrame({"feature":FEATURES,"weight":bw}))

    contrib=pd.DataFrame(x,columns=FEATURES).assign(month=q.index).melt(id_vars="month",var_name="feature",value_name="core_standardized_value")
    contrib["abs_z"]=contrib.core_standardized_value.abs();m.save(p,"anomaly_feature_context",contrib)
    m.plot(p,"A08_1_pca",out,"PC1","PC2","cluster","Monthly regimes — PCA display, clusters fit in full space","PC2","scatter")
    m.plot(p,"A08_1_anomaly",out,"month","isolation_score","sample","Isolation Forest — retrospective anomaly score","score")
    m.plot(p,"A08_1_cluster_timeline",out.assign(cluster_id=labels),"month","cluster_id","sample","Assigned cluster (labels nominal)","cluster ID","scatter")
    m.plot(p,"A08_1_PC1",load,"feature","PC1",None,"First PCA component loadings","loading","bar")
    return {"core_rows":len(core),"extension_rows":len(q)-len(core),"features":len(FEATURES),"selected_k":k,"core_silhouette":float(silhouette_score(xc,km.labels_)),"pca_variance_ratio":pca.explained_variance_ratio_.tolist(),"noncovid_adjusted_rand":float(ari),"block_balanced_adjusted_rand":block_ari,"threshold":float(threshold),"flags":int(out.above_core_threshold.sum()),"clusters_are_not_causal_regimes":True}

LINKS=[
 ("petrol_retail_yoy","petrol_demand_yoy"),("diesel_retail_yoy","diesel_demand_yoy"),
 ("petrol_excise_yoy_cent","petrol_demand_yoy"),("diesel_excise_yoy_cent","diesel_demand_yoy"),
 ("petrol_retail_yoy","bev_yoy_pp"),("diesel_retail_yoy","bev_yoy_pp"),
 ("bev_yoy_pp","petrol_demand_yoy"),("phev_yoy_pp","diesel_demand_yoy"),
 ("brent_yoy","bev_yoy_pp"),("registrations_yoy","bev_yoy_pp")
]
def model(name):
    if name=="ridge":return make_pipeline(StandardScaler(),Ridge(alpha=10.))
    return GradientBoostingRegressor(n_estimators=60,max_depth=1,min_samples_leaf=6,learning_rate=.05,random_state=SEED)
def links(p,z):
    scans=[];metrics=[];preds=[]
    for source,target in LINKS:
        q=z[[source,target]].copy();q["target_l1"]=q[target].shift(1);q["target_l2"]=q[target].shift(2)
        for lag in range(1,7):
            q["src_l"+str(lag)]=q[source].shift(lag)
            for win,subset in [("discovery_2020_2024",q.loc[q.index.year<2025]),("2025_check",q.loc[q.index.year==2025]),("2026_stress",q.loc[q.index.year==2026])]:
                a=subset[[target,"src_l"+str(lag)]].dropna()
                scans.append({"source":source,"target":target,"lag_months":lag,"window":win,"n":len(a),"spearman":a.corr(method="spearman").iloc[0,1] if len(a)>=8 else None})
        # Compare baseline and added source on identical samples, fixed lag family 1–3.
        b=["target_l1","target_l2"];f=b+["src_l1","src_l2","src_l3"]
        q=q.dropna(subset=[target]+f)
        for y in [2022,2023,2024,2025,2026]:
            train=q.loc[q.index.year<min(y,2025)];test=q.loc[q.index.year==y]
            req(len(train)>=18 and len(test)>=8,"Cross-domain chronological sample")
            win="validation" if y<=2024 else "retrospective_test" if y==2025 else "2026_stress_frozen_2024"
            for name in ["ridge","shallow_boost"]:
                vals=[]
                for spec,fs in [("baseline",b),("plus_source",f)]:
                    fit=model(name);fit.fit(train[fs],train[target]);yh=fit.predict(test[fs]);mae=mean_absolute_error(test[target],yh);vals.append(mae)
                    for day,actual,pred in zip(test.index,test[target],yh):
                        preds.append(dict(source=source,target=target,year=y,window=win,model=name,spec=spec,month=day,actual=actual,prediction=pred))
                metrics.append(dict(source=source,target=target,year=y,window=win,model=name,n_train=len(train),n_test=len(test),baseline_mae=vals[0],plus_source_mae=vals[1],gain_pct=100*(1-vals[1]/vals[0]) if vals[0]>0 else np.nan))
    a=pd.DataFrame(scans);b=pd.DataFrame(metrics);m.save(p,"lag_scan",a);m.save(p,"paired_model_scores",b);m.save(p,"predictions",pd.DataFrame(preds))
    v=b.loc[b.window=="validation"].groupby(["source","target","model"],as_index=False).agg(validation_gain_pct=("gain_pct","mean"),positive_validation_years=("gain_pct",lambda x:int((x>0).sum())))
    for yr in [2025,2026]:
        v=v.merge(b.loc[b.year==yr,["source","target","model","gain_pct"]].rename(columns={"gain_pct":"gain_"+str(yr)+"_pct"}),on=["source","target","model"],validate="one_to_one")
    v["stable_positive"]=((v.positive_validation_years>=2)&(v.validation_gain_pct>0)&(v.gain_2025_pct>0)&(v.gain_2026_pct>0))
    m.save(p,"link_stability",v)
    for name,g in v.groupby("model"):
        h=g.copy();h["link"]=h.source+" → "+h.target
        m.plot(p,"A08_2_gain_"+name,h,"link","validation_gain_pct",None,"Incremental lagged information — validation "+name,"mean MAE reduction (%)","bar")
    for target,g in a.loc[a.window=="discovery_2020_2024"].groupby("target"):
        m.plot(p,"A08_2_lags_"+target,g,"lag_months","spearman","source","Discovery lag correlations — "+target,"Spearman rho")
    return {"predefined_links":len(LINKS),"lag_scan_rows":len(a),"paired_score_rows":len(b),"stable_positive_model_links":int(v.stable_positive.sum()),"causality_claim":False,"overlapping_yoy_windows":True,"test_previously_explored":True}

SUPPLY_SQL="""
SELECT source_id,source_snapshot_sha256,dataset_code,original_series_key,period_start,
 geo_code,product_code,unit_code,stock_flow_code,partner_code,
 quantity_thousand_tonnes,original_flag,storage_kind
FROM wds.v_oil_supply_all_observed
WHERE geo_code='IT' AND unit_code='THS_T' AND period_start >= '20180101' AND period_start < '20261101'
 AND ((dataset_code='nrg_ti_oilm' AND product_code='O4100_TOT' AND partner_code IN ('TOTAL','RU'))
 OR (dataset_code='nrg_stk_oilm' AND product_code='O4000' AND stock_flow_code='STKCL_EUE'))
ORDER BY dataset_code,original_series_key,period_start
"""
def supply(p,z,conn):
    d=m.extract(conn,p,"oil_supply_original",SUPPLY_SQL,["source_snapshot_sha256","original_series_key","period_start"])
    pins={"nrg_ti_oilm":"c517110aa35957707b66b714f24ffc138976099938bc2c425a8d731e030adf41","nrg_stk_oilm":"8dac7006fe8b52946dafe1dc94822949d01b7d2ac5d6b131b42b47ac5e419e19"}
    req(all(r.source_snapshot_sha256==pins[r.dataset_code] for r in d.itertuples()),"Original supply vintage")
    d["series"]=np.where(d.dataset_code=="nrg_stk_oilm","emergency_stock",np.where(d.partner_code=="TOTAL","crude_total","crude_russia"))
    req(not d.duplicated(["series","period_start"]).any(),"Supply series duplicate")
    m.save(p,"source_rows",d)
    q=d.pivot(index="period_start",columns="series",values="quantity_thousand_tonnes").reindex(pd.date_range("2018-01-01","2026-10-01",freq="MS"))
    for name in ["crude_total","crude_russia","emergency_stock"]:
        if name not in q:q[name]=np.nan
    q["russia_share_pct"]=100*q.crude_russia.where(q.crude_russia>=0)/q.crude_total.where(q.crude_total>0)
    q.loc[~q.russia_share_pct.between(0,100),"russia_share_pct"]=np.nan
    q["imports_yoy"]=100*np.log(q.crude_total.where(q.crude_total>0)).diff(12)
    q["stock_yoy"]=100*np.log(q.emergency_stock.where(q.emergency_stock>0)).diff(12)
    q["russia_share_yoy_pp"]=q.russia_share_pct.diff(12)
    q=q.rename_axis("month")
    m.save(p,"supply_panel",q.reset_index())
    for name in ["crude_total","crude_russia","emergency_stock","russia_share_pct"]:
        if q[name].notna().any():m.plot(p,"A08_3_"+name,q.reset_index(),"month",name,None,name+" — original Eurostat","percent" if name.endswith("pct") else "thousand tonnes")
    v=z.join(q[["imports_yoy","stock_yoy","russia_share_yoy_pp"]],validate="one_to_one")
    coeff=[];diag=[];skip=[]
    for fuel in ["petrol","diesel"]:
        target=fuel+"_net_yoy";v["target_l1"]=v[target].shift(1)
        for group in ["imports_yoy","stock_yoy","russia_share_yoy_pp"]:
            v["supply_l1"]=v[group].shift(1)
            base=["brent_yoy","target_l1"];fs=base+["supply_l1"]
            for window,end in [("core","2026-01-01"),("extended","2026-11-01")]:
                g=v.loc[v.index<end];a=g[[target]+fs].dropna();n=len(a);meta={"fuel":fuel,"supply_feature":group,"window":window,"n":n}
                if n<36 or a.supply_l1.nunique()<5:skip.append({**meta,"reason":"insufficient complete months or variation"});continue
                for name,features in [("baseline",base),("plus_supply",fs)]:
                    X=sm.add_constant(a[features],has_constant="add").to_numpy(float)
                    if np.linalg.matrix_rank(X)!=X.shape[1]:skip.append({**meta,"model":name,"reason":"rank deficiency"});continue
                    fit=sm.OLS(a[target].to_numpy(float),X).fit();labels=["const"]+features
                    cov=ext.calendar_cov(X,np.asarray(fit.resid),g.index.get_indexer(a.index),len(g),12)
                    md={**meta,"model":name}
                    for term in labels:coeff.append({**md,"term":term,**ext.contrast(np.asarray(fit.params),cov,n,labels,{term:1})})
                    diag.append({**md,"adjusted_r2":fit.rsquared_adj,"first":a.index.min(),"last":a.index.max()})
    m.save(p,"coefficients",pd.DataFrame(coeff) if coeff else pd.DataFrame(columns=["term"]))
    m.save(p,"diagnostics",pd.DataFrame(diag) if diag else pd.DataFrame(columns=["model"]))
    m.save(p,"skipped_models",pd.DataFrame(skip) if skip else pd.DataFrame(columns=["reason"]))
    return {"source_rows":len(d),"observed_months_by_series":{k:int(q[k].count()) for k in ["crude_total","crude_russia","emergency_stock"]},"models":len(diag),"skipped":len(skip),"original_vintages_only":True,"no_causal_claim":True}

def convex(x,y):
    # Offset handles persistent level differences; weights constrained to simplex.
    xx=x-x.mean(axis=0);yy=y-y.mean()
    def loss(w):return float(np.mean((yy-xx@w)**2))
    n=x.shape[1]
    if n==1:return np.ones(1)
    fit=minimize(loss,np.repeat(1/n,n),method="SLSQP",bounds=[(0,1)]*n,constraints=[{"type":"eq","fun":lambda w:w.sum()-1}],options={"ftol":1e-12,"maxiter":500})
    req(fit.success and abs(fit.x.sum()-1)<1e-7 and fit.x.min()>=-1e-8,"Convex donor optimizer")
    return fit.x
def counterfactual(p,data,z03):
    eu=e.load(data,"eu_weekly")
    registry=pd.read_csv(io.BytesIO(z03["03-policy-and-events/A03.2/outputs/event_registry.csv"]),parse_dates=["event_date"])
    selected=registry.loc[registry.event_id.isin(["IT_2022_cut","IT_2026_cut"])]
    req(len(selected)==2,"Fiscal event anchors")
    donors=["DE","FR","ES"];sets=[donors]+[[x for x in donors if x!=leave] for leave in donors]+[[x] for x in donors]
    results=[];curves=[];weights=[]
    for ev in selected.itertuples():
        actual_anchor=ev.event_date+pd.Timedelta(days=7-ev.event_date.weekday())
        for product,g in eu.groupby("product_code"):
            levels=g.pivot(index="period_start",columns="geography_code",values=["with_tax_eur_l","without_tax_eur_l"])
            for kind,anchor in [("actual",actual_anchor),("pre_period_placebo",actual_anchor-pd.Timedelta(weeks=26))]:
                dates=pd.date_range(anchor-pd.Timedelta(weeks=52),anchor+pd.Timedelta(weeks=3),freq="W-MON")
                a=levels.reindex(dates);a.index=np.arange(-52,4)
                for ds in sets:
                    countries=["IT"]+ds;gross=a["with_tax_eur_l"][countries];net=a["without_tax_eur_l"][countries]
                    ok=gross.notna().all(axis=1)&net.notna().all(axis=1)
                    tr=ok&ok.index.to_series().between(-52,-13);val=ok&ok.index.to_series().between(-12,-3);post=ok&ok.index.to_series().between(0,3)
                    meta={"event_id":ev.event_id,"product":product,"kind":kind,"anchor":anchor,"donor_set":"+".join(ds),"n_train":int(tr.sum()),"n_validation":int(val.sum()),"n_post":int(post.sum())}
                    overlap=registry.loc[registry.country.isin(ds)&registry.event_date.between(dates[0],dates[-1]),"event_id"].tolist()
                    meta["selected_donor_transitions"]=";".join(overlap) if overlap else "none_in_selected_ledger_not_certified"
                    if tr.sum()<30 or val.sum()<7 or post.sum()<3:results.append({**meta,"status":"insufficient coverage"});continue
                    w=convex(gross.loc[tr,ds].to_numpy(),gross.loc[tr,"IT"].to_numpy())
                    for donor,weight in zip(ds,w):weights.append({**meta,"donor":donor,"weight":float(weight)})
                    residuals={}
                    for basis,df in [("gross",gross),("net",net),("tax",gross-net)]:
                        offset=float((df.loc[tr,"IT"]-df.loc[tr,ds].to_numpy()@w).mean())
                        synthetic=df[ds].to_numpy()@w+offset;gap=df.IT.to_numpy()-synthetic
                        residuals[basis]=gap
                        results.append({**meta,"basis":basis,"status":"descriptive benchmark","train_rmse_cent":100*np.sqrt(np.mean(gap[tr.to_numpy()]**2)),"validation_rmse_cent":100*np.sqrt(np.mean(gap[val.to_numpy()]**2)),"post_gap_cent":100*np.mean(gap[post.to_numpy()]),"offset_eur_l":offset})
                        for week,day,obs,cf,eligible in zip(a.index,dates,df.IT,synthetic,ok):
                            curves.append({**meta,"basis":basis,"relative_week":week,"period_start":day,"observed_eur_l":obs if eligible else np.nan,"synthetic_eur_l":cf if eligible else np.nan,"gap_cent":100*(obs-cf) if eligible else np.nan})
                    req(np.allclose(residuals["gross"][ok],residuals["net"][ok]+residuals["tax"][ok],rtol=0,atol=1e-10),"Synthetic accounting identity")
    a=pd.DataFrame(results);v=pd.DataFrame(curves);m.save(p,"synthetic_benchmark_scores",a);m.save(p,"donor_weights",pd.DataFrame(weights));m.save(p,"benchmark_curves",v)
    req(not v.empty,"No synthetic comparisons")
    for (event,product),g in v.loc[(v.kind=="actual")&(v.basis=="gross")].groupby(["event_id","product"]):
        m.plot(p,"A08_4_"+event+"_"+product,g,"relative_week","gap_cent","donor_set","Observed minus synthetic — "+event+" "+product,"cent/L")
    return {"event_count":len(selected),"donor_sets":len(sets),"score_rows":len(a),"successful_component_rows":int((a.status=="descriptive benchmark").sum()),"pre_period_placebos":True,"donors_not_certified_untreated":True,"causal_effect_estimated":False}

def selftest():
    rng=np.random.default_rng(SEED);x=rng.normal(size=(40,3));w=np.array([.2,.3,.5]);y=x@w+.7
    req(np.max(np.abs(convex(x,y)-w))<1e-4,"Convex known weights")
    req(np.array_equal(convex(x[:,:1],y),[1.]),"Single donor")
    g=pd.Series(np.arange(24.),index=pd.date_range("2019-01-01",periods=24,freq="MS"))
    req(g.diff(12).dropna().eq(12).all(),"Annual calendar fixture")
    print("P3_S06_SELF_TEST_PASS",flush=True)

def main():
    ap=argparse.ArgumentParser()
    for arg in ["s01","s03","restore-work","out"]:ap.add_argument("--"+arg,type=Path)
    ap.add_argument("--self-test",action="store_true");x=ap.parse_args();selftest()
    if x.self_test:return
    req(all([x.s01,x.s03,x.restore_work,x.out]),"Required paths")
    out=x.out.resolve();req(not out.exists() and not out.is_relative_to(m.ROOT),"New external output");out.mkdir(parents=True)
    import importlib.metadata as md
    meta={"commit":subprocess.check_output(["git","-C",str(m.ROOT),"rev-parse","HEAD"],text=True).strip(),"backup_sha256":m.BACKUP,"s01_archive_sha256":s01.PIN,"s03_archive_sha256":s03.PIN,"colleague_commit":COLLEAGUE,"colleague_panel_sha256":PANEL_HASHES,"seed":SEED,"packages":{k:md.version(k) for k in ["pandas","numpy","pyarrow","matplotlib","statsmodels","scipy","scikit-learn","pyodbc"]},"scientific_review_pending":True}
    status={};start=time.perf_counter();conn=None
    def run(id,fn,*args):
        p=folder(out,id)
        try:
            qa=fn(p,*args);e.manifest(p,id,qa,meta,"RUN_PASS");status[id]="RUN_PASS";print("ANALYSIS_RUN_PASS",id,qa,flush=True)
        except Exception as ex:
            detail=m.safe_sql_codes(ex) if type(ex).__module__.startswith("pyodbc") else str(ex)[:1000]
            e.manifest(p,id,{"error":type(ex).__name__,"detail":detail},meta,"PARTIAL");status[id]="PARTIAL";print("ANALYSIS_PARTIAL",id,detail,flush=True)
    try:
        data=s01.verify(x.s01);z03=s03.verify(x.s03)
        with threadpool_limits(limits=1):
            z=panel(data);run("A08.1",regime,z);run("A08.2",links,z);run("A08.4",counterfactual,data,z03)
            conn=ext.read_only(x.restore_work);run("A08.3",supply,z,conn)
    except Exception as ex:
        detail=m.safe_sql_codes(ex) if type(ex).__module__.startswith("pyodbc") else str(ex)[:1000]
        e.dump(out/"error.json",{"type":type(ex).__name__,"detail":detail});print("P3_S06_STOP",type(ex).__name__,detail,flush=True)
    finally:
        if conn:conn.close()
        ok=all(status.get(k)=="RUN_PASS" for k in IDS)
        e.dump(out/"summary.json",{**meta,"status":"RUN_PASS" if ok else "PARTIAL","analyses":status,"seconds":round(time.perf_counter()-start,3),"png_figures":len(list(out.rglob("*.png"))),"chart_csv":len(list(out.glob("**/chart_data/*.csv"))),"research_tables_modified":False})
        dest=out.parent/(out.name+"_EVIDENCE.zip")
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.rglob("*")):
                if f.is_file():z.write(f,f.relative_to(out).as_posix())
        with zipfile.ZipFile(dest) as z:req(z.testzip() is None,"Evidence CRC")
        print("P3_S06_EVIDENCE",dest,m.sha(dest),flush=True)
    if not ok:sys.exit(2)
if __name__=="__main__":main()
