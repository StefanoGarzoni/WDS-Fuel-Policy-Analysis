#!/usr/bin/env python3
"""Recover missing official UNRAE originals without modifying the frozen base."""
import argparse, datetime as dt, hashlib, json, re, time, zipfile
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit, unquote
from urllib.request import Request, urlopen
from acquire_unrae import allowed, links

BASE_SHA = "d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f"
SEEDS = {
    "2026-01": "https://unrae.it/dati-statistici/immatricolazioni/7513/struttura-del-mercato-gennaio-2026",
    "2026-02": "https://mobile.unrae.it/sala-stampa/unrae/7552/struttura-del-mercato-febbraio-2026",
    "2026-03": "https://mobile.unrae.it/sala-stampa/unrae/7586/struttura-del-mercato-marzo-2026",
    "2026-04": "https://mobile.unrae.it/sala-stampa/unrae/7623/struttura-del-mercato-aprile-2026",
    "2026-05": "https://mobile.unrae.it/sala-stampa/conferenze-stampa/7659/struttura-del-mercato-maggio-2026",
    "2026-06": "https://mobile.unrae.it/sala-stampa/unrae/7702/struttura-del-mercato-giugno-2026",
    "2026-07": "https://mobile.unrae.it/sala-stampa/veicoli-commerciali/7745/struttura-del-mercato-luglio-2026",
    "2026-08": "https://mobile.unrae.it/pubblicazioni/book-statistiche-annuali/7764/struttura-del-mercato-agosto-2026",
    "2026-09": "https://www.unrae.it/dati-statistici/immatricolazioni/7814/struttura-del-mercato-settembre-2026",
}
DIRECT = {
    "annual_summary_2023": "https://www.unrae.it/files/AnnualReportUNRAE_2023_completo_6684fcc5db502.pdf",
    "2026-01_direct": "https://www.unrae.it/files/04%20Struttura%20del%20mercato%20Gennaio%202026_6980ca1171dd7.pdf",
    "2026-09_direct": "https://www.unrae.it/files/04%20Struttura%20del%20mercato%20Settembre%202026_6abe7ed860fca.pdf",
}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def ascii_url(url):
    u = urlsplit(url)
    return urlunsplit((u.scheme, u.netloc, quote(u.path, safe="/%:@!$&'()*+,;=-._~"),
                       quote(u.query, safe="=&%+;:/?@-._~"), ""))

def self_test():
    assert ascii_url("https://www.unrae.it/x/–-dicembre%20test") == "https://www.unrae.it/x/%E2%80%93-dicembre%20test"
    assert ascii_url("https://www.unrae.it/x/a%20b.pdf") == "https://www.unrae.it/x/a%20b.pdf"
    assert len(SEEDS)==9
    assert all(allowed(u) for u in list(SEEDS.values())+list(DIRECT.values()))
    print("SELF_TEST_PASS")

