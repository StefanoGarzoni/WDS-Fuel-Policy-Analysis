"""S03: acquire (or verify offline) Normattiva snapshots for the D4 scope (Italian fuel-price measures).

usage:
  python acquire_policy_timeline.py acquire   # NEW snapshot raw/<UTC stamp>/ (network); never overwrites raw/
  python acquire_policy_timeline.py acquire-candidates [codice ...]   # NEW snapshot: candidate acts without stored articles,
                                                          # plus the named acts re-acquired in full (e.g. truncated by a network outage)
  python acquire_policy_timeline.py acquire-retry [--articles-only]   # NEW snapshot: articles whose request failed (non-404) and were never
                                                     # stored, with continuation probing, plus the L. 79/2022 lookup (PT-005)
  python acquire_policy_timeline.py lookup-l79   # NEW snapshot: exact type/number/year lookup of L. 79/2022 (PT-005)
  python acquire_policy_timeline.py acquire-gap-acts   # NEW snapshot: PT-012 D2 leads by exact lookup, L. 244/2007 art. 1
                                                       # again (PT-013), Allegato I probes for D.Lgs. 504/1995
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


def acquire_retry():
    """S03 gap recovery (PT-004, PT-007, PT-009, PT-005): re-request every article whose last request failed with a
    non-404 answer and was never stored later, probing on until two consecutive 404s (a failure counted as a miss may
    have cut the act short); articles already stored count as present and are not re-requested. Then look up
    L. 79/2022 (PT-005) and store its articles only if its title names a fuel/excise term (S05 P5 candidate rule)."""
    stored, failed = set(), {}
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        if "20261203T221645Z" in m.name:  # superseded snapshot (PT-003)
            continue
        for r in csv.DictReader(m.open(encoding="utf-8", newline="")):
            if r["kind"] != "it_article":
                continue
            b = json.loads(r["request_body"])
            k = (b["codiceRedazionale"], b["idArticolo"], b["sottoArticolo"])
            if r["status"] == "ok":
                stored.add(k)
            elif "404" not in r["status"]:
                failed[k] = b["dataGU"]
            else:  # a later 404 answers the earlier failure: the article does not exist
                failed.pop(k, None)
    todo = sorted(k for k in failed if k not in stored)
    print(len(todo), "failed articles never stored:", todo)
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    try:
        for code_red, art, sub in todo:
            gu, misses, first = failed[(code_red, art, sub)], 0, True
            while misses < 2 and art <= 400:
                if not first and (code_red, art, 1) in stored:  # already stored: present, not re-requested
                    misses, art = 0, art + 1
                    continue
                first, n = False, sub
                while True:
                    status, _ = run.get(f"retry_{code_red}_a{art}_s{n}", API + "atto/dettaglio-atto", "it_article",
                                        {"dataGU": gu, "codiceRedazionale": code_red, "idArticolo": art, "sottoArticolo": n})
                    if status != 200:
                        break
                    stored.add((code_red, art, n))
                    n += 1
                misses = misses + 1 if n == 1 else 0
                art, sub = art + 1, 1
        if "--articles-only" in sys.argv:  # PT-005 already resolved by lookup-l79; skip the lookup
            return
        target, page, pages = ("LEGGE", "79", "2022"), 1, 1
        hit = None
        # the text "legge 79 2022" matched 63,418 acts (orphan folder 20261204T100841Z, PT-010); this text is the title
        # L. 79/2022 is expected to carry (conversion of DL 36/2022); the hit is accepted only on type/number/year
        while page <= pages and page <= 3 and not hit:
            _, raw = run.get(f"lookup_legge_79_2022_p{page}", API + "ricerca/semplice", "it_lookup",
                             {"testoRicerca": "conversione decreto-legge 30 aprile 2022, n. 36", "orderType": "recente",
                              "paginazione": {"paginaCorrente": page, "numeroElementiPerPagina": 50}})
            if raw is None:
                break
            d = json.loads(raw)
            pages = d.get("numeroPagine") or 1
            hit = next((a for a in d.get("listaAtti") or [] if a  # the API can return null items
                        and (a["denominazioneAtto"], a["numeroProvvedimento"], a["annoProvvedimento"]) == target), None)
            page += 1
        terms = r"accis|imposta di fabbricazione|imposte di fabbricazione|oli minerali|prodotti petroliferi|carburant|benzina|gasolio|prezzi petroliferi"
        print("L. 79/2022:", "not found" if not hit else f'{hit["codiceRedazionale"]} {hit["dataGU"]} {hit["titoloAtto"].strip()}')
        if hit and re.search(terms, hit["titoloAtto"], re.I):
            articles(run, "LEGGE_79_2022", hit["dataGU"], hit["codiceRedazionale"])
    except Blocked as e:
        print("STOPPED, blocked:", e)
    finally:  # a crash must not leave stored files without a manifest (PT-010)
        run.write_manifest()


def lookup_l79():
    """PT-005: exact lookup of LEGGE 79/2022 via ricerca/avanzata (fields numeroProvvedimento, annoProvvedimento,
    denominazioneAtto, as sent by the dati.normattiva.it client, Category 2 snapshot 016_normattiva_opendata_bundle.js),
    plus the S02 probe text "rideterminazione delle aliquote di accisa" (never stored) to test the transcription
    hypothesis. Article 1 of the hit is stored as lookup evidence (kind it_lookup_article, not profiled); every article
    is stored as it_article only if the title or article 1 is in the S06 D4 scope (fuel AND excise term, or display duty)."""
    target, hit = ("LEGGE", "79", "2022"), None
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    key = lambda a: (a["denominazioneAtto"], a["numeroProvvedimento"], a["annoProvvedimento"])
    try:
        for i, body in enumerate([{"denominazioneAtto": "LEGGE", "numeroProvvedimento": "79", "annoProvvedimento": "2022"},
                                  {"numeroProvvedimento": "79", "annoProvvedimento": "2022"}]):
            _, raw = run.get(f"lookup_avanzata_legge_79_2022_v{i + 1}", API + "ricerca/avanzata", "it_lookup",
                             {**body, "orderType": "recente", "paginazione": {"paginaCorrente": 1, "numeroElementiPerPagina": 50}})
            if raw:
                d = json.loads(raw)
                print("avanzata", body, "->", d.get("numeroAttiTrovati", d.get("numeroPagine")),
                      [key(a) for a in d.get("listaAtti") or [] if a][:10])
                hit = hit or next((a for a in d.get("listaAtti") or [] if a and key(a) == target), None)
            if hit:
                break
        page, pages, s02 = 1, 1, set()
        while page <= pages:
            _, raw = run.get(f"lookup_s02probe_rideterminazione_p{page}", API + "ricerca/semplice", "it_lookup",
                             {"testoRicerca": "rideterminazione delle aliquote di accisa", "orderType": "recente",
                              "paginazione": {"paginaCorrente": page, "numeroElementiPerPagina": 50}})
            if raw is None:
                break
            d = json.loads(raw)
            pages = d.get("numeroPagine") or 1
            s02 |= {key(a) for a in d.get("listaAtti") or [] if a}
            page += 1
        print("S02 probe pages", pages, "acts", len(s02), "| LEGGE 79/2022 in it:", target in s02,
              "| LEGGE 79/2026 in it:", ("LEGGE", "79", "2026") in s02)
        if not hit:
            print("L. 79/2022: not found")
            return
        print("L. 79/2022:", hit["codiceRedazionale"], hit["dataGU"], hit["titoloAtto"].strip())
        _, raw = run.get("lookup_LEGGE_79_2022_a1_s1", API + "atto/dettaglio-atto", "it_lookup_article",
                         {"dataGU": hit["dataGU"], "codiceRedazionale": hit["codiceRedazionale"], "idArticolo": 1, "sottoArticolo": 1})
        text = re.sub(r"<[^>]+>", " ", (raw or b"").decode("utf-8", "replace"))
        fuel = r"carburant|benzina|gasolio|gpl|gas di petrolio liquefatt|gas naturale|oli minerali|prodotti petroliferi"
        excise = r"accis|imposta di fabbricazione|imposte di fabbricazione|prezzo medio|prezzi medi"
        scope = {k: bool(re.search(fuel, s, re.I) and re.search(excise, s, re.I))
                 for k, s in (("title", hit["titoloAtto"]), ("article1", text))}
        print("D4 scope (fuel AND excise/display term):", scope)
        if any(scope.values()):
            articles(run, "LEGGE_79_2022", hit["dataGU"], hit["codiceRedazionale"])
    except Blocked as e:
        print("STOPPED, blocked:", e)
    finally:  # a crash must not leave stored files without a manifest (PT-010)
        run.write_manifest()


# PT-012 D2 review leads (s08_mase_excise_gap_review.csv), admitted by the S02 addendum of 2026-12-04
GAP_ACTS = [("DECRETO-LEGGE", "201", "2011"), ("DECRETO-LEGGE", "262", "2006"), ("DECRETO LEGISLATIVO", "26", "2007"),
            ("DECRETO-LEGGE", "16", "2005"), ("DECRETO-LEGGE", "74", "2012"), ("LEGGE", "9", "2014"),
            ("LEGGE", "190", "2014"), ("LEGGE", "549", "1995"), ("LEGGE", "350", "2003"), ("DECRETO-LEGGE", "355", "2003")]


def acquire_gap_acts():
    """S03 for PT-012/PT-013: exact ricerca/avanzata lookups (lookup-l79 method) of GAP_ACTS, every article of each
    hit; L. 244/2007 art. 1 again plus parameter probes (stored at comma 100, PT-013); probes for Allegato I of
    D.Lgs. 504/1995 (kind it_probe, not profiled). Request bodies of the probes are guesses: the API documentation
    is not stored, so unknown fields may be ignored by the server; the answers are kept as evidence either way."""
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    key = lambda a: (a["denominazioneAtto"], a["numeroProvvedimento"], a["annoProvvedimento"])
    try:
        for act in GAP_ACTS:
            name = slug("_".join(act))
            _, raw = run.get(f"lookup_{name}", API + "ricerca/avanzata", "it_lookup",
                             {"denominazioneAtto": act[0], "numeroProvvedimento": act[1], "annoProvvedimento": act[2],
                              "orderType": "recente", "paginazione": {"paginaCorrente": 1, "numeroElementiPerPagina": 50}})
            hit = next((a for a in (json.loads(raw).get("listaAtti") or []) if a and key(a) == act), None) if raw else None
            print(act, "->", "not found" if not hit else f'{hit["codiceRedazionale"]} {hit["dataGU"]} {hit["titoloAtto"].strip()[:90]}')
            if hit:
                articles(run, name, hit["dataGU"], hit["codiceRedazionale"])
        base = {"dataGU": "2007-12-28", "codiceRedazionale": "007G0264", "idArticolo": 1, "sottoArticolo": 1}
        run.get("act_LEGGE_244_2007_a1_s1", API + "atto/dettaglio-atto", "it_article", base)
        for i, extra in enumerate([{"sottoArticolo1": 1}, {"progressivo": 1}, {"versione": 1}], 1):
            run.get(f"probe_LEGGE_244_2007_a1_v{i}", API + "atto/dettaglio-atto", "it_probe", {**base, **extra})
        tud = {"dataGU": "1995-11-29", "codiceRedazionale": "095G0523"}
        for i, extra in enumerate([{}, {"idArticolo": 0, "sottoArticolo": 1}, {"idArticolo": 0, "sottoArticolo": 2},
                                   {"idArticolo": 1, "sottoArticolo": 1, "allegato": "I"}], 1):
            run.get(f"probe_DLGS_504_1995_allegato_v{i}", API + "atto/dettaglio-atto", "it_probe", {**tud, **extra})
        _, raw = run.get("probe_search_allegato_I_504_1995", API + "ricerca/semplice", "it_probe",
                         {"testoRicerca": "allegato I decreto legislativo 26 ottobre 1995, n. 504", "orderType": "recente",
                          "paginazione": {"paginaCorrente": 1, "numeroElementiPerPagina": 50}})
    except Blocked as e:
        print("STOPPED, blocked:", e)
    finally:  # a crash must not leave stored files without a manifest (PT-010)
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
    {"acquire": acquire, "acquire-candidates": acquire_candidates, "acquire-retry": acquire_retry, "lookup-l79": lookup_l79, "acquire-gap-acts": acquire_gap_acts, "verify": lambda: sys.exit(1 if verify() else 0)}[sys.argv[1]]()
