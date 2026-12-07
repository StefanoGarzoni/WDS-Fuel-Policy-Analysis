"""S04: profile every stored MIMIT press item and listing entry (offline). No database write, raw/ is only read.

usage:
  python -I profile_official_press.py profile    # writes processed/s04_*.csv and processed/s04_profile.json
  python -I profile_official_press.py selftest   # parser asserts on inline fixtures

Inputs: the ok rows of raw/SNAPSHOT_MANIFEST_20261204T152704Z.csv (90 listing pages, 887 items) and
raw/SNAPSHOT_MANIFEST_20261204T192141Z.csv (912 items) (OP-003/OP-004). Snapshot 20261204T144645Z holds only robots.txt;
the orphan folder 20261204T144724Z (OP-002) is not read. Every input is re-hashed against its manifest row.
Pages are untrusted data: they are parsed with regular expressions only, nothing in them is executed or followed.
Source fields are copied verbatim (whitespace trimmed); parsed dates, act keys and relevance are derived columns.
Relevance (D10) follows relevance_rules_v1.json: a keyword rule, not a human judgement.
"""
import csv, hashlib, html, json, re, sys, urllib.parse
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, OUT, CAT = HERE / "raw", HERE / "processed", HERE.parent
REPO = HERE.parent.parent  # 01-data-collection
SITE = "https://www.mimit.gov.it"
SNAPSHOTS = ["20261204T152704Z", "20261204T192141Z"]
RULES = HERE / "relevance_rules_v1.json"
MONTHS_IT = {m: i for i, m in enumerate("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre "
                                        "novembre dicembre".split(), 1)}
MON = "|".join(MONTHS_IT)
ATTACH = re.compile(r"\.(pdf|docx?|xlsx?|pptx?|odt|ods|odp|rtf|zip|rar|7z|p7m|csv|xml|mp4|mp3)(?:[?#]|$)", re.I)
LEGAL_HOSTS = ("gazzettaufficiale.it", "eur-lex.europa.eu", "normattiva.it")
# Italian acts: type + optional date + "n." number (+ "/year" or "del year"), or type + number/year.
IT_TYPES = [("DL", r"decreto[\s-]+legge|d\.\s?l\.|\bdl\b"), ("DLGS", r"decreto\s+legislativo|d\.\s?lgs\.?|\bdlgs\b"),
            ("DPCM", r"\bdpcm\b|decreto\s+del\s+presidente\s+del\s+consiglio\s+dei\s+ministri"),
            ("DPR", r"\bdpr\b|d\.p\.r\.|decreto\s+del\s+presidente\s+della\s+repubblica"),
            ("DM", r"decreto\s+(?:ministeriale|interministeriale|direttoriale)|\bd\.m\."), ("L", r"\blegge\b")]
IT_ACT = re.compile(r"(?P<t>%s)\s*(?:del\s+)?(?:(?P<d>\d{1,2})°?\s+(?P<m>%s)\s+(?P<y1>\d{4}))?\s*,?\s*"
                    r"(?:(?:n\.|n°|numero)\s*(?P<n>\d{1,4})(?:\s*/\s*(?P<y2>\d{4})|\s+del\s+(?P<y3>\d{4}))?"
                    r"|(?P<n2>\d{1,4})\s*/\s*(?P<y4>\d{4})\b)?" % ("|".join(f"(?:{p})" for _, p in IT_TYPES), MON), re.I)
EU_ACT = re.compile(r"(?P<t>regolament[oi]|direttiv[ae]|decisione)\s+(?:delegat[oa]\s+|di\s+esecuzione\s+)?"
                    r"\((?P<org>UE|CE|CEE|PESC|Euratom)\)\s*(?:n\.\s*)?(?P<a>\d{1,4})/(?P<b>\d{1,4})"
                    r"|(?P<t2>direttiva|decisione)\s+(?P<y>\d{4})/(?P<n>\d{1,4})/(?P<org2>UE|CE|CEE|PESC)", re.I)
CELEX_LETTER = {"regolament": "R", "direttiv": "L", "decision": "D"}
NIR = re.compile(r"urn:nir:stato:(decreto\.legge|decreto\.legislativo|legge|decreto\.del\.presidente\.della\.repubblica)"
                 r":(\d{4})-\d{2}-\d{2};(\d+)", re.I)
