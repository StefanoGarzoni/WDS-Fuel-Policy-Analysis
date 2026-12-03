"""P04: one batch acquisition for the post-S09 recovery (network). Never overwrites anything.

usage:  python -I gap-recovery/acquire_gap_recovery.py [windows-retry|windows-retry2]
Writes gap-recovery/raw/<UTC>/NNN_<name>.<ext> and gap-recovery/raw/SNAPSHOT_MANIFEST_GR_<UTC>.csv
(snapshot_file, source_url, method, request_body, kind, retrieved_at_utc, http_status, sha256, bytes,
content_type, status). Failed requests are kept as manifest rows without a file.

The snapshots live under gap-recovery/raw/, not ../raw/: the certified v1 scripts treat every folder and
manifest in ../raw/ as part of v1 (their tests would fail on a new one), and v1 must keep its bytes.

Method only, no access control is bypassed: plain HTTP, generic user agent, 1 s between requests. Normattiva
Open Data: synchronous endpoints only (CC BY 4.0 from 2026-01-01, S02 follow-up); the run stops at the first
"blocked" answer from that host. No Gazzetta Ufficiale request (blocked in S02; owner decision pending).
"""
import csv, hashlib, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
UA = "research-data-collector"  # generic client name, no personal data
CELLAR = "http://publications.europa.eu/resource/celex/"
SPARQL = "http://publications.europa.eu/webapi/rdf/sparql"
API = "https://api.normattiva.it/t/normattiva.api/bff-opendata/v1/api/v1/"
COLUMNS = ("snapshot_file,source_url,method,request_body,kind,retrieved_at_utc,http_status,sha256,bytes,"
           "content_type,status").split(",")
S = "^^<http://www.w3.org/2001/XMLSchema#string>"
P = "PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>\n"
CITING = ["32023R1805", "32023L2413", "32023R2405", "32023L2661", "32024L1275", "32024R1610", "32024R1679",
          "32024R1866", "32024R2754", "32025R1914", "32025L2482"]
QUERIES = {
    "relations_32023R1804": P + 'SELECT DISTINCT ?celex ?rel ?doc WHERE { ?t cdm:resource_legal_id_celex "32023R1804"%s . '
    'VALUES (?p ?rel) {(cdm:resource_legal_amends_resource_legal "amends")(cdm:resource_legal_based_on_resource_legal "based_on")'
    '(cdm:resource_legal_corrects_resource_legal "corrects")(cdm:resource_legal_implements_resource_legal "implements")'
    '(cdm:resource_legal_repeals_resource_legal "repeals")(cdm:work_cites_work "cites")} ?w ?p ?t ; cdm:resource_legal_id_celex ?celex . '
    'OPTIONAL {?w cdm:work_date_document ?doc} } ORDER BY ?rel ?celex\n' % S,
    "titles_candidates": P + 'SELECT DISTINCT ?celex ?doc ?title WHERE { VALUES ?celex {%s} ?w cdm:resource_legal_id_celex ?celex . '
    'OPTIONAL {?w cdm:work_date_document ?doc} OPTIONAL { ?e cdm:expression_belongs_to_work ?w ; cdm:expression_title ?title ; '
    'cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> } } ORDER BY ?celex\n'
    % " ".join(f'"{c}"{S}' for c in ["32023R1804R(01)"] + CITING),
    "corrigendum_expressions": P + 'SELECT DISTINCT ?lang ?title ?mtype WHERE { ?w cdm:resource_legal_id_celex "32023R1804R(01)"%s . '
    '?e cdm:expression_belongs_to_work ?w ; cdm:expression_uses_language ?lang . OPTIONAL { ?e cdm:expression_title ?title } '
    'OPTIONAL { ?m cdm:manifestation_manifests_expression ?e ; cdm:manifestation_type ?mtype } } ORDER BY ?mtype\n' % S,
    "consolidations": P + 'SELECT DISTINCT ?base ?cons ?d WHERE { VALUES ?base {"32023R1804"%s "32014L0094"%s} '
    '?w cdm:resource_legal_id_celex ?base . ?c cdm:act_consolidated_consolidates_resource_legal ?w ; cdm:resource_legal_id_celex ?cons . '
    'OPTIONAL {?c cdm:work_date_document ?d} } ORDER BY ?cons\n' % (S, S),
}
EU_TEXTS = [("32023L2413", "eng"), ("32023L2661", "eng"), ("32024L1275", "eng"), ("32024R1679", "eng"),
            ("32023R1804R(01)", "ces"),  # the corrigendum exists only in Czech (P02)
            ("02023R1804-20230922", "eng"), ("02014L0094-20141117", "eng")]  # AFIR-003 retry
IT_ACTS = [("dlgs_5_2026", "2026-01-20", "26G00018", None), ("dlgs_199_2021", "2021-11-30", "21G00214", None),
           ("dlgs_187_2025", "2025-12-16", "25G00196", 1)]  # None = every article
WINDOWS = [("2021-12-11", "2022-12-10"), ("2022-12-11", "2023-12-10"), ("2023-12-11", "2024-12-10"),
           ("2024-12-11", "2025-12-10"), ("2025-12-11", "2026-12-03")]


class Blocked(Exception):
    pass


