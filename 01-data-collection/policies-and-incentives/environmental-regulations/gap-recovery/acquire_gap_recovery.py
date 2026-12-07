"""P04: one acquisition batch into a new immutable snapshot ../raw/<UTC stamp>/ (stdlib only).

Saved files get a `gr_` prefix so that no stem collides with a v1 snapshot (the v1 normalizer stops on
duplicate stems). The manifest ../raw/SNAPSHOT_MANIFEST_<stamp>.csv lists saved files only (v1 column
layout plus http_status); every request, including 404s and failures, is logged in
../raw/ACQUISITION_ATTEMPTS_<stamp>.csv, which the v1 manifest glob does not read. Existing raw files are
never touched. Cellar serves either XHTML or HTML for a given act: XHTML is asked first, HTML only after a 404.
"""
import csv, hashlib, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "raw"
CELLAR = "http://publications.europa.eu/resource/celex/"
SPARQL = "http://publications.europa.eu/webapi/rdf/sparql"
NIR = "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:"
# The 47 CELEX documents that the v1 Cellar relations query lists as amending or repealing a base act (ENV-007).
RELATED = ("31974L0290 31977L0102 31978L0665 31983L0351 31988L0076 31988L0436 31989L0458 31989L0491 31993L0059 "
           "31996L0001 31996L0044 31996L0069 31998L0077 31999L0102 32001L0001 32001L0027 32001L0100 32002L0051 "
           "32002L0080 32003L0076 32003L0077 32005L0030 32005L0078 32006L0027 32006L0051 32006L0072 32006L0096 "
           "32007L0046 32008L0074 32008R0692 32009L0108 32011R0566 32011R0582 32012R0459 32013L0060 32014R0133 "
           "32014R0134 32018R0858 32019R0129 32019R1242 32020R1694 32024D1254 32024R1252 32024R1689 32024R2838 "
           "32024R2847 32026R1738").split()
GAZZETTA = {  # authentic Italian texts (ENV-001, ENV-002)
    "gr_gu_2021_284_so40": "https://www.gazzettaufficiale.it/eli/gu/2021/11/29/284/so/40/sg/pdf",
    "gr_gu_2023_213": "https://www.gazzettaufficiale.it/eli/gu/2023/09/12/213/sg/pdf",
    "gr_gu_2026_225": "https://www.gazzettaufficiale.it/eli/gu/2026/09/28/225/sg/pdf",
}
NORMATTIVA = {"gr_it_DL_121_2023_act": NIR + "decreto.legge:2023-09-12;121",  # newer article versions since v1?
              "gr_it_DL_121_2021_act": NIR + "decreto.legge:2021-09-10;121"}
TERMS = {"gr_terms_gazzettaufficiale_robots": "https://www.gazzettaufficiale.it/robots.txt"}
BASE = ("31970L0220 31988L0077 31991L0441 31991L0542 31994L0012 31997L0024 31998L0069 31999L0096 "
        "32005L0055 32007R0715 32009L0033 32009R0595 32013R0168 32019L1161 32024R1257").split()
VALUES = " ".join(f'"{c}"^^<http://www.w3.org/2001/XMLSchema#string>' for c in BASE)
# Same relations query as v1 (acquire_environmental_regulations.py), re-run for acts published since 2026-12-01.
RELATIONS = ("PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>\n"
             "SELECT DISTINCT ?celex ?k ?v WHERE { VALUES ?celex {%s} ?w cdm:resource_legal_id_celex ?celex . "
             'VALUES (?p ?k) {(cdm:resource_legal_amends_resource_legal "amended_by")'
             '(cdm:resource_legal_repeals_resource_legal "repealed_by")'
             '(cdm:resource_legal_implicitly_repeals_resource_legal "implicitly_repealed_by")} '
             "?a ?p ?w ; cdm:resource_legal_id_celex ?v . }\n" % VALUES)
SUFFIX = {"text/html": ".html", "application/xhtml+xml": ".xhtml", "text/csv": ".csv", "text/plain": ".txt",
          "application/pdf": ".pdf", "application/sparql-query": ".rq"}
FIELDS = ["snapshot_file", "source_url", "kind", "linked_from", "retrieved_at_utc", "sha256", "bytes", "content_type",
          "status", "http_status"]


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Run:
    def __init__(self):
        self.stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.out = RAW / self.stamp
        self.out.mkdir(parents=True)  # fails if the folder exists: a snapshot is never reused
        self.saved, self.attempts = [], []

    def save(self, name, body, url, kind, ctype, retrieved, code):
        path = self.out / (name + SUFFIX.get(ctype, ".bin"))
        with path.open("xb") as h:
            h.write(body)
        row = dict(snapshot_file=f"{self.stamp}/{path.name}", source_url=url, kind=kind, linked_from="",
                   retrieved_at_utc=retrieved, sha256=hashlib.sha256(body).hexdigest(), bytes=len(body),
                   content_type=ctype, status="ok", http_status=code)
        self.saved.append(row)
        return row

    def get(self, name, url, kind, accept=None, data=None):
        retrieved, code, ctype, body, error = now(), "", "", b"", ""
        headers = {"User-Agent": "research-data-collector", "Accept-Language": "ita", **({"Accept": accept} if accept else {})}
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers, data=data), timeout=300) as r:
                code, ctype, body = r.status, r.headers.get_content_type(), r.read()
            if not body or b"Request Rejected" in body[:2000]:
                error = "rejected or empty response"
        except urllib.error.HTTPError as e:
            code, error = e.code, f"HTTP {e.code}"
        except Exception as e:  # network error: logged, not retried
            error = repr(e)
        self.attempts.append(dict(name=name, source_url=url, accept=accept or "", retrieved_at_utc=retrieved,
                                  http_status=code, content_type=ctype, bytes=len(body), outcome=error or "saved"))
        time.sleep(1)
        return None if error else self.save(name, body, url, kind, ctype, retrieved, code)


def main():
    run = Run()
    for c in RELATED:
        if not run.get(f"gr_eu_{c}", CELLAR + c, "eu_text", "application/xhtml+xml"):
            if run.attempts[-1]["http_status"] == 404:
                run.get(f"gr_eu_{c}", CELLAR + c, "eu_text", "text/html")
    query = RELATIONS.encode()
    run.save("gr_eu_sparql_relations_query", query, SPARQL, "query", "application/sparql-query", now(), "")
    run.get("gr_eu_sparql_relations", SPARQL, "eu_metadata", "text/csv", urllib.parse.urlencode({"query": RELATIONS}).encode())
    for name, url in GAZZETTA.items():
        run.get(name, url, "it_gazzetta_pdf")
    for name, url in NORMATTIVA.items():
        run.get(name, url, "it_act")
    for name, url in TERMS.items():
        run.get(name, url, "terms")
    with (RAW / f"SNAPSHOT_MANIFEST_{run.stamp}.csv").open("x", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(run.saved)
    with (RAW / f"ACQUISITION_ATTEMPTS_{run.stamp}.csv").open("x", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(run.attempts[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(run.attempts)
    missing = {a["name"] for a in run.attempts} - {Path(r["snapshot_file"]).stem for r in run.saved}
    print(f"{run.stamp}: {len(run.saved)} saved, {len(run.attempts)} requests, not saved: {sorted(missing)}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