NIR_TYPE = {"decreto.legge": "DL", "decreto.legislativo": "DLGS", "legge": "L", "decreto.del.presidente.della.repubblica": "DPR"}

ITEM_COLS = ("item_url,snapshot_file,sha256,bytes,retrieved_at_utc,utf8_valid,listing_url,listing_snapshot_file,listing_sha256,"
             "listing_position,listing_date_text,listing_title,og_url,og_title,html_title,h1_title,breadcrumb_section,"
             "published_text,published_datetime_attr,modified_text,modified_datetime_attr,tags,tag_hrefs,joomla_article_id,"
             "body_chars,body_text_sha256,attachment_links,legal_links,"
             "listing_date,published_date,published_attr_local_date,modified_date,date_check").split(",")
CIT_COLS = "item_url,snapshot_file,sha256,where,kind,quoted,act_key,match_basis,policy_timeline_codes,eu_sanctions_codes,category2_codes".split(",")
REL_COLS = "item_url,sha256,relevance_class,fuel_terms,energy_terms,matched_in,exclusion_reason,rule_version".split(",")


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def it_date(s):
    """'02 Dicembre 2026' (any case, optional 'Ultima modifica:') -> '2026-12-02'; '' if not a full Italian date."""
    m = re.search(r"(\d{1,2})°?\s+(%s)\s+(\d{4})" % MON, s or "", re.I)
    return date(int(m[3]), MONTHS_IT[m[2].lower()], int(m[1])).isoformat() if m else ""


def first(pat, h, flags=re.S):
    m = re.search(pat, h, flags)
    return m.group(1) if m else ""


def listing_entries(h):
    """(href, date text, title) per archive entry, as in acquire_official_press.listing_items plus the link text."""
    out = []
    for li in re.findall(r'<li[^>]*class="list-title[^"]*"[^>]*>(.*?)</li>', h, re.S):
        a = re.search(r'<h2[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', li, re.S)
        d = re.search(r'<p class="list-date[^"]*">\s*([^<]*?)\s*</p>', li)
        if a:
            out.append((a.group(1), d.group(1) if d else "", clean(a.group(2))))
    return out


def body_html(h):
    i = h.find('itemprop="articleBody"')
    if i < 0:
        return None
    i = h.find(">", i) + 1
    j = h.find('<div class="article-info text-muted', i)  # the article-info block after the body (1,799 of 1,799)
    return h[i:j] if j > 0 else None


def parse_item(h, url):
    """Source fields of one item page, verbatim (trimmed). Raises if the body cannot be delimited."""
    body = body_html(h)
    if body is None:
        raise ValueError(f"no articleBody block: {url}")
    pub = re.search(r'<div class="published">\s*<time datetime="([^"]*)" itemprop="datePublished">(.*?)</time>', h, re.S)
    mod = re.search(r'<div class="last_update_mise[^"]*">\s*<time datetime="([^"]*)"[^>]*>(.*?)</time>', h, re.S)
    tags = re.search(r'<ul id="tags-sidebar"[^>]*>(.*?)</ul>', h, re.S)
    tag_list = re.findall(r'<li class="tag-\d+[^"]*"[^>]*>.*?<a href="([^"]+)"[^>]*>(.*?)</a>', tags.group(1), re.S) if tags else []
    crumbs = re.findall(r'breadcrumb-item[^>]*>(.*?)</li>', h, re.S)
    hrefs = list(dict.fromkeys(urllib.parse.urljoin(url, html.unescape(x)) for x in re.findall(r'href="([^"]+)"', body)))
    text = clean(body)
    return {
        "og_url": html.unescape(first(r'<meta property="og:url" content="([^"]*)"', h)),
        "og_title": html.unescape(first(r'<meta property="og:title" content="([^"]*)"', h)),
        "html_title": clean(first(r"<title>(.*?)</title>", h)),
        "h1_title": clean(first(r'<h1 itemprop="headline"[^>]*>(.*?)</h1>', h)),
        "breadcrumb_section": " > ".join(clean(c) for c in crumbs[1:-1]),
        "published_text": clean(pub.group(2)) if pub else "", "published_datetime_attr": pub.group(1) if pub else "",
        "modified_text": clean(mod.group(2)) if mod else "", "modified_datetime_attr": mod.group(1) if mod else "",
        "tags": " | ".join(clean(t) for _, t in tag_list), "tag_hrefs": " | ".join(html.unescape(u) for u, _ in tag_list),
        "joomla_article_id": first(r'for="content_vote_(\d+)"', h),
        "body_chars": len(text), "body_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "attachment_links": " | ".join(u for u in hrefs if ATTACH.search(u)),
        "legal_links": " | ".join(u for u in hrefs if any(x in urllib.parse.urlsplit(u).netloc for x in LEGAL_HOSTS)),
        "_text": text,
    }


