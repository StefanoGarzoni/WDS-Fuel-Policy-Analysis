"""S03: acquire (or verify offline) the EU light-duty CO2 fleet-standard acts from the Publications Office.

usage:
  python acquire_eu_co2_standards.py verify   # offline: re-hash raw/ against every manifest, no unlisted files
  python acquire_eu_co2_standards.py eu       # NEW snapshot (network); never overwrites raw/
  python acquire_eu_co2_standards.py cons     # NEW snapshot: consolidation list + latest consolidated text per base act
  python acquire_eu_co2_standards.py text CELEX...  # NEW snapshot with only the listed consolidated texts
                                              # (used for 02011R0510-20190708: the 2020-01-01 consolidation of a
                                              # repealed act is only a repeal notice)

Method, no access control bypassed: plain HTTP GET/POST to the Cellar content-negotiation endpoint and the public
SPARQL endpoint, user agent research-data-collector, 1 s between requests. The act list is the three base
regulations plus every act that Cellar records as amending them (stored as eu_sparql_amenders.csv in the snapshot).
"""
import csv, hashlib, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAW = Path(__file__).resolve().parent / "raw"
COLUMNS = "snapshot_file,source_url,kind,linked_from,retrieved_at_utc,sha256,bytes,content_type,status".split(",")
BASE = ["32009R0443", "32011R0510", "32019R0631"]
# Amenders returned by the eu_sparql_amenders query on 2026-12-02 (re-checked against the stored result by verify).
AMENDERS = ["32013R0397", "32014R0333", "32015R0006", "32017R1502", "32018R0649", "32012R0205", "32014R0404",
            "32014R0253", "32017R0748", "32017R1499", "32019R0986", "32020R0022", "32020R1590", "32020R2173",
            "32021R1961", "32023R0851", "32023R1634", "32023R2502", "32025R0371", "32025R1214"]
ACTS = BASE + AMENDERS
CELLAR = "http://publications.europa.eu/resource/celex/"
SPARQL = "http://publications.europa.eu/webapi/rdf/sparql"
X = "^^<http://www.w3.org/2001/XMLSchema#string>"
P = "PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>\n"


