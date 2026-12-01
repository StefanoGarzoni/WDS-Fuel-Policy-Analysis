"""S03: download official texts and metadata into a new immutable snapshot (stdlib only).

EU: the Publications Office machine interfaces (Cellar content negotiation, SPARQL).
IT: Normattiva act pages, article-version pages and their official amendment notes.
Existing files in raw/ are never touched: each run writes raw/<UTC stamp>/.
A failed or rejected request is recorded in the manifest, never retried by another route.
"""
import csv
import hashlib
import html
import http.cookiejar
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAW = Path(__file__).parent / "raw"
CELLAR = "http://publications.europa.eu/resource/celex/"
SPARQL = "http://publications.europa.eu/webapi/rdf/sparql"
NIR = "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:"
# Base acts of the declared inventory (see README).
CELEX = ("31970L0220 31988L0077 31991L0441 31991L0542 31994L0012 31997L0024 31998L0069 31999L0096 "
         "32005L0055 32007R0715 32009L0033 32009R0595 32013R0168 32019L1161 32024R1257").split()
OLD = set(CELEX[:8])  # no XHTML manifestation: HTTP 404 on 2026-12-01
TERMS = ["32011D0833"]  # Commission reuse decision
# (urn, article id, Normattiva segment "progressivo", versions to keep; None = all)
PROVISIONS = [
    ("decreto.legge:2023-09-12;121", 1, 0, None),
    ("decreto.legge:2021-09-10;121", 4, 0, None),
    ("legge:2014-12-23;190", 1, 3, [1, 44, 45, 92]),  # commi 201-300; c.232 first differs at v45
    ("decreto.legislativo:2021-11-08;187", 1, 0, None),
    ("decreto.legislativo:2021-11-08;187", 2, 0, None),
    ("decreto.legislativo:2021-11-08;187", 4, 0, None),
    ("decreto.legislativo:2021-11-08;187", 7, 0, None),
    ("decreto.legge:2026-09-28;167", 1, 0, None),
    ("legge:2026-11-19;210", 1, 0, None),
]
ANNEX_ACTS = ["decreto.legislativo:2021-11-08;187"]  # annex pages carry the procurement targets
EXTRA = ["https://www.normattiva.it/staticPage/legal", "https://www.normattiva.it/robots.txt",
         "https://publications.europa.eu/robots.txt"]
VALUES = " ".join(f'"{c}"^^<http://www.w3.org/2001/XMLSchema#string>' for c in CELEX)
PREFIX = "PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>\n"
SELECT = "SELECT DISTINCT ?celex ?k ?v WHERE { VALUES ?celex {%s} ?w cdm:resource_legal_id_celex ?celex . " % VALUES
QUERIES = {
    "dates": SELECT + 'VALUES (?p ?k) {(cdm:work_date_document "document")'
             '(cdm:resource_legal_date_entry-into-force "entry_into_force")'
             '(cdm:resource_legal_date_end-of-validity "end_of_validity")'
             '(cdm:resource_legal_in-force "in_force")} ?w ?p ?v . }',
    "oj": SELECT + '?w cdm:resource_legal_published_in_official-journal ?j . ?j ?p ?v . '
          'FILTER(?p = cdm:publication_general_date_publication) BIND("oj_publication" AS ?k) }',
    "relations": SELECT + 'VALUES (?p ?k) {(cdm:resource_legal_amends_resource_legal "amended_by")'
                 '(cdm:resource_legal_repeals_resource_legal "repealed_by")'
                 '(cdm:resource_legal_implicitly_repeals_resource_legal "implicitly_repealed_by")} '
                 '?a ?p ?w ; cdm:resource_legal_id_celex ?v . }',
}