def celex(kind, a, b, org):
    """CELEX of an EU act cited as a/b: (UE) acts from 2015 are year/number, older ones number/year."""
    a, b = int(a), int(b)
    ya, yb = 1950 <= a <= 2100, 1950 <= b <= 2100
    year, num = (a, b) if ya and (not yb or (org.upper() == "UE" and a >= 2015)) else (b, a)
    if not 1950 <= year <= 2100:
        return ""
    return f"3{year}{next(v for k, v in CELEX_LETTER.items() if kind.lower().startswith(k))}{num:04d}"


def eu_key(m):
    c = celex(m["t"], m["a"], m["b"], m["org"]) if m["t"] else celex(m["t2"], m["y"], m["n"], "UE")
    return "CELEX:" + c if c else ""


def it_key(m):
    t = next(code for code, p in IT_TYPES if re.fullmatch(p, m["t"], re.I))
    n = m["n"] or m["n2"]
    y = m["y2"] or m["y3"] or m["y4"] or m["y1"]
    if n:
        return f"{t}:{int(n)}/{y}" if y else f"{t}:{int(n)}/?"
    if m["y1"] and t in ("DM", "DPCM"):  # decrees usually cited by date only
        return f"{t}:{date(int(m['y1']), MONTHS_IT[m['m'].lower()], int(m['d'])).isoformat()}"
    return ""


def citations(text):
    """(kind, quoted string, act_key) for every legal-act mention; the quoted string is the matched source text."""
    out = []
    for m in IT_ACT.finditer(text):
        k = it_key(m)
        if k:
            out.append(("it_act", m.group(0).strip(" ,"), k))
    for m in EU_ACT.finditer(text):
        k = eu_key(m)
        if k:
            out.append(("eu_act", m.group(0).strip(), k))
    return out


def url_key(u):
    c = re.search(r"CELEX(?::|%3A)(\w+)", u, re.I)
    if c:
        return "CELEX:" + c.group(1).upper()
    n = NIR.search(urllib.parse.unquote(u))
    return f"{NIR_TYPE[n.group(1).lower()]}:{int(n.group(3))}/{n.group(2)}" if n else ""


def loaded_events():
    """act_key -> event codes for the policy_events exports of policy-timeline, eu-sanctions and Category 2 (read only)."""
    files = {"policy_timeline": [CAT / "policy-timeline/processed/policy_events.csv"],
             "eu_sanctions": [CAT / "eu-sanctions/processed/policy_events.csv"],
             "category2": sorted(p for p in (REPO / "policies-and-incentives").rglob("*.csv")
                                 if re.search(r"(^|_)(policy_)?events\.csv$|_events\.csv$", p.name))}
    keys, urls = {g: defaultdict(set) for g in files}, defaultdict(set)
    for g, paths in files.items():
        for p in paths:
            for r in csv.DictReader(p.open(encoding="utf-8", newline="")):
                code = r["event_code"]
                ks = {"CELEX:" + c for c in re.findall(r"\b3\d{4}[A-Z]\d{4}\b", code)}
                ks |= {k for _, _, k in citations(r["event_title"])}
                ks |= {url_key(r["event_url"])} - {""}
                for k in ks:
                    keys[g][k].add(f"{r['source_id']}:{code}")
                urls[r["event_url"].rstrip("/")].add(f"{r['source_id']}:{code}")
    return keys, urls, {g: [str(p.relative_to(REPO)).replace("\\", "/") for p in ps] for g, ps in files.items()}


def relevance(rules, title, text):
    found = {c: {} for c in rules["classes"]}
    for c, pats in rules["classes"].items():
        for where, s in (("title", title), ("body", text)):
            for p in pats:
                for m in re.finditer(p, s, re.I):
                    found[c].setdefault(m.group(0).lower(), set()).add(where)
    cls = next((c for c in rules["precedence"] if found[c]), rules["default_class"])
    where = sorted({w for c in found for ws in found[c].values() for w in ws})
    return cls, {c: sorted(v) for c, v in found.items()}, "+".join(where)


