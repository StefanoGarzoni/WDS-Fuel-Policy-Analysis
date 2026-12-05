"""S04 profiling parser for the owner's local OPEC snapshot (D18, D19, D20). No network access, no database write.

usage: python -P parse_opec_decisions.py run | selftest      (needs PyMuPDF: pip install --user pymupdf)
Reads only files listed in raw/SNAPSHOT_MANIFEST_*.csv (hash-checked), DOWNLOAD_LIST_*.csv (series) and
IMAGE_TRANSCRIPTIONS_20261205.csv (curator transcription of the image tables, D20 item 5), and writes processed/s04_*:
  s04_listing_items.csv  every release card on the 25 yearly listing pages (date, place, title, url, selected series)
  s04_releases.csv       one row per saved release: dates from three places, meeting number, event date (event_date_rule_v1)
  s04_tables.csv         every table: html / pdf (text) / image, role, shape, header, unit and unit_source
  s04_table_cells.csv    one row per value cell of a production table, as printed (col = value column, 0 = first after the
                         row label), with row label, column header (where recoverable), page, reading method, unit,
                         flag; HTML cells, PDF word positions (revised reader, OD-010), image transcriptions (OD-006, OD-009)
  s04_image_transcription_sample.csv  5 transcribed tables for the owner to compare against the images (D20 item 5)
  s04_sequence_gaps.csv  meeting numbers missing from the listing titles (OD-005, OD-008)
  s04_profile.json       counts and checks
D19: full release texts are not written; only titles, dates, short phrases and table cells (minimal facts).
"""
import csv, hashlib, html, json, re, sys, urllib.parse
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
RAW, OUT = HERE / "raw", HERE / "processed"
TRANSCRIPTIONS = HERE / "IMAGE_TRANSCRIPTIONS_20261205.csv"
SOURCE_ID = "EVENTS_AND_NEWS__OPEC_DECISIONS"
ATTRIBUTION = "Source: OPEC. © OPEC (Organization of the Petroleum Exporting Countries)"
FLAGS = {("458-30-nov-2016", "IR Iran"): "OD-013 excluded from certification"}  # D20 item 6
SAMPLE = ["277-05-jan-2021", "11-02-jun-2024", "519-20-march-2025", "579-02-november-2025", "597-5-april-2026"]
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
DATE_RE = r"(\d{1,2})(?:st|nd|rd|th)?\s+(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.?,?\s+(\d{4})"
EVENT_RE = re.compile(r"\b(?:on|held on|took place on|convened on)\s+(?:(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s+)?" + DATE_RE, re.I)
QTY_RE = re.compile(r"\d[\d,.]*\s*(?:mb/d|tb/d|kb/d|b/d|bpd|million barrels|thousand barrels|barrels)", re.I)
SEQ = {"conference": re.compile(r"(\d+)(?:st|nd|rd|th)\s+(?:\((?:Extraordinary|Ordinary)\)\s+)?(?:OPEC\s+)?Meeting of the (?:OPEC )?Conference|OPEC (\d+)(?:st|nd|rd|th)\s+(?:\((?:Extraordinary|Ordinary)\)\s+)?Meeting (?:of the Conference )?concludes|^(\d+)(?:st|nd|rd|th) \(Extraordinary\) OPEC Meeting|(\d+)(?:st|nd|rd|th) OPEC Conference", re.I),
       "onomm": re.compile(r"(\d+)(?:st|nd|rd|th)\s+(?:\(?\w+\)?\s+)?OPEC(?: and|,) non-OPEC Ministerial Meeting", re.I),
       "jmmc": re.compile(r"(\d+)(?:st|nd|rd|th)\s+(?:Meeting of the\s+)?(?:Joint Ministerial Monitoring Committee|JMMC)|(?:JMMC\)?|Committee)\s+(?:held|convened)\s+its\s+(\d+)(?:st|nd|rd|th)", re.I)}
ROLE_RE = re.compile(r"b/d|tb/d|quota|production|decrease|increase|adjust|ceiling|target", re.I)
UNIT_RE = re.compile(r"(?<![a-z])(tb/d|kb/d|kbd|mb/d|b/d|t/b|thousand barrels(?: per day| a day)?|barrels per day)(?![a-z])", re.I)
NUM_TOKEN = re.compile(r"^[\-–‐−]?\d[\d,]*(?:\.\d+)?$")
MONTH = re.compile(r"^(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", re.I)
HEADER_WORDS = re.compile(r"(?i)required|reference|production|adjustment|level|effective|country|voluntary|end of")


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def pdate(s):
    d, m, y = re.fullmatch(DATE_RE, s.strip(), re.I).groups()
    return date(int(y), MONTHS[m[:3].lower()], int(d))


