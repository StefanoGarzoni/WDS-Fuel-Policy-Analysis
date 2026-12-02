#!/usr/bin/env python3
"""One bounded affordability recovery batch; retain exact originals, no imputation."""
import argparse,csv,hashlib,io,json,re,time,datetime as dt,urllib.request,urllib.error,urllib.parse,zipfile
from collections import Counter,defaultdict
from decimal import Decimal
from pathlib import Path
from html.parser import HTMLParser
BASE="https://www.iea.org"
CHART="/data-and-statistics/charts/"
PINS={"first":"fd732a4712c0bd2851828a0c0caaaccdef21a0ff0152e277fe64f218d7f1b151","residual":"07afca95aa04073cf20644e26b9e6a17b241f140acad65c5186218bc45413eaf","companion":"d94971f13d9c2e095356269b88f5a0097575bc025bf72caa601d9b7997cd1be8","annual":"42089ced00eb5808c8bb29edd5b2b8f0a07dd732366264eec32e790bd6cf9523"}
COMPANION="WDS_IEA_AFFORDABILITY_20261129_201556_887972.zip"
FOCUS=("Italy","Germany","France","Spain")
MATCH=re.compile(r"price|affordab|cost|payback|resale|ownership|spending|car-model|battery-size|battery-pack|battery-cell|value-retention|models-available",re.I)
SEEDS=[
"total-cost-of-ownership-difference-between-bev-and-ice-cars-and-bev-payback-period",
"average-annual-running-cost-savings-of-a-battery-electric-car-compared-to-a-gasoline-internal-combustion-engine-car-in-select-markets-2020-2025",
"payback-periods-for-road-vehicles",
"battery-price-index-by-selected-region-2020-2023",
"car-model-availability-by-powertrain-2015-2027",
"electric-car-model-availability-in-selected-countries-by-size-2018-2022",
"global-consumer-and-government-spending-on-electric-cars-2017-2024",
"number-of-electric-hdvs-models-available-by-segment-and-year-2020-2023",
"price-and-installed-capacity-of-li-ion-batteries-2010-2017",
"price-of-selected-battery-materials-and-lithium-ion-batteries-2015-2023",
"total-cost-of-ownership-of-heavy-freight-trucks-by-powertrain-in-china-2025",
"value-retention-of-electric-cars-compared-to-overall-car-market-for-major-regions-2021-2025",
"weighted-average-truck-battery-pack-size-and-cost-2020-2024"]
PAGES=["/commentaries/the-energy-crisis-creates-even-stronger-impetus-for-eu-electrification",
"/reports/global-ev-outlook-2023/trends-in-electric-light-duty-vehicles",
"/reports/breakthrough-agenda-report-2025/road-transport",
"/reports/what-next-for-the-global-car-industry/the-importance-of-the-growth-in-ev-sales-for-the-car-industry"]
ERRATA="https://www.iea.org/files/1d28c76b-802c-45d7-b3a9-0e989afc412a/GlobalEVOutlook2026_CorrigendaNotice.pdf"
def req(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def official(u):
    p=urllib.parse.urlsplit(u)
    return p.scheme=="https" and p.hostname in ("www.iea.org","iea.org","api.iea.org","iea.blob.core.windows.net") and not p.username and not p.password and p.port in (None,443)
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req_,fp,code,msg,headers,newurl):
        req(official(newurl),"unapproved redirect")
        return super().redirect_request(req_,fp,code,msg,headers,newurl)