def get(url):
    url=ascii_url(url)
    if not allowed(url):
        raise ValueError("not an official HTTPS host")
    for n in range(3):
        time.sleep(0.5)
        try:
            with urlopen(Request(url,headers={"User-Agent":"WDS academic acquisition/1.0"}),timeout=45) as r:
                if not allowed(r.geturl()):
                    raise ValueError("non-UNRAE redirect")
                return r.read(),r.geturl()
        except Exception:
            if n==2:
                raise
            time.sleep(2**n)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--base",type=Path)
    ap.add_argument("--out",type=Path)
    ap.add_argument("--self-test",action="store_true")
    args=ap.parse_args()
    self_test()
    if args.self_test:
        return
    if args.base is None or args.out is None:
        ap.error("--base and --out required")
    with args.base.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=BASE_SHA:
            raise ValueError("base archive SHA mismatch")
    with zipfile.ZipFile(args.base) as z:
        if z.testzip() is not None:
            raise ValueError("base CRC failure")
        base=json.loads(z.read("manifest.json"))
    known={a["sha256"]:a["path"] for a in base["attachments"] if "sha256" in a}
    root=args.out.resolve()
    root.mkdir(parents=True,exist_ok=False)
    (root/"html").mkdir()
    (root/"pdf").mkdir()
    manifest={"base_sha256":BASE_SHA,"started_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
              "articles":[],"attachments":[],"failures":[]}
    jobs={}
    for a in base["articles"]:
        if not a.get("attachment_urls"):
            jobs[a["id"]]={"label":a.get("month_hint") or a["kind"],"url":a["url"],"id":a["id"]}
    for label,url in SEEDS.items():
        id_=urlsplit(url).path.split("/")[-2]
        jobs[id_]={"label":label,"url":url,"id":id_}
    pdf_jobs={}
    def add_pdf(url,label,article=None):
        url=ascii_url(url)
        q=pdf_jobs.setdefault(url,{"url":url,"labels":[],"articles":[]})
        if label not in q["labels"]:q["labels"].append(label)
        if article and article not in q["articles"]:q["articles"].append(article)
    def fail(stage,url,label,e):
        manifest["failures"].append({"stage":stage,"url":url,"label":label,"error":str(e)})
        print("FAILED",stage,label,str(e),flush=True)
    for j in jobs.values():
        url=j["url"]
        # Try original category URL first, then official mobile article endpoint.
        variants=[url,"https://mobile.unrae.it/sala-stampa/unrae/"+j["id"]+"/"+urlsplit(url).path.split("/")[-1]]
        ok=False
        for candidate in dict.fromkeys(variants):
            try:
                b,final=get(candidate)
                h=sha(b)
                path="html/"+h+".html"
                (root/path).write_bytes(b)
                candidates=[(u,t) for u,t in links(b,final) if "/files/" in urlsplit(u).path
                            and urlsplit(u).path.lower().endswith(".pdf")
                            and not re.search(r"privacy|informativa|regolamento|statuto|codice.etico|npi_elenco",unquote(u),re.I)]
                manifest["articles"].append({**j,"request_url":ascii_url(candidate),"final_url":final,
                    "path":path,"sha256":h,"bytes":len(b),"pdf_urls":sorted({u for u,t in candidates})})
                if not candidates:
                    raise ValueError("no matching PDF link")
                for u,t in candidates:add_pdf(u,j["label"],j["id"])
                print("ARTICLE",j["label"],j["id"],len(candidates),flush=True)
                ok=True
                break
            except Exception as e:
                fail("article_attempt",candidate,j["label"],e)
        if not ok:
            print("ARTICLE_UNRESOLVED",j["label"],j["id"],flush=True)
    for label,url in DIRECT.items():
        add_pdf(url,label)
    for q in pdf_jobs.values():
        try:
            b,final=get(q["url"])
            if not b.startswith(b"%PDF-") or b"%%EOF" not in b[-4096:]:
                raise ValueError("not a complete PDF")
            h=sha(b)
            q.update(sha256=h,bytes=len(b),final_url=final,
                     retrieved_utc=dt.datetime.now(dt.timezone.utc).isoformat())
            if h in known:
                q.update(storage="base",path=known[h])
            else:
                path="pdf/"+h+".pdf"
                (root/path).write_bytes(b)
                q.update(storage="recovery",path=path)
            print("PDF",q["labels"],q["storage"],h[:12],flush=True)
        except Exception as e:
            fail("pdf",q["url"],",".join(q["labels"]),e)
        manifest["attachments"].append(q)
    manifest["finished_utc"]=dt.datetime.now(dt.timezone.utc).isoformat()
    manifest["summary"]={"article_jobs":len(jobs),"pdf_urls_ok":sum("sha256" in x for x in manifest["attachments"]),
        "new_unique_pdf_files":len(list((root/"pdf").glob("*.pdf"))),"failed_attempts":len(manifest["failures"])}
    (root/"manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    bundle=root.with_suffix(".zip")
    with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(root.rglob("*")):
            if f.is_file():z.write(f,f.relative_to(root))
    with zipfile.ZipFile(bundle) as z:
        if z.testzip() is not None:raise ValueError("recovery CRC failed")
    with bundle.open("rb") as f:digest=hashlib.file_digest(f,"sha256").hexdigest()
    print("UNRAE_RECOVERY_RESULT",json.dumps(manifest["summary"]),flush=True)
    print("ZIP",bundle,flush=True)
    print("SHA256",digest,flush=True)
    print("RECOVERY_RUN_COMPLETE",flush=True)

if __name__=="__main__":
    main()
