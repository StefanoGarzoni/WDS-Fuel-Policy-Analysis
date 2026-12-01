"""S03: acquire (or verify offline) the AFIR / Directive 2014/94/EU / Italian implementation snapshots.

usage:
  python acquire_afir_charging_mandates.py verify       # offline: re-hash raw/ against every manifest and
                                                        # rebuild the requested URLs from stored pages
  python acquire_afir_charging_mandates.py eu           # NEW EU snapshot (network); never overwrites raw/
  python acquire_afir_charging_mandates.py it1|it2      # NEW Italian snapshot for spec 1 or spec 2 (network)
  python acquire_afir_charging_mandates.py eu-retry     # NEW snapshot with only the consolidated texts
                                                        # that failed in the EU manifest(s)

Method only, no access control is bypassed: plain HTTP GET/POST, user agent research-data-collector,
1 s between requests, no search paths (Normattiva robots.txt disallows only /ricerca/). Italian and EU
consolidated texts are non-authentic; the Gazzetta Ufficiale legal notice rejects automated clients, so
Gazzetta texts are not acquired (see DISCREPANCIES.md).
"""
import csv, hashlib, html, http.cookiejar, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAW = Path(__file__).resolve().parent / "raw"
COLUMNS = "snapshot_file,source_url,kind,linked_from,retrieved_at_utc,sha256,bytes,content_type,status".split(",")
BASE = ["32023R1804", "32014L0094", "32018R0732", "32018R0674", "32020R0858", "32019R1745", "32021R1444",
        "32025R0656", "32025R0655", "32025R0671", "32025R0645"]
CONS = ["02023R1804-20230922", "02023R1804-20250414", "02023R1804-20260108",
        "02014L0094-20141117", "02014L0094-20200524", "02014L0094-20211112"]
CELLAR = "http://publications.europa.eu/resource/celex/"
SPARQL = "http://publications.europa.eu/webapi/rdf/sparql"
NIR = "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:"
IT_SPECS = {
    "it1": ["https://www.normattiva.it/staticPage/legal", "https://www.normattiva.it/robots.txt",
            ["decreto.legislativo:2016-12-16;257", "all"],
            ["decreto.legge:2012-06-22;83", {"art": [17], "sub": [2, 3, 4, 5, 6, 7]}],
            ["legge:2012-08-07;134", "act"]],
    "it2": ["https://mit.gov.it/node/2762", "https://mit.gov.it/note-legali", "https://mit.gov.it/robots.txt",
            "https://www.gazzettaufficiale.it/informazioni/note-legali",  # rejected by the site: documented block
            ["decreto.legislativo:2021-11-08;199", {"art": [45], "sub": [1]}],
            ["decreto.legislativo:2021-11-08;210", {"art": [23], "sub": [1]}],
            ["decreto.legge:2017-04-24;50", {"art": [52], "sub": [2]}],
            ["legge:2017-06-21;96", "act"],
            ["decreto.legge:2014-09-12;133", {"art": [39], "sub": [1]}],
            ["legge:2014-11-11;164", "act"],
            ["decreto.legge:2020-07-16;76", {"art": [57], "sub": [1]}],
            ["legge:2020-12-30;178", "act"]],
}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sparql_queries():
    P = "PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>\n"
    X = "^^<http://www.w3.org/2001/XMLSchema#string>"
    vals = " ".join(f'"{c}"{X}' for c in BASE)
    q = {
        "dates": 'SELECT DISTINCT ?celex ?k ?v WHERE { VALUES ?celex {%s} ?w cdm:resource_legal_id_celex ?celex . VALUES (?p ?k) {(cdm:work_date_document "document")(cdm:resource_legal_date_entry-into-force "entry_into_force")(cdm:resource_legal_date_end-of-validity "end_of_validity")(cdm:resource_legal_in-force "in_force")} ?w ?p ?v . }' % vals,
        "oj": 'SELECT DISTINCT ?celex ?k ?v WHERE { VALUES ?celex {%s} ?w cdm:resource_legal_id_celex ?celex . ?w cdm:resource_legal_published_in_official-journal ?j . ?j ?p ?v . FILTER(?p = cdm:publication_general_date_publication) BIND("oj_publication" AS ?k) }' % vals,
        "relations": 'SELECT DISTINCT ?celex ?k ?v WHERE { VALUES ?celex {%s} ?w cdm:resource_legal_id_celex ?celex . VALUES (?p ?k) {(cdm:resource_legal_amends_resource_legal "amended_by")(cdm:resource_legal_repeals_resource_legal "repealed_by")(cdm:resource_legal_implicitly_repeals_resource_legal "implicitly_repealed_by")} ?a ?p ?w ; cdm:resource_legal_id_celex ?v . }' % vals,
        "based_on": 'SELECT DISTINCT ?celex ?base ?title WHERE { VALUES ?base {"32023R1804"%s "32014L0094"%s} ?w cdm:resource_legal_id_celex ?base . ?a cdm:resource_legal_based_on_resource_legal ?w . ?a cdm:resource_legal_id_celex ?celex . OPTIONAL { ?e cdm:expression_belongs_to_work ?a ; cdm:expression_title ?title ; cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> } }' % (X, X),
        "consolidations": 'SELECT DISTINCT ?base ?cons ?d WHERE { VALUES ?base {"32023R1804"%s "32014L0094"%s} ?w cdm:resource_legal_id_celex ?base . ?c cdm:act_consolidated_consolidates_resource_legal ?w ; cdm:resource_legal_id_celex ?cons . OPTIONAL {?c cdm:work_date_document ?d} } ORDER BY ?cons' % (X, X),
    }
    return {n: (P + s + "\n").encode() for n, s in q.items()}


