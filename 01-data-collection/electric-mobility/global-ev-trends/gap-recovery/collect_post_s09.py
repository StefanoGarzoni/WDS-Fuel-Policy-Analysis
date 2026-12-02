#!/usr/bin/env python3
"""Bounded IEA post-S09 acquisition and baseline census. Python 3.11 stdlib."""
import argparse, csv, datetime as dt, hashlib, io, json, re, time, urllib.error, urllib.parse, urllib.request, zipfile
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from decimal import Decimal
BASE="https://www.iea.org"
API="https://api.iea.org/electric-vehicles"
REPORT="/reports/"
CHART="/data-and-statistics/charts/"
FOCUS=("Italy","Germany","France","Spain")
BASE_SHA="7ba1f7959e57db876a4fda8c34d7b7f6fa56f71b7b2d551da1a2605c4c02b3e9"
SHARED_SHA="d94971f13d9c2e095356269b88f5a0097575bc025bf72caa601d9b7997cd1be8"
SHARED_NAME="WDS_IEA_AFFORDABILITY_20261129_201556_887972.zip"
REPORTS=[f"global-ev-outlook-{y}" for y in (2013,2017,2018,2019,2021,2022,2023,2024,2025,2026)]+["electric-car-markets-in-a-time-of-uncertainty"]
SHARED_PDFS={2021:"GEVO_2021.pdf",2022:"GEVO_2022.pdf",2025:"GEVO_2025.pdf",2026:"GEVO_2026.pdf"}
SEEDS=["global-electric-car-sales-2020-2026","electric-car-sales-by-region-during-the-first-half-of-the-year-2025-2026","global-new-car-sales-by-powertrain-2000-2026","quarterly-electric-car-sales-2022-2025-q1","electricity-demand-by-mode-and-scenario-2025-2030-and-2035","electric-car-exports-from-china-and-overseas-sales-by-region-2025-h1-2026","domestic-car-sales-and-exports-from-china-2025-q2-2026"]
CHAPTERS=re.compile(r"trend|market|outlook|charging|batter|energy|executive-summary|annex|manufactur|trade",re.I)
INCLUDE=re.compile(r"sales|registration|stock|fleet|deployment|charging|charger|oil-displacement|oil-demand|electricity-demand|battery-demand|battery-deployment|fuel-consumption|powertrain|trade|exports|imports",re.I)
EXCLUDE=re.compile(r"price|affordab|cost|payback|resale|ownership|spending|battery-size|battery-pack-price|battery-cell-price|car-model|critical-mineral|cobalt|lithium",re.I)
LIMIT=100_000_000
def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def official(u):
    p=urllib.parse.urlsplit(u)
    return p.scheme=="https" and p.hostname in ("www.iea.org","iea.org","api.iea.org","iea.blob.core.windows.net") and not p.username and not p.password and p.port in (None,443)
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        require(official(newurl),"unapproved redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.links=[]; self.charts=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a" and a.get("href"): self.links.append(a["href"])
        if "m-chart-block" in a.get("class","").split() and a.get("data-chart-listing")=="0": self.charts.append(a)
def parse(b,u):
    p=Parser(); p.feed(b.decode("utf-8","replace"))
    return sorted({urllib.parse.urljoin(u,x) for x in p.links if official(urllib.parse.urljoin(u,x))}),p.charts
def native_chart(b,u):
    _,charts=parse(b,u); out=[]
    for a in charts:
        c=a.get("data-chart-csv",""); o=a.get("data-chart-chartoptions","")
        out.append({"id":a.get("data-chart-identifier"),"csv_chars":len(c),"options_chars":len(o),"csv_sha256":sha(c.encode()),"options_sha256":sha(o.encode())})
    return out
def validate(b,kind):
    if kind=="html": require(b"<html" in b[:65536].lower() or b"<!doctype html" in b[:65536].lower(),"not HTML")
    elif kind=="pdf": require(b.startswith(b"%PDF-") and b"%%EOF" in b[-8192:],"not complete PDF")
    elif kind=="xlsx":
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            require(z.testzip() is None and "[Content_Types].xml" in z.namelist() and "xl/workbook.xml" in z.namelist(),"not XLSX")
    elif kind=="csv":
        if not b.strip(): return {"rows":0,"empty":True}
        r=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""))
        require(r.fieldnames==["region","category","parameter","mode","powertrain","year","unit","value"],"API header")
        rows=list(r); require(all(None not in x and None not in x.values() for x in rows),"API row shape")
        require(all(Decimal(x["value"]).is_finite() and x["year"].isdigit() for x in rows),"API tokens")
        return {"rows":len(rows),"years":sorted({x["year"] for x in rows}),"categories":sorted({x["category"] for x in rows})}
    return {}
