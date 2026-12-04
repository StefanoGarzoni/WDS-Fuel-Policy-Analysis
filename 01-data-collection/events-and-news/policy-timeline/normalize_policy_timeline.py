"""S06: normalized, SQL-ready exports (offline). No correction is applied.

usage: python -I normalize_policy_timeline.py
Inputs: processed/s04_article_profile.csv, processed/s05_act_checks.csv, raw snapshots.
Writes processed/policy_events.csv (049 columns, one row per in-scope article), processed/fuel_excise_rates.csv
(rate phrases as printed), processed/s06_article_screen.csv (every article with its scope decision and reason).
Scope rule (S01/D4): an article is in scope when it names a fuel AND an excise term or an average-price display duty. Category 2
acts are excluded unless the article is a fuel-excise provision (S01 overlap rule); none overlaps (S05 P4).
"""
import csv, html, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, PROC = HERE / "raw", HERE / "processed"
SID = "EVENTS_AND_NEWS__POLICY_TIMELINE"
URN = {"LEGGE": "legge", "DECRETO-LEGGE": "decreto.legge", "DECRETO LEGISLATIVO": "decreto.legislativo",
       "DECRETO DEL PRESIDENTE DELLA REPUBBLICA": "decreto.del.presidente.della.repubblica"}
FUEL = r"benzin|gasolio|gas di petrolio liquefatt|\bgpl\b|gas naturale|metano|carburant|oli minerali|prodotti petroliferi"
EXCISE = r"accis|imposta di fabbricazione|imposte di fabbricazione"
DISPLAY = r"(?:prezzo medio|prezzi medi).{0,400}(?:cartell|espo[sn])|(?:cartell|espo[sn]).{0,400}(?:prezzo medio|prezzi medi)"
NON_ROAD = r"riscaldamento|agricol|aviazione|aeromobil|navigazione|forze armate|combustione"
RATE = (r"((?:euro|lire|L\.)\s*[\d.]+(?:,\d+)?|[\d.]+(?:,\d+)?\s*(?:euro|lire))\s+(?:per|al|a)\s+"
        r"(mille litri|1\.000 litri|ettolitro|litro|chilogrammo|quintale|mille chilogrammi|tonnellata|metro cubo|mc)")
EV_COLS = ("source_id,source_snapshot_sha256,event_code,event_type,event_title,event_url,document_date,announced_date,enacted_date,"
           "effective_date,gazette_publication_date,public_known_date,public_date_basis,date_evidence_sha256,effective_evidence_sha256").split(",")


def text(a):
    j = json.loads((RAW / a["snapshot_file"]).read_bytes())["data"]["atto"]
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", j["articoloHtml"] or ""))).strip()
    # Normattiva editorial notes ("AGGIORNAMENTO (n)") describe later amendments; they are not the act's text
    return re.split(r"-{5,}\s*AGGIORNAMENTO \(", t)[0].strip(), re.sub(r"\s+", " ", j["sottoTitolo"] or "").strip()


def event_type(low, act_type, code):
    if code == "095G0523":  # D.Lgs. 504/1995, consolidated excise act (base act of the regime)
        return "excise_base_act_provision"
    if re.search(DISPLAY, low):
        return "price_display_obligation"
    if re.search(r"riduzion\w* (?:delle )?aliquot|aliquot\w* (?:di accisa )?(?:sono )?ridott", low):
        return "excise_rate_reduction"
    if act_type == "LEGGE" and "conversione" in low:
        return "conversion_law"
    return "excise_rate_change"


