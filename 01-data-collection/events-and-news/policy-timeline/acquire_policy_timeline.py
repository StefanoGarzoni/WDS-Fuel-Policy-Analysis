"""S03: acquire (or verify offline) Normattiva snapshots for the D4 scope (Italian fuel-price measures).

usage:
  python acquire_policy_timeline.py acquire   # NEW snapshot raw/<UTC stamp>/ (network); never overwrites raw/
  python acquire_policy_timeline.py acquire-candidates [codice ...]   # NEW snapshot: candidate acts without stored articles,
                                                          # plus the named acts re-acquired in full (e.g. truncated by a network outage)
  python acquire_policy_timeline.py verify    # offline: re-hash every manifest row, no missing or unlisted files

Method (README "Source assessment (S02)"): Normattiva Open Data synchronous endpoints only, plain HTTP, user agent
research-data-collector, 1 s between requests, no credentials. The run stops at the first blocked answer
(HTTP 403/409 or "Request Rejected"). No Gazzetta Ufficiale or ADM request (decision D6).
Search hits are leads: screening by article is S04 work.
"""
import csv, hashlib, json, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
API = "https://api.normattiva.it/t/normattiva.api/bff-opendata/v1/api/v1/"
COLUMNS = "snapshot_file,source_url,request_body,kind,retrieved_at_utc,http_status,sha256,bytes,content_type,status".split(",")
TERMS = ["https://www.normattiva.it/staticPage/legal",
         "https://www.mimit.gov.it/it/note",
         "https://www.mimit.gov.it/it/normativa/decreti-ministeriali/decreto-ministeriale-31-marzo-2023-comunicazione-prezzi-medi-carburanti"]
SEARCHES = ["accisa carburanti", "aliquote di accisa sulla benzina", "prezzi petroliferi", "imposta di fabbricazione benzina"]
# (type as in denominazioneAtto, number, year): S02 candidate list plus the two base acts of the excise regime
ACTS = [("DECRETO LEGISLATIVO", "504", "1995"), ("LEGGE", "244", "2007"),
        ("DECRETO-LEGGE", "21", "2022"), ("LEGGE", "51", "2022"), ("DECRETO-LEGGE", "115", "2022"),
        ("LEGGE", "91", "2022"), ("LEGGE", "79", "2022"), ("DECRETO-LEGGE", "144", "2022"),
        ("DECRETO-LEGGE", "176", "2022"), ("LEGGE", "6", "2023"), ("DECRETO-LEGGE", "5", "2023"),
        ("LEGGE", "23", "2023"), ("DECRETO LEGISLATIVO", "43", "2025"), ("DECRETO-LEGGE", "33", "2026"),
        ("DECRETO-LEGGE", "63", "2026"), ("LEGGE", "113", "2026"), ("DECRETO-LEGGE", "133", "2026"),
        ("DECRETO-LEGGE", "157", "2026"), ("DECRETO-LEGGE", "162", "2026")]


