"""S03: acquire (or verify offline) the EU sanctions snapshots, Russia and Iran regimes (decision D5).

usage:
  python acquire_eu_sanctions.py acquire   # NEW snapshot raw/<UTC stamp>/ (network); never overwrites raw/
  python acquire_eu_sanctions.py retry    # NEW snapshot with only the texts that failed in the latest manifest
  python acquire_eu_sanctions.py verify    # offline: re-hash every manifest row, no missing or unlisted files

Method (README "Source assessment (S02)"): plain HTTP, user agent research-data-collector, 1 s between
requests, no credentials. The Council site (HTTP 403) is not contacted. One SPARQL query per base act
(multi-act queries time out). Act texts: Cellar CELEX resource, XHTML first, then HTML, then PDF.
"""
import csv, hashlib, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAW = Path(__file__).resolve().parent / "raw"
COLUMNS = "snapshot_file,source_url,kind,linked_from,retrieved_at_utc,sha256,bytes,content_type,status".split(",")
BASES = {"32014R0833": "RU", "32014D0512": "RU", "32012R0267": "IR", "32010D0413": "IR",
         "32010R0961": "IR", "32007R0423": "IR", "32007E0140": "IR"}
CELLAR = "http://publications.europa.eu/resource/celex/"
SPARQL = "http://publications.europa.eu/webapi/rdf/sparql"
NOTICE = "https://eur-lex.europa.eu/content/legal-notice/legal-notice.html"
X = "^^<http://www.w3.org/2001/XMLSchema#string>"
P = "PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>\n"
FORMATS = [("application/xhtml+xml", ".xhtml"), ("text/html", ".html"), ("application/pdf", ".pdf")]


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def queries(celex):
    w = '?w cdm:resource_legal_id_celex "%s"%s . ' % (celex, X)
    rel = (P + 'SELECT DISTINCT ?k ?other ?d WHERE { ' + w +
           '{ ?a cdm:resource_legal_amends_resource_legal ?w . BIND("amended_by" AS ?k) } UNION '
           '{ ?a cdm:resource_legal_repeals_resource_legal ?w . BIND("repealed_by" AS ?k) } UNION '
           '{ ?w cdm:resource_legal_repeals_resource_legal ?a . BIND("repeals" AS ?k) } UNION '
           '{ ?a cdm:resource_legal_corrects_resource_legal ?w . BIND("corrected_by" AS ?k) } '
           '?a cdm:resource_legal_id_celex ?other . OPTIONAL { ?a cdm:work_date_document ?d } } ORDER BY ?k ?d ?other\n')
    cons = (P + 'SELECT DISTINCT ?cons ?d WHERE { ' + w +
            '?c cdm:act_consolidated_consolidates_resource_legal ?w ; cdm:resource_legal_id_celex ?cons . '
            'OPTIONAL { ?c cdm:work_date_document ?d } } ORDER BY ?cons\n')
    return {"relations": rel.encode(), "consolidations": cons.encode()}