def num(tok):
    """Numeric value of a printed token ('1,055', '–48', '‐32', '23,000, ​ 000', '1,007 (2)') or None ('na.', '-', '')."""
    t = re.sub(r"\(\d\)|\*+|\s+|​", "", tok).replace("–", "-").replace("‐", "-").replace("−", "-").replace(",", "")
    return float(t) if re.fullmatch(r"-?\d+(?:\.\d+)?", t) else None


def manifest_files():
    """{relative path: manifest row} for every registered file (hashes are checked when a file is read)."""
    out = {}
    for man in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        for r in csv.DictReader(man.open(encoding="utf-8")):
            out[r["snapshot_file"]] = r
    return out


def read_checked(man, rel):
    b = (RAW / rel).read_bytes()
    assert hashlib.sha256(b).hexdigest() == man[rel]["sha256"], f"snapshot changed: {rel}"
    return b


def release_fields(t):
    """Headline, intro, content and mail-share date of one saved release page."""
    def grab(idname, tag):
        m = re.search(r'(?s)id="%s"[^>]*>(.*?)</%s>' % (idname, tag), t)
        return m.group(1) if m else ""
    head = text(grab("articleHeadline", "h3"))
    intro = text(grab("articleIntro", "p"))
    m = re.search(r'(?s)id="articleContent"[^>]*>(.*?)</article>', t)
    content = m.group(1) if m else ""
    mail = re.search(r"mailto:\?subject=[^\"]*?body=([^\"]+)", t)
    mail_date = ""
    if mail:
        parts = urllib.parse.unquote(html.unescape(mail.group(1))).split("\r\n")
        mail_date = next((p for p in parts if re.fullmatch(DATE_RE, p.strip(), re.I)), "")
    return head, intro, content, mail_date


def event_date_rule_v1(intro, published, series):
    """D20 item 2: the first 'on <date>' phrase of the intro paragraph, kept only if 0-3 days before publication
    (0-45 days for Conference resolutions, published after the meeting). Returns (date or '', verbatim phrase or '')."""
    m = EVENT_RE.search(intro)
    if not m or not published:
        return "", ""
    d = pdate(" ".join(m.groups()))
    lag = (date.fromisoformat(published) - d).days
    return (d.isoformat(), m.group(0)) if 0 <= lag <= (45 if series == "conference_resolutions" else 3) else ("", "")


