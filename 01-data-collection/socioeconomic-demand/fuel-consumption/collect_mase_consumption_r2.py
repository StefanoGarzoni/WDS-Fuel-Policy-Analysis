#!/usr/bin/env python3
"""R2: recover R1 originals, discover real links, bounded direct acquisition."""
from __future__ import annotations
import argparse, concurrent.futures as cf, datetime as dt, hashlib, io, json, re, sys, time, urllib.error, urllib.request, zipfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urldefrag
from bs4 import BeautifulSoup

BASE="https://sisen.mase.gov.it/dgsaie/"
HOST="sisen.mase.gov.it"
RECOVERY_SHA="3f98492863adc06036a7890fd22be2a2726f9be1e3c02eec709bcf02acd81d35"
LIMIT=100*1024**2
BULLETIN=re.compile(r"^(?:tab|tav)\.?\s*[\d\w–-]+\s*:\s*(?:vendite\b|immissioni\b|consumi\b)",re.I)
def sha(b): return hashlib.sha256(b).hexdigest()
def now(): return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def allowed(url):
    p=urlsplit(url)
    return p.scheme=="https" and p.hostname==HOST and not p.username and not p.password and p.port in (None,443)
def dump(p,v):
    t=p.with_suffix(".tmp")
    t.write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    t.replace(p)
def kind(b):
    if not b or len(b)>LIMIT: raise ValueError("empty/oversized payload")
    if b.startswith(bytes.fromhex("d0cf11e0a1b11ae1")): return "xls"
    if b.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            names=set(z.namelist())
            if z.testzip() is not None: raise ValueError("ZIP CRC")
            if "[Content_Types].xml" in names:
                if "xl/workbook.xml" in names: return "xlsx"
                if "xl/workbook.bin" in names: return "xlsb"
        raise ValueError("unrecognized ZIP")
    if b.startswith(b"%PDF-") and b"%%EOF" in b[-8192:]: return "pdf"
    s=BeautifulSoup(b,"html.parser")
    if s.select_one("table tr td") and not s.select_one("main .white-overlay"):
        return "html"
    raise ValueError("not a supported source payload")
def put(root,b,ext):
    h=sha(b); rel=f"raw/objects/{h}.{ext}"; p=root/rel
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():
        t=p.with_suffix(".tmp"); t.write_bytes(b); t.replace(p)
    if sha(p.read_bytes())!=h: raise ValueError("object hash")
    return dict(path=rel,sha256=h,size_bytes=len(b),format=ext)
def links(html,family,url,year=None):
    s=BeautifulSoup(html,"html.parser")
    main=s.select_one("main")
    if main is None: return []
    out=[]
    for a in main.select("a[href]"):
        target=urldefrag(urljoin(url,a["href"]))[0]
        if target==url: continue
        label=a.parent.get_text(" ",strip=True)
        text=a.get_text(" ",strip=True)
        card=a.find_parent(class_="card")
        header=card.select_one(".card-header").get_text(" ",strip=True) if card and card.select_one(".card-header") else ""
        cmis="/api/v1/cmis/documents/" in urlsplit(target).path
        file=bool(re.search(r"\.(?:xlsx?|xlsb|html?|pdf)$",urlsplit(target).path,re.I))
        if family=="bulletin": selected=bool(BULLETIN.match(label) or BULLETIN.match(text)) and (cmis or file)
        elif family=="consumption": selected=(cmis or file) and bool(re.search(r"preconsuntiv|definitiv|consumi.?petrol",header+" "+text,re.I))
        elif family=="balance": selected=(cmis or file) and bool(re.search(r"\bBEN\b|bilancio|metodologia|note",header+" "+text,re.I))
        else: selected=False
        if not selected: continue
        out.append(dict(url=target,label=label,anchor=text,card=header,family=family,year=year,index_url=url,allowed=allowed(target)))
    return out
def recover(archive,root):
    if sha(archive.read_bytes())!=RECOVERY_SHA: raise ValueError("R1 archive SHA mismatch")
    old=root/"r1_indexes"; old.mkdir(exist_ok=True)
    cache={}; indexes=[]; occurrences=[]
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None: raise ValueError("R1 archive CRC")
        m=json.loads(z.read("manifest.json"))
        for r in m["receipts"]:
            if r.get("status")!="OK": continue
            b=z.read(r["path"])
            if sha(b)!=r["sha256"] or len(b)!=r["size_bytes"]: raise ValueError("R1 payload integrity")
            v=put(root,b,kind(b)); cache[r["final_url"]]={**v,"status":"OK","transport":"R1_verified","retrieved_at_utc":r["retrieved_at_utc"],"filename":r.get("suggested_filename")}
        for x in m["indexes"]:
            for key in ("response","rendered"):
                if not x.get(key): continue
                q=x[key]; b=z.read(q["path"])
                if sha(b)!=q["sha256"]: raise ValueError("R1 index integrity")
                (old/Path(q["path"]).name).write_bytes(b)
            if x["family"]=="bulletin" and x.get("rendered"):
                q=x["rendered"]; b=z.read(q["path"]); rows=links(b,"bulletin",x["url"],x["year"])
                if rows:
                    indexes.append(dict(family="bulletin",year=x["year"],url=x["url"],status="R1_INDEX_VERIFIED",path="r1_indexes/"+Path(q["path"]).name,sha256=q["sha256"],selected=len(rows)))
                    occurrences.extend(rows)
    urls={x["url"] for x in occurrences}
    if len(cache)!=131 or len(urls)!=434 or len(urls&cache.keys())!=131:
        raise ValueError(f"R1 census mismatch {len(cache)}/{len(urls)}")
    return cache,indexes,occurrences