class Run:
    def __init__(self, stamp):
        self.stamp, self.rows, self.dir = stamp, [], RAW / stamp
        self.dir.mkdir(parents=True)  # fails if the snapshot folder exists: raw/ is never rewritten

    def keep(self, name, body, url, kind, linked, t, ct):
        (self.dir / name).write_bytes(body)
        self.rows.append(dict(snapshot_file=f"{self.stamp}/{name}", source_url=url, kind=kind, linked_from=linked,
                              retrieved_at_utc=t, sha256=hashlib.sha256(body).hexdigest(), bytes=len(body),
                              content_type=ct, status="ok"))

    def fetch(self, url, headers, data=None, tries=2):
        for i in range(tries):
            try:
                req = urllib.request.Request(url, data=data, headers={"User-Agent": "research-data-collector", **headers})
                with urllib.request.urlopen(req, timeout=120) as r:
                    body, ct = r.read(), r.headers.get_content_type()
                time.sleep(1)
                if not body:
                    raise ValueError("empty response")
                if b"awsWafCookieDomainList" in body[:3000]:  # bot challenge (EUR-Lex, 20261203T221412Z): a block, not content
                    return None, "", "blocked: challenge page"
                return body, ct, ""
            except Exception as e:  # recorded in the manifest, never retried with another client
                err = f"failed: {e}"
                time.sleep(1)
                if getattr(e, "code", None) in (403, 404, 406):
                    break
        return None, "", err

    def fail(self, url, kind, linked, t, why):
        self.rows.append(dict(snapshot_file="", source_url=url, kind=kind, linked_from=linked, retrieved_at_utc=t,
                              sha256="", bytes="", content_type="", status=why))

    def sparql(self, base, name, qb):
        self.keep(f"sparql_{name}_{base}.rq", qb, SPARQL, "query", base, now(), "application/sparql-query")
        t = now()
        body, ct, err = self.fetch(SPARQL, {"Accept": "text/csv", "Content-Type": "application/x-www-form-urlencoded"},
                                   urllib.parse.urlencode({"query": qb.decode()}).encode())
        if body is None:
            self.fail(SPARQL, "eu_metadata", f"sparql_{name}_{base}.rq", t, err)
            return []
        self.keep(f"sparql_{name}_{base}.csv", body, SPARQL, "eu_metadata", f"sparql_{name}_{base}.rq", t, ct)
        return list(csv.DictReader(body.decode("utf-8").splitlines()))

    def text(self, celex, kind, linked):
        t, err = now(), ""
        for accept, ext in FORMATS:
            url = CELLAR + urllib.parse.quote(celex)  # "(" in corrigendum CELEX must be encoded (20261203T221412Z: all 404)
            body, ct, err = self.fetch(url, {"Accept": accept, "Accept-Language": "eng"})
            if body is not None:
                return self.keep(f"eu_{celex}{ext}".replace("(", "_").replace(")", ""), body, url, kind, linked, t, ct)
        self.fail(CELLAR + urllib.parse.quote(celex), kind, linked, t, err)

    def write_manifest(self):
        path = RAW / f"SNAPSHOT_MANIFEST_{self.stamp}.csv"
        with path.open("x", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
            w.writeheader()
            w.writerows(self.rows)
        print(path.name, len(self.rows), "rows,", sum(r["status"] != "ok" for r in self.rows), "failed")


def acquire():
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    t = now()
    body, ct, err = run.fetch(NOTICE, {"Accept": "text/html"})
    run.keep("eurlex_legal_notice.html", body, NOTICE, "legal_notice", "", t, ct) if body else run.fail(NOTICE, "legal_notice", "", t, err)
    texts = {}  # celex -> (kind, linked_from base)
    for base in BASES:
        texts[base] = ("eu_text_base", "")
        for r in run.sparql(base, "relations", queries(base)["relations"]):
            o = r["other"]
            if not o.startswith("3"):  # C-series notices and other non-legal documents: listed in the CSV, not acquired
                continue
            kind = {"corrected_by": "eu_text_corrigendum"}.get(r["k"], "eu_text_related")
            texts.setdefault(o, (kind, base))
        run.sparql(base, "consolidations", queries(base)["consolidations"])
    for celex, (kind, base) in sorted(texts.items()):
        run.text(celex, kind, base)
    run.write_manifest()


def retry():
    last = sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv"))[-1]
    failed = [r for r in csv.DictReader(last.open(encoding="utf-8", newline="")) if r["status"] != "ok" and r["kind"].startswith("eu_text")]
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    for r in failed:
        run.text(urllib.parse.unquote(r["source_url"].rsplit("/", 1)[1]), r["kind"], r["linked_from"])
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
        stored = [r for r in ok if r["kind"] == "query"]
        for r in stored:  # regenerated queries must be byte-identical to the stored .rq files
            base, name = r["linked_from"], r["snapshot_file"].split("sparql_")[1].split("_")[0]
            if hashlib.sha256(queries(base)[name]).hexdigest() != r["sha256"]:
                print("QUERY DIFFERS", r["snapshot_file"]); bad += 1
        print(f"{m.name}: rows={len(rows)} ok={len(ok)} failed={len(rows) - len(ok)} queries={len(stored)} unlisted={sorted(unlisted)}")
        bad += len(unlisted)
    print("VERIFY", "PASS" if bad == 0 else f"FAIL ({bad})")
    return bad


if __name__ == "__main__":
    {"acquire": acquire, "retry": retry, "verify": lambda: sys.exit(1 if verify() else 0)}[sys.argv[1]]()
