"""S05: quality checks, act-link verification, event_date extraction and relevance v1/v2 comparison (offline).

usage:
  python -I validate_official_press.py validate   # writes processed/s05_*; exit code 1 if a hard check fails
  python -I validate_official_press.py selftest   # rule asserts on inline fixtures

Reads raw/ (re-hashed against the manifests) and the S04 outputs; reads the policy_events exports and raw manifests of
policy-timeline, eu-sanctions and Category 2 (read only). No network, no database, raw/ is never written.
Source fields are never changed here: corrections, if any, live in corrections.json (none applied at S05).
"""
import csv, functools, hashlib, html, json, re, sys, urllib.parse, zlib
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # sibling module of this dataset (python -I does not add the script folder)
import profile_official_press as P  # noqa: E402

OUT, CAT, REPO = P.OUT, P.CAT, P.REPO
SOURCE_ID, PUBLISHER = "EVENTS_AND_NEWS__OFFICIAL_PRESS", "Ministero delle Imprese e del Made in Italy"
SCOPE_MIN, SCOPE_MAX = "2022-10-22", "2026-12-04"  # earliest archive item (D3) .. acquisition day
RULES_V1, RULES_V2 = HERE / "relevance_rules_v1.json", HERE / "relevance_rules_v2.json"
CORRECTIONS = HERE / "corrections.json"
OP005_URL = ("https://www.mimit.gov.it/it/notizie-stampa/ue-urso-a-bruxelles-incontra-ministri-di-svezia-francia-germania-"
             "e-polonia-filiera-del-bianco-sia-riconosciuta-strategica")
EVENT_RULE = "event_date_rule_v1"
EVENT_MAX_LAG_DAYS = 31
DATE_RE = r"(\d{1,2})°?\s+(%s)\s+(\d{4})" % P.MON
MONTH_NAME = {i: m for m, i in P.MONTHS_IT.items()}
GU_HEAD = {"DPCM": "DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI", "DM": "DECRETO", "L": "LEGGE",
           "DL": "DECRETO[- ]LEGGE", "DLGS": "DECRETO LEGISLATIVO", "DPR": "DECRETO DEL PRESIDENTE DELLA REPUBBLICA"}
CODICE = re.compile(r"\\?\((\d{2}[AG]\d{5})\\?\)")
GU_STATED = re.compile(r"Gazzetta\s+Ufficiale\s+(?:il|del)\s+" + DATE_RE, re.I)  # "pubblicato in Gazzetta Ufficiale il 25 maggio 2024"
LINK_COLS = ("item_url,sha256,where,kind,quoted,act_key,match_basis,candidate_event,candidate_title,candidate_url,"
             "link_status,evidence_basis,evidence").split(",")
EVT_COLS = "item_url,sha256,published_date,event_date,status,basis,quoted,lag_days,rule_version".split(",")
REL2_COLS = ("item_url,sha256,relevance_class,fuel_terms,ignored_fuel_terms,energy_terms,energy_terms_body_only,matched_in,"
             "exclusion_reason,rule_version").split(",")
SAMPLE_COLS = ("stratum,item_url,published_date,h1_title,v1_class,v2_class,v2_fuel_terms,v2_ignored_fuel_terms,v2_energy_terms,"
               "v2_energy_terms_body_only,v2_exclusion_reason,owner_class,owner_note").split(",")


def sha(b):
    return hashlib.sha256(b).hexdigest()


@functools.lru_cache(maxsize=None)
def file_sha(p):
    return sha(p.read_bytes())


def read_csv(p):
    return list(csv.DictReader(p.open(encoding="utf-8", newline="")))


# ---------------------------------------------------------------- relevance v2 (proposal)
def relevance_v2(rules, title, text, tags):
    """(class, counted fuel, ignored fuel, energy title/tags, energy body-only, matched_in, exclusion reason)."""
    def terms(pats, s):
        return {m.group(0).lower() for p in pats for m in re.finditer(p, s or "", re.I)}
    fuel_all = terms(rules["classes"]["fuel"], title) | terms(rules["classes"]["fuel"], text)
    ignored = {t for t in fuel_all if t.startswith(tuple(rules["fuel_terms_ignored_prefixes"]))}
    fuel = fuel_all - ignored
    e_title, e_tags = terms(rules["classes"]["energy"], title), terms(rules["classes"]["energy"], tags)
    energy, e_body = e_title | e_tags, terms(rules["classes"]["energy"], text) - e_title - e_tags
    if fuel:
        cls = "fuel"
        where = sorted({"title" for p in rules["classes"]["fuel"] for m in re.finditer(p, title, re.I) if m.group(0).lower() in fuel}
                       | {"body" for p in rules["classes"]["fuel"] for m in re.finditer(p, text, re.I) if m.group(0).lower() in fuel})
    elif energy:
        cls, where = "energy", sorted({"title"} if e_title else set()) + (["tags"] if e_tags else [])
    else:
        cls, where = rules["default_class"], []
    reason = ""
    if cls == rules["default_class"]:
        r = rules["default_reasons"]
        reason = (r["biofuel_only_and_energy_body_only"] if ignored and e_body else r["biofuel_only"] if ignored
                  else r["energy_body_only"] if e_body else r["none"])
    return cls, sorted(fuel), sorted(ignored), sorted(energy), sorted(e_body), "+".join(where), reason


