"""S04: profile the stored Normattiva snapshot (offline). No database write.

usage: python -I profile_policy_timeline.py
Writes processed/s04_article_profile.csv (one row per stored article) and processed/s04_search_hits.csv (one row
per distinct act in the search lists). Fuel terms are a screening aid for S05, not a scope decision.
"""
import csv, hashlib, html, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, PROC = HERE / "raw", HERE / "processed"
SKIP = {"SNAPSHOT_MANIFEST_20261203T221645Z.csv"}  # PT-003: incomplete snapshot, superseded and not profiled
FUEL = ["accisa", "accise", "aliquot", "benzina", "gasolio", "gpl", "gas naturale", "prezzo medio", "cartello",
        "carburant", "imposta di fabbricazione"]


def ymd(s):
    s = str(s or "")
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if re.fullmatch(r"\d{8}", s) and s != "99999999" else ""


def main():
    rows = [r for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")) if m.name not in SKIP
            for r in csv.DictReader(m.open(encoding="utf-8", newline="")) if r["status"] == "ok"]
    arts, hits = [], {}
    for r in rows:
        b = (RAW / r["snapshot_file"]).read_bytes()
        assert hashlib.sha256(b).hexdigest() == r["sha256"], r["snapshot_file"]
        if r["kind"] == "it_search":
            req = json.loads(r["request_body"])
            for a in json.loads(b)["listaAtti"] or []:
                h = hits.setdefault(a["codiceRedazionale"], dict(
                    codice_redazionale=a["codiceRedazionale"], act_type=a["denominazioneAtto"],
                    act_number=a["numeroProvvedimento"], act_date=a["dataEmanazione"][:10], gu_date=a["dataGU"],
                    gu_number=a["numeroGU"], title=re.sub(r"\s+", " ", a["titoloAtto"]).strip("[] "), searches=set()))
                h["searches"].add(req["testoRicerca"])
        elif r["kind"] == "it_article":
            req, a = json.loads(r["request_body"]), json.loads(b)["data"]["atto"]
            text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", a["articoloHtml"] or ""))).strip()
            low = text.lower()
            arts.append(dict(
                codice_redazionale=req["codiceRedazionale"], act_title=a["titolo"], act_type=a["tipoProvvedimentoDescrizione"],
                act_date=f'{a["annoProvvedimento"]:04d}-{a["meseProvvedimento"]:02d}-{a["giornoProvvedimento"]:02d}',
                gu_date=f'{a["annoGU"]:04d}-{a["meseGU"]:02d}-{a["giornoGU"]:02d}', gu_number=a["numeroGU"],
                id_articolo=req["idArticolo"], sotto_articolo=req["sottoArticolo"],
                in_force_from=ymd(a["articoloDataInizioVigenza"]), in_force_to=ymd(a["articoloDataFineVigenza"]),
                text_chars=len(text), fuel_terms=";".join(k for k in FUEL if k in low),
                snapshot_file=r["snapshot_file"], sha256=r["sha256"]))
    latest = {}  # an article re-acquired in a later snapshot (e.g. 008G0132 after the DNS outage) keeps the latest copy
    for a in arts:
        latest[(a["codice_redazionale"], a["id_articolo"], a["sotto_articolo"])] = a
    print(f"duplicate article copies superseded by a later snapshot: {len(arts) - len(latest)}")
    arts = list(latest.values())
    assert arts and hits
    assert len({(a["codice_redazionale"], a["id_articolo"], a["sotto_articolo"]) for a in arts}) == len(arts), "unique article key"
    assert all(a["gu_date"] >= a["act_date"] for a in arts), "GU publication never precedes the act date"
    PROC.mkdir(exist_ok=True)
    with (PROC / "s04_article_profile.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(arts[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(arts)
    hl = sorted(({**h, "searches": ";".join(sorted(h["searches"]))} for h in hits.values()), key=lambda h: (h["gu_date"], h["codice_redazionale"]))
    with (PROC / "s04_search_hits.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(hl[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(hl)
    acts = {a["codice_redazionale"] for a in arts}
    print(f"articles {len(arts)} of {len(acts)} acts; with fuel terms {sum(bool(a['fuel_terms']) for a in arts)};"
          f" in-force-from filled {sum(bool(a['in_force_from']) for a in arts)}; empty text {sum(a['text_chars'] == 0 for a in arts)}")
    print(f"search hits: {len(hl)} distinct acts, GU dates {hl[0]['gu_date']} to {hl[-1]['gu_date']};"
          f" from 1970 on {sum(h['gu_date'] >= '1970-01-01' for h in hl)}")
    types = {}
    for h in hl:
        types[h["act_type"]] = types.get(h["act_type"], 0) + 1
    print("hit types:", types)


if __name__ == "__main__":
    main()
