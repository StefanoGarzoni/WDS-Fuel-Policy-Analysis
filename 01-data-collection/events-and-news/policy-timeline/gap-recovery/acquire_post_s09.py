"""Post-S09 P02/P04 (PT-G1, PT-G3, PT-G7): one Normattiva batch with the v1 method, into gap-recovery/raw/.

usage:
  python -I acquire_post_s09.py acts      # NEW snapshot A: Normattiva legal notice; the 4 fixed Open Data searches again
                                          # (PT-G7) and every article of each new title-candidate act; the Normattiva act
                                          # page of every acquired act (v1 s05_act_checks.csv) and of the PT-G1 leads
  python -I acquire_post_s09.py articles  # NEW snapshot B, from the act pages stored in A: (1) later segments
                                          # (art.progressivo >= 2) of every article split by the site, current version
                                          # (PT-013 class, PT-G1); (2) version 1 of every article of the 99 PT-017 events
                                          # (PT-G3, after a one-request probe); (3) the annex pages of D.Lgs. 504/1995
                                          # linked from the act page (PT-001 lead); (4) every article of the PT-G1 lead DL 145/2013
  python -I acquire_post_s09.py articles_retry  # NEW snapshot: only the article URLs with a space (sent as %20)
  python -I acquire_post_s09.py segments_v1     # NEW snapshot: version 1 of the new in-scope later segments listed in
                                                # gr_article_screen.csv (run build_post_s09.py first)
  python -I acquire_post_s09.py verify    # offline: v1 verify on gap-recovery/raw

The v1 module acquire_policy_timeline.py is imported unchanged; only RAW is pointed at gap-recovery/raw, so the
certified raw/ folder stays untouched and the v1 profiler never reads these snapshots. Method as v1 and as the
Category 2 Normattiva acquisitions (S02 row "Normattiva act pages", selected): plain HTTP, user agent
research-data-collector, 1 s spacing, stop at the first blocked answer (HTTP 403/409, "Request Rejected").
No Gazzetta Ufficiale or ADM request (D6). Texts are Normattiva consolidated texts, not authentic.
"""
import csv, html, http.cookiejar, json, re, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DS = HERE.parent
sys.path.insert(0, str(DS))
import acquire_policy_timeline as v1  # noqa: E402

V1_RAW = v1.RAW
v1.RAW = HERE / "raw"
SITE = "https://www.normattiva.it"
ACT_PAGE = SITE + "/atto/caricaDettaglioAtto?atto.dataPubblicazioneGazzetta={gu}&atto.codiceRedazionale={code}"
TITLE_TERMS = r"accis|imposta di fabbricazione|imposte di fabbricazione|oli minerali|prodotti petroliferi|carburant|benzina|gasolio|prezzi petroliferi"
# PT-G1 lead not acquired in v1: DL 145/2013, converted by L. 9/2014 (lead for 2014-03); found by exact lookup
LEAD_ACTS = [("DECRETO-LEGGE", "145", "2013")]
LEADS = {}  # codice -> GU date, filled by the lookup in `acts` and re-read from the stored lookup in `articles`


class Referer(urllib.request.BaseHandler):
    """Session as in the Category 2 Normattiva acquisitions (environmental-regulations, ev-incentives): the site serves
    caricaArticolo only inside the session opened by the act page, with that page as Referer. A first run without the
    session got no article (2026-12-05, two empty folders removed, see README)."""
    ref = None

    def http_request(self, req):
        if self.ref and not req.has_header("Referer"):
            req.add_unredirected_header("Referer", self.ref)
        return req

    https_request = http_request


def session():
    urllib.request.install_opener(urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()), Referer()))


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def v1_csv(name):
    return list(csv.DictReader((DS / "processed" / name).open(encoding="utf-8")))