def manifest(stamp):
    return list(csv.DictReader((RAW / f"SNAPSHOT_MANIFEST_{stamp}.csv").open(encoding="utf-8", newline="")))


def read_checked(r):
    b = (RAW / r["snapshot_file"]).read_bytes()
    if hashlib.sha256(b).hexdigest() != r["sha256"] or len(b) != int(r["bytes"]):
        raise SystemExit(f"hash/size mismatch with manifest: {r['snapshot_file']}")
    return b


def write_csv(path, cols, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def profile():
    rules = json.loads(RULES.read_text(encoding="utf-8"))
    rows = {s: manifest(s) for s in SNAPSHOTS}
    listings = [r for r in rows[SNAPSHOTS[0]] if r["kind"] == "listing" and r["status"] == "ok"]
    items_ok = {r["url"]: r for s in SNAPSHOTS for r in rows[s] if r["kind"] == "item" and r["status"] == "ok"}
    attach_rows = Counter(r["linked_from"] for s in SNAPSHOTS for r in rows[s] if r["kind"] == "attachment_link")
    entries = []
    for lr in listings:
        h = read_checked(lr).decode("utf-8")
        for pos, (href, dtext, title) in enumerate(listing_entries(h), 1):
            entries.append((urllib.parse.urljoin(SITE, href), lr, pos, dtext, title))
    assert len(listings) == 90 and len(entries) == 1799 == len({e[0] for e in entries}), (len(listings), len(entries))
    assert {e[0] for e in entries} == set(items_ok), "listing URLs and stored item URLs differ"
    keys, ev_urls, ev_files = loaded_events()
    out, cits, rels, mism = [], [], [], []
    enc_bad = []
    for url, lr, pos, dtext, ltitle in entries:
        r = items_ok[url]
        b = read_checked(r)
        try:
            h, ok8 = b.decode("utf-8"), True
        except UnicodeDecodeError as e:
            h, ok8 = b.decode("utf-8", "replace"), False
            enc_bad.append({"item_url": url, "snapshot_file": r["snapshot_file"], "error": str(e)})
        f = parse_item(h, url)
        row = {"item_url": url, "snapshot_file": r["snapshot_file"], "sha256": r["sha256"], "bytes": r["bytes"],
               "retrieved_at_utc": r["retrieved_at_utc"], "utf8_valid": ok8, "listing_url": lr["url"],
               "listing_snapshot_file": lr["snapshot_file"], "listing_sha256": lr["sha256"], "listing_position": pos,
               "listing_date_text": dtext, "listing_title": ltitle, **f}
        row["listing_date"], row["published_date"] = it_date(dtext), it_date(f["published_text"])
        row["published_attr_local_date"] = f["published_datetime_attr"][:10]
        row["modified_date"] = it_date(f["modified_text"])
        checks = []
        if not row["published_date"]:
            checks.append("item_date_missing")
        elif row["listing_date"] != row["published_date"]:
            checks.append("listing_vs_item_date")
        if row["published_date"] and row["published_attr_local_date"] != row["published_date"]:
            checks.append("item_text_vs_datetime_attr")
        row["date_check"] = ";".join(checks) or "equal"
        if checks:
            mism.append(row)
        out.append(row)
        text = f["_text"]
        for where, s in (("title", f["h1_title"]), ("body", text)):
            for kind, quoted, k in citations(s):
                cits.append({"item_url": url, "snapshot_file": r["snapshot_file"], "sha256": r["sha256"], "where": where,
                             "kind": kind, "quoted": quoted, "act_key": k})
        for u in filter(None, f["legal_links"].split(" | ")):
            cits.append({"item_url": url, "snapshot_file": r["snapshot_file"], "sha256": r["sha256"], "where": "body_link",
                         "kind": "legal_url", "quoted": u, "act_key": url_key(u)})
        cls, found, where = relevance(rules, f["h1_title"], text)
        rels.append({"item_url": url, "sha256": r["sha256"], "relevance_class": cls,
                     "fuel_terms": " | ".join(found.get("fuel", [])), "energy_terms": " | ".join(found.get("energy", [])),
                     "matched_in": where if cls != rules["default_class"] else "",
                     "exclusion_reason": rules["default_reason"] if cls == rules["default_class"] else "",
                     "rule_version": rules["version"]})
    for c in cits:
        # a decree cited by date alone is ambiguous: several decrees can share a date, so such a match is only a lead
        k = c["act_key"]
        c["match_basis"] = ("" if not k else "type+number, year unknown (not matched)" if k.endswith("/?") else
                            "type+date only (ambiguous)" if re.match(r"(DM|DPCM):\d{4}-", k) else
                            "celex" if k.startswith("CELEX") else "type+number+year")
        for g, col in (("policy_timeline", "policy_timeline_codes"), ("eu_sanctions", "eu_sanctions_codes"), ("category2", "category2_codes")):
            c[col] = " | ".join(sorted(keys[g].get(c["act_key"], ())))
    # duplicates / re-issues
    def groups(field, rows=out):
        g = defaultdict(list)
        for x in rows:
            if x[field]:
                g[x[field].casefold() if field.endswith("title") else x[field]].append(x["item_url"])
        return {k: v for k, v in g.items() if len(v) > 1}
    dup = {f: groups(f) for f in ("og_url", "joomla_article_id", "h1_title", "body_text_sha256")}
    rel_count = Counter(x["relevance_class"] for x in rels)
    sample = []
    by_url = {y["item_url"]: y for y in out}
    for cls, w in [("fuel", "title"), ("fuel", "body"), ("energy", "title"), ("energy", "body"), ("not_relevant", "")]:
        # stratum: class x whether a term matched in the title or in the body only; 4 per stratum, fixed by URL hash
        pool = [x for x in rels if x["relevance_class"] == cls and (w == "" or ("title" in x["matched_in"]) == (w == "title"))]
        pool.sort(key=lambda x: hashlib.sha256(x["item_url"].encode()).hexdigest())
        for x in pool[:4]:
            sample.append({"stratum": f"{cls}/{w or 'none'}", **x, "published_date": by_url[x["item_url"]]["published_date"],
                           "h1_title": by_url[x["item_url"]]["h1_title"], "owner_class": "", "owner_note": ""})
    OUT.mkdir(exist_ok=True)
    write_csv(OUT / "s04_items.csv", ITEM_COLS, out)
    write_csv(OUT / "s04_act_citations.csv", CIT_COLS, cits)
    write_csv(OUT / "s04_relevance.csv", REL_COLS, rels)
    write_csv(OUT / "s04_relevance_review_sample.csv", ["stratum", "item_url", "published_date", "h1_title", "relevance_class",
              "fuel_terms", "energy_terms", "matched_in", "owner_class", "owner_note"], sample)
    write_csv(OUT / "s04_date_mismatches.csv", ["item_url", "snapshot_file", "sha256", "listing_snapshot_file", "listing_date_text",
              "published_text", "published_datetime_attr", "listing_date", "published_date", "published_attr_local_date", "date_check"], mism)
    filled = {c: sum(1 for x in out if str(x[c]) not in ("", "0")) for c in ITEM_COLS}
    cited = [c for c in cits if c["act_key"]]
    prof = {
        "inputs": {"snapshots": SNAPSHOTS, "listing_pages": len(listings), "listing_entries": len(entries),
                   "item_pages": len(out), "items_per_snapshot": Counter(x["snapshot_file"].split("/")[0] for x in out),
                   "rules": {"file": RULES.name, "sha256": hashlib.sha256(RULES.read_bytes()).hexdigest()},
                   "loaded_event_files": ev_files},
        "filled": filled,
        "dates": {"listing_min": min(x["listing_date"] for x in out), "listing_max": max(x["listing_date"] for x in out),
                  "published_min": min(x["published_date"] for x in out if x["published_date"]),
                  "published_max": max(x["published_date"] for x in out if x["published_date"]),
                  "date_check": Counter(x["date_check"] for x in out),
                  "datetime_attr_offsets": Counter(x["published_datetime_attr"][19:] for x in out),
                  "datetime_attr_time_00_00_00": sum(1 for x in out if x["published_datetime_attr"][11:19] == "00:00:00"),
                  "items_with_modified": sum(1 for x in out if x["modified_text"]),
                  "modified_before_published": sum(1 for x in out if x["modified_date"] and x["modified_date"] < x["published_date"]),
                  "per_year": Counter(x["published_date"][:4] for x in out)},
        "titles": {"h1_eq_og_title": sum(1 for x in out if x["h1_title"] == x["og_title"]),
                   "h1_eq_listing_title": sum(1 for x in out if x["h1_title"] == x["listing_title"]),
                   "h1_eq_html_title": sum(1 for x in out if x["h1_title"] == x["html_title"])},
        "urls": {"og_url_eq_item_url": sum(1 for x in out if x["og_url"] == x["item_url"]),
                 "og_url_differs": [(x["item_url"], x["og_url"]) for x in out if x["og_url"] != x["item_url"]]},
        "sections": Counter(x["breadcrumb_section"] for x in out),
        "tags": {"items_with_tags": sum(1 for x in out if x["tags"]),
                 "distinct": Counter(t for x in out for t in filter(None, x["tags"].split(" | "))).most_common()},
        "body_chars": {"min": min(x["body_chars"] for x in out), "max": max(x["body_chars"] for x in out),
                       "median": sorted(x["body_chars"] for x in out)[len(out) // 2],
                       "under_200": [x["item_url"] for x in out if x["body_chars"] < 200]},
        "attachments": {"items_with_body_attachment": sum(1 for x in out if x["attachment_links"]),
                        "body_attachment_links": sum(len(x["attachment_links"].split(" | ")) for x in out if x["attachment_links"]),
                        "manifest_attachment_rows": sum(attach_rows.values())},
        "duplicates": {f: {"groups": len(g), "items": sum(len(v) for v in g.values()), "list": g} for f, g in dup.items()},
        "encoding": {"invalid_utf8": enc_bad, "replacement_char_in_text": sum(1 for x in out if "�" in x["_text"])},
        "citations": {"rows": len(cits), "with_act_key": len(cited), "items_citing": len({c["item_url"] for c in cited}),
                      "distinct_act_keys": len({c["act_key"] for c in cited}),
                      "act_keys_without_year": sorted({c["act_key"] for c in cited if c["act_key"].endswith("/?")}),
                      "legal_url_rows": sum(1 for c in cits if c["kind"] == "legal_url"),
                      "items_citing_policy_timeline": len({c["item_url"] for c in cits if c["policy_timeline_codes"]}),
                      "items_citing_eu_sanctions": len({c["item_url"] for c in cits if c["eu_sanctions_codes"]}),
                      "items_citing_category2": len({c["item_url"] for c in cits if c["category2_codes"]}),
                      "acts_policy_timeline": sorted({c["act_key"] for c in cits if c["policy_timeline_codes"]}),
                      "acts_eu_sanctions": sorted({c["act_key"] for c in cits if c["eu_sanctions_codes"]}),
                      "acts_category2": sorted({c["act_key"] for c in cits if c["category2_codes"]})},
        "loaded_event_url_equal_to_press_item": {u: sorted(ev_urls[u]) for u in (x["item_url"] for x in out) if u in ev_urls},
        "relevance": {"counts": rel_count, "fuel_title": sum(1 for x in rels if x["relevance_class"] == "fuel" and "title" in x["matched_in"]),
                      "energy_title": sum(1 for x in rels if x["relevance_class"] == "energy" and "title" in x["matched_in"]),
                      "sample_size": len(sample)},
    }
    prof["outputs"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob("s04_*.csv"))}
    (OUT / "s04_profile.json").write_text(json.dumps(prof, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: prof[k] for k in ("inputs", "dates", "relevance", "outputs")}, ensure_ascii=True, indent=1, default=str))