class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl): raise ValueError("redirect outside allowed host")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url,root):
    if not allowed(url): raise ValueError("non-allowlisted source")
    for attempt in range(2):
        try:
            op=urllib.request.build_opener(Redirect())
            req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 WDS University Research","Accept-Encoding":"identity","Referer":BASE+"bollettino-petrolifero"})
            with op.open(req,timeout=12) as res:
                if not allowed(res.geturl()): raise ValueError("final host")
                b=res.read(LIMIT+1)
                n=res.headers.get("Content-Length")
                if n is not None and int(n)!=len(b): raise ValueError("HTTP byte count")
                ext=kind(b)
                return {**put(root,b,ext),"status":"OK","transport":"direct_http","final_url":res.geturl(),"http_status":res.status,"content_disposition":res.headers.get("Content-Disposition"),"content_type":res.headers.get("Content-Type"),"last_modified":res.headers.get("Last-Modified"),"retrieved_at_utc":now()}
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,502,503,504) or attempt: raise
            delay=e.headers.get("Retry-After","2")
            if delay.isdigit() and int(delay)>15: raise ValueError("server requests longer pause; stop/review") from e
            time.sleep(max(2,int(delay)) if delay.isdigit() else 3)
        except (TimeoutError,urllib.error.URLError):
            if attempt: raise
            time.sleep(2)