def queries():
    base = " ".join(f'"{c}"{X}' for c in BASE)
    acts = " ".join(f'"{c}"{X}' for c in ACTS)
    q = {
        "amenders": 'SELECT DISTINCT ?base ?amender ?d WHERE { VALUES ?base {%s} ?w cdm:resource_legal_id_celex ?base . ?a cdm:resource_legal_amends_resource_legal ?w ; cdm:resource_legal_id_celex ?amender . OPTIONAL {?a cdm:work_date_document ?d} } ORDER BY ?base ?d' % base,
        "dates": 'SELECT DISTINCT ?celex ?k ?v WHERE { VALUES ?celex {%s} ?w cdm:resource_legal_id_celex ?celex . VALUES (?p ?k) {(cdm:work_date_document "document")(cdm:resource_legal_date_entry-into-force "entry_into_force")(cdm:resource_legal_date_end-of-validity "end_of_validity")(cdm:resource_legal_in-force "in_force")} ?w ?p ?v . }' % acts,
        "oj": 'SELECT DISTINCT ?celex ?k ?v WHERE { VALUES ?celex {%s} ?w cdm:resource_legal_id_celex ?celex . ?w cdm:resource_legal_published_in_official-journal ?j . ?j ?p ?v . FILTER(?p = cdm:publication_general_date_publication) BIND("oj_publication" AS ?k) }' % acts,
        "repeals": 'SELECT DISTINCT ?celex ?k ?v WHERE { VALUES ?celex {%s} ?w cdm:resource_legal_id_celex ?celex . VALUES (?p ?k) {(cdm:resource_legal_repeals_resource_legal "repealed_by")(cdm:resource_legal_implicitly_repeals_resource_legal "implicitly_repealed_by")} ?a ?p ?w ; cdm:resource_legal_id_celex ?v . }' % base,
    }
    return {n: (P + s + "\n").encode() for n, s in q.items()}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Run:
    def __init__(self, stamp):
        self.stamp, self.rows, self.dir = stamp, [], RAW / stamp
        self.dir.mkdir(parents=True)

    def save(self, name, body, url, kind, t, ct, linked=""):
        (self.dir / name).write_bytes(body)
        self.rows.append(dict(snapshot_file=f"{self.stamp}/{name}", source_url=url, kind=kind, linked_from=linked,
                              retrieved_at_utc=t, sha256=hashlib.sha256(body).hexdigest(), bytes=len(body),
                              content_type=ct, status="ok"))

    def get(self, name, url, kind, accept, ext, data=None, linked="", ctype=None):
        t = now()
        h = {"User-Agent": "research-data-collector", "Accept": accept, "Accept-Language": "eng"}
        if ctype:
            h["Content-Type"] = ctype
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h, data=data), timeout=120) as r:
                body, ct = r.read(), r.headers.get_content_type()
            if not body:
                raise ValueError("empty response")
        except Exception as e:
            self.rows.append(dict(snapshot_file="", source_url=url, kind=kind, linked_from=linked, retrieved_at_utc=t,
                                  sha256="", bytes="", content_type="", status=f"failed: {e}"))
            return False
        finally:
            time.sleep(1)
        self.save(name + ext, body, url, kind, t, ct, linked)
        return True

    def write_manifest(self):
        path = RAW / f"SNAPSHOT_MANIFEST_EU_{self.stamp}.csv"
        with path.open("x", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
            w.writeheader()
            w.writerows(self.rows)
        print(path.name, len(self.rows), "rows,", sum(r["status"] != "ok" for r in self.rows), "failed")


def run_eu(run):
    for c in ACTS:  # XHTML first; acts without an XHTML rendition fall back to the HTML rendition
        if not run.get(f"eu_{c}", CELLAR + c, "eu_text", "application/xhtml+xml", ".xhtml"):
            run.get(f"eu_{c}", CELLAR + c, "eu_text", "text/html", ".html")
    run.get("eurlex_legal_notice", "https://eur-lex.europa.eu/content/legal-notice/legal-notice.html", "legal_notice",
            "text/html", ".html")
    for n, qb in queries().items():
        run.save(f"eu_sparql_{n}.rq", qb, SPARQL, "query", now(), "application/sparql-query")
        run.get(f"eu_sparql_{n}", SPARQL, "eu_metadata", "text/csv", ".csv",
                urllib.parse.urlencode({"query": qb.decode()}).encode(), f"eu_sparql_{n}.rq",
                "application/x-www-form-urlencoded")


def cons_query():
    base = " ".join(f'"{c}"{X}' for c in BASE)
    return (P + 'SELECT DISTINCT ?base ?cons ?d WHERE { VALUES ?base {%s} ?w cdm:resource_legal_id_celex ?base . '
            '?c cdm:act_consolidated_consolidates_resource_legal ?w ; cdm:resource_legal_id_celex ?cons . '
            'OPTIONAL {?c cdm:work_date_document ?d} } ORDER BY ?base ?cons\n' % base).encode()


def run_cons(run):
    """Independent check source: EUR-Lex consolidated (non-authentic) texts, latest version of each base act."""
    qb = cons_query()
    run.save("eu_sparql_consolidations.rq", qb, SPARQL, "query", now(), "application/sparql-query")
    if not run.get("eu_sparql_consolidations", SPARQL, "eu_metadata", "text/csv", ".csv",
                   urllib.parse.urlencode({"query": qb.decode()}).encode(), "eu_sparql_consolidations.rq",
                   "application/x-www-form-urlencoded"):
        return
    with (run.dir / "eu_sparql_consolidations.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for b in BASE:  # consolidation CELEX ends with the consolidation date, so max() is the latest version
        latest = max((r["cons"] for r in rows if r["base"] == b), default=None)
        if latest:
            run.get(f"eu_{latest}", CELLAR + latest, "eu_consolidated_text", "application/xhtml+xml", ".xhtml",
                    linked="eu_sparql_consolidations.csv")


def verify():
    bad = 0
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        with m.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        ok = [r for r in rows if r["status"] == "ok"]
        for r in ok:
            b = (RAW / r["snapshot_file"]).read_bytes()
            if hashlib.sha256(b).hexdigest() != r["sha256"] or len(b) != int(r["bytes"]):
                print("MISMATCH", r["snapshot_file"]); bad += 1
        folder = RAW / m.stem.rsplit("_", 1)[1]
        unlisted = {p.name for p in folder.iterdir()} - {Path(r["snapshot_file"]).name for r in ok}
        print(f"{m.name}: rows={len(rows)} ok={len(ok)} failed={len(rows) - len(ok)} unlisted={sorted(unlisted)}")
        bad += len(unlisted)
        for n, qb in {**queries(), "consolidations": cons_query()}.items():  # stored query text must equal the regenerated one
            s = next((r for r in ok if r["snapshot_file"].endswith(f"eu_sparql_{n}.rq")), None)
            if s and s["sha256"] != hashlib.sha256(qb).hexdigest():
                print("QUERY DIFFERS", n); bad += 1
        res = next((r for r in ok if r["snapshot_file"].endswith("eu_sparql_amenders.csv")), None)
        if res:  # the hard-coded act list must equal what Cellar returned
            with (RAW / res["snapshot_file"]).open(encoding="utf-8", newline="") as f:
                found = sorted({r["amender"] for r in csv.DictReader(f)})
            same = found == sorted(AMENDERS)
            print("  amender list vs stored SPARQL result:", "IDENTICAL" if same else f"DIFFERS {found}")
            bad += not same
    return bad


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if mode == "verify":
        sys.exit(1 if verify() else 0)
    if mode not in ("eu", "cons", "text") or (mode == "text" and len(sys.argv) < 3):
        sys.exit(__doc__)
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    if mode == "text":
        for c in sys.argv[2:]:
            run.get(f"eu_{c}", CELLAR + c, "eu_consolidated_text", "application/xhtml+xml", ".xhtml",
                    linked="eu_sparql_consolidations.csv")
    else:
        run_eu(run) if mode == "eu" else run_cons(run)
    run.write_manifest()