def acts():
    v1.RAW.mkdir(exist_ok=True)
    run = v1.Run(stamp())
    known = {h["codice_redazionale"] for h in v1_csv("s04_search_hits.csv")}
    try:
        run.get("normattiva_legal_notice", SITE + "/staticPage/legal", "terms", ext=".html")
        new = {}
        for text in v1.SEARCHES:  # PT-G7: same 4 fixed searches as v1 acquire()
            page, pages = 1, 1
            while page <= pages:
                _, raw = run.get(f"search_{v1.slug(text)}_p{page}", v1.API + "ricerca/semplice", "it_search",
                                 {"testoRicerca": text, "orderType": "recente",
                                  "paginazione": {"paginaCorrente": page, "numeroElementiPerPagina": 50}})
                if raw is None:
                    break
                d = json.loads(raw)
                pages = d.get("numeroPagine") or 1
                for a in d.get("listaAtti") or []:
                    if a and a["codiceRedazionale"] not in known and a["dataGU"] >= "1970-01-01" and re.search(TITLE_TERMS, a["titoloAtto"], re.I):
                        new.setdefault(a["codiceRedazionale"], a)
                page += 1
        print("new title-candidate acts:", [(c, a["dataGU"], a["titoloAtto"].strip()[:80]) for c, a in new.items()])
        for c, a in new.items():
            v1.articles(run, v1.slug(f'{a["denominazioneAtto"]}_{a["numeroProvvedimento"]}_{a["annoProvvedimento"]}'), a["dataGU"], c)
        key = lambda a: (a["denominazioneAtto"], a["numeroProvvedimento"], a["annoProvvedimento"])
        for act in LEAD_ACTS:  # v1 acquire-gap-acts lookup method (ricerca/avanzata by type/number/year)
            _, raw = run.get(f"lookup_{v1.slug('_'.join(act))}", v1.API + "ricerca/avanzata", "it_lookup",
                             {"denominazioneAtto": act[0], "numeroProvvedimento": act[1], "annoProvvedimento": act[2],
                              "orderType": "recente", "paginazione": {"paginaCorrente": 1, "numeroElementiPerPagina": 50}})
            hit = next((a for a in (json.loads(raw).get("listaAtti") or []) if a and key(a) == act), None) if raw else None
            print(act, "->", hit and (hit["codiceRedazionale"], hit["dataGU"], hit["titoloAtto"].strip()[:80]))
            if hit:
                LEADS[hit["codiceRedazionale"]] = hit["dataGU"]
        pages = {r["codice_redazionale"]: r["gu_date"] for r in v1_csv("s05_act_checks.csv")} | LEADS
        pages |= {c: a["dataGU"] for c, a in new.items()}
        for code, gu in sorted(pages.items()):
            run.get(f"web_act_{code}", ACT_PAGE.format(gu=gu, code=code), "it_web_act", ext=".html")
    except v1.Blocked as e:
        print("STOPPED, blocked:", e)
    finally:
        run.write_manifest()


def links(page):
    """Article/annex links of a stored act page: dict of the caricaArticolo query fields (art.* keys) + href."""
    for href in re.findall(r"showArticle\('(/atto/caricaArticolo\?[^']+)'", page):
        href = html.unescape(href)
        q = dict(re.findall(r"art\.(\w+)=([^&]*)", href))
        # some act pages print the GU date with a time ("2001-12-29 00:00:00.0"); the space is sent as %20, as in the
        # site's own data-href links (first run 20261205T153323Z: 17 such URLs rejected locally, never sent)
        yield {**q, "href": SITE + re.sub(r"&$", "", href).replace(" ", "%20")}


