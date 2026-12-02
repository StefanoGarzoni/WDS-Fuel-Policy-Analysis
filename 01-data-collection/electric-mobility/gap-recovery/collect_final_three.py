#!/usr/bin/env python3
"""Combined Ember/EAFO/UNRAE final recovery. Three independent bounded workers."""
import argparse, csv, hashlib, io, json, re, subprocess, sys, time, tempfile, zipfile, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit,urljoin,quote,unquote
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError

REPO="StefanoGarzoni/WDS-Fuel-Policy-Analysis"
BASE="7b48b009315b343e881d9296ad34e03b7f2e9efe"
EA="https://alternative-fuels-observatory.ec.europa.eu"
EM="https://ember-energy.org"
UN="https://www.unrae.it"
HOSTS={"ember":{"ember-energy.org","www.ember-energy.org","files.ember-energy.org","storage.googleapis.com"},"eafo":{urlsplit(EA).hostname},"unrae":{"www.unrae.it","unrae.it","mobile.unrae.it","gw173.unrae.it"}}
EPINS={"monthly_ev_sales.csv":"3b118fc2f7c5c9016057d7a7d8b80378c2fc43cbf4ef13a87a4e1b77bf0dcad2","monthly_ev_fleet_impact.csv":"1c790f2b3330643666e91ca981a38d15e3151149a79e8d1a8d027bbabb686ac5","ember_ev_sales_methodology.pdf":"529973b02b488b19812f16c8942d25713fdedb6fe3ab804e99e2156610433827"}
GAPS=["2010-01","2010-02","2010-06","2010-08","2010-09","2011-01","2011-07","2011-09","2011-11"]
def req(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def js(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def official(u,provider):
    p=urlsplit(u)
    return p.scheme=="https" and p.hostname in HOSTS[provider] and not p.username and not p.password and p.port in (None,443) and (p.hostname!="storage.googleapis.com" or p.path.startswith("/emb-prod-bkt-publicdata/"))
def encode_url(u):
    p=urlsplit(u);return p._replace(path=quote(unquote(p.path),safe="/:@!$&'()*+,;=-._~")).geturl()
class Redirect(HTTPRedirectHandler):
    def __init__(self,provider):self.provider=provider
    def redirect_request(self,r,fp,code,msg,headers,newurl):
        req(official(newurl,self.provider),"off-domain redirect")
        return super().redirect_request(r,fp,code,msg,headers,newurl)
class Parser(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.buf=None;self.config=[]
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t=="a" and a.get("href"):self.links.append(a["href"])
        if t=="script" and a.get("type")=="application/json":self.buf=[]
    def handle_data(self,s):
        if self.buf is not None:self.buf.append(s)
    def handle_endtag(self,t):
        if t!="script" or self.buf is None:return
        try:
            v=json.loads("".join(self.buf))
            if isinstance(v,dict) and isinstance(v.get("dataset"),dict):
                u=v["dataset"].get("source")
                if isinstance(u,str):self.config.append(u)
        except (ValueError,TypeError):pass
        self.buf=None
def parse(b,u,provider):
    p=Parser();p.feed(b.decode("utf-8","replace"))
    conv=lambda seq:sorted({encode_url(urljoin(u,x)) for x in seq if official(urljoin(u,x),provider)})
    return conv(p.links),conv(p.config)
def tabular(b):
    rows=list(csv.reader(io.StringIO(b.decode("utf-8-sig"),newline=""),strict=True))
    req(rows and len(rows[0])>=2 and all(len(r)==len(rows[0]) for r in rows),"CSV shape")
    return rows
def validate(b,kind):
    if kind=="csv":
        rows=tabular(b);return {"rows":len(rows)-1,"header":rows[0]}
    if kind=="pdf":
        req(b.startswith(b"%PDF-") and b"%%EOF" in b[-8192:],"incomplete PDF")
        return {}
    if kind=="xlsx":
        with zipfile.ZipFile(io.BytesIO(b)) as z:req(z.testzip() is None and "xl/workbook.xml" in z.namelist(),"not workbook")
        return {}
    req(kind=="html" and (b"<html" in b[:65536].lower() or b"<!doctype html" in b[:65536].lower()),"not HTML");return {}
class Capture:
    def __init__(self,provider,folder,delay,cap):
        self.provider=provider;self.folder=folder;folder.mkdir();self.delay=delay;self.cap=cap;self.last=None;self.records=[];self.stopped=False;self.count=0;self.opener=build_opener(Redirect(provider))
    def retain(self,b,name):
        p=self.folder/name;p.parent.mkdir(parents=True,exist_ok=True)
        if p.exists():req(p.read_bytes()==b,"object collision")
        else:p.write_bytes(b)
        return {"path":name,"sha256":sha(b),"bytes":len(b)}
    def get(self,label,u,kind):
        u=encode_url(u);rec={"label":label,"url":u,"kind":kind};self.records.append(rec)
        if self.stopped or self.count>=self.cap:
            rec["status"]="not_attempted_after_stop" if self.stopped else "deferred_cap";return None
        req(official(u,self.provider),"unapproved source")
        if self.last is not None:time.sleep(max(0,self.delay-(time.monotonic()-self.last)))
        self.count+=1
        try:
            with self.opener.open(Request(u,headers={"User-Agent":"WDS academic research/1.0","Accept-Encoding":"identity"}),timeout=45) as r:
                b=r.read(100_000_001);rec.update(final_url=r.geturl(),http_status=r.status,retrieved_utc=utc(),content_type=r.headers.get("Content-Type"))
            req(0<len(b)<=100_000_000 and official(rec["final_url"],self.provider),"response size/host")
            rec.update(validate(b,kind));rec.update(self.retain(b,"objects/"+sha(b)+"."+kind));rec["status"]="retrieved"
            print(self.provider,"retrieved",label,len(b),flush=True);return b
        except Exception as e:
            status=getattr(e,"code",None);self.stopped=status in (403,429)
            rec.update(status="stopped_http" if self.stopped else "failed",http_status=status,error=str(e)[:400])
            if self.stopped:rec["retry_after"]=e.headers.get("Retry-After")
            print(self.provider,rec["status"],label,status,flush=True);return None
        finally:self.last=time.monotonic()
    def finish(self,extra):
        m={"provider":self.provider,"created_utc":utc(),"records":self.records,"requests":self.count,"stopped":self.stopped,"statuses":dict(Counter(r["status"] for r in self.records)),**extra}
        (self.folder/"manifest.json").write_bytes(js(m));return m
def pinned(p,h):
    b=p.read_bytes();req(sha(b)==h,"pin "+str(p));return b
def compare_ember(old,new,keycols):
    a=tabular(old);b=tabular(new);req(a[0]==b[0],"header change: preserve original for review")
    def index(rows):
        ix={tuple(r[i] for i in keycols):r for r in rows[1:]};req(len(ix)==len(rows)-1,"duplicate keys");return ix
    x,y=index(a),index(b);common=x.keys()&y.keys();changes=Counter()
    for k in common:
        for i,(v,w) in enumerate(zip(x[k],y[k])):
            if v!=w:changes[a[0][i]]+=1
    return {"old_rows":len(x),"new_rows":len(y),"common":len(common),"added_keys":len(y.keys()-x.keys()),"removed_keys":len(x.keys()-y.keys()),"changed_rows":sum(x[k]!=y[k] for k in common),"changed_columns":dict(changes),"old_blank_by_column":dict(zip(a[0],[sum(r[i]=="" for r in x.values()) for i in range(len(a[0]))])),"new_blank_by_column":dict(zip(a[0],[sum(r[i]=="" for r in y.values()) for i in range(len(a[0]))]))}
def ember(root,out):
    c=Capture("ember",out,2,12);raw=root/"ev-registrations/raw";old={n:pinned(raw/n,h) for n,h in EPINS.items()}
    for n,b in old.items():c.retain(b,"transfer/"+n)
    req(len(tabular(old["monthly_ev_sales.csv"]))-1==47014 and len(tabular(old["monthly_ev_fleet_impact.csv"]))-1==61,"baseline census")
    b=c.get("dataset_page",EM+"/data/monthly-ev-sales-data/","html")
    links=parse(b,EM+"/data/monthly-ev-sales-data/","ember")[0] if b else []
    results={}
    for n in EPINS:
        found=[u for u in links if urlsplit(u).path.endswith("/"+n)]
        # Explicit named-file probe on the documented public transport outputs route.
        urls=found or ["https://files.ember-energy.org/public-downloads/transport/outputs/"+n]
        for u in urls[:2]:
            bb=c.get(n,u,"pdf" if n.endswith(".pdf") else "csv")
            if bb is not None:
                result={"same_baseline":sha(bb)==EPINS[n],"sha256":sha(bb),"url":u,"resolution":"page_link" if found else "named_file_probe"}
                if n.endswith(".csv"):
                    try:result["comparison"]=compare_ember(old[n],bb,(0,3,4,5) if "sales" in n else (0,))
                    except ValueError as e:result["comparison_pending"]=str(e)
                results[n]=result;break
    c.get("december_2_update",EM+"/latest-updates/fully-electric-cars-outsell-petrol-cars-in-the-eu-over-a-whole-year-for-the-first-time/","html")
    c.get("oil_security_analysis",EM+"/latest-insights/electric-energy-security-how-evs-are-reducing-oil-import-vulnerabilities/","html")
    return c.finish({"baseline":{"sales":47014,"impact":61},"refresh":results})
def eafo(root,out):
    c=Capture("eafo",out,15,30);d=root/"charging-infrastructure";g=d/"gap-recovery";r=g/"recovery_20261130"
    contracts=[(d/"processed",d/"processed/sql_candidate_manifest.json"),(r/"extension",r/"extension_contract.json"),(r/"residual",r/"residual_contract.json")]
    verified={}
    for folder,contract in contracts:
        for name,h in json.loads(contract.read_text(encoding="utf-8"))["exports"].items():
            b=pinned(folder/name,h);verified[name]=sha(b)
    req(sum(len(tabular((folder/name).read_bytes()))-1 for folder,contract in contracts for name in json.loads(contract.read_text(encoding="utf-8"))["exports"] if name.endswith("observations.csv"))==17560,"EAFO census")
    a=r/"r3_r4_archive_manifest.json";items=json.loads(a.read_text(encoding="utf-8"))["items"];zips=[]
    for item in items:
        if item["path"].startswith("raw/"):
            p=d/item["path"];b=pinned(p,item["sha256"]);c.retain(b,"transfer/"+p.name);zips.append(p)
    sys.path.insert(0,str(g))
    from resume_eafo_r4 import load,jobs
    r3,objects=load(zips[0],True);previous=[load(zips[1])];queue=jobs(r3,previous)
    req(len(queue)==53,"frozen R4 queue")
    c.get("hdv_november_2025",EA+"/system/files/documents/2025-12/HDV%20data%20November%202025.xlsx","xlsx")
    c.get("november_2026_news",EA+"/general-information/news/eafo-data-update-news-flash-november-2026","html")
    fresh=[]
    for area in ("italy","germany","france","spain","european-union-eu27"):
        u=EA+"/transport-mode/road/"+area+"/infrastructure";b=c.get("infra_"+area,u,"html")
        if b:
            _,configs=parse(b,u,"eafo")
            fresh.extend({"url":v,"area":area} for v in configs if urlsplit(v).path.endswith(".csv"))
    def priority(u):
        s=urlsplit(u).path.lower()
        return (not any(x in s for x in ("hdv","total_power","power_output","recharging_power")),not any(x in s for x in ("recharg","electricity")),s)
    fresh_urls=sorted({x["url"] for x in fresh},key=priority)
    fresh_selected=[u for u in fresh_urls if priority(u)[0]==False or priority(u)[1]==False][:12]
    attempted={x["url"] for x in c.records}
    for u in fresh_selected:
        if u not in attempted:c.get("fresh_config",u,"csv");attempted.add(u)
    for j in queue:
        if j["url"] not in attempted:c.get("prior_r4_"+j["key"],j["url"],j["kind"]);attempted.add(j["url"])
    maps=json.loads((r/"residual/comparison.json").read_text(encoding="utf-8"))["map_references"]
    return c.finish({"baseline_positions":17560,"baseline_exports":verified,"frozen_r4_jobs":queue,"fresh_config_references":fresh,"fresh_selected":fresh_selected,"fresh_not_selected":sorted(set(fresh_urls)-set(fresh_selected)),"historical_map_references":maps,"map_disposition":"Old tokenized map paths not retried blindly; current declared focus routes prioritized; all references retained."})
def unrae(root,out):
    c=Capture("unrae",out,3,35);d=root/"italy-registrations";r=d/"gap-recovery/recovery_20261130"
    orig=json.loads((d/"processed/normalization_summary.json").read_text(encoding="utf-8"))
    counts={};snaps=set();unknown=set();dates={}
    def audit(p,h):
        b=pinned(p,h);return list(csv.DictReader(io.StringIO(b.decode("utf-8"),newline="")))
    for name,e in orig["exports"].items():
        rows=audit(d/"processed"/name,e["sha256"]);req(len(rows)==e["rows"],"UNRAE base count")
        if name.endswith("cells.csv"):counts["base"]=len(rows)
        else:
            for x in rows:snaps.add(x["snapshot_sha256"]);dates[x["snapshot_sha256"]]=x.get("published_date","")
    for i in range(3,17):
        con=json.loads((r/f"r{i}_contract.json").read_text(encoding="utf-8"))
        for name,h in con["exports"].items():
            if not name.endswith(".csv"):continue
            rows=audit(r/f"r{i}"/name,h)
            if name.endswith("cells.csv"):counts[f"r{i}"]=len(rows)
            elif name.endswith("snapshots.csv"):
                for x in rows:
                    k=x["snapshot_sha256"];snaps.add(k)
                    if x.get("published_date") or k not in dates:dates[k]=x.get("published_date","")
    req(sum(counts.values())==64424 and len(snaps)==229,"UNRAE cumulative census")
    unknown={h for h in snaps if not dates[h]}
    queue=json.loads((r/"r17_pending_page_inventory.json").read_text(encoding="utf-8"))
    req(sum(len(x["pending_pages"]) for x in queue["documents"])==72,"credit queue")
    # Transfer already archived credit reports via authenticated gh; no new vintages asserted.
    retrieval=json.loads((r/"r14/fresh_release_retrieval.json").read_text(encoding="utf-8"))
    transfers=[]
    with tempfile.TemporaryDirectory(prefix="wds_credit_") as tmp:
        for e in retrieval["credit_archives"]:
            subprocess.run(["gh","release","download",e["release_tag"],"--repo",REPO,"--pattern",e["name"],"--dir",tmp],check=True)
            b=pinned(Path(tmp)/e["name"],e["sha256"]);req(len(b)==e["bytes"],"credit asset size")
            with zipfile.ZipFile(io.BytesIO(b)) as z:req(z.testzip() is None,"credit ZIP")
            transfers.append({**e,**c.retain(b,"transfer/"+e["name"])})
    pages=[
        "/sala-stampa/autovetture/7900/vetture-italia-mercato-novembre-a-52-manovra-e-fiscalita-flotte-basterebbero-150-milioni-per-rilanciare-competitivita-delle-imprese-e-mobilita-delle-famiglie-ma-il-governo-resta-in-silenzio",
        "/dati-statistici/immatricolazioni/7897/struttura-del-mercato-novembre-2026",
        "/dati-statistici/immatricolazioni/7896/immatricolazioni-di-autovetture-per-fasce-di-co2-novembre-2026",
        "/dati-statistici/immatricolazioni/7894/top-10-per-alimentazione-novembre-2026",
        "/dati-statistici/immatricolazioni/7899/immatricolazioni-di-autovetture-per-marca-novembre-2026",
        "/dati-statistici/immatricolazioni/tag/2026",
        "/dati-statistici/dati-storici"]
    attachments={UN+"/files/01%20Comunicato%20Stampa%20e%20Infografica%20UNRAE%20Mercato%20Auto%20Novembre%202026_6b0efb83e70da.pdf": "official_press_pdf",UN+"/files/03%20Gruppi_Novembre%202026_6b0eec3bae8d0.pdf":"official_groups_pdf"}
    article_links=set()
    for path in pages:
        u=UN+path;b=c.get("page_"+path.split("/")[-1],u,"html")
        if not b:continue
        links,_=parse(b,u,"unrae")
        for v in links:
            p=urlsplit(v).path.lower()
            if p.endswith(".pdf") and "/files/" in p and not path.endswith(("/2026","dati-storici")):attachments[v]=path
            if re.search(r"/immatricolazioni/\d+/",p) and "novembre-2026" in p:article_links.add(v)
    for u in sorted(article_links-set(UN+x for x in pages))[:8]:
        b=c.get("november_article",u,"html")
        if b:
            for v in parse(b,u,"unrae")[0]:
                if urlsplit(v).path.lower().endswith(".pdf") and "/files/" in urlsplit(v).path:attachments[v]=u
    for u,label in sorted(attachments.items()):c.get("november_pdf",u,"pdf")
    return c.finish({"baseline_counts":counts,"baseline_positions":64424,"snapshot_count":len(snaps),"unknown_publication_date_hashes":sorted(unknown),"legacy_missing_months":GAPS,"legacy_hint_count":21,"legacy_disposition":"Prior exact-month search found no new authentic fuel tables; no repeat of 83 guessed filename requests. Historical catalogue preserved; publication dates never inferred.","credit_review_queue":queue,"credit_transfers":transfers,"november_article_links":sorted(article_links),"november_pdf_candidates":attachments})
def self_test():
    req(official(EM,"ember") and not official("https://ember-energy.org.evil.example/a","ember"),"host fixture")
    b=b'<html><a href="/files/a%20b.pdf">a</a><script type="application/json">{"dataset":{"source":"/sites/default/files/csv/foo.csv"}}</script></html>'
    req(parse(b,EA,"eafo")[1]==[EA+"/sites/default/files/csv/foo.csv"],"chart fixture")
    a=b"A,B,C\nx,1,\ny,2,0\n";z=b"A,B,C\nx,1,0\nz,2,\n"
    q=compare_ember(a,z,(0,));req(q["added_keys"]==q["removed_keys"]==q["changed_rows"]==1,"revision fixture")
    print("C3_FINAL_SELF_TEST_PASS")
def main():
    a=argparse.ArgumentParser();a.add_argument("--out",type=Path);a.add_argument("--self-test",action="store_true");q=a.parse_args()
    if q.self_test:self_test();return
    req(q.out is not None and not q.out.exists(),"fresh output required")
    root=Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="wds_c3_final_") as tmp:
        work=Path(tmp);summary={}
        with ThreadPoolExecutor(max_workers=3) as ex:
            futures={n:ex.submit(f,root,work/n) for n,f in (("ember",ember),("eafo",eafo),("unrae",unrae))}
            for n,f in futures.items():
                try:
                    m=f.result();summary[n]={"worker":"completed","statuses":m["statuses"],"stopped":m["stopped"]}
                except Exception as e:
                    summary[n]={"worker":"failed","error":str(e)}
                    (work/n).mkdir(exist_ok=True);(work/n/"worker_error.json").write_bytes(js(summary[n]))
                    print("WORKER_FAILED",n,str(e),flush=True)
        (work/"manifest.json").write_bytes(js({"baseline":BASE,"scope":"review bundle, not certification","workers":summary}))
        with zipfile.ZipFile(q.out,"x",zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for p in sorted(work.rglob("*")):
                if p.is_file():z.write(p,p.relative_to(work).as_posix())
        with zipfile.ZipFile(q.out) as z:
            req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),"bundle integrity")
            for n,s in summary.items():
                if s["worker"]!="completed":continue
                m=json.loads(z.read(n+"/manifest.json"))
                for r in m["records"]:
                    if "path" in r:req(sha(z.read(n+"/"+r["path"]))==r["sha256"],"object hash")
                for r in m.get("credit_transfers",[]):req(sha(z.read(n+"/"+r["path"]))==r["sha256"],"credit transfer hash")
        print("C3_FINAL_PACKAGE_PASS",json.dumps({"bytes":q.out.stat().st_size,"sha256":sha(q.out.read_bytes()),"workers":summary},sort_keys=True),flush=True);print("ZIP:",q.out)
        if any(s["worker"]!="completed" for s in summary.values()):sys.exit(2)
if __name__=="__main__":main()
