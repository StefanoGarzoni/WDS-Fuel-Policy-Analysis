"""P04: one-batch acquisition for the eu-co2-standards post-S09 recovery (Publications Office, Cellar).

usage:
  python -I gap-recovery/acquire_gap_recovery.py fetch    # NEW snapshot gap-recovery/raw/<UTC stamp>/ + manifest; never overwrites
  python -I gap-recovery/acquire_gap_recovery.py xhtml CELEX...  # NEW snapshot: listed proposals via XHTML (HTML gave 404)
  python -I gap-recovery/acquire_gap_recovery.py verify   # offline: re-hash every gap-recovery manifest, no unlisted files

Snapshots live in gap-recovery/raw/, not in ../raw/: the certified v1 normalizer and `verify` read every
../raw/SNAPSHOT_MANIFEST_*.csv and would fail on a second copy of the same file name.
Method, no access control bypassed: plain HTTP GET/POST to Cellar content negotiation and the public SPARQL endpoint,
user agent research-data-collector, 1 s between requests. A 300 (multiple choice) answer is stored as received and
every item it lists is fetched.
"""
import csv, hashlib, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import acquire_eu_co2_standards as v1  # noqa: E402  (same query builder: the amenders query text is identical)

RAW = HERE / "raw"
COLUMNS = v1.COLUMNS + ["http_status"]
X, P = v1.X, v1.P
BASE = v1.BASE
ADOPTED_BY_COD = ["32009R0443", "32011R0510", "32014R0253", "32014R0333", "32019R0631", "32023R0851", "32025R1214"]
PRECURSORS = ["31999H0125", "32000H0303", "32000H0304", "32000D1753"]
# Implementing decisions on manufacturer performance under 2019/631 (based_on query, 2026-12-03): only 2023/1623 states
# EU fleet-wide targets in g CO2/km; the others are kept as evidence of that negative finding.
DECISIONS = ["32020D1035", "32021D0973", "32022D2087", "32023D1623", "32024D0865", "32024D3098", "32026D1907"]
PROPOSALS = ["52007PC0856", "52009PC0593", "52012PC0393", "52012PC0394", "52017PC0676", "52021PC0556", "52025PC0136",
             "52025PC0995"]
NEW_ACTS = PRECURSORS + ["32023D1623"]


def lit(codes):
    return " ".join(f'"{c}"{X}' for c in codes)


