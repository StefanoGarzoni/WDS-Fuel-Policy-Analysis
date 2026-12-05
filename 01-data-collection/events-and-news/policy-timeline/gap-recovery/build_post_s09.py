"""Post-S09 P05 (PT-G1, PT-G3, PT-G5/PT-011, PT-G7): additive outputs from the post-S09 Normattiva snapshots (offline).

usage: python -I build_post_s09.py [selftest]
Inputs: gap-recovery/raw manifests (every file re-hashed), the v1 processed exports (read only).
Companion source `EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY` (Category 2 precedent): v1 asserts exact counts and
unique event codes for its own source, so post-S09 rows never reuse the v1 source ID. Outputs (gap-recovery/):
  gr_policy_events.csv (049 columns) and gr_fuel_excise_rates.csv (069 columns), one event per in-scope text (v1 S06 rule):
    (a) current version: later segments of articles the site splits (art.progressivo >= 2), which the Open Data API does
        not serve (PT-013 class), code IT:<codice>:<art>.<sub>:p<k>; every article of a PT-G1 lead act not in v1
        (DL 145/2013), code IT:<codice>:<art>.<sub>;
    (b) version 1 of the 99 PT-017 articles, code IT:<codice>:<art>.<sub>:v1 (all segments joined when split);
    (c) version 1 of the new later segments of (a), code IT:<codice>:<art>.<sub>:p<k>:v1;
  gr_article_screen.csv  every text read: D4 decision, new_event, and the v1 S09 PT-017 test (text version start not
                         later than entry into force, or GU + 15 days): events failing it are kept, as in v1, but are
                         not certifiable (P07 decides);
  gr_lead_act_checks.csv v1 S05 act checks (entry into force, Category 2 overlap) for lead acts not in v1;
  gr_event_url_fix.csv   PT-011: the 57 v1 events with the portal home as URL get the Normattiva act-page URL that
                         served this act (HTTP 200, page title = act title) and the issuer printed in its ELI metadata;
  gr_allegato_I_versions.csv  the annex pages of D.Lgs. 504/1995 the site served (current version only), with vigenza
                         and the rate phrases as printed (P03 evidence for PT-G1/PT-G2, no event).
The D4 rule, rate regex, event type and URN rule come from the v1 normalizer, EIF wording and Category 2 keys from the
v1 validator, all imported unchanged.
"""
import csv, hashlib, html, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DS = HERE.parent
sys.path.insert(0, str(DS))
import normalize_policy_timeline as N  # noqa: E402
import validate_policy_timeline as V  # noqa: E402
from datetime import date, timedelta  # noqa: E402

RAW = HERE / "raw"
SID = "EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY"
Q = re.compile(r"art\.(\w+)=([^&]*)")


def rows():
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        for r in csv.DictReader(m.open(encoding="utf-8", newline="")):
            if r["status"] == "ok":
                b = (RAW / r["snapshot_file"]).read_bytes()
                assert hashlib.sha256(b).hexdigest() == r["sha256"], r["snapshot_file"]
                yield r, b


def v1_csv(name):
    return list(csv.DictReader((DS / "processed" / name).open(encoding="utf-8")))


def dmy(s):
    m = re.search(r"(\d{1,2})-(\d{1,2})-(\d{4})", s or "")
    return f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}" if m else ""


def page(b):
    """(text without editorial notes, in-force-from, in-force-to, is_original) of a Normattiva article page."""
    h = b.decode("utf-8", "replace")
    body = h.split('<div class="bodyTesto">', 1)
    if len(body) < 2:
        return None
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body[1]))).strip()
    t = re.split(r"-{5,}\s*AGGIORNAMENTO \(", t)[0].strip()
    fr = re.search(r'id="artInizio"[^>]*>(.*?)</span>', h, re.S)
    to = re.search(r'id="artFine"[^>]*>(.*?)</span>', h, re.S)
    # "(orig.)" is printed only on some pages; the hidden version field is on all of them
    orig = re.search(r"<div>\s*\(orig\.\)\s*</div>", h) is not None or re.search(r"<p> version: 1</p>", h) is not None
    return t, dmy(fr[1] if fr else ""), dmy(to[1] if to else ""), orig


def scope(t, overlap="no"):
    """v1 S06 decision (normalize_policy_timeline.main): fuel AND (excise OR display duty); Category 2 acts flagged, kept."""
    low = t.lower()
    fuel, meas = re.search(N.FUEL, low), re.search(N.EXCISE, low) or re.search(N.DISPLAY, low)
    if not (fuel and meas):
        return "no_fuel_term" if not fuel else "no_excise_or_display_term"
    return "in_scope_category2_act" if overlap == "yes" else "in_scope"


