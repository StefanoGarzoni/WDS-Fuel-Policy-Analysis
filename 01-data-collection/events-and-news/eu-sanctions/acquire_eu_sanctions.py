"""S03: acquire (or verify offline) the EU sanctions snapshots, Russia and Iran regimes (decision D5).

usage:
  python acquire_eu_sanctions.py acquire   # NEW snapshot raw/<UTC stamp>/ (network); never overwrites raw/
  python acquire_eu_sanctions.py retry    # NEW snapshot with only the texts that failed in the latest manifest
  python acquire_eu_sanctions.py languages  # NEW snapshot: metadata-only language query per corrigendum not stored (EUS-001)
  python acquire_eu_sanctions.py describe CELEX ...  # NEW snapshot: every Cellar property in and out of each work (EUS-006)
  python acquire_eu_sanctions.py day YYYY-MM-DD ...  # NEW snapshot: every Cellar work dated that day, English title (EUS-006)
  python acquire_eu_sanctions.py meta KIND ARG ...  # NEW snapshot: one metadata query of KIND per ARG (relations, languages, describe, day, title)
  python acquire_eu_sanctions.py texts CELEX@LINKED ...  # NEW snapshot: act or corrigendum texts; language query when no English text
  python acquire_eu_sanctions.py scope     # offline: processed/s03_related_acts_review.csv (decision per related act found)
  python acquire_eu_sanctions.py verify    # offline: re-hash every manifest row, no missing or unlisted files

Method (README "Source assessment (S02)"): plain HTTP, user agent research-data-collector, 1 s between
requests, no credentials. The Council site (HTTP 403) is not contacted. One SPARQL query per base act
(multi-act queries time out). Act texts: Cellar CELEX resource, XHTML first, then HTML, then PDF.
"""
import csv, hashlib, re, sys, time, urllib.parse, urllib.request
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
    lang = (P + 'SELECT DISTINCT ?lang WHERE { ' + w +
            '?e cdm:expression_belongs_to_work ?w ; cdm:expression_uses_language ?lang . } ORDER BY ?lang\n')
    desc = (P + 'SELECT DISTINCT ?dir ?p ?o ?ocelex WHERE { ' + w +
            '{ ?w ?p ?o . BIND("out" AS ?dir) } UNION { ?o ?p ?w . BIND("in" AS ?dir) } '
            'OPTIONAL { ?o cdm:resource_legal_id_celex ?ocelex } } ORDER BY ?dir ?p ?o' + chr(10))
    # "day": here the argument is an ISO date, not a CELEX: every work dated that day, with its English title
    day = (P + 'SELECT DISTINCT ?celex ?title WHERE { ?w cdm:work_date_document "%s"^^<http://www.w3.org/2001/XMLSchema#date> ; '
           'cdm:resource_legal_id_celex ?celex . OPTIONAL { ?e cdm:expression_belongs_to_work ?w ; cdm:expression_uses_language '
           '<http://publications.europa.eu/resource/authority/language/ENG> ; cdm:expression_title ?title } } ORDER BY ?celex' % celex + chr(10))
    work = (P + 'SELECT DISTINCT ?d ?title WHERE { ' + w + 'OPTIONAL { ?w cdm:work_date_document ?d } '
            'OPTIONAL { ?e cdm:expression_belongs_to_work ?w ; cdm:expression_uses_language '
            '<http://publications.europa.eu/resource/authority/language/ENG> ; cdm:expression_title ?title } }' + chr(10))
    # "title": here the argument is a phrase: every work with an English title containing it (Virtuoso full-text index)
    title = (P + 'SELECT DISTINCT ?celex ?d ?title WHERE { ?e cdm:expression_uses_language '
             '<http://publications.europa.eu/resource/authority/language/ENG> ; cdm:expression_title ?title ; '
             'cdm:expression_belongs_to_work ?w . ?title bif:contains \'"%s"\' . ?w cdm:resource_legal_id_celex ?celex . '
             'OPTIONAL { ?w cdm:work_date_document ?d } } ORDER BY ?celex' % celex + chr(10))
    return {"relations": rel.encode(), "consolidations": cons.encode(), "languages": lang.encode(), "describe": desc.encode(),
            "day": day.encode(), "title": title.encode(), "work": work.encode()}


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

    def sparql(self, base, name, qb, linked=None):
        self.keep(f"sparql_{name}_{base}.rq", qb, SPARQL, "query", linked or base, now(), "application/sparql-query")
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


def languages():
    """EUS-001: which language versions exist for each corrigendum never stored in English (metadata only, no text)."""
    stored = {urllib.parse.unquote(r["source_url"].rsplit("/", 1)[1]) for m in RAW.glob("SNAPSHOT_MANIFEST_*.csv")
              for r in csv.DictReader(m.open(encoding="utf-8", newline="")) if r["status"] == "ok" and r["kind"] == "eu_text_corrigendum"}
    failed = sorted({urllib.parse.unquote(r["source_url"].rsplit("/", 1)[1]) for m in RAW.glob("SNAPSHOT_MANIFEST_*.csv")
                     for r in csv.DictReader(m.open(encoding="utf-8", newline="")) if r["kind"] == "eu_text_corrigendum"} - stored)
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    for celex in failed:
        run.sparql(celex.replace("(", "_").replace(")", ""), "languages", queries(celex)["languages"], celex)
    run.write_manifest()


def describe():
    """EUS-006: all metadata links of the given works (consolidated versions, acts, notices); probes are stored too."""
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    for celex in sys.argv[2:]:
        run.sparql(celex.replace("(", "_").replace(")", ""), "describe", queries(celex)["describe"], celex)
    run.write_manifest()


