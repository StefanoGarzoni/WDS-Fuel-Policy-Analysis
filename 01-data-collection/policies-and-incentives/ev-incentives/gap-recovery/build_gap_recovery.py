"""Gap recovery S06: additive rows for the 2013-2015 scheme, date resolutions and the amendment scan.

Reads only raw/ (never rewritten) and the certified processed files (never rewritten); writes only
gap-recovery/processed/ and gap-recovery/load_gap_recovery_sqlserver.sql. Run with PYTHONDONTWRITEBYTECODE=1
so that no cache appears next to the fingerprinted modules. Needs pdftotext.
"""
import csv, hashlib, html, io, json, re, subprocess, sys, unicodedata
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
EV = HERE.parent
RAW = EV / "raw"
OUT = HERE / "processed"
sys.path.insert(0, str(EV))
import normalize_ev_incentives as base  # noqa: E402  (read-only reuse of the loader generator)

SOURCE_ID = "POLICIES_AND_INCENTIVES__EV_INCENTIVES_GAP_RECOVERY"
PROGRAM = "MISE_LOW_EMISSION_VEHICLES_2013_2015"
PROGRAM_URL = "https://www.gazzettaufficiale.it/eli/gu/2012/08/11/187/so/171/sg/pdf"
ITALIAN = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()


def read_manifest(path):
    return list(csv.DictReader(path.open(encoding="utf-8")))