def pt017(start, eff, gu):
    """v1 S09 rule (certify_policy_timeline.main): the served text version must start by entry into force, or GU + 15 days."""
    limit = eff or (date.fromisoformat(gu) + timedelta(15)).isoformat()
    if start and start <= limit:
        return "pass"
    return f"fail: text version from {start or 'unknown'} > {limit}"


def lead_act(code, actpage, texts):
    """Act-level fields for a PT-G1 lead act not in the v1 profile, from its stored act page and article pages (v1 S05 rules)."""
    r, b = actpage
    h = b.decode("utf-8", "replace")
    title = re.search(r"<title>(.*?) - Normattiva</title>", h)[1].strip()
    typ = re.search(r'eli:type_document" resource="gu:tables/resource-type#([\w-]+)"', h)[1].replace("_", " ")
    gu = re.search(r"dataPubblicazioneGazzetta=(\d{4}-\d{2}-\d{2})", r["source_url"])[1]
    day = re.search(r'eli:date_document" content="(\d{4}-\d{2}-\d{2})"', h)[1]
    rule, eff, src = "not_found", "", ""
    for (art, sub, prog), (sha, t) in sorted(texts.items(), key=lambda x: (int(x[0][0]), int(x[0][1]), x[0][2]), reverse=True):
        if "entra in vigore" in t.lower():
            src = sha
            for name, rx, days in V.EIF:
                if re.search(rx, t, re.I):
                    rule, eff = name, (date.fromisoformat(gu) + timedelta(days)).isoformat()
                    break
            else:
                rule = "other_wording"
            break
    num = re.search(r"n\. (\d+)", title)[1]
    c2 = {(k.split(":")[0], k.split(";")[1], k.split(":")[1][:4]) for k in V.cat2_keys()}
    overlap = (V.URN_TYPE.get(typ, typ.lower()), num, day[:4]) in c2
    return dict(codice_redazionale=code, act_title=title, act_type=typ, act_date=day, gu_date=gu, entry_into_force_rule=rule,
                entry_into_force_date=eff, eif_evidence_sha256=src, category2_overlap="yes" if overlap else "no")