# ---------------------------------------------------------------- event_date (conservative rule)
def event_date(text, published):
    """Date the text states for the reported event: only the photo-gallery captions ('Galleria fotografica ... Roma,
    11 novembre 2025 Un momento dell'incontro') qualify, and only one distinct full date there. Never inferred."""
    i = text.rfind("Galleria fotografica")
    if i < 0:
        return "", "none", "", "", ""
    cap = text[i:]
    found = list(re.finditer(DATE_RE, cap, re.I))
    ds = sorted({P.it_date(m.group(0)) for m in found})
    if not ds:
        return "", "none", "gallery_caption", "", ""
    quoted = cap[max(0, found[0].start() - 40):found[0].end()].strip()
    rng = re.search(r"\d{1,2}°?\s*[-–]\s*" + DATE_RE, cap, re.I)  # "16 - 18 ottobre 2025": a range, not one date
    if rng:
        return "", "ambiguous_date_range", "gallery_caption", rng.group(0), ""
    if len(ds) > 1:
        return "", "ambiguous_multiple_dates", "gallery_caption", " / ".join(ds), ""
    d = ds[0]
    lag = (date.fromisoformat(published) - date.fromisoformat(d)).days
    if lag < 0:
        return "", "rejected_after_publication", "gallery_caption", quoted, lag
    if lag > EVENT_MAX_LAG_DAYS:
        return "", f"rejected_lag_over_{EVENT_MAX_LAG_DAYS}_days", "gallery_caption", quoted, lag
    return d, "extracted", "gallery_caption", quoted, lag


# ---------------------------------------------------------------- act links
PDF_PAREN = re.compile(rb"\(((?:[^()\x5c]|\x5c.)*)\)", re.S)
PDF_STR = re.compile(rb"\(((?:[^()\x5c]|\x5c.)*)\)\s*Tj|\[((?:[^\[\]\x5c]|\x5c.)*)\]\s*TJ", re.S)


@functools.lru_cache(maxsize=None)
def pdf_text(path, stop=None, max_streams=80):
    """Text strings of the first PDF content streams (Tj/TJ operands), enough for a Gazzetta heading or summary."""
    b, out, n = path.read_bytes(), [], 0
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", b, re.S):
        try:
            d = zlib.decompress(m.group(1))
        except zlib.error:
            continue
        n += 1
        for s in PDF_STR.findall(d):  # linear-time patterns: escaped characters consumed as pairs
            s = s[0] or b"".join(PDF_PAREN.findall(s[1]))
            out.append(s.decode("latin-1"))
        if (stop and re.search(stop, "".join(out[-50:]), re.I)) or n >= max_streams:
            break
    return "".join(out)


def raw_text(path, stop=None):
    return pdf_text(path, stop) if path.suffix.lower() == ".pdf" else path.read_bytes().decode("utf-8", "replace")


def heading_re(key):
    """Regex of the printed heading of an act key ('L:178/2020' or 'DPCM:2024-05-20')."""
    t, rest = key.split(":", 1)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", rest):
        d = date.fromisoformat(rest)
        return r"%s\s+0?%d°?\s+%s\s+%d" % (GU_HEAD[t], d.day, MONTH_NAME[d.month], d.year)
    n, y = rest.split("/")
    return r"%s\s+\d{1,2}°?\s+(?:%s)\s+%s,?\s+n\.\s*%s\b" % (GU_HEAD[t], P.MON, y, n)


def primary_key(title, code):
    """The act an event row is about: first Italian act in its title, or the CELEX in its code."""
    for m in P.IT_ACT.finditer(title or ""):
        k = P.it_key(m)
        if k:
            return k
    c = re.search(r"\b3\d{4}[A-Z]\d{4}\b", code)
    return "CELEX:" + c.group(0) if c else ""