def audit(root):
    f=root/"processed/iea_observations.csv"; b=f.read_bytes(); require(sha(b)==BASE_SHA,"baseline CSV hash")
    keys=set(); counts=Counter(); canonical=set(); focus=defaultdict(set); invalid=[]; negative=0; numeric=0; blanks=0; zeros=0
    for r in csv.DictReader(io.StringIO(b.decode("utf-8"),newline="")):
        k=(r["source_id"],r["source_snapshot_sha256"],r["locator"]); require(k not in keys,"physical duplicate");keys.add(k)
        counts[r["format"]]+=1
        if r["value"]:
            v=Decimal(r["value"]); require(v.is_finite(),"nonfinite");numeric+=1;negative+=v<0;zeros+=v==0
        else: blanks+=1;v=None
        if r["format"]=="XLSX":
            sk=tuple(r[x] for x in ("region","category","parameter","mode","powertrain","year","unit"));canonical.add(sk)
            if r["category"]=="Historical" and r["region"] in FOCUS and v is not None:
                focus[(r["region"],r["parameter"],r["mode"],r["powertrain"],r["unit"])].add(int(r["year"]))
            if r["parameter"] in ("EV sales share","EV stock share") and v is not None and v>100:invalid.append({"locator":r["locator"],"key":sk,"value":r["value"]})
    require(len(keys)==60285 and numeric==57201 and blanks==3084 and len(canonical)==26778 and len(invalid)==5 and negative==0,"baseline regression")
    return {"source_sha256":BASE_SHA,"positions":len(keys),"numeric":numeric,"blanks":blanks,"zeros":zeros,"format_counts":dict(counts),"native_duplicates":0,"canonical_keys":len(canonical),"invalid_shares":invalid,"focus_series":[{"key":k,"numeric_years":sorted(v),"absent_2010_2025":sorted(set(range(2010,2026))-v),"note":"axis census only; not all combinations/years expected"} for k,v in sorted(focus.items())]}
