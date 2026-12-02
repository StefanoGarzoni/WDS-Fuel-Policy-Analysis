"""S03: snapshot the official texts of the ev-tax-benefits subset (stdlib only).

IT: Normattiva act pages, every version of the selected articles and their amendment notes;
    Piemonte: regional gazette PDF (l.r. 31/2015) and the Arianna consolidated text (l.r. 23/2003).
DE: gesetze-im-internet.de KraftStG XML archive and § 3d page.
ES: BOE consolidated-legislation API, article 95 of RDL 2/2004 with all its versions.
Known access blocks (see S02) are requested once and recorded, never bypassed.
Existing files in raw/ are never touched: each run writes raw/<UTC stamp>/.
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
NIR = "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:"
# (urn, article id, versions expected) — every version is kept
PROVISIONS = [("decreto.del.presidente.della.repubblica:1953-02-05;39", 20, 3), ("legge:1997-12-27;449", 17, 6)]
FILES = [
    ("it_pie_lr31_2015_bu", "https://www.regione.piemonte.it/governo/bollettino/abbonati/2015/corrente/attach/l201531_auto.pdf"),
    ("it_pie_lr23_2003_arianna", "http://arianna.cr.piemonte.it/iterlegcoordweb/dettaglioLegge.do?urnLegge=urn:nir:regione.piemonte:legge:2003-09-23;23"),
    ("de_kraftstg_xml", "https://www.gesetze-im-internet.de/kraftstg/xml.zip"),
    ("de_kraftstg_3d", "https://www.gesetze-im-internet.de/kraftstg/__3d.html"),
    ("es_rdl2_2004_a95", "https://www.boe.es/datosabiertos/api/legislacion-consolidada/id/BOE-A-2004-4214/texto/bloque/a95"),
    ("terms_normattiva", "https://www.normattiva.it/staticPage/legal"),
    ("terms_normattiva_robots", "https://www.normattiva.it/robots.txt"),
    ("terms_arianna", "http://arianna.cr.piemonte.it/iterlegcoordweb/note_legali.do"),
    ("terms_arianna_robots", "http://arianna.cr.piemonte.it/robots.txt"),
    ("terms_gii", "https://www.gesetze-im-internet.de/hinweise.html"),
    ("terms_gii_robots", "https://www.gesetze-im-internet.de/robots.txt"),
    ("terms_boe", "https://www.boe.es/informacion/aviso_legal/index.php"),
]
# Requested once to document the block (S02); a failure here is expected, not an error.
BLOCKED = [
    ("fr_legifrance_cibs_l421", "https://www.legifrance.gouv.fr/codes/section_lc/LEGITEXT000044595989/LEGISCTA000044598810/"),
    ("it_lom_normelombardia_lr10_2003", "https://normelombardia.consiglio.regione.lombardia.it/NormeLombardia/Accessibile/main.aspx?view=showdoc&iddoc=lr002003071400010"),
    ("de_bgbl_2025_342", "https://www.recht.bund.de/bgbl/1/2025/342/VO.html"),
]
# Round 2 (S09-v2 extension). Arianna point-in-time versions are discovered from the timeline of a fresh copy
# of the l.r. 23/2003 page; Trento's code serves the consolidated text through the page's own POST endpoint.
ARIANNA = "http://arianna.cr.piemonte.it/iterlegcoordweb/"
ARIANNA_LR23 = ARIANNA + "dettaglioLegge.do?urnLegge=urn:nir:regione.piemonte:legge:2003-09-23;23"
TN_TEXT = "https://www.consiglio.provincia.tn.it/_layouts/15/DetailControl/CodiceProvinciale_response.aspx"
ROUND2_FILES = [
    ("it_vda_lr16_2019_storico", "https://www.consiglio.vda.it/app/leggieregolamenti/dettaglio?pk_lr=9241&versione=S"),
    ("it_vda_lr28_2023_vigente", "https://www.consiglio.vda.it/app/leggieregolamenti/dettaglio?pk_lr=10862&versione=V"),
    ("it_vda_lr28_2023_storico", "https://www.consiglio.vda.it/app/leggieregolamenti/dettaglio?pk_lr=10862&versione=S"),
    ("it_lom_circolare_4_2025", "https://www.regione.lombardia.it/content/dam/rl/canali-tematici-servizi/02-bollo-auto-e-tributi-regionali/01-tassa-automobilistica---bollo-auto/red-bollo-auto-tutto-quello-da-sapere/allegati/Circolare_4_2025.pdf"),
    ("es_rdl2_2004_metadatos", "https://www.boe.es/datosabiertos/api/legislacion-consolidada/id/BOE-A-2004-4214/metadatos"),
    ("terms_vda_robots", "https://www.consiglio.vda.it/robots.txt"),
    ("terms_tn", "https://www.consiglio.provincia.tn.it/Util/Pages/Note-legali.aspx"),
    ("terms_tn_robots", "https://www.consiglio.provincia.tn.it/robots.txt"),
    ("terms_lom_robots", "https://www.regione.lombardia.it/robots.txt"),
    ("terms_bz_robots", "https://lexbrowser.provinz.bz.it/robots.txt"),
]
ROUND2_POST = [("it_tn_lp10_1998_testo", TN_TEXT, "id=832&tipoContenuto=ultimotesto",
                "https://www.consiglio.provincia.tn.it/leggi-e-archivi/codice-provinciale/Pages/legge.aspx?uid=832")]
SUFFIX = {"text/html": ".html", "application/xml": ".xml", "text/xml": ".xml", "application/pdf": ".pdf",
          "application/zip": ".zip", "text/plain": ".txt"}


class Run:
    def __init__(self):
        self.stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.out = RAW / self.stamp
        self.out.mkdir(parents=True)
        self.rows = []
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def get(self, name, url, kind, ref="", expect_block=False, data=None):
        retrieved = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        row = {"snapshot_file": "", "source_url": url + (f" [POST {data}]" if data else ""), "kind": kind,
               "linked_from": ref, "retrieved_at_utc": retrieved,
               "sha256": "", "bytes": "", "content_type": "", "status": ""}
        self.rows.append(row)
        headers = {"User-Agent": "research-data-collector", "Accept": "application/xml" if "/datosabiertos/" in url else "*/*"}
        if ref:
            headers["Referer"] = ref
        try:
            body_in = data.encode() if data else None
            if data:
                headers["Content-Type"] = "application/x-www-form-urlencoded"
            with self.opener.open(urllib.request.Request(url, data=body_in, headers=headers), timeout=300) as r:
                body, ctype = r.read(), r.headers.get_content_type()
            if not body or b"Request Rejected" in body[:2000]:
                raise ValueError("rejected or empty response")
            if url.endswith(".pdf") and not body.startswith(b"%PDF"):
                raise ValueError("response is not a PDF")
        except Exception as error:
            row["status"] = ("blocked: " if expect_block else "failed: ") + str(error)[:180]
            print(row["status"], url)
            time.sleep(1)
            return ""
        filename = name + SUFFIX.get(ctype, ".bin")
        with open(self.out / filename, "xb") as handle:
            handle.write(body)
        row.update(snapshot_file=f"{self.stamp}/{filename}", sha256=hashlib.sha256(body).hexdigest(),
                   bytes=len(body), content_type=ctype, status="ok")
        time.sleep(1)
        return body.decode("utf-8", "replace")


def slug(urn):
    kind, rest = urn.split(":", 1)
    date, number = rest.split(";")
    return f"it_{''.join(w[0] for w in kind.split('.')).upper()}_{number}_{date[:4]}"


def arianna_versions(page):
    """(label, urn link, 'dal dd/mm/yyyy al dd/mm/yyyy') for every l.r. 23/2003 version in the page timeline."""
    found = re.findall(r'"nota":"([^"]+)",\s*"urn":"\./(dettaglioLegge\.do\?urnLegge=urn:nir:regione\.piemonte:legge:'
                       r'2003-09-23;23@[0-9-]+)"[^}]*?"label":"(V\d+)"', page)
    return [(label, link, note) for note, link, label in found]


def write_manifest(run):
    manifest = RAW / f"SNAPSHOT_MANIFEST_{run.stamp}.csv"
    with manifest.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=run.rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(run.rows)
    failed = [r for r in run.rows if r["status"].startswith("failed")]
    print(f"{manifest.name}: {sum(r['status'] == 'ok' for r in run.rows)} saved, "
          f"{sum(r['status'].startswith('blocked') for r in run.rows)} documented blocks, {len(failed)} failed")
    return 1 if failed else 0


def round2():
    """S09-v2 extension: Valle d'Aosta, Trento, Piemonte version history, BOE metadata; blocks re-checked."""
    run = Run()
    page = run.get("it_pie_lr23_2003_arianna_r2", ARIANNA_LR23, "text")
    versions = arianna_versions(page)
    if not versions:
        run.rows.append(dict(run.rows[-1], snapshot_file="", sha256="", bytes="", content_type="",
                             status="failed: no Arianna timeline versions found"))
    for label, link, _ in versions:
        run.get(f"it_pie_lr23_2003_arianna_{label}", ARIANNA + link, "it_regional_version", ref=ARIANNA_LR23)
    for name, url in ROUND2_FILES:
        run.get(name, url, "terms" if name.startswith("terms") else "text")
    for name, url, data, ref in ROUND2_POST:
        run.get(name, url, "text", ref=ref, data=data)
    for name, url in BLOCKED:
        run.get(name + "_r2", url, "access_check", expect_block=True)
    return write_manifest(run)