def gr_manifest_paths():
    """Gap-recovery manifests are the ones with a `purpose` column (the S09 v1 manifests have none)."""
    found = [p for p in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")) if "purpose" in p.read_text(encoding="utf-8").splitlines()[0]]
    assert found, "no gap-recovery manifest"
    return found


def verified(rows):
    """Re-hash every file named by a manifest row; a changed byte stops the build."""
    for row in rows:
        if row["status"] != "ok":
            continue
        data = (RAW / row["snapshot_file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != row["sha256"] or len(data) != int(row["bytes"]):
            raise ValueError(f"raw snapshot changed: {row['snapshot_file']}")
    return rows


GR = verified([r for m in gr_manifest_paths() for r in read_manifest(m)])
BASE = []
for _m in sorted(RAW.glob("SNAPSHOT_MANIFEST_2026*.csv")):
    if _m not in gr_manifest_paths():
        BASE += [r for r in read_manifest(_m) if r["status"] == "ok"]
BY_SHA = {r["sha256"]: r for r in BASE + GR if r["status"] == "ok"}


def issue(path):
    """Manifest row of the Gazette issue with ELI path e.g. 2012/08/11/187/so/171."""
    rows = [r for r in GR if r["source_url"].endswith(path + "/sg/pdf")]
    assert len(rows) == 1, path
    return rows[0]


@lru_cache(maxsize=None)
def pdf_text(snapshot_file, layout=False):
    path = RAW / snapshot_file
    if path.suffix == ".html":
        out = html.unescape(re.sub(r"<[^>]+>", " ", path.read_bytes().decode("utf-8", "replace")))
    else:
        cmd = ["pdftotext", "-enc", "UTF-8"] + (["-layout"] if layout else []) + [str(path), "-"]
        out = subprocess.run(cmd, capture_output=True, check=True).stdout.decode("utf-8")
    # NFKC folds ligatures (fi); U+2019/U+FFFD (the Gazette fonts' apostrophe, sometimes an accent) become a plain apostrophe.
    out = unicodedata.normalize("NFKC", out).replace("’", "'").replace("�", "'")
    return " ".join(out.replace("-\n", "").split())


def italian_date(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {ITALIAN[int(m) - 1]} {y}"


# --- legal events -----------------------------------------------------------------------
GU = "https://www.gazzettaufficiale.it/eli/gu/"
# code, type, title, issue path, document date, gazette date, effective date, effective proof ("" = none stated)
EVENTS = [
    ("LAW_20120807_134", "legge_conversione", "Legge 7 agosto 2012, n. 134 (DL 83/2012, artt. 17-bis..17-terdecies)",
     "2012/08/11/187/so/171", "2012-08-07", "2012-08-11", "2012-08-12", "gu"),
    ("LAW_20121224_228", "legge", "Legge 24 dicembre 2012, n. 228 (art. 1, commi 422 e 559)",
     "2012/12/29/302/so/212", "2012-12-24", "2012-12-29", "2013-01-01", "nv:decies:2"),
    ("DM_20130111", "decreto_interministeriale", "Decreto 11 gennaio 2013 (incentivi veicoli a basse emissioni, art. 17-undecies c. 4)",
     "2013/02/12/36", "2013-01-11", "2013-02-12", "", ""),
    ("LAW_20141111_164", "legge_conversione", "Legge 11 novembre 2014, n. 164 (DL 133/2014, art. 39)",
     "2014/11/11/262/so/85", "2014-11-11", "2014-11-11", "2014-11-12", "gu"),
]
ENACTED = {code: doc for code, _, _, _, doc, *_ in EVENTS}  # each act prints its own date in its heading


def normattiva(sub, version):
    rows = [r for r in GR if r["purpose"] == f"Normattiva art. 17 sub {sub} version {version}" and r["status"] == "ok"]
    assert len(rows) == 1, (sub, version)
    return rows[0]


SUBARTICLE = {"decies": 10, "undecies": 11}


def evidence(kind, issue_row):
    if kind == "gu":
        return issue_row["sha256"]
    _, art, version = kind.split(":")
    return normattiva(SUBARTICLE[art], int(version))["sha256"]


def build_events():
    rows = []
    for code, kind, title, path, doc, gazette, effective, proof in EVENTS:
        row = issue(path)
        rows.append({"source_id": SOURCE_ID, "source_snapshot_sha256": row["sha256"], "event_code": code,
                     "program_code": PROGRAM, "event_type": kind, "event_title": title, "event_url": row["source_url"],
                     "document_date": doc, "announced_date": "", "enacted_date": doc, "effective_date": effective,
                     "gazette_publication_date": gazette, "site_publication_date": "", "mimit_list_date": "",
                     "public_known_date": gazette, "public_date_basis": "PUBLICATION_STATED",
                     "retrieved_at_utc": row["retrieved_at_utc"], "date_evidence_sha256": row["sha256"],
                     "effective_evidence_sha256": evidence(proof, row) if proof else ""})
    return rows


# --- grant terms: art. 17-decies c. 1, three dated wordings ---------------------------------
BANDS = [("a", 20, 5000, 50, "2013-01-01", "2014-12-31"), ("b", 15, 3500, 50, "2015-01-01", "2015-12-31"),
         ("c", 20, 4000, 95, "2013-01-01", "2014-12-31"), ("d", 15, 3000, 95, "2015-01-01", "2015-12-31"),
         ("e", 20, 2000, 120, "2013-01-01", "2014-12-31"), ("f", 15, 1800, 120, "2015-01-01", "2015-12-31")]
CATEGORY = "L, M1, N1 low-emission (art. 17-bis c. 2)"


def build_terms():
    rows = []

    def add(measure, letter, percent, cap, co2, start, end, scrappage, flag, superseded, note):
        rows.append({"measure_code": measure, "article_ref": f"art. 17-decies c. 1{letter}", "vehicle_category": CATEGORY,
                     "vehicle_condition": f"CO2 <= {co2} g/km{note}", "beneficiary": "any buyer", "scrappage_condition": scrappage,
                     "component": "percent_of_price", "amount_eur": "", "percent_value": str(percent), "cap_eur": str(cap),
                     "price_cap_eur": "", "valid_from": start, "valid_to": end, "superseded_on": superseded, "quality_flag": flag})

    old = "Required: owned/used 12 months, registered 10 years"
    for letter, percent, cap, co2, start, end in BANDS:  # L 134/2012, replaced on the day L 228/2012 applies
        add("LAW_20120807_134", letter, percent, cap, co2, start, end, old, "", "2013-01-01", "")
    for letter, percent, cap, co2, start, end in BANDS:  # L 228/2012 c. 422: start moves to 30 days after the DM; no date stated
        add("LAW_20121224_228", letter, percent, cap, co2, "", end, old, "VALUES_BY_REFERENCE", "2014-11-12",
            "; applies from the 30th day after the DM of art. 17-undecies c. 4 enters into force")
    new = "Required (12-month and 10-year conditions removed)"
    for letter, percent, cap, co2, start, end in BANDS:  # L 164/2014 art. 39: "fino al" percent
        add("LAW_20141111_164", letter, percent, cap, co2, max(start, "2014-11-12"), end, new, "VALUES_BY_REFERENCE", "",
            "; percent is an upper bound (fino al)")
    for i, row in enumerate(rows, 1):
        row["term_id"] = f"G{i:03d}"
    return rows


def build_funding():
    rows = []

    def add(measure, article, item, year, kind, amount):
        rows.append({"measure_code": measure, "article_ref": article, "measure_item": item, "fiscal_year": str(year),
                     "funding_kind": kind, "amount_eur": str(amount), "share_percent": "", "base_amount_eur": ""})

    for year, amount in ((2013, 50), (2014, 45), (2015, 45)):
        add("LAW_20120807_134", "art. 17-undecies c. 1", "1", year, "annual_ceiling_replaced", amount * 10**6)
    add("LAW_20120807_134", "art. 17-undecies c. 2a", "2a", 2013, "reserved_subset", 15 * 10**6)
    add("LAW_20120807_134", "art. 17-undecies c. 2b", "2b", 2013, "reserved_subset", 35 * 10**6)
    add("LAW_20120807_134", "art. 17-undecies c. 4", "4", 2013, "minimum_quota", 5 * 10**6)
    for year, amount in ((2013, 40), (2014, 35), (2015, 45)):  # as printed in the Gazette note to c. 559
        add("LAW_20121224_228", "art. 17-undecies c. 1 (L 228/2012 c. 559)", "1", year, "annual_ceiling_restated", amount * 10**6)
    for i, row in enumerate(rows, 1):
        row["funding_id"] = f"H{i:03d}"
    return rows


# --- date resolutions (documentation level, not loaded) ---------------------------------
DECREE_TYPES = {"legge", "legge_conversione", "decreto_legge", "dpcm", "decreto_direttoriale", "decreto_interministeriale"}


def base_events():
    return list(csv.DictReader((EV / "processed" / "ev_incentives_normative_events.csv").open(encoding="utf-8")))


def date_resolutions():
    rows = []
    gu_2026 = issue("2026/07/07/155")
    gu_2024 = issue("2024/10/01/230")
    rows.append(("EVI-003", "DPCM_20260610", "enacted_date", "", "2026-06-10", gu_2026["sha256"],
                 "GU n. 155 of 7 July 2026, notice 26A03342: \"decreto del Presidente del Consiglio dei ministri del 10 giugno 2026\"",
                 "The Gazette carries only a notice; art. 9(2) of the DPCM publishes the text on the ministry site."))
    rows.append(("EVI-003", "DPCM_20260610", "gazette_publication_date", "2026-07-07", "2026-07-07", gu_2026["sha256"],
                 "same notice", "Date of the notice (avviso), not of the text: no entry into force depends on it, so it does not precede the 26 June entry into force."))
    rows.append(("EVI-017", "DD_20240923", "enacted_date", "", "2024-09-23", gu_2024["sha256"],
                 "GU n. 230 of 1 October 2024, notice 24A05100: \"decreto del direttore generale ... del 23 settembre 2024\"", ""))
    rows.append(("EVI-017", "DD_20240923", "public_known_date", "2024-09-24", "2024-10-01", gu_2024["sha256"],
                 "same notice: first proven publication", "Basis GAZETTE_NOTICE; the 24 September list date stays unproven. Use 2024-10-01 for leakage-safe joins."))
    for event in base_events():
        code = event["event_code"]
        if event["event_type"] in DECREE_TYPES and event["enacted_date"] == "" and event["document_date"] and code not in {"DPCM_20260610", "DD_20240923"}:
            rows.append(("ENACTED", code, "enacted_date", "", event["document_date"], event["date_evidence_sha256"],
                         f"title/heading of the act prints {italian_date(event['document_date'])}", "Act states its own date; enacted = document date as for the certified decrees."))
    return [dict(zip(("issue_id", "event_code", "field", "previous_value", "resolved_value", "evidence_sha256", "evidence_locator", "note"), r)) for r in rows]


# --- amendment scan over the acquired 2018-2023 corpus (inventory check) -------------------------
CORPUS = {  # base raw file -> act the inventory already covers and its disposition
    "20261201T151023Z/001": ("DPCM_20220804", "applied"), "20261201T151023Z/002": ("DM_20190320", "event only (procedural)"),
    "20261201T151023Z/003": ("LAW_20181230_145", "applied"), "20261201T151023Z/004": ("LAW_20201230_178", "applied"),
    "20261201T152746Z/016": ("LAW_20190628_58", "applied"), "20261201T152746Z/021": ("LAW_20200717_77", "applied"),
    "20261201T152746Z/022": ("DL_20200814_104", "applied"), "20261201T152746Z/023": ("LAW_20201013_126", "applied"),
    "20261201T152746Z/025": ("LAW_20210723_106", "applied"), "20261201T152746Z/026": ("DL_20210910_121", "not applied: procedure and word order"),
    "20261201T152746Z/027": ("LAW_20211109_156", "applied"), "20261201T152746Z/028": ("DL_20211021_146", "applied"),
}
SCAN = re.compile(r"contribut[oi][^.]{0,200}(acquisto|acquistano)[^.]{0,250}(veicol|autoveicol|motocicl|ciclomotor|autovettur)"
                  r"|(acquisto|acquistano)[^.]{0,200}(veicol|autoveicol|autovettur)[^.]{0,250}contribut", re.I | re.S)
SCAN_NOTE = "regex over every page of the acquired issue: purchase grant for vehicles; hits within 3000 characters are one passage"


def amendment_scan():
    rows = []
    for row in BASE:
        if row["snapshot_file"].split("_")[0] not in CORPUS or not row["snapshot_file"].endswith(".pdf"):
            continue
        act, status = CORPUS[row["snapshot_file"].split("_")[0]]
        text = pdf_text(row["snapshot_file"])
        last = -10**9
        for match in SCAN.finditer(text):
            if match.start() - last < 3000:
                continue
            last = match.start()
            rows.append({"snapshot_file": row["snapshot_file"], "sha256": row["sha256"], "offset": match.start(), "act": act,
                         "inventory_status": status, "snippet": text[match.start():match.start() + 140].replace("�", "'")})
    return rows


# --- certified rows added by this step ---------------------------------------------------
def recertified():
    terms = [r for r in csv.DictReader((EV / "processed" / "ev_incentives_grant_terms.csv").open(encoding="utf-8"))
             if r["measure_code"] in {"DPCM_20260610", "DD_20240923"} and r["quality_flag"] in ("", "VALUES_BY_REFERENCE")]
    funding = [r for r in csv.DictReader((EV / "processed" / "ev_incentives_funding.csv").open(encoding="utf-8"))
               if r["measure_code"] in {"DPCM_20260610", "DD_20240923"}]
    rows = [{"table": "base_grant_terms", "row_id": r["term_id"], "reason": "EVI-003" if r["measure_code"] == "DPCM_20260610" else "EVI-017"} for r in terms]
    rows += [{"table": "base_funding", "row_id": r["funding_id"], "reason": "EVI-003" if r["measure_code"] == "DPCM_20260610" else "EVI-017"} for r in funding]
    rows += [{"table": "base_events", "row_id": c, "reason": i} for c, i in (("DPCM_20260610", "EVI-003"), ("DD_20240923", "EVI-017"))]
    return rows


def corrections():
    """Exact-key date entries (event, field, previous value) with independent evidence; additive: v1 processed files stay as certified."""
    return [{"issue_id": r["issue_id"], "key": {"source_id": base.SOURCE_ID, "event_code": r["event_code"], "field": r["field"], "previous_value": r["previous_value"]},
             "resolved_value": r["resolved_value"], "evidence_sha256": r["evidence_sha256"], "evidence_locator": r["evidence_locator"],
             "scope": "gap-recovery additive date resolution; not applied to processed/ev_incentives_*.csv"} for r in date_resolutions()]


def to_csv(rows):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def tables():
    base_cols = {"source_id": SOURCE_ID}
    events = build_events()
    sha = {e["event_code"]: e["source_snapshot_sha256"] for e in events}
    terms = [{**base_cols, "source_snapshot_sha256": sha[r["measure_code"]], "program_code": PROGRAM, **r} for r in build_terms()]
    funding = [{**base_cols, "source_snapshot_sha256": sha[r["measure_code"]], "program_code": PROGRAM, **r} for r in build_funding()]
    program = [{**base_cols, "source_snapshot_sha256": sha["LAW_20120807_134"], "program_code": PROGRAM,
                "program_name": "Incentives for low-emission vehicles 2013-2015 (DL 83/2012 art. 17-decies)", "program_url": PROGRAM_URL}]
    used = {r["source_snapshot_sha256"] for rows in (events, terms, funding) for r in rows} | {r["date_evidence_sha256"] for r in events} \
        | {r["effective_evidence_sha256"] for r in events if r["effective_evidence_sha256"]}
    snapshots = [{**base_cols, "source_snapshot_sha256": s, "raw_file_path": "01-data-collection/policies-and-incentives/ev-incentives/raw/" + BY_SHA[s]["snapshot_file"],
                  "retrieved_at_utc": BY_SHA[s]["retrieved_at_utc"]} for s in sorted(used)]
    return {"program": program, "normative_events": events, "grant_terms": terms, "funding": funding, "snapshots": snapshots}


def loader(tbl):
    base.SOURCE_ID, base.PROGRAM_URL = SOURCE_ID, PROGRAM_URL
    sql = base.loader_sql(tbl)
    assert sql.count("'ev-incentives'") == 1  # the data_sources slug must differ: UNIQUE(category, dataset_slug)
    sql = sql.replace("'ev-incentives'", "'ev-incentives-gap-recovery'").replace("normalize_ev_incentives.py", "gap-recovery/build_gap_recovery.py")
    return sql


def main():
    OUT.mkdir(exist_ok=True)
    tbl = tables()
    for name, rows in (("events", tbl["normative_events"]), ("grant_terms", tbl["grant_terms"]), ("funding", tbl["funding"]),
                       ("program", tbl["program"])):
        (OUT / f"gr_{name}.csv").write_bytes(to_csv(rows))
        print(name, len(rows))
    (OUT / "gr_date_resolutions.csv").write_bytes(to_csv(date_resolutions()))
    (OUT / "gr_amendment_scan.csv").write_bytes(to_csv(amendment_scan()))
    (HERE / "corrections.json").write_text(json.dumps(corrections(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (OUT / "gr_recertified_rows.csv").write_bytes(to_csv(recertified()))
    (HERE / "load_gap_recovery_sqlserver.sql").write_bytes(loader(tbl).encode("utf-8-sig"))
    print("snapshots", len(tbl["snapshots"]))


if __name__ == "__main__":
    main()