def scan(page,root,family,url,year=None):
    name=f"{family}_{year or 'main'}"
    page.goto(url,wait_until="domcontentloaded",timeout=35000)
    if not allowed(page.url): raise ValueError("index redirect")
    start=time.monotonic(); last=None; stable=0; rows=[]
    while time.monotonic()-start<25:
        html=page.content()
        soup=BeautifulSoup(html,"html.parser")
        busy=bool(soup.select_one("main .white-overlay"))
        heading=not year or any(e.get_text(" ",strip=True)==f"Anno {year}" for e in soup.select("main h1,main h2,main h3,main h4,main h5"))
        rows=links(html,family,url,year)
        sig=tuple((x["url"],x["label"]) for x in rows)
        stable=stable+1 if sig==last else 0; last=sig
        if not busy and heading and rows and stable>=2:
            break
        if not busy and heading and family=="reference": break
        page.wait_for_timeout(500)
    b=page.content().encode("utf-8"); p=root/"indexes"/(name+".html")
    p.parent.mkdir(exist_ok=True); p.write_bytes(b)
    ok=not busy and heading and (bool(rows) or family=="reference")
    return dict(family=family,year=year,url=url,status="OK" if ok else "UNVERIFIED",path=p.relative_to(root).as_posix(),sha256=sha(b),selected=len(rows),busy=busy,heading=heading),rows if ok else []

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--recovery",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--self-test",action="store_true")
    args=ap.parse_args(); root=args.out.resolve()
    root.mkdir(parents=True,exist_ok=True)
    cache,indexes,occurrences=recover(args.recovery,root)
    print("R1_REUSE_PASS: 131 objects; 434 links; 303 missing",flush=True)
    if args.self_test:
        assert kind(b"<html><table><tr><td>12</td></tr></table></html>")=="html"
        assert not allowed("https://sisen.mase.gov.it.evil.example/a")
        assert not links('<main><small>Consumi_Petroliferi_Definitivi_ANNO.xls[x]</small></main>',"consumption",BASE)
        assert links('<main><div class="card"><div class="card-header">Dati definitivi</div><a href="/dgsaie/api/v1/cmis/documents/test">2002</a></div></main>',"consumption",BASE)
        print("SELF_TEST_PASS",flush=True);return 0
    state=root/"receipts.json"; errors=[]; passed=False
    if state.exists():
        for u,v in json.loads(state.read_text(encoding="utf-8")).items():
            if v.get("status")!="OK" or not allowed(u): continue
            p=root/v["path"]
            if p.resolve().is_relative_to(root) and p.is_file() and sha(p.read_bytes())==v["sha256"] and p.stat().st_size==v["size_bytes"]:
                cache.setdefault(u,v)
    def save(): dump(state,cache)
    def one(u):
        try: return u,fetch(u,root)
        except Exception as e: return u,{"status":"FAILED","error":str(e)[:500]}
    def run_batch(urls,workers=4):
        pending=list(dict.fromkeys(u for u in urls if cache.get(u,{}).get("status")!="OK"))
        for start in range(0,len(pending),16):
            batch=pending[start:start+16]
            with cf.ThreadPoolExecutor(max_workers=workers) as pool:
                bad=0
                for f in cf.as_completed([pool.submit(one,u) for u in batch]):
                    u,v=f.result();cache[u]=v;save()
                    bad+=v["status"]!="OK"
                    print(f"[{sum(cache.get(x,{}).get('status')=='OK' for x in pending)}/{len(pending)} new] {v['status']} {u.rsplit('/',1)[-1]} {v.get('error','')}",flush=True)
            if bad>=max(2,len(batch)//2): raise RuntimeError(f"circuit breaker: {bad}/{len(batch)} failed")
    try:
        # Representative formerly missing national and provincial-LPG links; no mass retry before proof.
        sample=[]
        for prefix in ("Tab. 9:","Tab. 11:"):
            sample.append(next(x["url"] for x in occurrences if x["label"].startswith(prefix) and cache.get(x["url"],{}).get("status")!="OK") if any(x["label"].startswith(prefix) and cache.get(x["url"],{}).get("status")!="OK" for x in occurrences) else next(x["url"] for x in occurrences if x["label"].startswith(prefix)))
        run_batch(sample,2)
        if not all(cache.get(u,{}).get("status")=="OK" for u in sample): raise RuntimeError("representative HTTP gate failed")
        print("HTTP_SAMPLE_PASS",flush=True)
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            page=browser.new_page()
            tasks=[("consumption",BASE+"consumi-petroliferi",None)]
            tasks += [("bulletin",BASE+"bollettino-petrolifero?anno="+str(y),y) for y in range(2015,1995,-1)]
            tasks += [("balance",BASE+"bilancio-energetico-nazionale",None),("reference",BASE+"open-data",None),("reference",BASE+"note-legali",None),("reference",BASE+"questionario-petrolifero",None)]
            for family,url,year in tasks:
                print("INDEX",family,year or "",flush=True)
                try:
                    ix,rows=scan(page,root,family,url,year);indexes.append(ix);occurrences.extend(rows)
                    print(ix["status"],ix["selected"],flush=True)
                    if family=="consumption":
                        if not rows: raise RuntimeError("primary consumption index not loaded")
                        # Baseline reference floor only, not a limit on new releases.
                        if len({x["url"] for x in rows})<33: raise RuntimeError("primary inventory below known 33-link reference")
                        run_batch([rows[0]["url"]],1)
                        if cache.get(rows[0]["url"],{}).get("status")!="OK": raise RuntimeError("primary HTTP gate failed")
                except Exception as e:
                    errors.append(dict(family=family,year=year,url=url,error=str(e)[:500]))
                    if family=="consumption": raise
                dump(root/"index_inventory.json",{"indexes":indexes,"occurrences":occurrences,"errors":errors})
            browser.close()
        urls={x["url"] for x in occurrences if x["allowed"]}
        run_batch(sorted(urls))
        failed=[u for u in sorted(urls) if cache.get(u,{}).get("status")!="OK"]
        unverified=[x for x in indexes if x["status"]=="UNVERIFIED"]
        passed=not failed and not errors and not unverified and all(x["allowed"] for x in occurrences)
    except Exception as e:
        errors.append(dict(error=str(e)[:500]));print("STOP:",str(e),flush=True)
    finally:
        save()
        urls={x["url"] for x in occurrences}
        m={"source_id":"SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION","r1_sha256":RECOVERY_SHA,"indexes":indexes,"occurrences":occurrences,"receipts":cache,"errors":errors,"finished_utc":now(),"summary":{"selected_urls":len(urls),"successful_urls":sum(cache.get(u,{}).get("status")=="OK" for u in urls),"failed_or_pending":sum(cache.get(u,{}).get("status")!="OK" for u in urls),"unique_objects":len({v["sha256"] for v in cache.values() if v.get("status")=="OK"}),"unverified_indexes":sum(x["status"]=="UNVERIFIED" for x in indexes)}}
        dump(root/"manifest.json",m)
        archive=root.parent/(root.name+"_"+dt.datetime.now().strftime("%Y%m%d-%H%M%S")+"_EVIDENCE.zip")
        with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for p in sorted(root.rglob("*")):
                if p.is_file() and p.suffix!=".tmp":z.write(p,p.relative_to(root).as_posix())
        with zipfile.ZipFile(archive) as z:
            if z.testzip() is not None: raise ValueError("ZIP CRC")
        print(json.dumps(m["summary"]),flush=True);print("EVIDENCE:",archive,flush=True)
        print("ACQUISITION_PASS" if passed else "ACQUISITION_PARTIAL",flush=True)
    return 0 if passed else 2
if __name__=="__main__":sys.exit(main())