def queries():
    q = {
        "amenders": v1.queries()["amenders"].decode()[len(P):-1],
        "proposals": 'SELECT DISTINCT ?act ?prop ?d WHERE { VALUES ?act {%s} ?w cdm:resource_legal_id_celex ?act ; cdm:resource_legal_adopts_resource_legal ?p . ?p cdm:resource_legal_id_celex ?prop . OPTIONAL {?p cdm:work_date_document ?d} } ORDER BY ?act' % lit(ADOPTED_BY_COD),
        "proposals_to_amend": 'SELECT DISTINCT ?base ?prop ?d WHERE { VALUES ?base {%s} ?w cdm:resource_legal_id_celex ?base . ?p cdm:resource_legal_proposes_to_amend_resource_legal ?w ; cdm:resource_legal_id_celex ?prop . OPTIONAL {?p cdm:work_date_document ?d} } ORDER BY ?base ?d' % lit(BASE),
        "based_on_631": 'SELECT DISTINCT ?c ?d ?t WHERE { ?b cdm:resource_legal_id_celex "32019R0631"%s . ?w cdm:resource_legal_based_on_resource_legal ?b ; cdm:resource_legal_id_celex ?c . OPTIONAL {?w cdm:work_date_document ?d} OPTIONAL {?e cdm:expression_belongs_to_work ?w ; cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> ; cdm:expression_title ?t} FILTER(STRSTARTS(STR(?c),"3")) } ORDER BY ?d' % X,
        "dates": 'SELECT DISTINCT ?celex ?k ?v WHERE { VALUES ?celex {%s} ?w cdm:resource_legal_id_celex ?celex . VALUES (?p ?k) {(cdm:work_date_document "document")(cdm:resource_legal_date_entry-into-force "entry_into_force")(cdm:resource_legal_date_end-of-validity "end_of_validity")(cdm:resource_legal_in-force "in_force")} ?w ?p ?v . }' % lit(NEW_ACTS + PROPOSALS),
        "oj": 'SELECT DISTINCT ?celex ?k ?v WHERE { VALUES ?celex {%s} ?w cdm:resource_legal_id_celex ?celex . ?w cdm:resource_legal_published_in_official-journal ?j . ?j ?p ?v . FILTER(?p = cdm:publication_general_date_publication) BIND("oj_publication" AS ?k) }' % lit(NEW_ACTS),
    }
    return {n: (P + s + "\n").encode() for n, s in q.items()}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Run:
    def __init__(self, stamp):
        self.stamp, self.rows, self.dir = stamp, [], RAW / stamp
        self.dir.mkdir(parents=True)

    def add(self, name, body, url, kind, t, ct, status, linked=""):
        (self.dir / name).open("xb").write(body)
        self.rows.append(dict(snapshot_file=f"{self.stamp}/{name}", source_url=url, kind=kind, linked_from=linked,
                              retrieved_at_utc=t, sha256=hashlib.sha256(body).hexdigest(), bytes=len(body),
                              content_type=ct, status="ok", http_status=status))

    def get(self, name, url, kind, accept, ext, data=None, linked="", ctype=None):
        t = now()
        h = {"User-Agent": "research-data-collector", "Accept": accept, "Accept-Language": "eng"}
        if ctype:
            h["Content-Type"] = ctype
        try:
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=h, data=data), timeout=120) as r:
                    body, ct, status = r.read(), r.headers.get_content_type(), r.status
            except urllib.error.HTTPError as e:
                if e.code != 300:
                    raise
                body, ct, status = e.read(), e.headers.get_content_type(), 300
            if not body:
                raise ValueError("empty response")
        except Exception as e:
            self.rows.append(dict(snapshot_file="", source_url=url, kind=kind, linked_from=linked, retrieved_at_utc=t,
                                  sha256="", bytes="", content_type="", status=f"failed: {e}",
                                  http_status=getattr(e, "code", "")))
            return None
        finally:
            time.sleep(1)
        self.add(name + (".choices.html" if status == 300 else ext), body, url, kind, t, ct, status, linked)
        return body if status != 300 else ("300", body)

    def get_doc(self, name, celex, kind, accept, ext):
        """Cellar celex URI; on 300 fetch every listed item (DOC_n) as its own file."""
        got = self.get(name, v1.CELLAR + celex, kind, accept, ext)
        if isinstance(got, tuple):
            for item in sorted(set(re.findall(rb'href="(http://publications\.europa\.eu/resource/cellar/[^"]+/DOC_\d+)"', got[1]))):
                doc = item.decode().rsplit("/", 1)[1]
                # items are served only in the manifestation's own type (406 otherwise, seen in 20261203T161615Z)
                self.get(f"{name}_{doc}", item.decode(), kind, accept, ext, linked=f"{name}.choices.html")
        return got

    def write_manifest(self):
        path = RAW / f"SNAPSHOT_MANIFEST_GR_{self.stamp}.csv"
        with path.open("x", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
            w.writeheader()
            w.writerows(self.rows)
        print(path.name, len(self.rows), "rows,", sum(r["status"] != "ok" for r in self.rows), "failed")


def fetch():
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    for n, qb in queries().items():
        run.add(f"eu_sparql_{n}.rq", qb, v1.SPARQL, "query", now(), "application/sparql-query", "")
        run.get(f"eu_sparql_{n}", v1.SPARQL, "eu_metadata", "text/csv", ".csv",
                urllib.parse.urlencode({"query": qb.decode()}).encode(), f"eu_sparql_{n}.rq",
                "application/x-www-form-urlencoded")
    for c in PRECURSORS:  # no XHTML rendition for these acts (404 in P02): HTML text and the OJ PDF
        run.get_doc(f"eu_{c}", c, "eu_text", "text/html", ".html")
        run.get_doc(f"eu_{c}", c, "eu_text_pdf", "application/pdf", ".pdf")
    for c in DECISIONS:
        run.get_doc(f"eu_{c}", c, "eu_text", "application/xhtml+xml", ".xhtml")
    for c in PROPOSALS:
        run.get_doc(f"eu_{c}", c, "com_proposal_text", "text/html", ".html")
    run.get("eurlex_legal_notice", "https://eur-lex.europa.eu/content/legal-notice/legal-notice.html", "legal_notice",
            "text/html", ".html")
    run.write_manifest()


def verify():
    bad = 0
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_GR_*.csv")):
        rows = list(csv.DictReader(m.open(encoding="utf-8", newline="")))
        ok = [r for r in rows if r["status"] == "ok"]
        for r in ok:
            b = (RAW / r["snapshot_file"]).read_bytes()
            if hashlib.sha256(b).hexdigest() != r["sha256"] or len(b) != int(r["bytes"]):
                print("MISMATCH", r["snapshot_file"]); bad += 1
        folder = RAW / m.stem.rsplit("_", 1)[1]
        unlisted = {p.name for p in folder.iterdir()} - {Path(r["snapshot_file"]).name for r in ok}
        bad += len(unlisted)
        for n, qb in (queries().items() if any(r["kind"] == "query" for r in ok) else ()):
            s = next((r for r in ok if r["snapshot_file"].endswith(f"/eu_sparql_{n}.rq")), None)
            if s is None or s["sha256"] != hashlib.sha256(qb).hexdigest():
                print("QUERY MISSING OR DIFFERS", n); bad += 1
        print(f"{m.name}: rows={len(rows)} ok={len(ok)} failed={len(rows) - len(ok)} unlisted={sorted(unlisted)}")
    return bad


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if mode == "fetch":
        fetch()
    elif mode == "xhtml" and len(sys.argv) > 2:  # NEW snapshot: proposals without an HTML rendition (404 in fetch)
        run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
        for c in sys.argv[2:]:
            run.get_doc(f"eu_{c}", c, "com_proposal_text", "application/xhtml+xml", ".xhtml")
        run.write_manifest()
    elif mode == "verify":
        sys.exit(1 if verify() else 0)
    else:
        sys.exit(__doc__)