def manifest_index():
    """sha256 -> [(raw path, url, linked_from)] over the raw manifests of the datasets whose events can be linked."""
    idx = defaultdict(list)
    roots = [CAT / "policy-timeline", CAT / "eu-sanctions", REPO / "policies-and-incentives"]
    for root in roots:
        for m in sorted(root.rglob("SNAPSHOT_MANIFEST*.csv")):
            for r in csv.DictReader(m.open(encoding="utf-8-sig", newline="")):
                f, s = r.get("snapshot_file") or r.get("raw_file_path") or "", r.get("sha256") or ""
                if not (f and s):
                    continue
                cands = [m.parent / f, REPO.parent / f, REPO / f]
                path = next((c for c in cands if c.is_file()), None)
                idx[s].append((path, r.get("source_url") or r.get("page_url") or "", r.get("linked_from") or ""))
    return idx


def event_rows():
    _, _, files = P.loaded_events()
    rows = defaultdict(list)
    for g, paths in files.items():
        for p in paths:
            for r in read_csv(REPO / p):
                rows[f"{r['source_id']}:{r['event_code']}"].append((r, p))
    return rows


def verify_link(c, cand, ev, idx, hrefs, text):
    """(status, basis, evidence) for one citation and one candidate event row."""
    r, evfile = ev
    key, basis = c["act_key"], c["match_basis"]
    files = [(p, u, lf) for p, u, lf in idx.get(r["source_snapshot_sha256"], []) if p]
    checked = [(p, u, lf) for p, u, lf in files if file_sha(p) == r["source_snapshot_sha256"]]
    if files and not checked:
        return "unverified", "", f"stored file of {cand} does not match its SHA-256"
    if basis in ("type+number+year", "celex"):
        pk = primary_key(r["event_title"], r["event_code"])
        if pk != key:
            return "rejected", "different_act", (f"event {cand} is about {pk or 'an unparsed act'} ({r['event_title']}); "
                                                 f"{key} is only named in its title or code ({evfile})")
        if key.startswith("CELEX:"):
            return "confirmed", "celex_in_event_code", f"event code {r['event_code']} carries {key} ({evfile})"
        for p, _, _ in checked:
            m = re.search(heading_re(key), raw_text(p, heading_re(key)), re.I)
            if m:
                return "confirmed", "act_heading_in_stored_source", (
                    f"heading '{m.group(0)}' in {p.relative_to(REPO).as_posix()} (SHA-256 {r['source_snapshot_sha256']})")
        return "unverified", "", f"event title names {key}, but its heading was not found in the stored source file"
    # date-only key: needs document-level evidence (OP-009)
    targets = {u.rstrip("/") for _, u, lf in checked for u in (u, lf) if u} | {r["event_url"].rstrip("/")}
    hit = sorted(h for h in hrefs if h.rstrip("/") in targets)
    if hit:
        return "confirmed", "item_links_same_document", (f"item links {hit[0]}, which is the URL or landing page of the stored "
                                                         f"file of {cand} (manifest of {evfile.split('/')[1]})")
    head = heading_re(key)
    for p, _, _ in checked:
        if p.suffix.lower() != ".pdf":
            continue
        t = raw_text(p)
        codici = {m.group(1) for h in re.finditer(head, t, re.I) for m in [CODICE.search(t, h.end(), h.end() + 400)] if m}
        linked = {m.group(1) for h in hrefs for m in [re.search(r"/(\d{2}[AG]\d{5})(?:/|$)", h)] if m}
        if codici & linked:
            return "confirmed", "item_links_gazzetta_act", (f"item links Gazzetta act {sorted(codici & linked)[0]}; the stored "
                                                            f"Gazzetta issue {p.relative_to(REPO).as_posix()} prints it under the "
                                                            f"heading of {key}")
        stated = {P.it_date(m.group(0)) for m in GU_STATED.finditer(text)}
        if r.get("gazette_publication_date") in stated and len(codici) == 1:
            return "confirmed", "gazette_date_stated_and_unique", (
                f"item states Gazzetta Ufficiale publication on {r['gazette_publication_date']}; the stored issue of that day "
                f"{p.relative_to(REPO).as_posix()} has exactly one act under the heading of {key} ({sorted(codici)[0]})")
    same_day = [h for h in hrefs if "/normativa/" in h and date_slug(key) in h]
    if same_day:
        return "rejected", "no_document_evidence", (f"date-only key; the item links {same_day[0]}, which is not the URL or "
                                                    f"landing page of the stored file of {cand}; identity not proven (OP-009)")
    return "rejected", "no_document_evidence", ("date-only key; the item has no link, Gazzetta reference or other document-level "
                                                f"evidence tying it to {cand} (OP-009)")