FIXTURE = """<html><head><title>Carburanti: Urso firma il decreto</title>
<meta property="og:title" content="Carburanti: Urso firma il decreto"/>
<meta property="og:url" content="https://www.mimit.gov.it/it/notizie-stampa/carburanti-urso"/></head><body>
<li itemprop="itemListElement" class="mod-breadcrumbs__item breadcrumb-item"><a href="/it/"><span>Home</span></a></li>
<li itemprop="itemListElement" class="mod-breadcrumbs__item breadcrumb-item"><a href="/it/notizie-stampa"><span itemprop="name">Notizie</span></a></li>
<li aria-current="page" class="mod-breadcrumbs__item breadcrumb-item active"><span>Carburanti</span></li>
<h1 itemprop="headline" class="">
  Carburanti: Urso firma il decreto  </h1>
<div class="published">
\t<time datetime="2023-01-14T18:05:00+01:00" itemprop="datePublished">
\t\t14 Gennaio 2023\t</time>
</div>
<div itemprop="articleBody" class="com-content-article__body">
<p>Il decreto-legge 14 gennaio 2023, n. 5 sui prezzi dei carburanti e il <a href="/images/decreto.pdf">testo</a>.
Il Regolamento (UE) 2022/879 e il Regolamento (UE) n. 833/2014. Vedi
<a href="https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legge:2023-01-14;5">qui</a> e la legge n. 197/2022.</p>
</div>
<div class="article-info text-muted mt-3">
<div class="last_update_mise text-right font-italic small">
\t<time datetime="2023-02-01T10:00:00+01:00" itemprop="datePublished">
\t\tUltima modifica: 01 Febbraio 2023\t</time></div></div>
<ul id="tags-sidebar" class="tags tags-sidebar list-inline mt-4"><h2>Argomenti:</h2>
<li class="tag-2209 tag-list2 mb-2" itemprop="keywords"><span></span>
<a href="/it/component/tags/tag/carburanti" class="label">
\t\tCarburanti\t</a></li></ul>
<form id="content_vote_form"><label for="content_vote_2048319">Valuta</label></form>
</body></html>"""


