#!/usr/bin/env python3
"""MASE public-source acquisition; never writes SQL or modifies the checkout."""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import io
import json
import re
import sys
import time
import unicodedata
import zipfile
from pathlib import Path
from urllib.parse import urlsplit, urljoin

BASE = "https://sisen.mase.gov.it/dgsaie/"
HOST = "sisen.mase.gov.it"
MAX_BYTES = 100 * 1024**2
RULES = {
    "consumption": r"^consumi[\s_-]+petrol(?:io|iferi)[\w\s.-]*\.(?:xlsx?|xlsb)\b",
    "bulletin": r"^(?:tab|tav)\.?\s*[\d\w-]+\s*:\s*(?:vendite\b|immissioni\b|consumi\b)",
    "balance": r"^(?:ben[\s_-].*\.(?:xlsb|xlsx?|pdf)|note ben.*\.pdf)\b",
}
DOM = r"""(pattern) => {
 const rx = new RegExp(pattern, 'i');
 const norm = s => (s || '').normalize('NFKC').replace(/\s+/g,' ').trim();
 const items = [...document.querySelectorAll('body *')].filter(e => {
   if (!e.getClientRects().length || ['SCRIPT','STYLE'].includes(e.tagName)) return false;
   const t = norm(e.innerText || e.textContent);
   return t.length < 450 && rx.test(t) &&
     ![...e.children].some(c => c.getClientRects().length && rx.test(norm(c.innerText || c.textContent)));
 });
 document.querySelectorAll('[data-wds-id]').forEach(e => e.removeAttribute('data-wds-id'));
 return items.map((e,i) => {
   const a = e.closest('a,button,[role=button]') || e;
   a.setAttribute('data-wds-id', String(i));
   const li = e.closest('li');
   return {id:String(i),label:norm(e.innerText||e.textContent),
       href:a.getAttribute('href'),context:norm((li?.parentElement?.previousElementSibling)?.innerText).slice(0,200),
       tag:a.tagName};
 });
}"""
def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def digest(b):
    return hashlib.sha256(b).hexdigest()
def allowed(url):
    p = urlsplit(url)
    return p.scheme == "https" and p.hostname == HOST and not p.username and not p.password and p.port in (None,443)
def matches(family, label):
    return re.search(RULES[family], unicodedata.normalize("NFKC",label),re.I) is not None
def kind(data):
    if not data or len(data)>MAX_BYTES:
        raise ValueError("empty or oversized payload")
    if data.startswith(bytes.fromhex("d0cf11e0a1b11ae1")):
        return "xls"
    if data.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names=set(z.namelist())
            if z.testzip() is not None: raise ValueError("ZIP CRC")
            if "[Content_Types].xml" in names:
                if "xl/workbook.xml" in names: return "xlsx"
                if "xl/workbook.bin" in names: return "xlsb"
        raise ValueError("unexpected ZIP payload")
    if data.startswith(b"%PDF-") and b"%%EOF" in data[-8192:]:
        return "pdf"
    sample=data[:2*1024**2].lower().replace(b"\x00",b"")
    if re.search(rb"<table(?:\s|>)",sample) and re.search(rb"<t[dh](?:\s|>)",sample):
        return "html"
    raise ValueError("unrecognized payload / application or error page")
def put(root,data,ext):
    h=digest(data); rel=f"raw/objects/{h}.{ext}"; p=root/rel
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():
        if digest(p.read_bytes())!=h: raise ValueError("object collision")
    else: p.write_bytes(data)
    if digest(p.read_bytes())!=h: raise ValueError("object readback")
    return {"path":rel,"sha256":h,"size_bytes":len(data),"format":ext}
def write_json(path,obj):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(path)
def profile(data,ext):
    result=[]
    if ext=="xlsx":
        import openpyxl
        w=openpyxl.load_workbook(io.BytesIO(data),read_only=True,data_only=True)
        try:
            for s in w:
                result.append({"sheet":s.title,"rows":s.max_row,"columns":s.max_column,
                    "preview":[list(r) for r in s.iter_rows(max_row=min(s.max_row or 12,12),max_col=min(s.max_column or 24,24),values_only=True)]})
        finally: w.close()
    elif ext=="xls":
        import xlrd
        w=xlrd.open_workbook(file_contents=data,on_demand=True)
        try:
            for s in w.sheets():
                result.append({"sheet":s.name,"rows":s.nrows,"columns":s.ncols,
                    "preview":[s.row_values(i,0,min(s.ncols,24)) for i in range(min(s.nrows,12))]})
        finally: w.release_resources()
    elif ext=="html":
        result.append({"table_tags":len(re.findall(rb"<table(?:\s|>)",data.lower().replace(b"\x00",b"")))})
    return json.loads(json.dumps(result,default=str,ensure_ascii=False))