class Parser(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.charts=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a" and a.get("href"):self.links.append(a["href"])
        if "m-chart-block" in a.get("class","").split() and a.get("data-chart-listing")=="0":self.charts.append(a)
def parse(b,u):
    p=Parser();p.feed(b.decode("utf8","replace"))
    return p,sorted({urllib.parse.urljoin(u,x) for x in p.links if official(urllib.parse.urljoin(u,x))})
def chart_url(u):
    p=urllib.parse.urlsplit(u)
    return BASE+p.path.rstrip("/") if official(u) and p.path.startswith(CHART) else None
def relevant(u):
    slug=urllib.parse.urlsplit(u).path.split("/")[-1]
    return bool(MATCH.search(slug) and re.search(r"car|vehicle|truck|battery|batteries|bev|phev|ev-|evs|road|charging|lithium",slug,re.I))
def audit(b):
    req(sha(b)==PINS["annual"],"baseline annual pin")
    rows=list(csv.DictReader(io.StringIO(b.decode("utf8"),newline="")))
    keys={(r["source_id"],r["source_snapshot_sha256"],r["locator"]) for r in rows}
    req(len(rows)==len(keys)==48589,"baseline physical census")
    req(all(r["category"]=="Historical" and r["unit"]=="" and Decimal(r["value"]).is_finite() and Decimal(r["value"])>=0 for r in rows),"baseline native scope")
    api=[r for r in rows if r["format"]=="CSV"];wb=[r for r in rows if r["format"]=="XLSX"]
    key=lambda r:tuple(r[x] for x in ("region","category","parameter","mode","powertrain","year","unit"))
    a={key(r):Decimal(r["value"]) for r in api};w={key(r):Decimal(r["value"]) for r in wb}
    req(len(api)==len(a)==26007 and len(wb)==len(w)==22582 and all(k in a and a[k]==v for k,v in w.items()),"baseline format census")
    req(not any(r["year"]=="2020" for r in rows),"unexpected 2020")
    cov={c:{"rows":sum(r["region"]==c for r in api),"years":sorted({int(r["year"]) for r in api if r["region"]==c}),"parameter_counts":dict(Counter(r["parameter"] for r in api if r["region"]==c))} for c in FOCUS+("",)}
    req([cov[c]["rows"] for c in FOCUS+("",)]==[1523,2098,1554,0,1238],"focus baseline")
    return {"positions":len(rows),"physical_duplicates":0,"numeric":len(rows),"zeros":sum(Decimal(r["value"])==0 for r in rows),"api":len(api),"xlsx":len(wb),"common_keys":len(w),"coverage":cov}
def collect(first,residual,root,out):
    inputs={"first":first,"residual":residual,"companion":root/"raw"/COMPANION}
    for k,f in inputs.items():req(sha(f.read_bytes())==PINS[k],k+" archive pin")
    annual=(root/"processed/affordability_annual.csv").read_bytes();census=audit(annual)
    known={};source_pages=[];records=[];objects={};stopped=False
    def save_ref(key,r,b,path):
        u=r.get("url","")
        if not u or r.get("kind")!="html":return
        cu=chart_url(u);entry={"archive":inputs[key].name,"archive_sha256":PINS[key],"member":path,"sha256":sha(b),"bytes":len(b),"url":u}
        if cu:known.setdefault(cu,[]).append(entry)
        elif "/reports/" in u or "/commentaries/" in u:source_pages.append((b,u))
    for k,f in inputs.items():
        with zipfile.ZipFile(f) as z:
            req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),k+" integrity")
            m=json.loads(z.read("manifest.json"))
            for r in m["results"] if k=="companion" else m["records"]:
                if k=="companion" and r.get("status")!="OK":continue
                if "path" not in r:continue
                b=z.read(r["path"]);req(sha(b)==r["sha256"] and len(b)==r["bytes"],"source member hash");save_ref(k,r,b,r["path"])
    candidates={BASE+CHART+s for s in SEEDS}
    def discover(b,u):
        for v in parse(b,u)[1]:
            cu=chart_url(v)
            if cu and relevant(cu):candidates.add(cu)
    for b,u in source_pages:discover(b,u)
    def get(label,u,kind):
        nonlocal stopped
        rec={"label":label,"url":u,"kind":kind}
        if stopped:records.append(dict(rec,status="not_attempted_after_429"));return
        try:
            req(official(u),"source host")
            request=urllib.request.Request(u,headers={"User-Agent":"WDS academic research/1.0","Accept-Encoding":"identity"})
            with urllib.request.build_opener(Redirect()).open(request,timeout=45) as r:
                b=r.read(100_000_001);rec.update(final_url=r.geturl(),http_status=r.status,content_type=r.headers.get("Content-Type"),retrieved_utc=dt.datetime.now(dt.timezone.utc).isoformat())
            req(len(b)<=100_000_000 and official(rec["final_url"]),"response size/host")
            if kind=="pdf":req(b.startswith(b"%PDF-") and b"%%EOF" in b[-8192:],"incomplete PDF")
            else:req(b"<html" in b[:65536].lower() or b"<!doctype html" in b[:65536].lower(),"not HTML")
            if chart_url(u):
                p,_=parse(b,u);rec["primary_charts"]=[{"id":a.get("data-chart-identifier"),"csv_sha256":sha(a.get("data-chart-csv","").encode()),"options_sha256":sha(a.get("data-chart-chartoptions","").encode()),"csv_chars":len(a.get("data-chart-csv","")),"options_chars":len(a.get("data-chart-chartoptions",""))} for a in p.charts]
            elif kind=="html":discover(b,u)
            h=sha(b);path="objects/"+h+"."+kind;objects[path]=b;records.append(dict(rec,status="retrieved",path=path,sha256=h,bytes=len(b)));print("retrieved",label,len(b),flush=True)
        except Exception as e:
            stopped=isinstance(e,urllib.error.HTTPError) and e.code==429
            records.append(dict(rec,status="failed",http_status=getattr(e,"code",None),error=str(e)[:500]));print("failed",label,str(e)[:160],flush=True)
        finally:time.sleep(1)
    get("2026_corrigenda",ERRATA,"pdf")
    for path in PAGES:get("page_"+path.split("/")[-1],BASE+path,"html")
    missing=candidates-set(known)
    for u in sorted(candidates&set(known)):records.append({"label":"existing_"+u.split("/")[-1],"url":u,"kind":"html","status":"reused_original","references":known[u]})
    priority=[BASE+CHART+s for s in SEEDS if BASE+CHART+s in missing]
    selected=priority+sorted(missing-set(priority))[:100]
    for u in selected:get("chart_"+u.split("/")[-1],u,"html")
    manifest={"scope":"affordability recovery; original chart bytes and official errata; no price imputation","created_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"input_pins":PINS,"records":records,"all_candidates":sorted(candidates),"selected_new_charts":selected,"deferred_charts":sorted(missing-set(selected)),"known_chart_urls":sorted(known),"stop_429":stopped,"transfer":{"companion":{"path":"transfer/"+COMPANION,"sha256":PINS["companion"]},"annual":{"path":"transfer/affordability_annual.csv","sha256":PINS["annual"]}}}
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
        for path,b in sorted(objects.items()):z.writestr(path,b)
        z.write(inputs["companion"],"transfer/"+COMPANION);z.writestr("transfer/affordability_annual.csv",annual)
        z.writestr("manifest.json",json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+"\n");z.writestr("baseline_audit.json",json.dumps(census,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    with zipfile.ZipFile(out) as z:
        req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),"output CRC")
        for r in records:
            if "path" in r:req(sha(z.read(r["path"]))==r["sha256"] and len(z.read(r["path"]))==r["bytes"],"output hash")
        for r in manifest["transfer"].values():req(sha(z.read(r["path"]))==r["sha256"],"transfer hash")
    print("AFFORDABILITY_POST_S09_PACKAGE_PASS",json.dumps({"bytes":out.stat().st_size,"sha256":sha(out.read_bytes()),"statuses":dict(Counter(r["status"] for r in records)),"new_chart_requests":len(selected),"deferred":len(manifest["deferred_charts"]),"baseline_positions":census["positions"]},sort_keys=True));print("ZIP:",out)
def self_test():
    req(official(BASE) and not official("https://www.iea.org.evil.example/a"),"host fixture")
    p,ls=parse(b'<html><a href="/data-and-statistics/charts/car-price">x</a><a href="https://bad.example/x">bad</a><div class="m-chart-block" data-chart-listing="0" data-chart-csv="A;B"></div></html>',BASE)
    req(len(ls)==1 and relevant(ls[0]) and chart_url(ls[0])==BASE+CHART+"car-price" and len(p.charts)==1,"chart fixture")
    req(not relevant(BASE+CHART+"wholesale-electricity-price"),"scope fixture")
    print("AFFORDABILITY_POST_S09_SELF_TEST_PASS")
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--first",type=Path);a.add_argument("--residual",type=Path);a.add_argument("--out",type=Path);a.add_argument("--self-test",action="store_true");args=a.parse_args()
    if args.self_test:self_test()
    else:
        req(args.first is not None and args.residual is not None and args.out is not None and not args.out.exists(),"fresh output required")
        collect(args.first,args.residual,Path(__file__).resolve().parents[1],args.out)