def selftest():
    assert it_date("02 Dicembre 2026") == "2026-12-02" and it_date("1° MARZO 2023") == "2023-03-01"
    assert it_date("Ultima modifica: 28 Settembre 2026") == "2026-09-28"
    assert all(it_date(f"5 {m} 2024") == f"2024-{i:02d}-05" for m, i in MONTHS_IT.items())
    assert it_date("Dicembre 2026") == "" and it_date("") == ""
    try:
        it_date("31 Febbraio 2023")
        raise AssertionError("invalid calendar date accepted")
    except ValueError:
        pass
    f = parse_item(FIXTURE, "https://www.mimit.gov.it/it/notizie-stampa/carburanti-urso")
    assert f["h1_title"] == f["og_title"] == f["html_title"] == "Carburanti: Urso firma il decreto"
    assert f["og_url"] == "https://www.mimit.gov.it/it/notizie-stampa/carburanti-urso"
    assert f["breadcrumb_section"] == "Notizie" and f["joomla_article_id"] == "2048319"
    assert (f["published_text"], f["published_datetime_attr"]) == ("14 Gennaio 2023", "2023-01-14T18:05:00+01:00")
    assert (f["modified_text"], it_date(f["modified_text"])) == ("Ultima modifica: 01 Febbraio 2023", "2023-02-01")
    assert f["tags"] == "Carburanti" and f["tag_hrefs"] == "/it/component/tags/tag/carburanti"
    assert f["attachment_links"] == "https://www.mimit.gov.it/images/decreto.pdf"
    assert f["legal_links"].startswith("https://www.normattiva.it/") and "Ultima modifica" not in f["_text"]
    keys = [k for _, _, k in citations(f["_text"])]
    assert keys == ["DL:5/2023", "L:197/2022", "CELEX:32022R0879", "CELEX:32014R0833"], keys
    assert url_key(f["legal_links"]) == "DL:5/2023"
    assert url_key("https://eur-lex.europa.eu/legal-content/IT/TXT/?uri=CELEX%3A32014R0833") == "CELEX:32014R0833"
    assert [k for _, _, k in citations("DECRETO-LEGGE 30 settembre 2000, n. 268 (Misure urgenti)")] == ["DL:268/2000"]
    assert [k for _, _, k in citations("il dl 21/2022 e il d.lgs. n. 199 del 2021; la legge di bilancio")] == ["DL:21/2022", "DLGS:199/2021"]
    assert [k for _, _, k in citations("decreto ministeriale 10 marzo 2023")] == ["DM:2023-03-10"]
    assert [k for _, _, k in citations("Direttiva 2014/94/UE e Decisione (PESC) 2022/266")] == ["CELEX:32014L0094", "CELEX:32022D0266"]
    rules = json.loads(RULES.read_text(encoding="utf-8"))
    assert relevance(rules, "Carburanti: prezzo medio", "testo")[0] == "fuel"
    assert relevance(rules, "Bollette", "il gas naturale")[0:3:2] == ("energy", "body+title")
    assert relevance(rules, "Bollettino filatelico", "pompe di calore, gasdotto")[0] == "not_relevant"
    print("SELFTEST PASS")


if __name__ == "__main__":
    {"profile": profile, "selftest": selftest}[sys.argv[1]]()