class Run:
    def __init__(self):
        self.stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.out = RAW / self.stamp
        self.out.mkdir(parents=True)
        self.rows = []
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def fail(self, url, kind, reason):
        self.rows.append({"snapshot_file": "", "source_url": url, "kind": kind, "linked_from": "",
                          "retrieved_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                          "sha256": "", "bytes": "", "content_type": "", "status": f"failed: {reason}"})

    def save(self, filename, body, url, kind, ref, ctype, retrieved):
        (self.out / filename).write_bytes(body)
        self.rows.append({"snapshot_file": f"{self.stamp}/{filename}", "source_url": url, "kind": kind,
                          "linked_from": ref, "retrieved_at_utc": retrieved,
                          "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body),
                          "content_type": ctype, "status": "ok"})

    def get(self, name, url, kind, ref="", headers=None, data=None):
        url = url.replace(" ", "%20")
        retrieved = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        h = {"User-Agent": "research-data-collector", **(headers or {})}
        if ref:
            h["Referer"] = ref
        try:
            with self.opener.open(urllib.request.Request(url, headers=h, data=data), timeout=300) as r:
                body, ctype = r.read(), r.headers.get_content_type()
            if b"Request Rejected" in body[:2000] or not body:
                raise ValueError("rejected or empty response")
        except Exception as error:
            self.fail(url, kind, error)
            return ""
        suffix = {"text/html": ".html", "application/xhtml+xml": ".xhtml", "text/csv": ".csv",
                  "text/plain": ".txt"}.get(ctype, ".bin")
        self.save(name + suffix, body, url, kind, ref, ctype, retrieved)
        time.sleep(1)
        return body.decode("utf-8", "replace")


def slug(urn):
    kind, rest = urn.split(":", 1)
    date, number = rest.split(";")
    initials = "".join(w[0] for w in kind.split(".")).upper()
    return f"it_{initials}_{number}_{date[:4]}"


def article_links(act_page):
    for link in re.findall(r"showArticle\('([^']+)'", act_page):
        link = html.unescape(link)
        yield link, dict(urllib.parse.parse_qsl(link.split("?", 1)[1]))


def main():
    run = Run()
    if sys.argv[1:]:  # extra CELEX texts only, e.g. later amendments that must be checked
        for c in sys.argv[1:]:
            run.get(f"eu_{c}", CELLAR + c, "eu_text",
                    headers={"Accept": "application/xhtml+xml", "Accept-Language": "ita"})
        return finish(run)
    for c in CELEX + TERMS:
        run.get(f"eu_{c}", CELLAR + c, "eu_text", headers={
            "Accept": "text/html" if c in OLD else "application/xhtml+xml", "Accept-Language": "ita"})
    for name, body in QUERIES.items():
        query = (PREFIX + body + "\n").encode()
        run.save(f"eu_sparql_{name}.rq", query, SPARQL, "query", "", "application/sparql-query",
                 datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        run.get(f"eu_sparql_{name}", SPARQL, "eu_metadata", headers={"Accept": "text/csv"},
                data=urllib.parse.urlencode({"query": query.decode()}).encode())
    for url in EXTRA:
        run.get("terms_" + re.sub(r"\W+", "_", url.split("//")[1]), url, "terms")
    acts = {}
    for urn, art, segment, versions in PROVISIONS:
        if urn not in acts:
            acts[urn] = run.get(slug(urn) + "_act", NIR + urn, "it_act")
        links = {}
        for link, q in article_links(acts[urn]):
            if [q.get("art." + k) for k in ("idArticolo", "idSottoArticolo", "flagTipoArticolo", "progressivo")] \
                    == [str(art), "1", "0", str(segment)]:
                links.setdefault(int(q["art.versione"]), link)
        missing = [v for v in (versions or [None]) if (v is None and not links) or (v and v not in links)]
        if missing:
            run.fail(NIR + urn, "it_article", f"no link for article {art} versions {missing}")
        for v in sorted(v for v in (versions or links) if v in links):
            base = f"{slug(urn)}_art{art}_s{segment}_v{v}"
            page = run.get(base, "https://www.normattiva.it" + links[v], "it_article", ref=NIR + urn)
            notes = re.search(r'data-href="(/do/atto/vediAggiornamentiAllArticolo[^"]+)"', page)
            if notes:
                run.get(base + "_updates", "https://www.normattiva.it" + html.unescape(notes[1]),
                        "it_article_updates", ref=NIR + urn)
    for urn in ANNEX_ACTS:
        annexes = {}
        for link, q in article_links(acts[urn]):
            if q.get("art.flagTipoArticolo") != "0":
                annexes.setdefault(tuple(q.get("art." + k) for k in
                                         ("flagTipoArticolo", "idGruppo", "idArticolo", "progressivo")), link)
        for i, link in enumerate(annexes.values()):
            run.get(f"{slug(urn)}_annex{i}", "https://www.normattiva.it" + link, "it_annex", ref=NIR + urn)
    return finish(run)


def finish(run):
    manifest = RAW / f"SNAPSHOT_MANIFEST_{run.stamp}.csv"
    with manifest.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=run.rows[0])
        writer.writeheader()
        writer.writerows(run.rows)
    failed = [r for r in run.rows if r["status"] != "ok"]
    print(f"{manifest.name}: {len(run.rows) - len(failed)} saved, {len(failed)} failed")
    for r in failed:
        print(r["status"], r["source_url"])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