def main():
    if sys.argv[1:] == ["--round2"]:
        return round2()
    run = Run()
    for urn, art, expected in PROVISIONS:
        act = run.get(slug(urn) + "_act", NIR + urn, "it_act")
        links = {}
        for link in re.findall(r"showArticle\('([^']+)'", act):
            link = html.unescape(link)
            q = dict(urllib.parse.parse_qsl(link.split("?", 1)[1]))
            if q.get("art.idArticolo") == str(art) and q.get("art.progressivo") == "0":
                links.setdefault(int(q["art.versione"]), link)
        if sorted(links) != list(range(1, expected + 1)):
            run.rows.append(dict(run.rows[-1], snapshot_file="", sha256="", bytes="", content_type="",
                                 kind="it_article", status=f"failed: versions found {sorted(links)}, expected 1..{expected}"))
        for v in sorted(links):
            base = f"{slug(urn)}_art{art}_v{v}"
            page = run.get(base, "https://www.normattiva.it" + links[v], "it_article", ref=NIR + urn)
            notes = re.search(r'data-href="(/do/atto/vediAggiornamentiAllArticolo[^"]+)"', page)
            if notes:
                run.get(base + "_updates", "https://www.normattiva.it" + html.unescape(notes[1]), "it_article_updates", ref=NIR + urn)
    for name, url in FILES:
        run.get(name, url, "terms" if name.startswith("terms") else "text")
    for name, url in BLOCKED:
        run.get(name, url, "access_check", expect_block=True)
    return write_manifest(run)


if __name__ == "__main__":
    sys.exit(main())