class Blocked(Exception):
    pass


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Run:
    def __init__(self, stamp):
        self.stamp, self.rows, self.dir, self.n = stamp, [], RAW / stamp, 0
        self.dir.mkdir(parents=True)  # fails if the snapshot folder exists: raw/ is never rewritten

    def get(self, name, url, kind, body=None, ext=".json"):
        t, data = now(), json.dumps(body, ensure_ascii=False).encode() if body is not None else None
        h = {"User-Agent": "research-data-collector", "Accept": "application/json" if data else "text/html"}
        if data:
            h["Content-Type"] = "application/json"
        row = dict(source_url=url, request_body=(data or b"").decode(), kind=kind, retrieved_at_utc=t)
        for attempt in range(3):  # the API answers transient HTTP 500s (20261203T221645Z); 404 marks the end of an act
            try:
                with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=120) as r:
                    raw, code, ct = r.read(), r.status, r.headers.get_content_type()
            except urllib.error.HTTPError as e:
                raw, code, ct = b"", e.code, ""
            except Exception as e:
                self.rows.append({**row, "snapshot_file": "", "http_status": "", "status": f"failed: {e}"})
                time.sleep(1)
                return None, None
            time.sleep(1)
            if code < 500:
                break
            time.sleep(5 * (attempt + 1))
        if code in (403, 409) or b"Request Rejected" in raw[:3000]:
            self.rows.append({**row, "snapshot_file": "", "http_status": code, "status": "blocked"})
            raise Blocked(f"{code} {url}")
        if code != 200 or not raw:
            self.rows.append({**row, "snapshot_file": "", "http_status": code, "status": f"failed: HTTP {code}"})
            return code, None
        self.n += 1
        fn = f"{self.n:03d}_{name}{ext}"
        (self.dir / fn).write_bytes(raw)
        self.rows.append({**row, "snapshot_file": f"{self.stamp}/{fn}", "http_status": code, "status": "ok",
                          "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "content_type": ct})
        return code, raw

    def write_manifest(self):
        path = RAW / f"SNAPSHOT_MANIFEST_{self.stamp}.csv"
        with path.open("x", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n", restval="")
            w.writeheader()
            w.writerows(self.rows)
        print(path.name, len(self.rows), "rows,", sum(r["status"] != "ok" for r in self.rows), "not ok")


def slug(s):
    return re.sub(r"\W+", "_", s).strip("_")[:60]


def acquire():
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    found = {}  # (type, number, year) -> (dataGU, codiceRedazionale)
    try:
        for url in TERMS:
            run.get(slug(url.split("//")[1]), url, "terms" if "note" in url or "legal" in url else "secondary_reference", ext=".html")
        for text in SEARCHES:
            page, pages = 1, 1
            while page <= pages:
                _, raw = run.get(f"search_{slug(text)}_p{page}", API + "ricerca/semplice", "it_search",
                                 {"testoRicerca": text, "orderType": "recente",
                                  "paginazione": {"paginaCorrente": page, "numeroElementiPerPagina": 50}})
                if raw is None:
                    break
                d = json.loads(raw)
                pages = d.get("numeroPagine") or 1
                for a in d.get("listaAtti") or []:
                    found.setdefault((a["denominazioneAtto"], a["numeroProvvedimento"], a["annoProvvedimento"]),
                                     (a["dataGU"], a["codiceRedazionale"]))
                page += 1
        for act in ACTS:
            if act not in found:
                run.rows.append(dict(snapshot_file="", source_url="", request_body=json.dumps(act), kind="it_act",
                                     retrieved_at_utc=now(), status="not in search results"))
                continue
            articles(run, slug("_".join(act)), *found[act])
    except Blocked as e:
        print("STOPPED, blocked:", e)
    run.write_manifest()


def articles(run, name, gu, code_red):
    """Every article of one act; an act ends after two consecutive missing article numbers (HTTP 404)."""
    art, misses = 1, 0
    while misses < 2 and art <= 400:
        sub = 1
        while True:  # sub-articles (bis, ter, ...) until the first non-200
            status, _ = run.get(f"act_{name}_a{art}_s{sub}", API + "atto/dettaglio-atto", "it_article",
                                {"dataGU": gu, "codiceRedazionale": code_red, "idArticolo": art, "sottoArticolo": sub})
            if status != 200:
                break
            sub += 1
        misses = misses + 1 if sub == 1 else 0
        art += 1


def acquire_candidates():
    """S03 supplement (S05 check P5): every article of the title-screened candidate acts not acquired yet."""
    have = {json.loads(r["request_body"])["codiceRedazionale"] for m in RAW.glob("SNAPSHOT_MANIFEST_*.csv")
            for r in csv.DictReader(m.open(encoding="utf-8", newline="")) if r["status"] == "ok" and r["kind"] == "it_article"}
    # acts with no stored article in any snapshot (e.g. DNS outage 2026-12-04T00:07-00:10Z in 20261203T232247Z)
    cand = [c for c in csv.DictReader((HERE / "processed" / "s05_candidate_acts.csv").open(encoding="utf-8"))
            if c["acquired"] == "no" and (c["codice_redazionale"] not in have or c["codice_redazionale"] in sys.argv[2:])]
    print(len(cand), "candidate acts without any stored article")
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    try:
        for c in cand:
            articles(run, slug(f'{c["act_type"]}_{c["act_number"]}_{c["act_date"][:4]}'), c["gu_date"], c["codice_redazionale"])
    except Blocked as e:
        print("STOPPED, blocked:", e)
    run.write_manifest()


def verify():
    bad = 0
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        rows = list(csv.DictReader(m.open(encoding="utf-8", newline="")))
        ok = [r for r in rows if r["status"] == "ok"]
        for r in ok:
            b = (RAW / r["snapshot_file"]).read_bytes()
            if hashlib.sha256(b).hexdigest() != r["sha256"] or len(b) != int(r["bytes"]):
                print("MISMATCH", r["snapshot_file"]); bad += 1
        folder = RAW / m.stem.rsplit("_", 1)[1]
        unlisted = {p.name for p in folder.iterdir()} - {Path(r["snapshot_file"]).name for r in ok}
        print(f"{m.name}: rows={len(rows)} ok={len(ok)} not_ok={len(rows) - len(ok)} unlisted={sorted(unlisted)}")
        bad += len(unlisted)
    print("VERIFY", "PASS" if bad == 0 else f"FAIL ({bad})")
    return bad


if __name__ == "__main__":
    {"acquire": acquire, "acquire-candidates": acquire_candidates, "verify": lambda: sys.exit(1 if verify() else 0)}[sys.argv[1]]()