class Run:
    def __init__(self):
        self.stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.dir = RAW / self.stamp
        self.dir.mkdir(parents=True)  # raises if it exists: never overwrite a snapshot
        self.rows = []

    def save(self, name, body, **row):
        n = f"{len(self.rows):03d}_{name}"
        (self.dir / n).write_bytes(body)
        self.rows.append(dict(row, snapshot_file=f"{self.stamp}/{n}", sha256=hashlib.sha256(body).hexdigest(),
                              bytes=len(body), status="ok"))

    def get(self, name, url, kind, headers=None, data=None, ext=".bin"):
        t = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        body_txt = data.decode() if data else ""
        row = dict(source_url=url, method="POST" if data else "GET", request_body=body_txt, kind=kind, retrieved_at_utc=t)
        req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                body, code, ct = r.read(), r.status, r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            body, code, ct = e.read(), e.code, e.headers.get("Content-Type", "")
        except Exception as e:  # network error: record, no file
            self.rows.append(dict(row, snapshot_file="", http_status="", sha256="", bytes="", content_type="",
                                  status=f"failed: {e}"))
            time.sleep(1)
            return None, None
        time.sleep(1)
        if b"bloccata dai sistemi di protezione" in body[:3000] or b"Request Rejected" in body[:3000]:
            self.rows.append(dict(row, snapshot_file="", http_status=code, sha256="", bytes=len(body), content_type=ct,
                                  status="failed: blocked by the site"))
            raise Blocked(url)
        if code != 200 or not body:
            self.rows.append(dict(row, snapshot_file="", http_status=code, sha256="", bytes=len(body), content_type=ct,
                                  status=f"failed: HTTP {code}"))
            return code, None
        self.save(name + ext, body, **row, http_status=code, content_type=ct)
        return code, body

    def write_manifest(self):
        path = RAW / f"SNAPSHOT_MANIFEST_GR_{self.stamp}.csv"
        with path.open("x", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
            w.writeheader()
            w.writerows({c: r.get(c, "") for c in COLUMNS} for r in self.rows)
        print(path.name, len(self.rows), "rows,", sum(r["status"] != "ok" for r in self.rows), "failed")


def api(run, name, endpoint, payload, kind):
    return run.get(name, API + endpoint, kind, {"Content-Type": "application/json", "Accept": "application/json"},
                   json.dumps(payload, separators=(",", ":")).encode(), ".json")


def windows_retry(label):
    """Extra snapshots for update windows that answered HTTP 400 (limit 12 months / 7000 acts per request)."""
    run = Run()
    try:
        for a, b in RETRY_WINDOWS[label]:
            api(run, f"it_updated_{a}_{b}", "ricerca/aggiornati",
                {"dataInizioAggiornamento": f"{a}T00:00:00.000Z", "dataFineAggiornamento": f"{b}T23:59:59.000Z"}, "it_updated")
    finally:
        run.write_manifest()


RETRY_WINDOWS = {
    "windows-retry": [("2024-12-11", "2025-06-10"), ("2025-06-11", "2025-12-10")],  # run 20261203T162332Z
    # 2025-03-11..2025-06-10 exceeds 7000 acts (probe 16:24Z): smaller windows, run 3
    "windows-retry2": [("2024-12-11", "2025-03-10"), ("2025-03-11", "2025-04-10"), ("2025-04-11", "2025-05-10"),
                       ("2025-05-11", "2025-06-10")],
}


def main():
    if sys.argv[1:] and sys.argv[1] in RETRY_WINDOWS:
        return windows_retry(sys.argv[1])
    run = Run()
    try:
        for name, q in QUERIES.items():
            qb = q.encode()
            run.save(f"eu_sparql_{name}.rq", qb, source_url=SPARQL, method="", request_body="", kind="query",
                     retrieved_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), http_status="",
                     content_type="application/sparql-query")
            run.get(f"eu_sparql_{name}", SPARQL, "eu_metadata",
                    {"Accept": "text/csv", "Content-Type": "application/x-www-form-urlencoded"},
                    urllib.parse.urlencode({"query": q}).encode(), ".csv")
        for celex, lang in EU_TEXTS:
            run.get(f"eu_{re.sub(r'[^0-9A-Za-z-]', '_', celex)}_{lang}", CELLAR + urllib.parse.quote(celex),
                    "eu_consolidated_text" if celex[0] == "0" else "eu_text",
                    {"Accept": "application/xhtml+xml", "Accept-Language": lang}, ext=".xhtml")
        code, home = run.get("normattiva_opendata_home", "https://dati.normattiva.it/", "terms", ext=".html")
        bundle = re.search(rb'src="(main\.[0-9a-f]+\.js)"', home or b"")
        if bundle:  # the licence text ("Dati disponibili") is inside the site bundle
            run.get("normattiva_opendata_bundle", "https://dati.normattiva.it/" + bundle[1].decode(), "terms", ext=".js")
        for text in ("2023/1804", "AFIR"):
            api(run, "it_search_" + re.sub(r"\W", "_", text), "ricerca/semplice",
                {"testoRicerca": text, "orderType": "recente", "paginazione": {"paginaCorrente": 1, "numeroElementiPerPagina": 50}},
                "it_search")
        for a, b in WINDOWS:
            api(run, f"it_updated_{a}_{b}", "ricerca/aggiornati",
                {"dataInizioAggiornamento": f"{a}T00:00:00.000Z", "dataFineAggiornamento": f"{b}T23:59:59.000Z"}, "it_updated")
        for name, gu, code_red, only in IT_ACTS:
            art, misses = 1, 0
            while misses < 2 and art <= (only or 400):
                sub = 1
                while True:  # sub-articles (bis, ter, ...) until the first 404
                    status, _ = api(run, f"it_{name}_a{art}_s{sub}", "atto/dettaglio-atto",
                                    {"dataGU": gu, "codiceRedazionale": code_red, "idArticolo": art, "sottoArticolo": sub},
                                    "it_article")
                    if status != 200:
                        break
                    sub += 1
                misses = misses + 1 if sub == 1 else 0
                art += 1
    except Blocked as e:
        print("STOPPED at the first blocked answer:", e)
    finally:  # a crash must still leave a manifest for every stored file
        run.write_manifest()
    print(run.stamp)


if __name__ == "__main__":
    sys.exit(main())