def stored(kind):
    for m in sorted(v1.RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        for r in csv.DictReader(m.open(encoding="utf-8", newline="")):
            if r["status"] == "ok" and r["kind"] == kind:
                yield r


def articles(retry=False):
    for r in stored("it_lookup"):
        for a in json.loads((v1.RAW / r["snapshot_file"]).read_bytes()).get("listaAtti") or []:
            if a and (a["denominazioneAtto"], a["numeroProvvedimento"], a["annoProvvedimento"]) in LEAD_ACTS:
                LEADS[a["codiceRedazionale"]] = a["dataGU"]
    pages = {}
    for r in stored("it_web_act"):
        code = re.search(r"codiceRedazionale=(\w+)", r["source_url"])[1]
        pages[code] = list(links((v1.RAW / r["snapshot_file"]).read_bytes().decode("utf-8", "replace")))
    excluded = {(e.split(":")[1], e.split(":")[2]) for e in (x["event_code"] for x in v1_csv("s09_certified_rows.csv") if x["certified"] == "no")}
    todo = {}  # href -> (name, kind)

    def add(l, kind, tag):
        name = f'{tag}_{l["codiceRedazionale"]}_a{l["idArticolo"]}_s{l["idSottoArticolo"]}_v{l["versione"]}_p{l["progressivo"]}_f{l["flagTipoArticolo"]}_g{l.get("idGruppo", "")}'
        todo.setdefault(l["href"], (name, kind))

    for code, ls in pages.items():
        arts = [l for l in ls if l.get("flagTipoArticolo") == "0"]
        cur = {}
        for l in arts:
            k = (l["idArticolo"], l["idSottoArticolo"])
            cur[k] = max(cur.get(k, 0), int(l["versione"]))
        for l in arts:
            k = (l["idArticolo"], l["idSottoArticolo"])
            segmented = any(int(x["progressivo"]) >= 2 for x in arts if (x["idArticolo"], x["idSottoArticolo"], x["versione"]) == (*k, str(cur[k])))
            if int(l["versione"]) == cur[k] and (segmented or code in LEADS):
                add(l, "it_web_article", "cur")  # (1) all segments of split articles; (4) every article of a PT-G1 lead
            if f'{l["idArticolo"]}.{l["idSottoArticolo"]}' in {a for c, a in excluded if c == code} and int(l["versione"]) == cur[k]:
                # (2) PT-G3: the act page links only the current version; version 1 is requested with the same fields
                # and art.versione=1 (the one-request probe below shows whether the site serves it)
                add({**l, "versione": "1", "href": l["href"].replace(f'art.versione={l["versione"]}&', "art.versione=1&")},
                    "it_web_article_v1", "v1")
        if code == "095G0523":  # (3) Allegato I and the other annexes of D.Lgs. 504/1995, every version
            for l in ls:
                if l.get("flagTipoArticolo") not in (None, "0"):
                    add(l, "it_web_annex", "annex")
    if retry:  # only the URLs that the previous run rejected locally (a space in the URL); probe already done there
        todo = {h: v for h, v in todo.items() if "%20" in h}
    print({k: sum(v[1] == k for v in todo.values()) for k in ("it_web_article", "it_web_article_v1", "it_web_annex")})
    session()
    acturl = {re.search(r"codiceRedazionale=(\w+)", r["source_url"])[1]: r["source_url"] for r in stored("it_web_act")}
    run = v1.Run(stamp())
    opened = set()

    def open_act(code):  # act page in this session (stored again: it is the page the article requests follow)
        if code not in opened:
            opened.add(code)
            Referer.ref = None
            run.get(f"web_act_session_{code}", acturl[code], "it_web_act_session", ext=".html")
            Referer.ref = acturl[code]

    try:
        probe = None if retry else next((h for h, (n, k) in todo.items() if k == "it_web_article_v1" and "_22G00032_a1_" in n), None)
        if probe:  # PT-G3 one-request probe first: stop the v1 group if the site serves no original version
            name, kind = todo.pop(probe)
            open_act("22G00032")
            _, body = run.get(name, probe, kind, ext=".html")
            if not body or b"bodyTesto" not in body:
                print("PT-G3 probe: no article text served for version 1; v1 group skipped")
                todo = {h: v for h, v in todo.items() if v[1] != "it_web_article_v1"}
        for href, (name, kind) in todo.items():
            open_act(re.search(r"codiceRedazionale=(\w+)", href)[1])
            run.get(name, href, kind, ext=".html")
        for r in list(run.rows):  # update notes of each annex version stored (amending acts with dates)
            if r["kind"] == "it_web_annex" and r["status"] == "ok":
                page = (v1.RAW / r["snapshot_file"]).read_bytes().decode("utf-8", "replace")
                n = re.search(r'data-href="(/do/atto/vediAggiornamentiAllArticolo[^"]+)"', page)
                if n:
                    Referer.ref = acturl["095G0523"]
                    run.get(Path(r["snapshot_file"]).stem.split("_", 1)[1] + "_updates", SITE + html.unescape(n[1]), "it_web_annex_updates", ext=".html")
    except v1.Blocked as e:
        print("STOPPED, blocked:", e)
    finally:
        run.write_manifest()


def segments_v1():
    """PT-G1 follow-up: version 1 of the later segments that build_post_s09.py found in scope only in the current text
    (gr_article_screen.csv: segment_current, new_event yes, PT-017 fail). Same session and URL as the current segment,
    with art.versione=1, the request form the PT-G3 probe proved."""
    session()
    acturl = {re.search(r"codiceRedazionale=(\w+)", r["source_url"])[1]: r["source_url"] for r in stored("it_web_act")}
    cur = {}
    for r in stored("it_web_article"):
        q = dict(re.findall(r"art\.(\w+)=([^&]*)", r["source_url"]))
        cur[f'IT:{q["codiceRedazionale"]}:{q["idArticolo"]}.{q["idSottoArticolo"]}:p{q["progressivo"]}'] = r["source_url"]
    want = [s["event_code"] for s in csv.DictReader((HERE / "gr_article_screen.csv").open(encoding="utf-8"))
            if s["kind"] == "segment_current" and s["new_event"] == "yes" and s["pt017_test"].startswith("fail")]
    print("segments:", want)
    run = v1.Run(stamp())
    try:
        for code in want:
            c, art, seg = code.split(":")[1], code.split(":")[2], code.split(":")[3]
            Referer.ref = None
            run.get(f"web_act_session_{c}", acturl[c], "it_web_act_session", ext=".html")
            Referer.ref = acturl[c]
            url = re.sub(r"art\.versione=\d+&", "art.versione=1&", cur[code])
            run.get(f"segv1_{c}_a{art}_{seg}", url, "it_web_segment_v1", ext=".html")
    except v1.Blocked as e:
        print("STOPPED, blocked:", e)
    finally:
        run.write_manifest()


if __name__ == "__main__":
    {"acts": acts, "articles": articles, "articles_retry": lambda: articles(retry=True), "segments_v1": segments_v1, "verify": lambda: sys.exit(1 if v1.verify() else 0)}[sys.argv[1]]()
