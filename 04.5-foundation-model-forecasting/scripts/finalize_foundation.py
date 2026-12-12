#!/usr/bin/env python3
"""P45-S04: verified archive import, matched comparison, figures and final Git-byte gate.
No SQL, model loading, weight download or fitting.
"""
import argparse,hashlib,io,itertools,json,subprocess,tempfile,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import archive_univariate as au
import run_foundation as f
import archive_forecast_s02 as p402
import archive_forecast_s03 as p403
ROOT=Path(__file__).resolve().parents[1]
PINS=[
 ("chronos2","WDS_P45_S03_chronos2_20261212-141058_EVIDENCE.zip","d0897bf0402efb6c4cffb9e29ccabba5603843581625725ec36e34568a7c6802"),
 ("timesfm30","WDS_P45_S03_timesfm30_20261212-141149_EVIDENCE.zip","e96bf798d62361aea6142ee9bcc161a1a7ef41240a7970ba585d8819c5198275"),
 ("timesfm25","WDS_P45_S03_timesfm25_20261212-141443_EVIDENCE.zip","9ac8430eaadb2c54151475d6e1eb70338fe65b43011c01820dc63a8cbc71b701")]
MODELS=["timesfm25","timesfm30","chronos2"]
K=["frequency","fuel","origin","target_date","horizon","split"]
C=["frequency","fuel","horizon"]
S=C+["split"]
P3="03-multivariate-ablation/outputs/"
P2="02-univariate-zero-shot/outputs/"
P1="01-local-model-setup/outputs/"
SYN="04-comparative-synthesis/"
req=f.req
def rd(data,p):return pd.read_csv(io.BytesIO(data[p]))
def js(data,p):return json.loads(data[p])
def verify_s03(downloads):
    files={}
    expected={"context_panel_month.csv","context_panel_week.csv","failures.csv","manifest.json","matched_comparisons.csv","metrics.csv","pip-freeze.txt","predictions.csv","receipt.json","smoke.json","summary.json"}
    for m,n,pin in PINS:
        p=downloads/n;req(f.sha(p)==pin,"S03 archive SHA "+n)
        with zipfile.ZipFile(p) as z:
            req(len(z.namelist())==11 and set(z.namelist())==expected and z.testzip() is None,"S03 inventory")
            manifest=json.loads(z.read("manifest.json"));s=json.loads(z.read("summary.json"));r=json.loads(z.read("receipt.json"))
            req(s["status"]=="RUN_PASS" and s["model"]==m and s["stage"]=="multivariate" and s["code_commit"]=="5858bf2a63b447210cf6dd0212fc40a94ef1be6b","S03 summary")
            req(r["status"]=="RUN_PASS" and r["prediction_rows"]==3906 and r["successful_calls"]==705 and r["failed_calls"]==0 and not r["future_actual_covariates_used"] and not r["neural_weights_updated"],"S03 receipt")
            req(len(manifest["artifacts"])==10 and {a["path"] for a in manifest["artifacts"]}==expected-{"manifest.json"},"S03 manifest")
            for a in manifest["artifacts"]:
                b=z.read(a["path"]);req(len(b)==a["bytes"] and hashlib.sha256(b).hexdigest()==a["sha256"],"S03 artifact "+a["path"])
            for p in expected:files[P3+m+"/"+p]=z.read(p)
    req(len(files)==33,"S03 archive count")
    return files
def scores(g,pred):
    e=100*(g[pred]-g.actual_eur_l)
    return dict(n=len(g),mae_cent_l=float(e.abs().mean()),rmse_cent_l=float(np.sqrt((e**2).mean())),bias_cent_l=float(e.mean()))
def prob(g):
    y=g.actual_eur_l
    r=scores(g,"q50");r.update(coverage=float(y.between(g.q10,g.q90).mean()),width_eur_l=float((g.q90-g.q10).mean()))
    for p,k in [(.1,"q10"),(.5,"q50"),(.9,"q90")]:
        d=y-g[k];r["pinball_"+k+"_cent_l"]=float(100*np.maximum(p*d,(p-1)*d).mean())
    return r