def slug(urn):
    k, rest = urn.split(":", 1)
    d, n = rest.split(";")
    return f"it_{''.join(w[0] for w in k.split('.')).upper()}_{n}_{d[:4]}"


class Run:
    """One snapshot run. offline=True reads the stored pages instead of the network (verify mode)."""

    def __init__(self, stamp, offline=False):
        self.stamp, self.offline, self.rows = stamp, offline, []
        self.dir = RAW / stamp
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        if not offline:
            self.dir.mkdir(parents=True)

    def fail(self, url, kind, linked, t, why):
        self.rows.append(dict(snapshot_file="", source_url=url, kind=kind, linked_from=linked,
                              retrieved_at_utc=t, sha256="", bytes="", content_type="", status=why))

    def get(self, name, url, kind, linked="", headers=None, data=None, ext=None, reject_marker=False):
        url, t = url.replace(" ", "%20"), now()
        if self.offline:  # record the URL that would be requested; read the stored page if present
            hits = sorted(self.dir.glob(name + ".*"))
            self.rows.append(dict(source_url=url, kind=kind))
            return hits[0].read_text(encoding="utf-8", errors="replace") if hits else ""
        h = {"User-Agent": "research-data-collector", **(headers or {})}
        try:
            with self.opener.open(urllib.request.Request(url, headers=h, data=data), timeout=120) as r:
                body, ct = r.read(), r.headers.get_content_type()
            if not body or (reject_marker and b"Request Rejected" in body[:2000]):
                raise ValueError("rejected or empty response")
        except Exception as e:
            self.fail(url, kind, linked, t, f"failed: {e}")
            return ""
        ext = ext or {"text/html": ".html", "application/pdf": ".pdf", "text/plain": ".txt"}.get(ct, ".bin")
        (self.dir / (name + ext)).write_bytes(body)
        self.rows.append(dict(snapshot_file=f"{self.stamp}/{name}{ext}", source_url=url, kind=kind, linked_from=linked,
                              retrieved_at_utc=t, sha256=hashlib.sha256(body).hexdigest(), bytes=len(body),
                              content_type=ct, status="ok"))
        time.sleep(1)
        return body.decode("utf-8", "replace")

    def write_manifest(self, prefix):
        path = RAW / f"SNAPSHOT_MANIFEST_{prefix}_{self.stamp}.csv"
        with path.open("x", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
            w.writeheader()
            w.writerows(self.rows)
        print(path.name, len(self.rows), "rows,", sum(r["status"] != "ok" for r in self.rows), "failed")


def run_eu(run, only=None):
    for c in only or (BASE + CONS):
        run.get(f"eu_{c}", CELLAR + c, "eu_consolidated_text" if c[0] == "0" else "eu_text",
                headers={"Accept": "application/xhtml+xml", "Accept-Language": "eng"}, ext=".xhtml")
    if only:
        return
    run.get("eu_eli_2023_1804_landing", "https://eur-lex.europa.eu/eli/reg/2023/1804/oj/eng", "eu_landing_page",
            headers={"Accept": "text/html"})
    run.get("eurlex_legal_notice", "https://eur-lex.europa.eu/content/legal-notice/legal-notice.html", "legal_notice",
            headers={"Accept": "text/html"})
    for n, qb in sparql_queries().items():
        if run.offline:
            run.rows.append(dict(source_url=SPARQL, kind="query"))
            run.rows.append(dict(source_url=SPARQL, kind="eu_metadata"))
            continue
        path = run.dir / f"eu_sparql_{n}.rq"
        path.write_bytes(qb)
        run.rows.append(dict(snapshot_file=f"{run.stamp}/{path.name}", source_url=SPARQL, kind="query", linked_from="",
                             retrieved_at_utc=now(), sha256=hashlib.sha256(qb).hexdigest(), bytes=len(qb),
                             content_type="application/sparql-query", status="ok"))
        run.get(f"eu_sparql_{n}", SPARQL, "eu_metadata", f"eu_sparql_{n}.rq",
                {"Accept": "text/csv", "Content-Type": "application/x-www-form-urlencoded"},
                urllib.parse.urlencode({"query": qb.decode()}).encode(), ext=".csv")


def run_it(run, spec):
    for item in spec:
        if isinstance(item, str):
            run.get(re.sub(r"\W+", "_", item.split("//")[1])[:80], item, "it_ministry_page" if "/node/" in item else "terms", reject_marker=True)
            continue
        urn, mode = item
        ref = NIR + urn
        page = run.get(slug(urn) + "_act", ref, "it_act", reject_marker=True)
        if mode == "act" or not page:
            continue
        seen = {}
        for m in re.findall(r"showArticle\('([^']+)'", page):
            link = html.unescape(m)
            q = dict(urllib.parse.parse_qsl(link.split("?", 1)[1]))
            if mode != "all" and not (q["art.flagTipoArticolo"] == "0" and int(q["art.idArticolo"]) in mode["art"]
                                      and int(q["art.idSottoArticolo"]) in mode["sub"]):
                continue
            k = tuple(q.get("art." + x) for x in ("flagTipoArticolo", "idGruppo", "idArticolo", "idSottoArticolo", "progressivo", "versione"))
            seen.setdefault(k, link)
        for k, link in sorted(seen.items()):
            base = f"{slug(urn)}_f{k[0]}_a{k[2]}_s{k[3]}_p{k[4]}_v{k[5]}"
            body = run.get(base, "https://www.normattiva.it" + link, "it_article", ref, reject_marker=True)
            n = re.search(r'data-href="(/do/atto/vediAggiornamentiAllArticolo[^"]+)"', body)
            if n:
                run.get(base + "_updates", "https://www.normattiva.it" + html.unescape(n[1]), "it_article_updates", ref, reject_marker=True)


def verify():
    """Offline: hashes and sizes of every ok row, no unlisted or missing files, and URL reproduction."""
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
        unlisted = ({p.name for p in folder.iterdir()} if folder.exists() else set()) - {Path(r["snapshot_file"]).name for r in ok}
        print(f"{m.name}: rows={len(rows)} ok={len(ok)} failed={len(rows) - len(ok)} unlisted_files={sorted(unlisted)}")
        bad += len(unlisted)
        stamp = m.stem.rsplit("_", 1)[1]
        kind = m.stem.split("_")[2]
        if kind == "EU":  # the regenerated SPARQL text must be byte-identical to the stored query files
            for n, qb in sparql_queries().items():
                stored = next((r for r in ok if r["snapshot_file"].endswith(f"eu_sparql_{n}.rq")), None)
                if stored and hashlib.sha256(qb).hexdigest() != stored["sha256"]:
                    print("QUERY DIFFERS", n); bad += 1
        run = Run(stamp, offline=True)
        if kind == "EU":
            run_eu(run, [r["source_url"].rsplit("/", 1)[1] for r in rows if r["kind"].startswith("eu_") and "celex" in r["source_url"]]
                   if all(r["kind"] in ("eu_consolidated_text", "eu_text") for r in rows) else None)
        else:
            run_it(run, IT_SPECS["it1" if stamp == "20261201T224350Z" else "it2"])
        want = sorted((r["source_url"], r["kind"]) for r in run.rows)
        have = sorted((r["source_url"], r["kind"]) for r in rows)
        print("  requested-URL reproduction:", "IDENTICAL" if want == have else f"DIFFERS ({len(want)} vs {len(have)})")
        bad += want != have
    return bad


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if mode == "verify":
        sys.exit(1 if verify() else 0)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run = Run(stamp)
    if mode == "eu":
        run_eu(run); run.write_manifest("EU")
    elif mode == "eu-retry":
        failed = set()
        for m in RAW.glob("SNAPSHOT_MANIFEST_EU_*.csv"):
            with m.open(encoding="utf-8", newline="") as f:
                failed |= {r["source_url"].rsplit("/", 1)[1] for r in csv.DictReader(f) if r["status"] != "ok"}
        run_eu(run, sorted(failed)); run.write_manifest("EU")
    elif mode in IT_SPECS:
        run_it(run, IT_SPECS[mode]); run.write_manifest("IT")
    else:
        sys.exit(__doc__)