def main():
    arts = list(csv.DictReader((PROC / "s04_article_profile.csv").open(encoding="utf-8")))
    acts = {r["codice_redazionale"]: r for r in csv.DictReader((PROC / "s05_act_checks.csv").open(encoding="utf-8"))}
    events, rates, screen = [], [], []
    for a in arts:
        t, sub = text(a)
        low = t.lower()
        fuel, meas, nonroad = re.search(FUEL, low), re.search(EXCISE, low) or re.search(DISPLAY, low), re.search(NON_ROAD, low)
        act = acts[a["codice_redazionale"]]
        if not (fuel and meas):
            reason = "no_fuel_term" if not fuel else "no_excise_or_display_term"
        elif act["category2_overlap"] == "yes":
            reason = "in_scope_category2_act"
        else:
            reason = "in_scope"
        code = f'IT:{a["codice_redazionale"]}:{a["id_articolo"]}.{a["sotto_articolo"]}'
        screen.append(dict(event_code=code, act_title=a["act_title"], decision=reason, non_road_terms=nonroad[0] if nonroad else "",
                           source_snapshot_sha256=a["sha256"]))
        if not reason.startswith("in_scope"):
            continue
        num = re.search(r"n\. (\d+)", a["act_title"])[1]
        urn = URN.get(a["act_type"])
        url = f"https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:{urn}:{a['act_date']};{num}" if urn else "https://www.normattiva.it/"
        head = re.match(r"(Art\. [\w-]+(?: \S+)? .{0,120}?)(?= 1\. | \d\. |$)", t)
        events.append(dict(source_id=SID, source_snapshot_sha256=a["sha256"], event_code=code, event_type=event_type(low, a["act_type"], a["codice_redazionale"]),
                           event_title=f'{a["act_title"]} ({sub.strip()}) {head[1] if head else "Art. " + a["id_articolo"]}'.strip()[:1024],
                           event_url=url, document_date=a["act_date"], announced_date="", enacted_date=a["act_date"],
                           effective_date=act["entry_into_force_date"], gazette_publication_date=a["gu_date"], public_known_date=a["gu_date"],
                           public_date_basis="GAZZETTA_UFFICIALE", date_evidence_sha256=a["sha256"],
                           effective_evidence_sha256=act["eif_evidence_sha256"] if act["entry_into_force_date"] else ""))
        for k, m in enumerate(re.finditer(RATE, t), 1):
            rates.append(dict(source_id=SID, source_snapshot_sha256=a["sha256"], event_code=code, rate_index=k,
                              rate_value_as_printed=m[1], rate_unit_as_printed=m[2],
                              context_as_printed=t[max(0, m.start() - 160):m.end() + 40]))
    keys = [(e["source_snapshot_sha256"], e["event_code"]) for e in events]
    assert len(keys) == len(set(keys)), "049 primary key unique"
    assert all(not e["effective_date"] or e["effective_evidence_sha256"] for e in events), "CK_policy_events_effective"
    assert all(e["gazette_publication_date"] >= e["document_date"] for e in events), "GU never before the act"
    assert all((r["source_snapshot_sha256"], r["event_code"]) in set(keys) for r in rates), "rate -> event FK"
    assert len(screen) == len(arts), "every article has a scope decision"
    for name, data in (("policy_events.csv", events), ("fuel_excise_rates.csv", rates), ("s06_article_screen.csv", screen)):
        with (PROC / name).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=EV_COLS if name == "policy_events.csv" else list(data[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(sorted(data, key=lambda r: (r["event_code"], str(r.get("rate_index", "")))))
    dec = {}
    for s in screen:
        dec[s["decision"]] = dec.get(s["decision"], 0) + 1
    types = {}
    for e in events:
        types[e["event_type"]] = types.get(e["event_type"], 0) + 1
    yrs = sorted(e["gazette_publication_date"] for e in events)
    print(f"articles screened {len(screen)}: {dec}; non-road terms among in-scope {sum(bool(s['non_road_terms']) for s in screen if s['decision'] == 'in_scope')}")
    print(f"events {len(events)} from {len({e['event_code'].split(':')[1] for e in events})} acts, GU {yrs[0]} to {yrs[-1]}; types {types};"
          f" with effective date {sum(bool(e['effective_date']) for e in events)}")
    print(f"rate phrases {len(rates)} in {len({r['event_code'] for r in rates})} events")
    print("ALL ASSERTIONS PASS")


if __name__ == "__main__":
    main()