def build():
    acts = {r["codice_redazionale"]: r for r in v1_csv("s05_act_checks.csv")}
    prof = {(a["codice_redazionale"], a["id_articolo"], a["sotto_articolo"]): a for a in v1_csv("s04_article_profile.csv")}
    v1screen = {s["event_code"]: s["decision"] for s in v1_csv("s06_article_screen.csv")}
    cert = {r["event_code"]: r for r in v1_csv("s09_certified_rows.csv")}
    events, rates, screen, annex, actpages = [], [], [], [], {}
    seg, orig, seen, leads, segv1 = {}, {}, {}, [], {}
    for r, b in rows():
        if r["kind"] == "it_web_act":
            actpages[re.search(r"codiceRedazionale=(\w+)", r["source_url"])[1]] = (r, b)
            continue
        if r["kind"] not in ("it_web_article", "it_web_article_v1", "it_web_segment_v1", "it_web_annex"):  # session act pages, update notes: evidence only
            continue
        q = dict(Q.findall(r["source_url"]))
        p = page(b)
        key = (q["codiceRedazionale"], q["idArticolo"], q.get("idSottoArticolo", ""))
        k = (r["kind"], q.get("idGruppo", ""), q.get("flagTipoArticolo", ""), q["versione"], *key, q["progressivo"])
        if k in seen:  # an act page can link one article twice (GU date with and without time): identical bytes only
            assert seen[k] == r["sha256"], (key, "two different texts for one article segment")
            continue
        seen[k] = r["sha256"]
        if r["kind"] == "it_web_annex":
            if p:
                t = p[0]
                annex.append(dict(codice_redazionale=q["codiceRedazionale"], id_gruppo=q.get("idGruppo", ""), id_articolo=q["idArticolo"],
                                  versione=q["versione"], progressivo=q["progressivo"], in_force_from=p[1], in_force_to=p[2],
                                  heading=t[:120], rate_phrases=" | ".join(m[0] for m in re.finditer(N.RATE, t)),
                                  source_snapshot_sha256=r["sha256"], snapshot_file=r["snapshot_file"]))
            continue
        if not p:
            continue
        if r["kind"] == "it_web_article":
            seg.setdefault(key, []).append((int(q["progressivo"]), r, p))
        elif r["kind"] == "it_web_article_v1":
            orig.setdefault(key, []).append((int(q["progressivo"]), r, p))
        else:
            segv1[(*key, int(q["progressivo"]))] = (r, p)

    for code in {k[0] for k in seg} - {k[0] for k in prof}:  # PT-G1 lead acts (DL 145/2013): every article is new
        acts[code] = lead_act(code, actpages[code], {(k[1], k[2], n): (r["sha256"], p[0]) for k, v in seg.items() if k[0] == code for n, r, p in v})
        leads.append(acts[code])

    def event(code, a, r, t, kind):
        act = acts[a["codice_redazionale"]]
        num = re.search(r"n\. (\d+)", a["act_title"])[1]
        urn = N.URN.get(a["act_type"])
        url = f"https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:{urn}:{a['act_date']};{num}" if urn else actpages[a["codice_redazionale"]][0]["source_url"]
        head = re.match(r"(Art\. [\w-]+(?: \S+)? .{0,120}?)(?= 1\. | \d\. |$)", t)
        events.append(dict(source_id=SID, source_snapshot_sha256=r["sha256"], event_code=code,
                           event_type=N.event_type(t.lower(), a["act_type"], a["codice_redazionale"]),
                           event_title=f'{a["act_title"]} {head[1] if head else "Art. " + a["id_articolo"]} [{kind}]'.strip()[:1024],
                           event_url=url, document_date=a["act_date"], announced_date="", enacted_date=a["act_date"],
                           effective_date=act["entry_into_force_date"], gazette_publication_date=a["gu_date"], public_known_date=a["gu_date"],
                           public_date_basis="OFFICIAL_JOURNAL", date_evidence_sha256=r["sha256"],
                           effective_evidence_sha256=act["eif_evidence_sha256"] if act["entry_into_force_date"] else ""))
        for k, m in enumerate(re.finditer(N.RATE, t), 1):
            rates.append(dict(source_id=SID, source_snapshot_sha256=r["sha256"], event_code=code, rate_index=k,
                              rate_value_as_printed=m[1], rate_unit_as_printed=m[2], context_as_printed=t[max(0, m.start() - 160):m.end() + 40]))

    for key, parts in sorted(seg.items()):  # (a) current version: later segments of split v1 articles; all of a lead act
        act = acts[key[0]]
        lead = key not in prof
        a = {**act, "id_articolo": key[1]} if lead else prof[key]
        for k, r, (t, fr, to, _) in sorted(parts, key=lambda x: x[0]):
            new = lead or k >= 2  # segment 0/1 of a v1 article is the text the Open Data API served (already a v1 event)
            code = f"IT:{key[0]}:{key[1]}.{key[2]}" + (f":p{k}" if k else "")
            d = scope(t, act["category2_overlap"])
            screen.append(dict(event_code=code, kind="lead_act_current" if lead else "segment_current", new_event="yes" if new and d.startswith("in_scope") else "no",
                               in_force_from=fr, decision=d, pt017_test=pt017(fr, act["entry_into_force_date"], a["gu_date"]),
                               v1_decision="" if lead else v1screen.get(f"IT:{key[0]}:{key[1]}.{key[2]}", ""), source_snapshot_sha256=r["sha256"]))
            if new and d.startswith("in_scope"):
                event(code, a, r, t, f"segment {k}, current version" if k else "current version")
    for key, parts in sorted(orig.items()):  # (b) original versions of PT-017 articles
        a = prof[key]
        base = f"IT:{key[0]}:{key[1]}.{key[2]}"
        parts = sorted(parts, key=lambda x: x[0])
        t = " ".join(p[2][0] for p in parts)
        fr, is_orig = parts[0][2][1], all(p[2][3] for p in parts)
        act = acts[key[0]]
        assert is_orig, (key, "version-1 request answered with another version")
        d = scope(t, act["category2_overlap"])
        screen.append(dict(event_code=base + ":v1", kind="original_version", new_event="yes" if d.startswith("in_scope") else "no",
                           in_force_from=fr, decision=d, pt017_test=pt017(fr, act["entry_into_force_date"], a["gu_date"]),
                           v1_decision=cert.get(base, {}).get("reason", ""), source_snapshot_sha256=parts[0][1]["sha256"]))
        if d.startswith("in_scope"):  # rates and evidence from the first segment's snapshot; text of all segments joined
            event(base + ":v1", a, parts[0][1], t, "original version")
    for (c, art, sub, k), (r, (t, fr, to, is_orig)) in sorted(segv1.items()):  # (c) version 1 of new later segments (PT-G1)
        assert is_orig, (c, art, k, "version-1 request answered with another version")
        act, code = acts[c], f"IT:{c}:{art}.{sub}:p{k}:v1"
        d = scope(t, act["category2_overlap"])
        screen.append(dict(event_code=code, kind="segment_original_version", new_event="yes" if d.startswith("in_scope") else "no",
                           in_force_from=fr, decision=d, pt017_test=pt017(fr, act["entry_into_force_date"], prof[(c, art, sub)]["gu_date"]),
                           v1_decision=v1screen.get(f"IT:{c}:{art}.{sub}", ""), source_snapshot_sha256=r["sha256"]))
        if d.startswith("in_scope"):
            event(code, prof[(c, art, sub)], r, t, f"segment {k}, original version")
    fixes = []  # PT-011
    for e in v1_csv("policy_events.csv"):
        if e["event_url"] != "https://www.normattiva.it/":
            continue
        c = e["event_code"].split(":")[1]
        r, b = actpages[c]
        h = b.decode("utf-8", "replace")
        title = re.search(r"<title>(.*?) - Normattiva</title>", h)[1].strip()
        a = next(x for k, x in prof.items() if k[0] == c)
        assert title == a["act_title"], (c, title)
        issuer = re.search(r'eli:passed_by" resource="gu:tables/issuers#(\w+)"', h)
        fixes.append(dict(event_code=e["event_code"], v1_source_snapshot_sha256=e["source_snapshot_sha256"], v1_event_url=e["event_url"],
                          derived_event_url=r["source_url"], issuer_eli=issuer[1] if issuer else "", act_title=title,
                          evidence_sha256=r["sha256"], evidence_file="gap-recovery/raw/" + r["snapshot_file"]))
    keys = [(e["source_snapshot_sha256"], e["event_code"]) for e in events]
    assert len(keys) == len(set(keys)) and len({e["event_code"] for e in events}) == len(events), "event codes unique"
    assert all((r["source_snapshot_sha256"], r["event_code"]) in set(keys) for r in rates), "rate -> event FK"
    assert not {e["event_code"] for e in events} & {e["event_code"] for e in v1_csv("policy_events.csv")}, "no v1 event code reused"
    return events, rates, screen, fixes, annex, leads