def html_tables(content):
    tables = []
    for tb in re.findall(r"(?is)<table.*?</table>", content):
        rows = [[text(td) for td in re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", tr)] for tr in re.findall(r"(?is)<tr.*?</tr>", tb)]
        tables.append([r for r in rows if any(r)])
    return tables


def html_value_rows(rows):
    """(row label, [(col, value text)], column headers) of an HTML table: a data row has a label in its first cell and
    only numbers in its other non-empty cells; the rows above the first data row are the header."""
    data, head = [], []
    for r in rows:
        vals = [(ci, v) for ci, v in enumerate(r[1:], 1) if v.replace("​", "").strip()]
        if r and r[0].strip() and vals and all(num(v) is not None for _, v in vals):
            data.append((r[0], vals))
        elif not data:
            head.append(r)
    cols = {ci: " / ".join(h[ci].replace("​", "").strip() for h in head if len(h) > ci and h[ci].strip()) for _, v in data for ci, _ in v}
    return data, cols


def pdf_lines(path):
    """Text lines of a PDF from word positions: words with the same vertical centre (±3 pt), left to right.
    Digit groups split by tiny gaps ('1 706') are joined. Returns [(page, y, [(x0, x1, text)])]."""
    import pymupdf
    out = []
    with pymupdf.open(path) as d:
        for pg in d:
            words = sorted(pg.get_text("words"), key=lambda w: ((w[1] + w[3]) / 2, w[0]))
            cur, y = [], None
            for w in words:
                yc = (w[1] + w[3]) / 2
                if y is None or abs(yc - y) > 3:
                    if cur:
                        out.append((pg.number + 1, y, cur))
                    cur, y = [], yc
                cur.append(w)
            if cur:
                out.append((pg.number + 1, y, cur))
    lines = []
    for page, y, ln in out:
        toks = []
        for w in sorted(ln, key=lambda w: w[0]):
            if toks and re.fullmatch(r"\d+", w[4]) and re.fullmatch(r"[\-–‐−]?\d[\d,]*", toks[-1][2]) and w[0] - toks[-1][1] < 2.5:
                toks[-1] = (toks[-1][0], w[2], toks[-1][2] + w[4])
            else:
                toks.append((w[0], w[2], w[4]))
        lines.append((page, y, toks))
    return lines


def split_line(toks):
    """(label, numeric tokens) of one line; 'OPEC 10' / 'Non-OPEC 10' stay labels; footnote marks are dropped."""
    label, nums = [], []
    for i, t in enumerate(toks):
        clean = re.sub(r"\(\d\)|\*+", "", t)
        if NUM_TOKEN.match(clean) and not (clean == "10" and i > 0 and toks[i - 1].upper().endswith("OPEC") and not nums):
            nums.append(clean)
        elif re.fullmatch(r"\(\d\)", t):
            continue
        elif not nums:
            label.append(t)
        else:
            return None  # text after numbers: prose, not a table row
    return " ".join(label), nums


def phrases(toks, gap=8):
    """Runs of words separated by less than `gap` points: [(x0, x1, text, n_words)]."""
    out = []
    for x0, x1, t in toks:
        if out and x0 - out[-1][1] < gap:
            out[-1] = (out[-1][0], x1, out[-1][2] + " " + t, out[-1][3] + 1)
        else:
            out.append((x0, x1, t, 1))
    return out


def table_rows_pdf(path):
    """Production table of a text PDF read from word positions (S04 revision, OD-010).
    Returns (rows, column labels, head text, notes); a row is {label, page, y, reading, vals: [(col, text)]}.
    Repairs two print layouts: a row whose left numbers sit on a separate line (merged into the neighbouring row that
    has fewer numbers than the table's usual count), and labels printed apart from all their numbers (paired in reading
    order when label-only and number-only lines are equally many: reading 'pdf_words_paired_by_order'). Labels left
    without numbers stay as rows with no figures (for example members exempt from a cut). Each value gets the column
    whose x centre is nearest; column labels are the short header phrases in the 100 pt above the first row."""
    items = []  # [kind, label, [(x0, x1, tok)], page, y, reading]
    lines = pdf_lines(path)
    for page, y, toks in lines:
        sp = split_line([t for _, _, t in toks])
        if sp is None:
            continue
        label, nums = sp
        words = label.split()
        if len(words) > 4 or any(MONTH.match(w) for w in words) or HEADER_WORDS.search(label):
            continue  # header or prose line
        xs = [(x0, x1, re.sub(r"\(\d\)|\*+", "", t)) for x0, x1, t in toks if re.sub(r"\(\d\)|\*+", "", t) in nums][: len(nums)]
        if label and nums:
            items.append(["row", label, xs, page, y, "pdf_words"])
        elif label and re.search(r"[A-Za-z]", label):
            items.append(["label", label, [], page, y, "pdf_words"])
        elif nums:
            items.append(["nums", "", xs, page, y, "pdf_words"])
    counts = Counter(len(i[2]) for i in items if i[0] == "row")
    usual = counts.most_common(1)[0][0] if counts else 0  # for split-row merging; recomputed after pairing below
    notes = []
    for k, it in enumerate(items):  # split rows: a number-only line next to a short row
        if it[0] != "nums":
            continue
        for nb in (k - 1, k + 1):
            if 0 <= nb < len(items) and items[nb][0] == "row" and len(items[nb][2]) + len(it[2]) == usual:
                items[nb][2] = sorted(items[nb][2] + it[2]); it[0] = "used"; notes.append(f"merged split row '{items[nb][1]}'"); break
    labels = [i for i in items if i[0] == "label"]
    numl = [i for i in items if i[0] == "nums"]
    if labels and len(labels) == len(numl):
        for lab, nm in zip(labels, numl):
            lab[0], lab[2], lab[5], nm[0] = "row", nm[2], "pdf_words_paired_by_order", "used"
        notes.append(f"{len(labels)} labels paired by order")
    left = [i[1] for i in items if i[0] == "label"] + [" ".join(t for _, _, t in i[2]) for i in items if i[0] == "nums"]
    if left:
        notes.append("not paired: " + ", ".join(left))
    body = [i for i in items if i[0] in ("row", "label")]
    counts = Counter(len(i[2]) for i in body if i[2])  # after merging and pairing (a fully paired table has no 'row' before)
    usual = counts.most_common(1)[0][0] if counts else 0
    full = [i for i in body if len(i[2]) == usual]
    centres = [median((v[0] + v[1]) / 2 for v in (i[2][j] for i in full)) for j in range(usual)]
    rows = []
    for i in body:
        cols = [min(range(usual), key=lambda j: abs((v[0] + v[1]) / 2 - centres[j])) for v in i[2]] if usual else []
        if len(set(cols)) < len(cols):
            cols = list(range(len(i[2])))  # two values nearest the same column: keep printed order
        rows.append({"label": i[1], "page": i[3], "y": i[4], "reading": i[5], "vals": [(c, v[2]) for c, v in zip(cols, i[2])]})
    first = min((r for r in rows if r["vals"]), key=lambda r: (r["page"], r["y"]), default=None)
    head_lines = [toks for page, y, toks in lines if first and page == first["page"] and first["y"] - 100 < y < first["y"] - 3]
    col_text, head_text = defaultdict(list), " ".join(t for toks in head_lines for _, _, t in toks)
    spacing = min((b - a for a, b in zip(centres, centres[1:])), default=100)
    for toks in head_lines:
        for x0, x1, t, n in phrases(toks):
            inside = [j for j, c in enumerate(centres) if x0 - 5 <= c <= x1 + 5]
            if n >= 6 or len(inside) > 1 or re.fullmatch(r"(\(\d\)|\*+)+", t.replace(" ", "")) or NUM_TOKEN.match(t):
                continue  # title, prose sentence, footnote mark or a table number printed apart from its label
            near = min(range(len(centres)), key=lambda j: abs((x0 + x1) / 2 - centres[j])) if centres else None
            for j in inside or ([near] if near is not None and abs((x0 + x1) / 2 - centres[near]) <= spacing / 2 else []):
                col_text[j].append(t)
    return rows, {j: " ".join(v) for j, v in col_text.items()}, head_text, notes


def unit_of(head_text):
    m = UNIT_RE.search(head_text)
    return (m.group(1), "printed") if m else ("tb/d", "inferred")  # D20 item 4: no printed unit -> tb/d inferred


def run():
    man = manifest_files()
    wanted = {}
    for lst in sorted(HERE.glob("DOWNLOAD_LIST_*.csv")):  # first list and the D20 complement
        wanted.update({r["url"]: r for r in csv.DictReader(lst.open(encoding="utf-8"))})
    tx = defaultdict(list)
    for r in csv.DictReader(TRANSCRIPTIONS.open(encoding="utf-8")):
        tx[(r["release_key"], r["table_ref"])].append(r)
    for rows in tx.values():  # a transcription is bound to the exact bytes it was read from
        assert man[rows[0]["source_file"]]["sha256"] == rows[0]["file_sha256"], rows[0]["source_file"]
        read_checked(man, rows[0]["source_file"])
    OUT.mkdir(exist_ok=True)
    prof = defaultdict(int)

    # 1. listing pages
    listing = []
    for rel, r in sorted(man.items()):
        if r["kind"] != "listing_year_page":
            continue
        t = read_checked(man, rel).decode("utf-8", "replace")
        for m in re.finditer(r'<h1 class="text-2xl font-semibold">(.*?)</h1>\s*<p[^>]*>(.*?)</p>\s*<p[^>]*>.*?</p>\s*<a href="([^"]*pr-detail[^"]*)"', t, re.S):
            title, dp, url = text(m.group(1)), text(m.group(2)), m.group(3)
            url = "https://opec.org/" + url[2:] if url.startswith("./") else url
            d, _, place = dp.partition("|")
            ok = re.fullmatch(DATE_RE, d.strip(), re.I)
            listing.append({"listing_year": re.search(r"(\d{4})\.html$", rel).group(1), "published_date": pdate(d).isoformat() if ok else "",
                            "date_text": d.strip(), "place": place.strip(), "title": title, "url": url, "selected_series": wanted.get(url, {}).get("series", ""),
                            "source_id": SOURCE_ID, "source_snapshot_sha256": r["sha256"]})
    seen, uniq = set(), []
    for x in listing:
        if x["url"] not in seen:
            seen.add(x["url"]); uniq.append(x)
    prof["listing_cards_raw"], prof["listing_items"] = len(listing), len(uniq)
    listing = uniq
    by_url = {x["url"]: x for x in listing}

    # 2. releases, 3. tables and cells
    releases, tables, cells, intros = [], [], [], []
    pdf_by_name = {Path(k).name: (k, v) for k, v in man.items() if v["kind"] == "attachment" and k.lower().endswith(".pdf")}
    assets = defaultdict(list)
    for k, v in man.items():
        if v["kind"] == "page_asset":
            assets[v["linked_from"]].append(k)

    def add_cells(slug, ref, page, sha, unit, usrc, rows):
        """rows: [(row label, reading, [(col, column label, value text)])]."""
        for ri, (label, reading, vals) in enumerate(rows):
            for ci, clab, v in vals:
                cells.append({"source_id": SOURCE_ID, "release_key": slug, "table_ref": ref, "page": page, "row": ri, "col": ci,
                              "row_label": label, "column_label": clab, "value_text": v, "reading": reading, "unit": unit,
                              "unit_source": usrc, "flag": FLAGS.get((slug, label), ""), "file_sha256": sha, "attribution": ATTRIBUTION})

    def add_transcribed(slug, ref, fmt):
        rows = tx.pop((slug, ref), None)
        if rows is None:
            tables.append({"release_key": slug, "table_ref": ref, "file": "", "file_sha256": "", "format": fmt, "page": "", "rows": "", "cols": "",
                           "header": "", "unit": "", "unit_source": "", "reading": "", "table_role": "not transcribed (OD-006)"})
            return
        t0 = rows[0]
        vals = [r for r in rows if r["row"] != ""]
        unit, usrc = (t0["unit_printed"], "printed") if t0["unit_printed"] else ("tb/d", "inferred")
        grid = defaultdict(list)
        for r in vals:
            if r["value_text"]:  # empty printed cells are not facts
                grid[(int(r["row"]), r["row_label"])].append((int(r["col"]), r["column_label"], r["value_text"]))
        heads = dict((int(r["col"]), r["column_label"]) for r in vals)
        tables.append({"release_key": slug, "table_ref": ref, "file": t0["source_file"], "file_sha256": t0["file_sha256"], "format": fmt,
                       "page": "1" if fmt != "image" else "", "rows": len({r["row"] for r in vals}) or "", "cols": (len(heads) + 1) if heads else "",
                       "header": " | ".join(heads[k] for k in sorted(heads)), "unit": unit if vals else "", "unit_source": usrc if vals else "",
                       "reading": "transcribed_from_image" if vals else "", "table_role": t0["table_role"]})
        add_cells(slug, ref, "1" if fmt != "image" else "", t0["file_sha256"], unit, usrc,
                  [(lab, "transcribed_from_image", grid[(ri, lab)]) for ri, lab in sorted(grid)])

    for rel, r in sorted(man.items()):
        if r["kind"] != "release_page":
            continue
        t = read_checked(man, rel).decode("utf-8", "replace")
        head, intro, content, mail_date = release_fields(t)
        intros.append(intro)
        lst = by_url.get(r["url"], {})
        slug = r["url"].rsplit("/", 1)[1][:-5]
        series = wanted.get(r["url"], {}).get("series", "")
        sm = re.search(r"-(\d{1,2})-([a-z]+)-(\d{4})$", slug)
        slug_date = date(int(sm.group(3)), MONTHS[sm.group(2)[:3]], int(sm.group(1))).isoformat() if sm else ""
        body = text(intro + " " + content)
        ev_date, ev_phrase = event_date_rule_v1(text(intro), lst.get("published_date", ""), series)
        mnum = {k: (lambda m: next(g for g in m.groups() if g) if m else "")(p.search(head)) for k, p in SEQ.items()}
        own_imgs = [a for a in assets[Path(rel).name] if re.search(r"\.(png|jpe?g)$", a, re.I)
                    and Path(a).name in t and not re.search(r"1739865647|1740051576", a)]
        linked = [Path(u).name for u in re.findall(r'href="(https?://[^"]+\.pdf)"', content, re.I)]
        htabs = html_tables(content)
        rec = {"source_id": SOURCE_ID, "release_key": slug, "url": r["url"], "snapshot_file": rel, "source_snapshot_sha256": r["sha256"],
               "series": series, "headline": head, "listing_title": lst.get("title", ""),
               "published_date_listing": lst.get("published_date", ""),
               "published_date_mailshare": pdate(mail_date).isoformat() if mail_date else "", "published_date_url": slug_date,
               "place": lst.get("place", ""), "conference_number": mnum["conference"], "onomm_number": mnum["onomm"], "jmmc_number": mnum["jmmc"],
               "extraordinary": "1" if "extraordinary" in head.lower() else "0",
               "event_date": ev_date, "event_date_phrase": ev_phrase, "event_date_rule": "event_date_rule_v1",
               "body_words": len(body.split()), "quantity_mentions": len(QTY_RE.findall(body)),
               "html_tables": len(htabs), "image_tables": len(own_imgs), "linked_pdfs": ";".join(linked),
               "retrieved_at_utc": r["saved_at_utc"]}
        dates = {rec["published_date_listing"], rec["published_date_mailshare"], rec["published_date_url"]} - {""}
        rec["published_date_check"] = "agree" if len(dates) == 1 else ("missing" if not dates else "disagree")
        releases.append(rec)
        for i, rows in enumerate(htabs, 1):
            prod = bool(ROLE_RE.search(" ".join(" ".join(x) for x in rows[:3])))
            data, cols = html_value_rows(rows)
            hdr = " | ".join(rows[0]) if rows else ""
            unit, usrc = unit_of(" ".join(" ".join(x) for x in rows[:3]))
            tables.append({"release_key": slug, "table_ref": f"html:{i}", "file": rel, "file_sha256": r["sha256"], "format": "html",
                           "page": "", "rows": len(data), "cols": max((len(x) for x in rows), default=0),
                           "header": hdr if prod else "(not kept: not a production table)", "unit": unit if prod else "",
                           "unit_source": usrc if prod else "", "reading": "html_cells" if prod else "",
                           "table_role": "production" if prod else "other (e.g. delegation list)"})
            if prod:  # delegation lists (personal names) are not needed and not written (D19 minimal facts)
                add_cells(slug, f"html:{i}", "", r["sha256"], unit, usrc, [(lab, "html_cells", [(ci - 1, cols[ci], v) for ci, v in vals]) for lab, vals in data])
        for a in own_imgs:
            add_transcribed(slug, f"image:{Path(a).name}", "image")
        for name in linked:
            if name not in pdf_by_name:
                prof["linked_pdf_not_saved"] += 1
                continue
            prel, pr = pdf_by_name[name]
            read_checked(man, prel)
            rows, cols, head_text, notes = table_rows_pdf(RAW / prel)
            if not any(x["vals"] for x in rows):
                add_transcribed(slug, f"pdf:{name}", "pdf_no_text_table")
                continue
            ref = f"pdf:{name}:1"
            unit, usrc = unit_of(head_text)
            readings = sorted({x["reading"] for x in rows if x["vals"]})
            pages = sorted({x["page"] for x in rows if x["vals"]})
            tables.append({"release_key": slug, "table_ref": ref, "file": prel, "file_sha256": pr["sha256"], "format": "pdf",
                           "page": ";".join(map(str, pages)), "rows": sum(1 for x in rows if x["vals"]), "cols": len(cols) + 1,
                           "header": " | ".join(cols[j] for j in sorted(cols)), "unit": unit, "unit_source": usrc,
                           "reading": "+".join(readings) + (" (" + "; ".join(notes) + ")" if notes else ""), "table_role": "production"})
            add_cells(slug, ref, pages[0] if len(pages) == 1 else "", pr["sha256"], unit, usrc,
                      [(x["label"], x["reading"], [(c, cols.get(c, ""), v) for c, v in x["vals"]]) for x in rows if x["vals"]])
    assert not tx, f"transcriptions without a table: {sorted(tx)}"

    # 4. meeting-number gaps (listing titles plus release headlines and intros)
    seen_nums = defaultdict(set)
    for s in [x["title"] for x in listing] + [x["headline"] for x in releases] + intros:
        for k, p in SEQ.items():
            for m in p.finditer(s):
                seen_nums[k].add(int(next(g for g in m.groups() if g)))
    gaps = []
    for k, nums in sorted(seen_nums.items()):
        lo, hi = min(nums), max(nums)
        missing = [n for n in range(lo, hi + 1) if n not in nums]
        gaps += [{"series": k, "missing_number": n, "observed_min": lo, "observed_max": hi} for n in missing]
        prof[f"seq_{k}_range"] = f"{lo}-{hi}"
        prof[f"seq_{k}_missing"] = len(missing)

    def write(name, rows):
        with (OUT / name).open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
            w.writeheader(); w.writerows(rows)
    # keep the owner's marks on a re-run (OD-026): same cell key, same value text
    old = OUT / "s04_image_transcription_sample.csv"
    marks = {(r["release_key"], r["table_ref"], r["row"], r["col"], r["value_text"]): r["owner_check"]
             for r in (csv.DictReader(old.open(encoding="utf-8")) if old.exists() else [])}
    sample = [{"image_file": f"raw/{t['file']}", "file_sha256": t["file_sha256"], "release_key": c["release_key"], "table_ref": c["table_ref"],
               "table_role": t["table_role"], "row": c["row"], "col": c["col"], "row_label": c["row_label"], "column_label": c["column_label"],
               "value_text": c["value_text"], "owner_check": marks.get((c["release_key"], c["table_ref"], str(c["row"]), str(c["col"]), c["value_text"]), "")}
              for k in SAMPLE for t in tables if t["release_key"] == k and t["reading"] == "transcribed_from_image"
              for c in cells if (c["release_key"], c["table_ref"]) == (k, t["table_ref"])]
    assert len({s["release_key"] for s in sample}) == len(SAMPLE)
    write("s04_listing_items.csv", listing)
    write("s04_releases.csv", releases)
    write("s04_tables.csv", tables)
    write("s04_table_cells.csv", cells)
    write("s04_image_transcription_sample.csv", sample)
    write("s04_sequence_gaps.csv", gaps or [{"series": "", "missing_number": "", "observed_min": "", "observed_max": ""}])
    prof.update({"releases": len(releases), "selected_in_listing": sum(1 for x in listing if x["selected_series"]),
                 "published_date_check": dict(Counter(x["published_date_check"] for x in releases)),
                 "headline_differs_from_listing_title": sum(1 for x in releases if x["headline"] != x["listing_title"]),
                 "event_date_rule_v1_dates": sum(1 for x in releases if x["event_date"]),
                 "event_date_rule_v1_by_series": dict(Counter(x["series"] for x in releases if x["event_date"])),
                 "tables_by_format": dict(Counter(x["format"] for x in tables)), "tables_by_role": dict(Counter(x["table_role"] for x in tables)),
                 "table_cells": len(cells), "table_cells_by_reading": dict(Counter(c["reading"] for c in cells)),
                 "tables_by_unit": dict(Counter(f"{x['unit']} ({x['unit_source']})" for x in tables if x["unit"])),
                 "flagged_cells": dict(Counter(c["flag"] for c in cells if c["flag"])),
                 "sample_tables": SAMPLE, "sample_cells": len(sample),
                 "releases_with_quantity_mentions": sum(1 for x in releases if x["quantity_mentions"]),
                 "series": dict(Counter(x["series"] for x in releases)),
                 "published_years": f"{min(x['published_date_listing'] for x in releases)}..{max(x['published_date_listing'] for x in releases)}",
                 "listing_items_without_date": [x["url"] for x in listing if not x["published_date"]]})
    (OUT / "s04_profile.json").write_text(json.dumps(dict(prof), indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(dict(prof), indent=1, sort_keys=True, ensure_ascii=False))
    return 0


def selftest():
    assert pdate("05 Oct 2022") == date(2022, 10, 5) and pdate("10 December 2025") == date(2025, 12, 10) and pdate("1st Feb. 2007") == date(2007, 2, 1)
    m = EVENT_RE.search("took place in person at the OPEC Secretariat in Vienna, Austria, on Wednesday, 5 October 2022.")
    assert m and pdate(" ".join(m.groups())) == date(2022, 10, 5)
    # event_date_rule_v1: window 0-3 days (0-45 for conference_resolutions), intro only, otherwise empty
    intro = "The 33rd ONOMM was held on Wednesday, 5 October 2022 in Vienna."
    assert event_date_rule_v1(intro, "2022-10-05", "onomm") == ("2022-10-05", "held on Wednesday, 5 October 2022")
    assert event_date_rule_v1(intro, "2022-10-09", "onomm") == ("", "")          # 4 days: outside 0-3
    assert event_date_rule_v1(intro, "2022-11-10", "conference_resolutions")[0] == "2022-10-05"  # 36 days: inside 0-45
    assert event_date_rule_v1(intro, "2022-10-04", "onomm") == ("", "")          # meeting after publication
    assert event_date_rule_v1("No date here.", "2022-10-05", "onomm") == ("", "")
    assert SEQ["onomm"].search("33rd OPEC and non-OPEC Ministerial Meeting").group(1) == "33"
    assert SEQ["onomm"].search("18th OPEC, non-OPEC Ministerial Meeting called off").group(1) == "18"
    assert SEQ["jmmc"].search("The 45th Meeting of the Joint Ministerial Monitoring Committee (JMMC)").group(1) == "45"
    assert SEQ["jmmc"].search("The Joint Ministerial Monitoring Committee (JMMC) held its 5th meeting").group(2) == "5"
    for s, n in (("OPEC 157th Meeting concludes", "157"), ("OPEC 179th Meeting of the Conference concludes", "179"),
                 ("189th OPEC Conference to take place on 10 December", "189"), ("OPEC 178th (Extraordinary) Meeting of the Conference concludes", "178")):
        c = SEQ["conference"].search(s); assert c and next(g for g in c.groups() if g) == n, s
    assert html_tables("<table><tr><th>Country</th><th>Production(tb/d)</th></tr><tr><td>Algeria</td><td>811</td></tr></table>") == [[["Country", "Production(tb/d)"], ["Algeria", "811"]]]
    data, cols = html_value_rows([["", "Decrease (b/d)"], ["Algeria", "59,000"], ["Total", "23,000, ​ 000"]])
    assert data == [("Algeria", [(1, "59,000")]), ("Total", [(1, "23,000, ​ 000")])] and cols == {1: "Decrease (b/d)"}, (data, cols)
    assert num("1,055") == 1055 and num("–48") == -48 and num("‐32") == -32 and num("abc") is None and num("na.") is None
    assert num("1,007 (2)") == 1007 and num("23,000, ​ 000") == 23000000 and num("-") is None and num("2,4500") == 24500
    assert split_line(["OPEC", "10", "26,689", "-1,273", "25,416"]) == ("OPEC 10", ["26,689", "-1,273", "25,416"])
    assert split_line(["UAE", "3,519", "(1)", "(2)"]) == ("UAE", ["3,519"])
    assert split_line(["Non‐OPEC", "10", "18,320"]) == ("Non‐OPEC 10", ["18,320"])
    assert split_line(["reduction", "of", "600", "tb/d", "production."]) is None
    assert phrases([(10, 40, "Member"), (42, 80, "Country"), (120, 170, "Adjustment")]) == [(10, 80, "Member Country", 2), (120, 170, "Adjustment", 1)]
    assert unit_of("Agreed crude oil production adjustments and levels* (tb/d)") == ("tb/d", "printed")
    assert unit_of("Required Production Table (kbd)") == ("kbd", "printed") and unit_of("Country | Nov 2021 Required Production") == ("tb/d", "inferred")
    # word-position reader on two synthetic PDFs: nearest-column assignment, header, printed unit, pairing by order
    import pymupdf, tempfile
    with tempfile.TemporaryDirectory() as tmp:
        doc = pymupdf.open(); pg = doc.new_page()
        for x, y, s in [(50, 40, "Agreed production levels for the group (tb/d)"), (200, 100, "Reference"), (300, 100, "Level"),
                        (50, 130, "Algeria"), (200, 130, "1,055"), (300, 130, "1,007"), (50, 150, "Angola"), (200, 150, "1,525"),
                        (300, 150, "1,455"), (50, 170, "Gabon"), (300, 170, "177")]:
            pg.insert_text((x, y), s, fontsize=10)
        doc.save(Path(tmp) / "a.pdf")
        rows, cols, head, _ = table_rows_pdf(Path(tmp) / "a.pdf")
        assert [(r["label"], r["vals"]) for r in rows] == [("Algeria", [(0, "1,055"), (1, "1,007")]), ("Angola", [(0, "1,525"), (1, "1,455")]),
                                                         ("Gabon", [(1, "177")])], rows
        assert cols == {0: "Reference", 1: "Level"} and unit_of(head) == ("tb/d", "printed"), (cols, head)
        doc = pymupdf.open(); pg = doc.new_page()
        for x, y, s in [(200, 80, "Required"), (50, 100, "Iraq"), (50, 120, "Kuwait"), (200, 200, "4,651"), (200, 220, "2,811")]:
            pg.insert_text((x, y), s, fontsize=10)
        doc.save(Path(tmp) / "b.pdf")
        rows, cols, head, notes = table_rows_pdf(Path(tmp) / "b.pdf")
        assert [(r["label"], r["reading"], r["vals"]) for r in rows] == [("Iraq", "pdf_words_paired_by_order", [(0, "4,651")]),
                                                                       ("Kuwait", "pdf_words_paired_by_order", [(0, "2,811")])], rows
        assert notes == ["2 labels paired by order"] and unit_of(head) == ("tb/d", "inferred"), (notes, head)
    page = ('<h3 id="articleHeadline">T</h3><p id="articleIntro">I</p></div></section><div id="articleContent"><p>C</p></div></section></article>'
            '<a href="mailto:?subject=x&amp;body=OPEC%0D%0AT%0D%0A05%20Oct%202022%0D%0A">')
    h, i, c, d = release_fields(page)
    assert (h, i, d) == ("T", "I", "05 Oct 2022") and "C" in c, (h, i, c, d)
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit({"run": run, "selftest": selftest}[sys.argv[1]]())
