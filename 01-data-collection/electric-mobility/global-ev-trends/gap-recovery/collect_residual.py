#!/usr/bin/env python3
"""Complete the frozen first-batch acquisition frontier and transfer pinned shared inputs."""
import argparse, json, time, urllib.error, urllib.request, urllib.parse, zipfile
from collections import Counter
from pathlib import Path
from collect_post_s09 import official, parse, native_chart, validate, require, sha, now, Redirect, BASE, CHART, INCLUDE, EXCLUDE, LIMIT, SHARED_NAME, SHARED_SHA
FIRST="fd732a4712c0bd2851828a0c0caaaccdef21a0ff0152e277fe64f218d7f1b151"
WB26="cb6c056fd2c495ee0d52369e547119b5519f3a8df98cab6579a1d4c88bd3561a"
POLICY="0ddae81b603b6b4741183106d11b8d39353fc8eb02e57b8adca90f7f60021521"
PDFS=("https://www.iea.org/files/525aa16b-7a9d-40f9-a89f-5e613f019220/GEVO2023_WEB.pdf","https://www.iea.org/files/dacf14d2-eabc-498a-8263-9f97fd5dc327/GEVO2023.pdf")
def collect(first,out,policy):
    require(sha(first.read_bytes())==FIRST,"first archive pin")
    root=Path(__file__).resolve().parents[1]
    shared=root.parent/"vehicle-affordability"/"raw"/SHARED_NAME
    require(sha(shared.read_bytes())==SHARED_SHA,"shared archive pin")
    wb=root/"raw"/"EV data by country 2026.xlsx"
    require(sha(wb.read_bytes())==WB26,"2026 workbook pin")
    with zipfile.ZipFile(first) as z:
        require(z.testzip() is None,"first CRC");m=json.loads(z.read("manifest.json"))
        for r in m["records"]:
            if "path" in r:
                b=z.read(r["path"]);require(len(b)==r["bytes"] and sha(b)==r["sha256"],"first object pin")
    require(len(m["deferred_chapters"])==11 and len(m["deferred_charts"])==75,"frontier census")
    amb=[r for r in m["records"] if r["status"]=="ambiguous_pdf_links"]
    require(len(amb)==1 and set(amb[0]["candidates"])==set(PDFS),"2023 links")
    results=[];objects={};shared_index={};stopped=False
    def save(label,u,kind,b,info,transfer=False):
        profile=validate(b,kind);h=sha(b);path=("transfer/" if transfer else "objects/")+h+"."+kind
        objects[path]=b
        r={"label":label,"url":u,"kind":kind,"path":path,"bytes":len(b),"sha256":h,"profile":profile,**info}
        if kind=="html" and CHART in u:r["primary_charts"]=native_chart(b,u)
        results.append(r);print(r["status"],label,len(b),flush=True);return b
    with zipfile.ZipFile(shared) as z:
        require(z.testzip() is None,"shared CRC")
        for r in json.loads(z.read("manifest.json"))["results"]:
            if r.get("status")=="OK" and r.get("kind") in ("html","pdf"):
                b=z.read(r["path"]);require(sha(b)==r["sha256"] and len(b)==r["bytes"],"shared member pin")
                shared_index[r["path"]]=(r,b)
    shared_urls={r["url"]:(r,b) for r,b in shared_index.values() if r.get("url")}
    for r in m["records"]:
        if r["status"]=="reused_github_original":
            s,b=shared_index[r["member"]];require(sha(b)==r["sha256"],"first reused pin")
            save(r["label"],r["url"],r["kind"],b,{"status":"transfer_existing_git","archive":SHARED_NAME,"archive_sha256":SHARED_SHA,"member":r["member"],"source_url":s.get("url"),"original_retrieved_utc":s.get("retrieved_utc")},True)
    save("baseline_workbook_2026","https://www.iea.org/data-and-statistics/data-product/global-ev-outlook-2026","xlsx",wb.read_bytes(),{"status":"transfer_existing_git","git_path":"raw/EV data by country 2026.xlsx"},True)
    if policy is not None:
        b=policy.read_bytes();require(sha(b)==POLICY,"policy original pin")
        save("policy_explorer_2025","https://www.iea.org/data-and-statistics/data-product/global-ev-outlook-2025","pdf",b,{"status":"owner_original_category2_reference","scope":"archive only; not trend fact; no policy certification"})
    def get(label,u,kind):
        nonlocal stopped
        require(official(u),"source host")
        if u in shared_urls and shared_urls[u][0]["kind"]==kind:
            r,b=shared_urls[u]
            return save(label,u,kind,b,{"status":"transfer_existing_git","archive":SHARED_NAME,"archive_sha256":SHARED_SHA,"member":r["path"],"original_retrieved_utc":r.get("retrieved_utc")},True)
        if stopped:
            results.append({"label":label,"url":u,"kind":kind,"status":"not_attempted_after_429"});return None
        try:
            req=urllib.request.Request(u,headers={"User-Agent":"WDS academic research/1.0","Accept-Encoding":"identity"})
            with urllib.request.build_opener(Redirect()).open(req,timeout=45) as r:
                b=r.read(LIMIT+1);info={"status":"retrieved","http_status":r.status,"final_url":r.geturl(),"retrieved_utc":now(),"content_type":r.headers.get("Content-Type")}
            require(len(b)<=LIMIT and official(info["final_url"]),"response limit/host")
            return save(label,u,kind,b,info)
        except Exception as e:
            stopped=isinstance(e,urllib.error.HTTPError) and e.code==429
            results.append({"label":label,"url":u,"kind":kind,"status":"failed","http_status":getattr(e,"code",None),"error":str(e)[:500]});print("FAILED",label,str(e)[:200],flush=True);return None
        finally:time.sleep(1)
    for i,u in enumerate(PDFS,1):get("report_2023_variant_"+str(i),u,"pdf")
    known=set(m["selected_charts"]);new=set(m["deferred_charts"])
    for u in m["deferred_chapters"]:
        b=get("chapter_"+u.split("/")[-2]+"_"+u.split("/")[-1],u,"html")
        if b is not None:
            for x in parse(b,u)[0]:
                path=urllib.parse.urlsplit(x).path
                if path.startswith(CHART) and INCLUDE.search(path) and not EXCLUDE.search(path):new.add(BASE+path.rstrip("/"))
    new-=known
    # Always complete the frozen 75; bound expansion from the 11 newly read chapters.
    original=sorted(m["deferred_charts"]);extra=sorted(new-set(original),key=lambda x:(not ("2026" in x),not ("oil-displacement" in x or "electricity-demand" in x),x))
    selected=original+extra[:100]
    for u in selected:get("chart_"+u.split("/")[-1],u,"html")
    require(len({r["label"] for r in results})==len(results),"unique request labels")
    manifest={"scope":"final acquisition frontier; transfer objects already in Git are review copies only","created_utc":now(),"first_archive_sha256":FIRST,"shared_archive_sha256":SHARED_SHA,"records":results,"frozen_deferred_chapters":m["deferred_chapters"],"frozen_deferred_charts":original,"extra_discovered_charts":extra,"selected_charts":selected,"not_attempted_extra_charts":extra[100:],"stop_429":stopped}
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
        for path,b in sorted(objects.items()):z.writestr(path,b)
        z.writestr("manifest.json",json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    with zipfile.ZipFile(out) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),"ZIP CRC/names")
        for r in results:
            if "path" in r:require(len(z.read(r["path"]))==r["bytes"] and sha(z.read(r["path"]))==r["sha256"],"object hash")
    print("IEA_RESIDUAL_PACKAGE_PASS",json.dumps({"bytes":out.stat().st_size,"sha256":sha(out.read_bytes()),"statuses":dict(Counter(r["status"] for r in results)),"selected_charts":len(selected),"deferred_extra":len(extra[100:]),"unique_objects":len(objects)},sort_keys=True))
    print("ZIP:",out)
def main():
    a=argparse.ArgumentParser();a.add_argument("--first",type=Path);a.add_argument("--out",type=Path);a.add_argument("--policy",type=Path);a.add_argument("--self-test",action="store_true");args=a.parse_args()
    if args.self_test:
        require(all(official(x) for x in PDFS) and len(set(PDFS))==2,"PDF URL fixture")
        require(not official("https://www.iea.org.example.com/a"),"host fixture")
        require(sha(b"abc")=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","SHA fixture")
        print("IEA_RESIDUAL_SELF_TEST_PASS");return
    require(args.first is not None and args.out is not None and not args.out.exists(),"fresh output required")
    collect(args.first,args.out,args.policy)
if __name__=="__main__":main()