def cohorts(g,m):
    r=f.REG[m][4]
    return [("all",g),("post_model_release",g[g.origin>r]),("post_all_release",g[g.origin>"2026-08-31"]),("2025_origin",g[g.origin.str[:4]=="2025"]),("2026_origin",g[g.origin.str[:4]=="2026"])]
def meta(cols,key):return dict(zip(cols,key))
def input_data(data,downloads):
    pred=[];cost=[]
    for m in MODELS:
        u=rd(data,P2+m+"/predictions.csv");v=rd(data,P3+m+"/predictions.csv");u["variant"]="s02_univariate"
        req(len(u)==676 and len(v)==3906,"Prediction census")
        req(not u.duplicated(K).any() and not v.duplicated(K+["variant"]).any(),"Duplicate predictions")
        for _,q in v.groupby("variant"):
            a=u[u.frequency.isin(q.frequency.unique())]
            j=q.merge(a,on=K,validate="one_to_one")
            req(len(j)==len(q)==len(a) and np.allclose(j.actual_eur_l_x,j.actual_eur_l_y,equal_nan=True,atol=1e-12,rtol=0),"Matched keys/actuals")
        r=js(data,P3+m+"/receipt.json");s=js(data,P2+m+"/receipt.json");prep=js(data,P1+m+"/receipt.json")
        req(r["revision"]==s["revision"]==prep["revision"],"Checkpoint revision")
        for stage,receipt in [("S02",s),("S03",r)]:
            cost.append(dict(model=m,stage=stage,inference_seconds=receipt["inference_seconds"],load_seconds=receipt["load_seconds"],rss_max_sampled_bytes=receipt["rss_max_sampled_bytes"],snapshot_bytes=prep["snapshot_bytes"],jobs=receipt["context_calls"] if stage=="S02" else receipt["successful_calls"]))
        for q in [u,v]:
            req(np.isfinite(q[["q10","q50","q90"]]).all().all() and (q.q10<=q.q50).all() and (q.q50<=q.q90).all(),"Quantile check")
        pred.extend([u,v])
    a=pd.concat(pred,ignore_index=True);req(len(a)==13746 and not a.duplicated(K+["model","variant"]).any(),"Combined census")
    req(sum(a.split=="archived_origin")==252,"Archived origin census")
    # Phase 4 S01 comparisons are frozen at the original common keys.
    p4=rd(data,P2+"chronos2/phase4_comparator_rows.csv")
    for m in MODELS:pd.testing.assert_frame_equal(p4,rd(data,P2+m+"/phase4_comparator_rows.csv"))
    p4=p4.rename(columns={"phase4_model":"comparator","phase4_prediction":"prediction"});p4["family"]="P4-S01"
    # Add previous sensitivity models, without changing their original selection.
    b=p402.verify(downloads/"WDS_P4_S02_20261212-115529_EVIDENCE.zip")
    c=p403.verify(downloads/"WDS_P4_S03_20261212-124205_EVIDENCE.zip")
    d=rd(b,"02-conditional-sarimax/outputs/rolling_predictions.csv")
    d=d[d.model.isin(["net_arima","market_sarimax","stock_sarimax"])].rename(columns={"model":"comparator","prediction_gross_eur_l":"prediction","actual_gross_eur_l":"actual_eur_l"});d["frequency"]="month";d["family"]="P4-S02";d["phase4_champion"]=False
    e=rd(c,"03-forecast-robustness/outputs/paired_predictions.csv");e=e[e.model=="equal_blend"].rename(columns={"model":"comparator","prediction_eur_l":"prediction"});e["family"]="P4-S03";e["phase4_champion"]=False
    g=rd(c,"04-dynamic-scenarios/outputs/paired_predictions.csv");g=g[g.model=="dynamic_arx"].rename(columns={"model":"comparator","prediction_eur_l":"prediction"});g["frequency"]="month";g["family"]="P4-S03";g["phase4_champion"]=False
    keep=K+["actual_eur_l","prediction","comparator","family","phase4_champion"]
    p4=pd.concat([x[keep] for x in [p4,d,e,g]],ignore_index=True)
    req(not p4.duplicated(K+["family","comparator"]).any(),"P4 comparator duplicates")
    return a,p4,pd.DataFrame(cost)
