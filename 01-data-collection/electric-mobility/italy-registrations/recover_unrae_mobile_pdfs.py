#!/usr/bin/env python3
"""Retry exactly the seven mobile-host PDF failures from the frozen recovery."""
import argparse, datetime as dt, hashlib, json, time, zipfile
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, urlopen
from recover_unrae import ascii_url
from acquire_unrae import allowed

RECOVERY_SHA = "bfd40abe2be8b8118d98fb11f902680a731cd67e55b4c7791ccb67eacae7820a"
BASE_SHA = "d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f"
MONTHS = {f"2026-{m:02d}" for m in range(2,9)}
def sha(b):
    return hashlib.sha256(b).hexdigest()
def candidates(url):
    u=urlsplit(url)
    if u.scheme!="https" or u.hostname!="mobile.unrae.it" or not u.path.startswith("/files/") or not u.path.lower().endswith(".pdf"):
        raise ValueError("unexpected attachment URL: "+url)
    return [ascii_url(urlunsplit(("https",host,u.path,u.query,""))) for host in ("www.unrae.it","unrae.it")]
def get(url):
    if not allowed(url):
        raise ValueError("non-official URL")
    with urlopen(Request(url,headers={"User-Agent":"WDS academic acquisition/1.0"}),timeout=45) as r:
        if not allowed(r.geturl()):
            raise ValueError("non-official redirect")
        b=r.read()
        if not b.startswith(b"%PDF-") or b"%%EOF" not in b[-4096:]:
            raise ValueError("incomplete or non-PDF response")
        return b,r.geturl()
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--recovery",type=Path)
    ap.add_argument("--out",type=Path)
    ap.add_argument("--self-test",action="store_true")
    args=ap.parse_args()
    assert candidates("https://mobile.unrae.it/files/a%20b.pdf")==["https://www.unrae.it/files/a%20b.pdf","https://unrae.it/files/a%20b.pdf"]
    print("SELF_TEST_PASS",flush=True)
    if args.self_test:return
    if args.recovery is None or args.out is None:ap.error("--recovery and --out required")
    with args.recovery.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=RECOVERY_SHA:raise ValueError("recovery ZIP SHA mismatch")
    with zipfile.ZipFile(args.recovery) as z:
        if z.testzip() is not None:raise ValueError("recovery ZIP CRC failure")
        prev=json.loads(z.read("manifest.json"))
        if prev["base_sha256"]!=BASE_SHA:raise ValueError("base lineage mismatch")
    jobs=[a for a in prev["attachments"] if "sha256" not in a]
    if len(jobs)!=7 or {a["labels"][0] for a in jobs}!=MONTHS or any(len(a["labels"])!=1 for a in jobs):
        raise ValueError("unexpected failed attachment inventory")
    root=args.out.resolve()
    root.mkdir(parents=True,exist_ok=False)
    (root/"pdf").mkdir()
    m={"base_sha256":BASE_SHA,"previous_recovery_sha256":RECOVERY_SHA,"started_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"attachments":[],"failures":[]}
    for a in jobs:
        label=a["labels"][0]
        rec={"label":label,"labels":[label],"article_ids":a["articles"],"original_url":a["url"],"attempts":[]}
        for u in candidates(a["url"]):
            try:
                time.sleep(.5)
                b,final=get(u)
                h=sha(b);path="pdf/"+h+".pdf"
                (root/path).write_bytes(b)
                rec.update(url=u,final_url=final,path=path,sha256=h,bytes=len(b),retrieved_utc=dt.datetime.now(dt.timezone.utc).isoformat())
                rec["attempts"].append({"url":u,"status":"OK"})
                print("PDF",label,len(b),h[:12],flush=True)
                break
            except Exception as exc:
                rec["attempts"].append({"url":u,"status":"FAILED","error":str(exc)})
                print("FAILED_ATTEMPT",label,u,str(exc),flush=True)
        if "sha256" not in rec:m["failures"].append({"label":label,"attempts":rec["attempts"]})
        m["attachments"].append(rec)
    m["finished_utc"]=dt.datetime.now(dt.timezone.utc).isoformat()
    m["summary"]={"requested":7,"recovered":sum("sha256" in a for a in m["attachments"]),"unresolved":len(m["failures"])}
    (root/"manifest.json").write_text(json.dumps(m,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    bundle=root.with_suffix(".zip")
    with zipfile.ZipFile(bundle,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(root.rglob("*")):
            if f.is_file():z.write(f,f.relative_to(root))
    with zipfile.ZipFile(bundle) as z:
        if z.testzip() is not None:raise ValueError("ZIP CRC failed")
    with bundle.open("rb") as f:digest=hashlib.file_digest(f,"sha256").hexdigest()
    print("UNRAE_FINAL_RECOVERY_RESULT",json.dumps(m["summary"]),flush=True)
    print("ZIP",bundle,flush=True)
    print("SHA256",digest,flush=True)
    print("ALL_SEVEN_RECOVERED" if not m["failures"] else "RECOVERY_COMPLETE_WITH_LIMITS",flush=True)
if __name__=="__main__":
    main()