def discover(page,family):
    return page.evaluate(DOM,RULES[family])
def wait_rows(page,family):
    previous=None
    for _ in range(25):
        rows=discover(page,family)
        sig=[(x["label"],x["href"],x["context"]) for x in rows]
        if rows and sig==previous: return rows
        previous=sig; page.wait_for_timeout(600)
    return discover(page,family)
def capture(page,ctx,row,root):
    href=row.get("href"); direct_error=None
    if href and not href.startswith(("#","javascript:","blob:")):
        url=urljoin(page.url,href)
        if allowed(url) and url!=page.url:
            try:
                res=ctx.request.get(url,timeout=45000)
                if not res.ok or not allowed(res.url): raise ValueError("HTTP or final host")
                data=res.body(); ext=kind(data)
                return data,ext,{"transport":"http","final_url":res.url,"http_status":res.status,
                    "content_type":res.headers.get("content-type"),"last_modified":res.headers.get("last-modified")}
            except Exception as exc: direct_error=str(exc)[:500]
    net=[]
    def on_response(res):
        if allowed(res.url):
            net.append({"url":res.url,"status":res.status,"content_type":res.headers.get("content-type")})
    page.on("response",on_response)
    try:
        with page.expect_download(timeout=30000) as ev:
            page.locator('[data-wds-id="'+row["id"]+'"]').click(timeout=10000)
        dl=ev.value
        if dl.failure(): raise ValueError(dl.failure())
        if not (allowed(dl.url) or dl.url.startswith("blob:https://"+HOST+"/")):
            raise ValueError("unexpected download origin")
        p=dl.path()
        if p.stat().st_size>MAX_BYTES: raise ValueError("oversized download")
        data=p.read_bytes()
        return data,kind(data),{"transport":"browser","final_url":dl.url,
            "suggested_filename":dl.suggested_filename,"network":net,"direct_error":direct_error}
    finally: page.remove_listener("response",on_response)