def synth(data,downloads,p):
    a,p4,cost=input_data(data,downloads)
    out=p/"outputs";fig=p/"figures";chart=out/"chart_data"
    for q in [out,fig,chart]:q.mkdir(parents=True,exist_ok=True)
    z=a[a.split!="archived_origin"].copy();req(len(z)==13494,"Observed census")
    metric=[];pair=[];cross=[];ablation=[]
    for key,g in z.groupby(S+["model","variant"]):
        r=meta(S+["model","variant"],key)
        for label,h in cohorts(g,r["model"]):
            if not h.empty:metric.append({**r,"cohort":label,**prob(h)})
        # Every eligible original and sensitivity comparator, on each pair's exact intersection.
        j=g.merge(p4,on=K,validate="one_to_many",suffixes=("","_p4"))
        req(np.allclose(j.actual_eur_l,j.actual_eur_l_p4,atol=1e-9,rtol=0),"Comparator actual")
        for (family,name),h in j.groupby(["family","comparator"]):
            x=scores(h,"q50");y=scores(h,"prediction")
            if family=="P4-S01":req(len(h)==len(g),"S01 coverage")
            pair.append({**r,"family":family,"comparator":name,"n":len(h),"foundation_mae_cent_l":x["mae_cent_l"],"p4_mae_cent_l":y["mae_cent_l"],"gain_cent_l":y["mae_cent_l"]-x["mae_cent_l"],"foundation_rmse_cent_l":x["rmse_cent_l"],"p4_rmse_cent_l":y["rmse_cent_l"]})
    for key,g in z.groupby(S+["variant"]):
        for m,n in itertools.combinations(MODELS,2):
            h=g[g.model==m].merge(g[g.model==n],on=K,validate="one_to_one",suffixes=("","_other"))
            req(len(h)==len(g[g.model==m])==len(g[g.model==n]),"Cross-model coverage")
            req(np.allclose(h.actual_eur_l,h.actual_eur_l_other,atol=1e-12,rtol=0),"Cross-model actual")
            x=scores(h,"q50");y=scores(h,"q50_other")
            cross.append({**meta(S+["variant"],key),"model_a":m,"model_b":n,"n":len(h),"mae_a_cent_l":x["mae_cent_l"],"mae_b_cent_l":y["mae_cent_l"],"gain_a_cent_l":y["mae_cent_l"]-x["mae_cent_l"]})
    req(len(pair)==5976 and len(cross)==504,"Comparison census")
    metrics=pd.DataFrame(metric);allm=metrics[metrics.cohort=="all"].copy();req(len(allm)==504,"All-cohort metric count")
    for key,g in allm[allm.frequency=="month"].groupby(S+["model"]):
        full=float(g.loc[g.variant=="full","mae_cent_l"].iloc[0])
        for r in g[g.variant.str.startswith("without_")].itertuples():
            ablation.append({**meta(S+["model"],key),"removed_group":r.variant[8:],"full_mae_cent_l":full,"removed_mae_cent_l":r.mae_cent_l,"removal_gain_cent_l":full-r.mae_cent_l,"n":r.n})
    ab=pd.DataFrame(ablation);req(len(ab)==180,"Ablation census")
    # Retrospective sensitivity selector on validation only, never replace original P4 champion.
    val=allm[allm.split=="validation"];test=allm[allm.split=="test"]
    keys=C+["model","variant"]
    choices=val.sort_values(C+["mae_cent_l","model","variant"]).groupby(C,as_index=False).head(1)
    per_model=val.sort_values(C+["model","mae_cent_l","variant"]).groupby(C+["model"],as_index=False).head(1)
    p4test=p4[(p4.family=="P4-S01")&(p4.split=="test")]
    def selection(v):
        x=v[keys+["mae_cent_l","n"]].rename(columns={"mae_cent_l":"validation_mae_cent_l","n":"validation_n"})
        x=x.merge(test[keys+["mae_cent_l","n","coverage","width_eur_l"]],on=keys,validate="one_to_one").rename(columns={"mae_cent_l":"test_mae_cent_l","n":"test_n"})
        for name,g in [("phase4",p4test[p4test.phase4_champion]),("naive",p4test[p4test.comparator=="naive"])]:
            q=g.assign(ae=100*(g.prediction-g.actual_eur_l).abs()).groupby(C,as_index=False).agg(**{name+"_mae_cent_l":("ae","mean")})
            x=x.merge(q,on=C,validate="many_to_one")
        return x
    selected=selection(choices);per=selection(per_model)
    req(len(selected)==12 and len(per)==36,"Selection census")
    pooled=[]
    for key,g in z.groupby(["frequency","model","variant","split"]):pooled.append({**meta(["frequency","model","variant","split"],key),**prob(g)})
    pooled=pd.DataFrame(pooled)
    for name,q in [("all_metrics",metrics),("phase4_pairwise",pd.DataFrame(pair)),("foundation_pairwise",pd.DataFrame(cross)),("ablation",ab),("validation_selected",selected),("validation_selected_per_model",per),("pooled_diagnostics",pooled),("resource_costs",cost),("archived_vintage_options",a[a.split=="archived_origin"][K+["model","variant","q10","q50","q90"]])]:f.save(out,name,q)
    # Charts use explicit, separately archived data and deterministic SVG metadata.
    matplotlib.rcParams["svg.hashsalt"]="WDS-P45-S04"
    def plot(name,q,x,y,group,title,ylabel):
        f.save(chart,name,q)
        labels=list(dict.fromkeys(q[x].astype(str)))
        groups=list(dict.fromkeys(q[group].astype(str)))
        xx=np.arange(len(labels));w=.8/len(groups)
        fg,ax=plt.subplots(figsize=(max(8,len(labels)*1.0),4.8))
        for i,k in enumerate(groups):
            h=q[q[group].astype(str)==k].copy();h[x]=h[x].astype(str);req(not h[x].duplicated().any(),"Chart duplicate "+name)
            ax.bar(xx+(i-(len(groups)-1)/2)*w,h.set_index(x)[y].reindex(labels),w,label=k)
        ax.set_xticks(xx,labels,rotation=35,ha="right");ax.set_ylabel(ylabel);ax.set_title(title);ax.axhline(0,color="gray",linewidth=.7);ax.legend(fontsize=8);ax.grid(axis="y",alpha=.2);fg.tight_layout()
        fg.savefig(fig/(name+".png"),dpi=160);fg.savefig(fig/(name+".svg"),metadata={"Date":None});plt.close(fg)
    def label(q):return q.fuel+" "+q.frequency+" "+q.horizon.astype(str)
    t=test[test.variant=="s02_univariate"][C+["model","mae_cent_l"]].copy()
    baseline=selected[C+["phase4_mae_cent_l","naive_mae_cent_l"]].melt(id_vars=C,var_name="model",value_name="mae_cent_l")
    t=pd.concat([t,baseline],ignore_index=True);t["task"]=label(t)
    plot("P45_S04_univariate_vs_phase4",t,"task","mae_cent_l","model","Univariate foundation models versus frozen Phase 4","MAE (cent/L)")
    for split in ["validation","test"]:
        q=ab[ab.split==split].groupby(["model","removed_group"],as_index=False).removal_gain_cent_l.mean()
        plot("P45_S04_ablation_"+split,q,"removed_group","removal_gain_cent_l","model","Mean task-level removal gain — "+split,"Full minus ablated MAE (cent/L)")
    q=pooled[(pooled.frequency=="month")&(pooled.split=="test")&pooled.variant.isin(["s02_univariate","matched_univariate","full"])]
    plot("P45_S04_monthly_accuracy",q,"model","mae_cent_l","variant","Monthly matched-window and long-history comparison","MAE (cent/L)")
    plot("P45_S04_monthly_coverage",q,"model","coverage","variant","Monthly nominal 80% interval coverage","Observed coverage (fraction)")
    q=selected[C+["test_mae_cent_l","phase4_mae_cent_l","naive_mae_cent_l"]].melt(id_vars=C,var_name="model",value_name="mae_cent_l");q["task"]=label(q)
    plot("P45_S04_validation_selected",q,"task","mae_cent_l","model","Retrospective validation-only foundation selection","Test MAE (cent/L)")
    plot("P45_S04_cpu_cost",cost,"model","inference_seconds","stage","Total measured CPU inference time (different job counts)","Seconds")
    qa=dict(status="P45_S04_SYNTHESIS_PASS",foundation_prediction_rows=len(a),observed_prediction_rows=len(z),archived_rows=int((a.split=="archived_origin").sum()),all_cohort_metrics=len(allm),cohort_metrics=len(metrics),phase4_pairwise_rows=len(pair),foundation_pairwise_rows=len(cross),ablation_rows=len(ab),validation_choices=len(selected),validation_selected_beats_phase4=int((selected.test_mae_cent_l<selected.phase4_mae_cent_l-1e-9).sum()),validation_selected_beats_naive=int((selected.test_mae_cent_l<selected.naive_mae_cent_l-1e-9).sum()),figures=7,sql_access=False,models_loaded=False,retrospective_selection=True)
    req(qa["validation_selected_beats_phase4"]==3 and qa["validation_selected_beats_naive"]==4,"Independent review selection check")
    f.dump(out/"summary.json",qa)
    f.dump(out/"manifest.json",{"artifacts":f.inventory(p)})
    return qa