def collect(root,out,workbook=None):
    census=audit(root)
    shared=root.parent/"vehicle-affordability"/"raw"/SHARED_NAME
    require(sha(shared.read_bytes())==SHARED_SHA,"shared archive pin")
    records=[]; objects={}; reused={}; shared_urls={}; stopped=False
    with zipfile.ZipFile(shared) as z:
        require(z.testzip() is None,"shared archive CRC")
        for r in json.loads(z.read("manifest.json"))["results"]:
            if r.get("status")=="OK":
                b=z.read(r["path"]);require(len(b)==r["bytes"] and sha(b)==r["sha256"],"shared member pin")
                if r.get("url") and r.get("kind") in ("html","pdf"):shared_urls[r["url"]]=(r,b)
                reused[r["path"]]=(r,b)
    def save(label,u,kind,b,info):
        profile=validate(b,kind); h=sha(b);rec={"label":label,"url":u,"kind":kind,"sha256":h,"bytes":len(b),"profile":profile,**info}
        if kind=="html" and CHART in u:rec["primary_charts"]=native_chart(b,u)
        if kind=="csv" and profile.get("empty"):rec["status"]="empty_response"
        path="objects/"+h+"."+kind;rec["path"]=path;objects[path]=b;records.append(rec);return b
    def reuse(label,u,pair):
        r,b=pair;records.append({"label":label,"url":u,"kind":r["kind"],"status":"reused_github_original","archive":SHARED_NAME,"archive_sha256":SHARED_SHA,"member":r["path"],"sha256":r["sha256"],"bytes":r["bytes"],"original_retrieved_utc":r.get("retrieved_utc")});return b
    def get(label,u,kind,allow_reuse=True):
        nonlocal stopped
        if allow_reuse and u in shared_urls and shared_urls[u][0]["kind"]==kind:return reuse(label,u,shared_urls[u])
        rec={"label":label,"url":u,"kind":kind}
        if stopped:records.append(dict(rec,status="not_attempted_after_429"));return None
        try:
            require(official(u),"source host")
            req=urllib.request.Request(u,headers={"User-Agent":"WDS academic research/1.0","Accept-Encoding":"identity"})
            with urllib.request.build_opener(Redirect()).open(req,timeout=45) as r:
                b=r.read(LIMIT+1);info={"status":"retrieved","http_status":r.status,"final_url":r.geturl(),"retrieved_utc":now(),"content_type":r.headers.get("Content-Type")}
            require(len(b)<=LIMIT and official(info["final_url"]),"response limit/host")
            return save(label,u,kind,b,info)
        except Exception as e:
            stopped=isinstance(e,urllib.error.HTTPError) and e.code==429
            records.append(dict(rec,status="failed",http_status=getattr(e,"code",None),error=str(e)[:500]));return None
        finally:time.sleep(1)
    def api(label,years):
        u=API+"?"+urllib.parse.urlencode({"category":"Historical","year":",".join(map(str,years)),"csv":"true"},safe=",")
        b=get(label,u,"csv",False)
        if b is not None and sha(b)=="43de47975d08de9458832cccc8574ebbb0bf7a9282636c9c07a242b03608e49b":
            rec=records[-1];objects.pop(rec.pop("path"),None);rec["status"]="same_baseline_payload"
    api("annual_refresh_2010_2025",range(2010,2026));api("annual_2026_probe",[2026])
    charts={BASE+CHART+s for s in SEEDS}; chapters=set()
    for slug in REPORTS:
        u=BASE+REPORT+slug; b=get("report_page_"+slug,u,"html")
        year=int(slug[-4:]) if slug[-4:].isdigit() else None
        member="raw/reports/"+SHARED_PDFS.get(year,"_")
        if member in reused:reuse("report_pdf_"+slug,u,reused[member])
        elif b is not None:
            ls,_=parse(b,u);pdf=[x for x in ls if urllib.parse.urlsplit(x).path.lower().endswith(".pdf")]
            if len(pdf)==1:get("report_pdf_"+slug,pdf[0],"pdf")
            elif pdf:
                named=[x for x in pdf if re.search(r"global.?ev.?outlook|global.?electric.?vehicle.?outlook|electric.?car.?markets",urllib.parse.unquote(x),re.I)]
                if len(named)==1:get("report_pdf_"+slug,named[0],"pdf")
                else:records.append({"label":"report_pdf_"+slug,"url":u,"status":"ambiguous_pdf_links","candidates":pdf})
            else:records.append({"label":"report_pdf_"+slug,"url":u,"status":"no_public_pdf_link"})
        if b is not None:
            ls,_=parse(b,u)
            for x in ls:
                path=urllib.parse.urlsplit(x).path
                if path.startswith(CHART) and INCLUDE.search(path) and not EXCLUDE.search(path):charts.add(BASE+path.rstrip("/"))
                if path.startswith(REPORT+slug+"/") and CHAPTERS.search(path.split("/")[-1]) and not EXCLUDE.search(path):chapters.add(BASE+path.rstrip("/"))
    # Prioritize the latest reports, then bound all secondary requests.
    ordered=sorted(chapters,key=lambda x:(not ("2026" in x or "uncertainty" in x),not ("2025" in x),x))
    selected_chapters=ordered[:28]
    for u in selected_chapters:
        b=get("chapter_"+u.split("/")[-2]+"_"+u.split("/")[-1],u,"html")
        if b is not None:
            for x in parse(b,u)[0]:
                path=urllib.parse.urlsplit(x).path
                if path.startswith(CHART) and INCLUDE.search(path) and not EXCLUDE.search(path):charts.add(BASE+path.rstrip("/"))
    seed=[BASE+CHART+s for s in SEEDS]
    selected_charts=seed+sorted(charts-set(seed),key=lambda x:(not ("2026" in x),not ("oil-displacement" in x or "electricity-demand" in x),x))[:45]
    for u in selected_charts:get("chart_"+u.split("/")[-1],u,"html")
    product=BASE+"/data-and-statistics/data-product/global-ev-outlook-2025"
    b=get("product_2025",product,"html")
    if workbook:
        data=workbook.read_bytes();save("workbook_2025_owner",product,"xlsx",data,{"status":"retrieved","method":"owner official product download; edition identity pending","original_filename":workbook.name,"packaged_utc":now()})
    else:
        links=[x for x in parse(b,product)[0] if urllib.parse.urlsplit(x).path.lower().endswith(".xlsx")] if b else []
        if len(links)==1:get("workbook_2025",links[0],"xlsx")
        else:records.append({"label":"workbook_2025","url":product,"status":"manual_download_needed","candidate_links":links})
    manifest={"scope":"IEA post-S09 original acquisition; no new SQL or normalization claim","created_utc":now(),"shared_archive_sha256":SHARED_SHA,"records":records,"all_chapters":ordered,"selected_chapters":selected_chapters,"all_charts":sorted(charts),"selected_charts":selected_charts,"deferred_chapters":sorted(chapters-set(selected_chapters)),"deferred_charts":sorted(charts-set(selected_charts)),"stop_429":stopped}
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
        for path,b in sorted(objects.items()):z.writestr(path,b)
        z.writestr("manifest.json",json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
        z.writestr("baseline_audit.json",json.dumps(census,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    with zipfile.ZipFile(out) as z:
        require(z.testzip() is None,"ZIP CRC")
        for r in records:
            if "path" in r:require(sha(z.read(r["path"]))==r["sha256"],"archive member hash")
    print("IEA_POST_S09_PACKAGE_PASS",json.dumps({"sha256":sha(out.read_bytes()),"bytes":out.stat().st_size,"statuses":dict(Counter(r["status"] for r in records)),"unique_objects":len(objects),"baseline_positions":census["positions"],"focus_series":len(census["focus_series"])},sort_keys=True));print("ZIP:",out)
def self_test():
    require(official(BASE) and not official("https://www.iea.org.evil.example") and not official("https://evil@www.iea.org"),"host fixture")
    h=b'<html><a href="/reports/global-ev-outlook-2013">x</a><a href="https://bad.example/x">bad</a><div class="m-chart-block" data-chart-listing="0" data-chart-csv="A;B"></div></html>'
    require(len(parse(h,BASE)[0])==1 and native_chart(h,BASE)[0]["csv_chars"]==3,"HTML fixture")
    require(validate(b"", "csv")["empty"],"empty CSV fixture")
    for b in (b"<html>not PDF</html>",b"%PDF-1.7\nincomplete"):
        try:validate(b,"pdf")
        except ValueError:pass
        else:raise AssertionError("invalid PDF accepted")
    print("IEA_POST_S09_SELF_TEST_PASS")
def main():
    a=argparse.ArgumentParser();a.add_argument("--out",type=Path);a.add_argument("--workbook",type=Path);a.add_argument("--self-test",action="store_true");args=a.parse_args()
    if args.self_test:self_test();return
    require(args.out is not None and not args.out.exists(),"fresh output required")
    collect(Path(__file__).resolve().parents[1],args.out,args.workbook)
if __name__=="__main__":main()