def day():
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    for d in sys.argv[2:]:
        run.sparql(d, "day", queries(d)["day"], d)
    run.write_manifest()


def meta():
    """meta KIND ARG ...: one NEW snapshot with one metadata query of KIND (relations, languages, describe, day, title) per ARG."""
    kind, run = sys.argv[2], Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    for x in sys.argv[3:]:
        run.sparql(re.sub(r"[^A-Za-z0-9-]+", "-", x).strip("-")[:60], kind, queries(x)[kind], x)
    run.write_manifest()


def texts():
    """texts CELEX@LINKED ...: one NEW snapshot with the act texts (corrigendum if the CELEX has R(nn)), then for each
    corrigendum with no English text the language metadata query (EUS-001 logic)."""
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    for arg in sys.argv[2:]:
        celex, linked = arg.split("@")
        kind = "eu_text_corrigendum" if "R(" in celex else "eu_text_related"
        n = len(run.rows)
        run.text(celex, kind, linked)
        if kind == "eu_text_corrigendum" and run.rows[n]["status"] != "ok":
            run.sparql(celex.replace("(", "_").replace(")", ""), "languages", queries(celex)["languages"], celex)
    run.write_manifest()


OTHER_REGIMES = ["in respect of actions undermining", "situation in Iran", "military support", "Belarus", "illegal recognition",
                 "illegal annexation", "situation in Russia", "2014/145", "269/2014", "692/2014", "359/2011", "2011/235"]


def scope():
    """offline: processed/s03_related_acts_review.csv, one row per legal act or corrigendum considered in the 2026-12-04
    search (title search, base-act links, relations of every stored act) and not stored before it, with the decision."""
    def rows(pattern):  # (query argument, result rows) of every stored metadata result matching pattern
        for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
            man = list(csv.DictReader(m.open(encoding="utf-8", newline="")))
            arg = {r["snapshot_file"].split("/")[-1]: r["linked_from"] for r in man if r["kind"] == "query"}
            for r in man:
                if r["status"] == "ok" and r["kind"] == "eu_metadata" and re.search(pattern, r["snapshot_file"]):
                    yield arg[r["linked_from"]], list(csv.DictReader((RAW / r["snapshot_file"]).open(encoding="utf-8")))
    before = {r["linked_from"] if r["kind"] == "eu_text_base" else urllib.parse.unquote(r["source_url"].rsplit("/", 1)[1])
              for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv"))[:2] for r in csv.DictReader(m.open(encoding="utf-8", newline=""))
              if r["kind"].startswith("eu_text") and r["status"] == "ok"}
    before |= set(BASES)
    titles, found = {}, {}
    for a, data in rows(r"sparql_work_"):
        titles[a] = data[0]["title"] if data else ""
    for a, data in rows(r"sparql_title_"):
        for x in data:
            titles.setdefault(x["celex"], x["title"])
            if x["celex"][0] == "3":
                found.setdefault(x["celex"], set()).add("title search: " + a)
    for base, data in rows(r"20261204T102154Z/sparql_describe_"):
        for x in data:
            if x["ocelex"][:1] == "3" and "corrects" not in x["p"]:
                found.setdefault(x["ocelex"], set()).add(f'{x["dir"]} {x["p"].rsplit("#", 1)[-1]} {base}')
    for act, data in rows(r"20261204T102428Z/sparql_relations_"):
        for x in data:
            found.setdefault(x["other"], set()).add(f'{x["k"]} {act}')
    stored_now = {urllib.parse.unquote(r["source_url"].rsplit("/", 1)[1]) for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv"))[2:]
                  for r in csv.DictReader(m.open(encoding="utf-8", newline="")) if r["kind"].startswith("eu_text") and r["status"] == "ok"}
    no_eng = {a for a, data in rows(r"sparql_languages_") if not any(x["lang"].endswith("/ENG") for x in data)}
    out = []
    for c in sorted(set(found) - before):
        how, t = "; ".join(sorted(found[c])), titles.get(c, "")
        if c in stored_now:
            d, why = "acquired", "corrigendum of an act in the dataset" if "R(" in c else "related to a base act without an amends link"
        elif c in no_eng:
            d, why = "metadata_only", "corrigendum with no English version (language metadata stored)"
        elif c[0] != "3":
            d, why = "excluded", "not a legal act (C-series notice or its corrigendum)"
        elif re.match(r"3\d{4}[ACG]", c):
            d, why = "excluded", "not a legal act of the regimes (notice, declaration)"
        elif "32013R0517" in how and not any(k in how for k in ("title search", "32014", "32012R0267", "32010", "32007")):
            d, why = "excluded", "relation of the horizontal Croatia accession act 32013R0517, not of the sanctions regimes"
        elif any(k in t for k in OTHER_REGIMES):
            d, why = "excluded", "other sanctions regime (S01 out of scope)"
        elif how.startswith(("in work_cites_work", "out work_cites_work")) and "title search" not in how:
            d, why = "excluded", "cited only; not a measure of the two regimes"
        else:
            d, why = "review", "not classified by the rules"
        out.append(dict(celex=c, found_by=how, english_title=t, decision=d, reason=why))
    with (RAW.parent / "processed" / "s03_related_acts_review.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    from collections import Counter
    print(len(out), Counter((o["decision"], o["reason"]) for o in out))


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
    {"acquire": acquire, "retry": retry, "languages": languages, "describe": describe, "day": day, "meta": meta, "texts": texts, "scope": scope, "verify": lambda: sys.exit(1 if verify() else 0)}[sys.argv[1]]()