def publish(files):
    for n,b in files.items():
        p=ROOT/n;req(p.resolve().is_relative_to(ROOT) and (not p.exists() or p.read_bytes()==b),"Existing different file "+n)
    for n,b in files.items():
        p=ROOT/n;p.parent.mkdir(parents=True,exist_ok=True)
        if not p.exists():p.write_bytes(b)
def verify_committed(files,ref):
    git=lambda *a:subprocess.check_output(["git","-C",str(ROOT.parent),*a])
    req(git("rev-parse",ref)==git("rev-parse","HEAD"),"Fetched ref != HEAD")
    req(not git("status","--porcelain"),"Working tree not clean")
    p=ROOT/SYN
    manifest=json.loads((p/"outputs/manifest.json").read_text(encoding="utf-8"))
    actual={x["path"] for x in f.inventory(p) if x["path"].startswith(("outputs/","figures/")) and not x["path"].endswith(".gitkeep")}
    req(actual=={a["path"] for a in manifest["artifacts"]}|{"outputs/manifest.json"},"Synthesis inventory")
    for a in manifest["artifacts"]:
        b=(p/a["path"]).read_bytes();req(len(b)==a["bytes"] and hashlib.sha256(b).hexdigest()==a["sha256"],"Synthesis SHA "+a["path"]);files[SYN+a["path"]]=b
    files[SYN+"outputs/manifest.json"]=(p/"outputs/manifest.json").read_bytes()
    tree={}
    for l in git("ls-tree","-r","-z",ref,"--",ROOT.name).split(b"\0"):
        if not l:continue
        h,n=l.split(b"\t",1);mode,kind,oid=h.decode().split()
        if kind=="blob":tree[n.decode()]=oid
    for n,b in files.items():
        req((ROOT/n).read_bytes()==b,"Working artifact mismatch "+n)
        oid=hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
        req(tree.get(ROOT.name+"/"+n)==oid,"Committed blob mismatch "+n)
    print(json.dumps(dict(status="P45_FINAL_HANDOFF_PASS",commit=git("rev-parse",ref).decode().strip(),source_archive_files=78,synthesis_files=len(files)-78,total_verified_files=len(files),figures=7,models_loaded=False),indent=2))
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--downloads",required=True,type=Path);ap.add_argument("--verify-ref");a=ap.parse_args()
    files=au.verify(a.downloads);files.update(verify_s03(a.downloads));req(len(files)==78,"All archive files")
    if a.verify_ref:verify_committed(files,a.verify_ref);return
    # Stage synthesis in external temporary storage; publish only after successful checks.
    with tempfile.TemporaryDirectory(prefix="wds_p45_s04_") as tmp:
        p=Path(tmp);qa=synth(files,a.downloads,p)
        generated={SYN+x["path"]:(p/x["path"]).read_bytes() for x in f.inventory(p)}
        files.update(generated);publish(files)
        print(json.dumps(qa,indent=2))
        print("P45_S04_IMPORT_PASS",len(files),flush=True)
if __name__=="__main__":main()