def date_slug(key):
    d = date.fromisoformat(key.split(":", 1)[1])
    return f"-{d.day}-{MONTH_NAME[d.month]}-{d.year}"


def body_hrefs(h, url):
    b = P.body_html(h) or ""
    return list(dict.fromkeys(urllib.parse.urljoin(url, html.unescape(x)) for x in re.findall(r'href="([^"]+)"', b)))


# ---------------------------------------------------------------- main
def validate():
    checks = []

    def check(cid, name, ok, detail, hard=True):
        checks.append({"id": cid, "check": name, "hard": hard, "result": ("PASS" if ok else "FAIL") if hard else "INFO",
                       "detail": detail})

    prof = json.loads((OUT / "s04_profile.json").read_text(encoding="utf-8"))
    out_hashes = {n: sha((OUT / n).read_bytes()) for n in prof["outputs"]}
    check("Q00", "S04 inputs unchanged (hashes in s04_profile.json; rules v1 hash)",
          out_hashes == prof["outputs"] and sha(RULES_V1.read_bytes()) == prof["inputs"]["rules"]["sha256"],
          {"s04_outputs": out_hashes, "rules_v1_sha256": sha(RULES_V1.read_bytes())})
    items, cits = read_csv(OUT / "s04_items.csv"), read_csv(OUT / "s04_act_citations.csv")
    rel1, mism = read_csv(OUT / "s04_relevance.csv"), read_csv(OUT / "s04_date_mismatches.csv")
    rules1, rules2 = json.loads(RULES_V1.read_text(encoding="utf-8")), json.loads(RULES_V2.read_text(encoding="utf-8"))
    check("Q01", "relevance v2 uses the v1 patterns unchanged", rules1["classes"] == rules2["classes"],
          {"rules_v2_sha256": sha(RULES_V2.read_bytes())})

    nk = Counter((SOURCE_ID, PUBLISHER, x["item_url"], x["published_date"]) for x in items)
    pk = Counter((SOURCE_ID, x["sha256"], x["item_url"]) for x in items)
    check("Q02", "natural key (source_id, publisher, item_url, published_date) unique",
          len(items) == 1799 and max(nk.values()) == 1, {"rows": len(items), "distinct": len(nk)})
    check("Q03", "primary key (source_id, source_snapshot_sha256, item_url) unique; page SHA-256 unique",
          max(pk.values()) == 1 and len({x["sha256"] for x in items}) == len(items), {"distinct": len(pk)})
    req = ["item_url", "snapshot_file", "sha256", "bytes", "retrieved_at_utc", "listing_url", "listing_snapshot_file",
           "listing_sha256", "listing_date_text", "og_url", "h1_title", "breadcrumb_section", "published_text",
           "published_datetime_attr", "joomla_article_id", "body_text_sha256", "listing_date", "published_date"]
    empty = {c: sum(1 for x in items if not x[c].strip()) for c in req}
    check("Q04", "required fields non-empty", not any(empty.values()) and all(int(x["body_chars"]) > 0 for x in items),
          {"empty_per_field": {k: v for k, v in empty.items() if v}})

    bad_range, bad_iso = [], []
    for x in items:
        for c in ("published_date", "listing_date"):
            try:
                date.fromisoformat(x[c])
            except ValueError:
                bad_iso.append((x["item_url"], c))
                continue
            if not SCOPE_MIN <= x[c] <= SCOPE_MAX:
                bad_range.append((x["item_url"], c, x[c]))
    check("Q05", f"dates valid ISO and in {SCOPE_MIN}..{SCOPE_MAX}", not bad_iso and not bad_range,
          {"invalid": bad_iso, "out_of_range": bad_range,
           "published_min": min(x["published_date"] for x in items), "published_max": max(x["published_date"] for x in items)})

    future = []
    for x in items:
        ret = datetime.fromisoformat(x["retrieved_at_utc"].replace("Z", "+00:00"))
        # Europe/Rome is at most UTC+2: a publication date after the Rome date of retrieval is impossible
        if x["published_date"] > (ret + timedelta(hours=2)).date().isoformat() or datetime.fromisoformat(x["published_datetime_attr"]) > ret:
            future.append(x["item_url"])
    check("Q06", "published_date (and datetime attribute instant) not after retrieval", not future, {"after_retrieval": future})

    dc = Counter(x["date_check"] for x in items)
    check("Q07", "listing date = item visible date = attribute local date", dc == {"equal": len(items)} and not mism,
          {"date_check": dict(dc), "s04_date_mismatches_rows": len(mism)})
    late_mod = [x["item_url"] for x in items if x["modified_date"] and x["modified_date"] < x["published_date"]]
    check("Q08", "'Ultima modifica' never before publication (OP-007)", not late_mod,
          {"items_with_modified": sum(1 for x in items if x["modified_text"]), "modified_before_published": late_mod})

    # traceability and verbatim re-parse of every item against the raw bytes
    man = {s: P.manifest(s) for s in P.SNAPSHOTS}
    item_rows = {r["url"]: r for s in P.SNAPSHOTS for r in man[s] if r["kind"] == "item" and r["status"] == "ok"}
    list_rows = {r["snapshot_file"]: r for r in man[P.SNAPSHOTS[0]] if r["kind"] == "listing" and r["status"] == "ok"}
    untraced, listing_bad, reparse_diff, enc_bad = [], [], [], []
    fields = ["og_url", "og_title", "html_title", "h1_title", "breadcrumb_section", "published_text", "published_datetime_attr",
              "modified_text", "modified_datetime_attr", "tags", "tag_hrefs", "joomla_article_id", "body_chars",
              "body_text_sha256", "attachment_links", "legal_links"]
    for lf, lr in list_rows.items():
        P.read_checked(lr)  # raises on a hash or size mismatch
    parsed = {}
    for x in items:
        r = item_rows.get(x["item_url"])
        if not r or (r["snapshot_file"], r["sha256"], r["bytes"], r["retrieved_at_utc"]) != (
                x["snapshot_file"], x["sha256"], x["bytes"], x["retrieved_at_utc"]):
            untraced.append(x["item_url"])
            continue
        lr = list_rows.get(x["listing_snapshot_file"])
        if not lr or lr["sha256"] != x["listing_sha256"] or lr["url"] != x["listing_url"]:
            listing_bad.append(x["item_url"])
        b = P.read_checked(r)
        try:
            h = b.decode("utf-8")
        except UnicodeDecodeError:
            h = b.decode("utf-8", "replace")
            enc_bad.append(x["item_url"])
        f = P.parse_item(h, x["item_url"])
        diff = [k for k in fields if str(f[k]) != x[k]]
        if diff or str(x["item_url"] not in enc_bad) != x["utf8_valid"]:
            reparse_diff.append((x["item_url"], diff))
        parsed[x["item_url"]] = (f, h)
    check("Q09", "every row traceable to an ok manifest row (file, SHA-256, bytes, retrieval time) and its listing page; "
          "all 1,799 item and 90 listing files re-hashed", not untraced and not listing_bad and len(list_rows) == 90,
          {"untraced": untraced, "listing_mismatch": listing_bad, "listing_pages": len(list_rows)})
    check("Q10", "verbatim source fields equal a fresh parse of the raw bytes (all items, %d fields)" % len(fields),
          not reparse_diff, {"items_reparsed": len(parsed), "differences": reparse_diff[:20]})
    check("Q11", "encoding: only the OP-005 page is invalid UTF-8", enc_bad == [OP005_URL],
          {"invalid_utf8": enc_bad, "flagged_in_s04": [x["item_url"] for x in items if x["utf8_valid"] != "True"]})

    # relevance v1 reproduction and v2 proposal
    v1 = {x["item_url"]: x for x in rel1}
    v1_diff = []
    rel2 = []
    for x in items:
        f, _ = parsed[x["item_url"]]
        cls, found, where = P.relevance(rules1, f["h1_title"], f["_text"])
        y = v1.get(x["item_url"])
        if not y or (y["relevance_class"], y["fuel_terms"], y["energy_terms"], y["matched_in"], y["sha256"]) != (
                cls, " | ".join(found["fuel"]), " | ".join(found["energy"]), where if cls != "not_relevant" else "", x["sha256"]):
            v1_diff.append(x["item_url"])
        c2, fu, ig, en, eb, w2, reason = relevance_v2(rules2, f["h1_title"], f["_text"], f["tags"])
        rel2.append({"item_url": x["item_url"], "sha256": x["sha256"], "relevance_class": c2, "fuel_terms": " | ".join(fu),
                     "ignored_fuel_terms": " | ".join(ig), "energy_terms": " | ".join(en), "energy_terms_body_only": " | ".join(eb),
                     "matched_in": w2, "exclusion_reason": reason, "rule_version": rules2["version"]})
    for ver, rows in (("v1", rel1), ("v2", rel2)):
        cov = Counter(r["item_url"] for r in rows)
        miss = len({x["item_url"] for x in items} - set(cov))
        nr = [r for r in rows if r["relevance_class"] == "not_relevant"]
        check(f"Q12{ver}", f"relevance {ver}: every item exactly once, one rule version",
              miss == 0 and max(cov.values()) == 1 and len(rows) == len(items) and len({r["rule_version"] for r in rows}) == 1,
              {"rows": len(rows), "missing": miss, "rule_version": sorted({r["rule_version"] for r in rows})})
        check(f"Q13{ver}", f"relevance {ver}: exclusion reason for every not_relevant row and only there",
              all(r["exclusion_reason"] for r in nr) and not any(r["exclusion_reason"] for r in rows if r["relevance_class"] != "not_relevant"),
              {"not_relevant": len(nr), "reasons": dict(Counter(r["exclusion_reason"] for r in nr))})
    check("Q14", "relevance v1 reproduced from the raw text (s04_relevance.csv)", not v1_diff, {"differences": v1_diff[:20]})
    v1c = {r["item_url"]: r["relevance_class"] for r in rel1}
    trans = Counter((v1c[r["item_url"]], r["relevance_class"]) for r in rel2)
    classes = ["fuel", "energy", "not_relevant"]

    # act links
    idx, evs = manifest_index(), event_rows()
    links = []
    for c in cits:
        f, h = parsed[c["item_url"]]
        cands = sorted({k for col in ("policy_timeline_codes", "eu_sanctions_codes", "category2_codes")
                        for k in c[col].split(" | ") if k})
        base = {k: c[k] for k in ("item_url", "sha256", "where", "kind", "quoted", "act_key", "match_basis")}
        if not cands:
            why = ("legal URL without a parsable act" if not c["act_key"] else
                   "number without year; not matched" if c["act_key"].endswith("/?") else
                   "no event of policy-timeline, eu-sanctions or Category 2 carries this act key; nothing to link")
            links.append({**base, "link_status": "unverified", "evidence": why})
            continue
        for cand in cands:
            for ev in evs[cand]:
                st, basis, evd = verify_link(c, cand, ev, idx, body_hrefs(h, c["item_url"]), f["_text"])
                links.append({**base, "candidate_event": cand, "candidate_title": ev[0]["event_title"],
                              "candidate_url": ev[0]["event_url"], "link_status": st, "evidence_basis": basis, "evidence": evd})
    lc = Counter((x["match_basis"] or "legal_url", x["link_status"]) for x in links)
    bad_conf = [x for x in links if x["link_status"] == "confirmed" and (not x["evidence"] or not x.get("candidate_event"))]
    covered = Counter((x["item_url"], x["where"], x["quoted"], x["act_key"]) for x in links)
    check("Q15", "act links: every citation has a status; confirmed only with candidate event and evidence; "
          "date-only confirmed only on document-level evidence",
          all((c["item_url"], c["where"], c["quoted"], c["act_key"]) in covered for c in cits) and not bad_conf and not any(
              x["link_status"] == "confirmed" and x["match_basis"].startswith("type+date") and x["evidence_basis"] not in
              ("item_links_same_document", "item_links_gazzetta_act", "gazette_date_stated_and_unique") for x in links),
          {"citation_rows": len(cits), "link_rows": len(links), "by_basis_and_status": {f"{a} | {b}": n for (a, b), n in sorted(lc.items())}})
    pairs = Counter((x["item_url"], x["where"], x["quoted"], x.get("candidate_event")) for x in links if x.get("candidate_event"))
    check("Q15b", "act links: candidate rows unique per citation and event", not pairs or max(pairs.values()) == 1,
          {"candidate_rows": sum(pairs.values())})

    # event_date
    evts = []
    for x in items:
        d, st, basis, q, lag = event_date(parsed[x["item_url"]][0]["_text"], x["published_date"])
        evts.append({"item_url": x["item_url"], "sha256": x["sha256"], "published_date": x["published_date"], "event_date": d,
                     "status": st, "basis": basis, "quoted": q, "lag_days": lag, "rule_version": EVENT_RULE})
    es = Counter(e["status"] for e in evts)
    bad_ev = [e["item_url"] for e in evts if e["event_date"] and (e["event_date"] > e["published_date"] or
              P.it_date(e["quoted"]) != e["event_date"])]
    check("Q16", "event_date: every item once; set only with its quoted date, never after publication",
          len(evts) == len(items) and not bad_ev, {"status": dict(es), "violations": bad_ev})

    corr = json.loads(CORRECTIONS.read_text(encoding="utf-8"))
    disc = (HERE / "DISCREPANCIES.md").read_text(encoding="utf-8")
    check("Q17", "corrections.json: every entry has an issue ID in DISCREPANCIES.md and an exact key",
          all(e.get("issue_id") and f"| {e['issue_id']} |" in disc and e.get("key") for e in corr["corrections"]),
          {"corrections": len(corr["corrections"])})

    # informative: gaps, outliers, duplicates
    months = Counter(x["published_date"][:7] for x in items)
    m, allm = date(2022, 10, 1), []
    while m <= date(2026, 12, 1):
        allm.append(m.isoformat()[:7])
        m = date(m.year + m.month // 12, m.month % 12 + 1, 1)
    per_day = Counter(x["published_date"] for x in items)
    check("I01", "monthly coverage 2022-10..2026-12 (gaps are months with no item)", True,
          {"months": len(allm), "months_without_item": [k for k in allm if not months[k]], "min_month": min(months[k] for k in allm),
           "max_month": max(months.values())}, hard=False)
    bc = sorted(int(x["body_chars"]) for x in items)
    check("I02", "outliers: body length and items per day", True,
          {"body_chars_min": bc[0], "body_chars_p01": bc[len(bc) // 100], "body_chars_p99": bc[-len(bc) // 100], "body_chars_max": bc[-1],
           "max_items_per_day": per_day.most_common(1)[0], "days_with_items": len(per_day)}, hard=False)
    dup = {k: v["groups"] for k, v in prof["duplicates"].items()}
    check("I03", "duplicates and re-issues (OP-008: 2 title pairs, distinct items)", True, dup, hard=False)

    # outputs
    sample, s04_sample = [], {r["item_url"] for r in read_csv(OUT / "s04_relevance_review_sample.csv")}
    by = {x["item_url"]: x for x in items}
    r2 = {r["item_url"]: r for r in rel2}
    for a in classes:
        for b in classes:
            pool = sorted((u for u, c in v1c.items() if c == a and r2[u]["relevance_class"] == b and u not in s04_sample),
                          key=lambda u: sha(("s05:" + u).encode()))
            for u in pool[:4]:
                y = r2[u]
                sample.append({"stratum": f"{a}->{b}", "item_url": u, "published_date": by[u]["published_date"],
                               "h1_title": by[u]["h1_title"], "v1_class": a, "v2_class": b, "v2_fuel_terms": y["fuel_terms"],
                               "v2_ignored_fuel_terms": y["ignored_fuel_terms"], "v2_energy_terms": y["energy_terms"],
                               "v2_energy_terms_body_only": y["energy_terms_body_only"],
                               "v2_exclusion_reason": y["exclusion_reason"], "owner_class": "", "owner_note": ""})
    P.write_csv(OUT / "s05_relevance_v2.csv", REL2_COLS, rel2)
    P.write_csv(OUT / "s05_relevance_transitions.csv", ["v1_class", "v2_class", "items"],
                [{"v1_class": a, "v2_class": b, "items": trans[(a, b)]} for a in classes for b in classes])
    P.write_csv(OUT / "s05_relevance_review_sample.csv", SAMPLE_COLS, sample)
    P.write_csv(OUT / "s05_act_links.csv", LINK_COLS, links)
    P.write_csv(OUT / "s05_event_dates.csv", EVT_COLS, evts)
    hard_fail = [c["id"] for c in checks if c["result"] == "FAIL"]
    rep = {"dataset": "official-press", "source_id": SOURCE_ID, "stage": "S05", "script": "validate_official_press.py",
           "result": "HARD CHECKS: FAIL" if hard_fail else "HARD CHECKS: PASS", "failed": hard_fail,
           "provisional_defaults_not_owner_decisions": {
               "OP-006": "published_at_precision = day (visible date only); the datetime attribute stays a verbatim source "
                         "field not used for timing; a date-only item is usable from the next calendar day Europe/Rome (S01)",
               "D10": "relevance_rules_v1 kept unchanged; relevance_rules_v2 is a proposal; neither is certified"},
           "checks": checks,
           "relevance": {"v1": dict(Counter(v1c.values())), "v2": dict(Counter(r["relevance_class"] for r in rel2)),
                         "transitions_v1_to_v2": {f"{a}->{b}": trans[(a, b)] for a in classes for b in classes},
                         "v2_reasons": dict(Counter(r["exclusion_reason"] for r in rel2 if r["exclusion_reason"])),
                         "review_sample_rows": len(sample)},
           "act_links": {"status": dict(Counter(x["link_status"] for x in links)),
                         "candidate_rows": [f"{x['item_url'].rsplit('/', 1)[1][:60]} | {x['act_key']} -> {x['candidate_event']}: "
                                            f"{x['link_status']} ({x['evidence_basis']})" for x in links if x.get("candidate_event")]},
           "event_date": {"rule": EVENT_RULE, "max_lag_days": EVENT_MAX_LAG_DAYS, "status": dict(es),
                          "extracted_equal_publication": sum(1 for e in evts if e["event_date"] and e["lag_days"] == 0)},
           "corrections_applied": len(corr["corrections"])}
    rep["outputs"] = {p.name: sha(p.read_bytes()) for p in sorted(OUT.glob("s05_*.csv"))}
    (OUT / "s05_quality_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, sort_keys=True, default=str) + "\n",
                                                 encoding="utf-8", newline="\n")
    for c in checks:
        print(c["id"], c["result"], c["check"])
    print(json.dumps({k: rep[k] for k in ("relevance", "act_links", "event_date", "outputs")}, ensure_ascii=True, indent=1, default=str))
    print(rep["result"])
    sys.exit(1 if hard_fail else 0)


def selftest():
    r2 = json.loads(RULES_V2.read_text(encoding="utf-8"))
    assert relevance_v2(r2, "Biocarburanti: firmato il decreto", "testo", "")[0] == "not_relevant"
    assert relevance_v2(r2, "Biocarburanti", "testo", "")[6] == r2["default_reasons"]["biofuel_only"]
    assert relevance_v2(r2, "Biocarburanti e carburanti", "x", "")[0:3] == ("fuel", ["carburanti"], ["biocarburanti"])
    assert relevance_v2(r2, "Industria", "consumi di energia", "")[0::6] == ("not_relevant", r2["default_reasons"]["energy_body_only"])
    assert relevance_v2(r2, "Bollette energia", "x", "")[0] == "energy"
    assert relevance_v2(r2, "Industria", "x", "Gas naturale")[0::5] == ("energy", "tags")
    assert relevance_v2(r2, "Prezzo medio", "biocarburanti, gas", "")[0] == "fuel"
    t = "Incontro. Galleria fotografica Roma, 11 novembre 2025 \" > Roma, 11 novembre 2025 Un momento dell'incontro"
    assert event_date(t, "2025-11-12")[0:2] == ("2025-11-11", "extracted")
    assert event_date(t, "2025-11-10")[1] == "rejected_after_publication"
    assert event_date(t, "2026-01-10")[1] == "rejected_lag_over_31_days"
    assert event_date("Galleria fotografica Roma, 1° marzo 2024 e 2 marzo 2024", "2024-03-02")[1] == "ambiguous_multiple_dates"
    assert event_date("Il tavolo si è svolto il 3 marzo 2024.", "2024-03-04")[1] == "none"  # only captions count
    assert event_date("Galleria fotografica Washington, 16 - 18 ottobre 2025", "2025-10-27")[1] == "ambiguous_date_range"
    assert event_date("Galleria fotografica Parigi, 22-23 novembre 2022", "2022-11-22")[1] == "ambiguous_date_range"
    assert re.search(heading_re("L:178/2020"), "SOMMARIO LEGGE 30 dicembre 2020, n. 178.  Bilancio")
    assert not re.search(heading_re("L:178/2020"), "LEGGE 30 dicembre 2020, n. 1780")
    assert re.search(heading_re("DL:33/2026"), '"titolo":"DECRETO-LEGGE 18 marzo 2026, n. 33"')
    h = re.search(heading_re("DPCM:2024-05-20"), "DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI 20 maggio 2024.  X \\(24A02694\\)")
    assert h and CODICE.search("DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI 20 maggio 2024.  X \\(24A02694\\)", h.end()).group(1) == "24A02694"
    assert primary_key("Legge 28 giugno 2019, n. 58 (DL 34/2019, art. 10-bis)", "LAW_20190628_58") == "L:58/2019"
    assert primary_key("x", "32014R0833") == "CELEX:32014R0833"
    assert date_slug("DM:2026-08-04") == "-4-agosto-2026"
    print("SELFTEST PASS")


if __name__ == "__main__":
    {"validate": validate, "selftest": selftest}[sys.argv[1]]()