def write(name, cols, data):
    with (HERE / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    events, rates, screen, fixes, annex, leads = build()
    write("gr_policy_events.csv", N.EV_COLS, sorted(events, key=lambda e: e["event_code"]))
    write("gr_fuel_excise_rates.csv", ["source_id", "source_snapshot_sha256", "event_code", "rate_index", "rate_value_as_printed",
                                       "rate_unit_as_printed", "context_as_printed"], sorted(rates, key=lambda r: (r["event_code"], r["rate_index"])))
    write("gr_article_screen.csv", ["event_code", "kind", "new_event", "in_force_from", "decision", "pt017_test", "v1_decision", "source_snapshot_sha256"], screen)
    write("gr_lead_act_checks.csv", list(leads[0]), leads)
    write("gr_event_url_fix.csv", list(fixes[0]), fixes)
    if annex:
        write("gr_allegato_I_versions.csv", list(annex[0]), sorted(annex, key=lambda x: (x["id_gruppo"], x["id_articolo"], int(x["versione"]), x["progressivo"])))
    from collections import Counter
    print("screen:", Counter((s["kind"], s["decision"].split(";")[0]) for s in screen))
    print("new events by PT-017 test:", Counter((s["kind"], s["pt017_test"][:4]) for s in screen if s["new_event"] == "yes"))
    print("lead acts:", [(x["act_title"], x["entry_into_force_rule"], x["entry_into_force_date"], x["category2_overlap"]) for x in leads])
    print(f"events {len(events)} ({Counter(e['event_title'].rsplit('[', 1)[1] for e in events)}), rates {len(rates)}, PT-011 URL fixes {len(fixes)}, annex pages {len(annex)}")


def selftest():
    b = ('<span id="artInizio" class="rosso">&nbsp;22-3-2022\n</span><span id="artFine" class="rosso">20-5-2022</span><div>\n(orig.)\n</div>'
         '<div class="bodyTesto"><h2>Art. 1</h2> 1. Le aliquote di accisa sulla benzina sono ridotte ------------- AGGIORNAMENTO (1) x</div>').encode()
    t, fr, to, o = page(b)
    assert (fr, to, o) == ("2022-03-22", "2022-05-20", True) and "AGGIORNAMENTO" not in t and scope(t) == "in_scope"
    assert page(b"<html>no body</html>") is None
    print("SELFTEST PASS")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["selftest"] else main()