def self_test():
    assert matches("consumption","Consumi_Petroliferi_Definitivi_2002.xls")
    assert matches("consumption","Consumi_Petrolio_2026_09.xls")
    assert matches("bulletin","Tav. 68-69: Vendite Provinciali di Benzina")
    assert matches("bulletin","Tav. 56: Immissioni sul Mercato Interno")
    assert matches("bulletin","Tab. 11: Vendite provinciali di GPL e lubrificanti - (Gennaio)")
    assert not matches("bulletin","Tav. 9a: Importazioni Olio Greggio")
    assert matches("balance","BEN - Italia Metodologia Eurostat 1990 - 2020.xlsb")
    assert not allowed("https://sisen.mase.gov.it.example.org/a")
    assert kind(b"<html><table><tr><td>12</td></tr></table></html>")=="html"
    for b in (b"",b"<html>You need to enable JavaScript</html>"):
        try: kind(b)
        except ValueError: pass
        else: raise AssertionError("accepted bad payload")
    import tempfile
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as d:
        assert put(Path(d),b"abc","html")==put(Path(d),b"abc","html")
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        page=browser.new_page()
        page.set_content("<ul><li><a href='/a'><span>Tav. 56: Immissioni sul Mercato Interno</span></a></li><li><button>Tab. 10: Vendite provinciali</button></li><li><a>Tav. 9a: Importazioni Olio Greggio</a></li></ul>")
        rows=discover(page,"bulletin")
        assert len(rows)==2 and len({r["id"] for r in rows})==2,rows
        assert page.locator('[data-wds-id="0"]').count()==1
        browser.close()
    print("SELF_TEST_PASS",flush=True)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path)
    ap.add_argument("--self-test",action="store_true")
    args=ap.parse_args()
    if args.self_test: self_test(); return 0
    if not args.out: ap.error("--out required")
    root=args.out.resolve(); root.mkdir(parents=True,exist_ok=False)
    pages=root/"indexes"; pages.mkdir()
    manifest={"started_utc":now(),"source_id":"SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION",
       "scope":"primary consumption and domestic/provincial bulletin tables; BEN review only",
       "indexes":[],"receipts":[],"errors":[]}
    tasks=[("consumption",BASE+"consumi-petroliferi",None,True)]
    tasks += [("bulletin",BASE+"bollettino-petrolifero?anno="+str(y),y,y>=2003)
              for y in range(dt.datetime.now().year,1995,-1)]
    tasks += [("balance",BASE+"bilancio-energetico-nazionale",None,True),
              ("reference",BASE+"open-data",None,False),
              ("reference",BASE+"note-legali",None,False),
              ("reference",BASE+"questionario-petrolifero",None,False)]
    from playwright.sync_api import sync_playwright
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            ctx=browser.new_context(accept_downloads=True)
            page=ctx.new_page()
            for n,(family,url,year,required) in enumerate(tasks,1):
                rec={"family":family,"url":url,"year":year,"required":required}
                manifest["indexes"].append(rec)
                print(f"[{n}/{len(tasks)}] {family} {year or ''}",flush=True)
                try:
                    nav=page.goto(url,wait_until="domcontentloaded",timeout=60000)
                    if not nav or not nav.ok or not allowed(page.url): raise ValueError("index navigation")
                    raw=nav.body(); p=pages/f"{n:02d}_response.html"; p.write_bytes(raw)
                    rec["response"]={"path":str(p.relative_to(root)).replace("\\","/"),"sha256":digest(raw)}
                    if year:
                        try:
                            page.get_by_text(re.compile(r"^Anno\s+"+str(year)+r"$",re.I)).first.wait_for(timeout=12000)
                        except Exception:
                            raise ValueError("requested year heading not rendered")
                    if family!="reference":
                        rows=wait_rows(page,family)
                        # Old quarter sections may be collapsed; expand only labelled collapsed controls.
                        if family=="bulletin":
                            for e in page.locator('[aria-expanded=false]').all():
                                if re.search(r"trimestre\s*[1-4]",e.inner_text(),re.I):
                                    e.click(timeout=5000)
                            rows=wait_rows(page,family)
                    else:
                        page.wait_for_timeout(1500); rows=[]
                    rendered=page.content().encode("utf-8"); p=pages/f"{n:02d}_rendered.html"; p.write_bytes(rendered)
                    rec["rendered"]={"path":str(p.relative_to(root)).replace("\\","/"),"sha256":digest(rendered)}
                    rec["selected"]=rows
                    if family!="reference" and not rows: raise ValueError("zero matching visible documents")
                    for i,row in enumerate(rows,1):
                        receipt={"family":family,"index_url":url,"index_year":year,"ordinal":i,
                                 "label":row["label"],"context":row["context"],"href":row["href"]}
                        manifest["receipts"].append(receipt)
                        try:
                            data,ext,meta=capture(page,ctx,row,root)
                            receipt.update(meta); receipt.update(put(root,data,ext));receipt["retrieved_at_utc"]=now()
                            try: receipt["profile"]=profile(data,ext)
                            except Exception as exc: receipt["profile_error"]=str(exc)[:500]
                            receipt["status"]="OK"
                        except Exception as exc:
                            receipt["status"]="FAILED";receipt["error"]=str(exc)[:500]
                            manifest["errors"].append({"url":url,"label":row["label"],"error":receipt["error"],"required":required})
                        if i==len(rows) or i%20==0: print(f"  {i}/{len(rows)}",flush=True)
                        page.wait_for_timeout(150)
                    rec["status"]="OK"
                except Exception as exc:
                    rec["status"]="FAILED" if required else "UNVERIFIED_PROBE"
                    rec["error"]=str(exc)[:500]
                    manifest["errors"].append({"url":url,"error":rec["error"],"required":required})
                    # Preserve rendered evidence even for failed/probe pages.
                    try:
                        b=page.content().encode("utf-8");p=pages/f"{n:02d}_failure.html";p.write_bytes(b)
                        rec["failure_dom"]={"path":str(p.relative_to(root)).replace("\\","/"),"sha256":digest(b)}
                    except Exception: pass
                write_json(root/"manifest.json",manifest)
            ctx.close();browser.close()
    except Exception as exc:
        manifest["errors"].append({"error":str(exc)[:500],"required":True})
    finally:
        ok=[x for x in manifest["receipts"] if x.get("status")=="OK"]
        stats={"indexes_attempted":len(manifest["indexes"]),"indexes_planned":len(tasks),
               "selected_occurrences":len(manifest["receipts"]),"downloaded_occurrences":len(ok),
               "unique_objects":len({x["sha256"] for x in ok}),
               "required_errors":sum(bool(x["required"]) for x in manifest["errors"]),
               "unverified_probes":sum(not x["required"] for x in manifest["errors"])}
        manifest["finished_utc"]=now();manifest["summary"]=stats
        write_json(root/"manifest.json",manifest)
        archive=root.parent/(root.name+"_EVIDENCE.zip")
        with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for p in sorted(root.rglob("*")):
                if p.is_file(): z.write(p,p.relative_to(root).as_posix())
        with zipfile.ZipFile(archive) as z:
            if z.testzip() is not None: raise RuntimeError("archive CRC")
        print(json.dumps(stats),flush=True)
        print("EVIDENCE:",archive,flush=True)
        passed=stats["required_errors"]==0 and stats["indexes_attempted"]==len(tasks) and bool(ok)
        print("ACQUISITION_PASS" if passed else "ACQUISITION_PARTIAL",flush=True)
    return 0 if passed else 2
if __name__=="__main__":
    sys.exit(main())
