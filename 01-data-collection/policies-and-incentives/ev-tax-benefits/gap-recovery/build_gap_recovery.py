"""P05: additive normalization for ev-tax-benefits gap recovery (deterministic; no network, no SQL; needs pdftotext).

Run: python -I gap-recovery/build_gap_recovery.py
Reads only gap-recovery/raw/ (its manifest) and the certified v2 events; never writes outside gap-recovery/.
Outputs (companion source POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS_GAP_RECOVERY):
  processed/gr_policy_benefits.csv  Campania l.r. 36/2020 art. 5 c. 1, 2020 and 2024 wordings
  processed/gr_policy_events.csv    l.r. 36/2020 and l.r. 24/2023 (Campania)
  processed/gr_date_resolutions.csv NULL fills of v2 Piemonte event dates (DISC-EVT-010), with quotes
  corrections.json                  the same fills as exact-key entries; NOT applied to the v2 rows in SQL
  load_gap_recovery_sqlserver.sql   insert-only, two-way reconciling loader (v2 load_block pattern)
"""
import csv, html, io, json, re, subprocess, sys
from datetime import date, timedelta
from pathlib import Path

GR = Path(__file__).resolve().parent
DS = GR.parent
sys.path.insert(0, str(DS))
import normalize_ev_tax_benefits as v2  # noqa: E402  (field lists, CSV/SQL writers, date parsing)

STAMP = "20261203T161641Z"
SOURCE_ID = "POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS_GAP_RECOVERY"
SLUG = "ev-tax-benefits-gap-recovery"
MANIFEST = {r["snapshot_file"].split("/", 1)[1].rsplit(".", 1)[0]: r
            for r in csv.DictReader(io.StringIO((GR / f"raw/SNAPSHOT_MANIFEST_{STAMP}.csv").read_text(encoding="utf-8")))
            if r["status"] == "ok"}
OFFICIAL_URL = MANIFEST["cam_lr36_2020_vigente"]["source_url"]
CAMPANIA_FLAG = "CONDITIONAL_ON_SCRAPPING_EURO0_4"


def sha(stem):
    return MANIFEST[stem]["sha256"]


def retrieved(*stems):
    return max(MANIFEST[s]["retrieved_at_utc"] for s in stems).replace("Z", "")


def text(stem):
    path = GR / "raw" / MANIFEST[stem]["snapshot_file"]
    if path.suffix == ".pdf":
        out = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", str(path), "-"], capture_output=True, check=True)
        return re.sub(r"\s+", " ", out.stdout.decode("utf-8")).strip()
    data = path.read_bytes()
    try:
        body = data.decode("utf-8")
    except UnicodeDecodeError:  # Arianna serves cp1252
        body = data.decode("cp1252")
    body = re.sub(r"(?s)<(script|style)\b.*?</\1>|<[^>]+>", " ", body)
    return re.sub(r"\s+", " ", html.unescape(body)).strip()


def cut(body, start, end):
    """Exact substring from a unique start anchor through the next end anchor; fails loudly otherwise."""
    assert body.count(start) == 1, (start, body.count(start))
    i = body.index(start)
    return body[i:body.index(end, i + len(start)) + len(end)]


def squash(s):
    return re.sub(r"\s+", "", s)


def campania():
    old, new, cons, lr5 = (text(s) for s in ("cam_lr36_2020_storico", "cam_lr24_2023_vigente",
                                             "cam_lr36_2020_vigente", "cam_lr5_2021_vigente"))
    assert old.startswith("Legge regionale 3 agosto 2020, n. 36.")
    c1_2020 = cut(old, "1. Le autovetture immatricolate successivamente", "ibrida - gas metano.")
    entry_2020 = cut(old, "1. La presente legge entra in vigore quindici giorni dopo", "Regione Campania.")
    burc = set(re.findall(r"fonte: http://burc\.regione\.campania\.it n\. (\d+) del (\d{1,2} \w+ \d{4})", old))
    assert len(burc) == 1, burc  # one BURC issue printed on every page
    number, printed = burc.pop()
    gazette_2020 = v2.it_date(printed)
    effective_2020 = (date.fromisoformat(gazette_2020) + timedelta(days=15)).isoformat()  # "quindici giorni dopo"

    assert "Testo vigente della Legge regionale 28 dicembre 2023, n. 24." in new
    c1_2024 = cut(new, "1. Le autovetture immatricolate successivamente", "gas metano/elettrica.")
    c3_2024 = cut(new, "3. Sono agevolabili solo le autovetture nuove", "di cui al comma 1.")
    entry_2024 = cut(new, "Art. 35 (Entrata in vigore)", "gennaio 2024.")
    assert "ed entra in vigore il 1" in entry_2024
    assert "L’articolo 5 della legge regionale 3 agosto 2020, n. 36" in new and "è sostituito dal seguente" in new
    # Later history of art. 5 up to the consolidation of l.r. 36/2020: l.r. 5/2021 only adds c. 3 bis,
    # l.r. 25/2024 changes only c. 2; c. 1 and c. 3 equal the 2024 replacement text.
    assert squash(c1_2024) in squash(cons) and squash(c3_2024) in squash(cons)
    assert "integralmente sostituito dall’articolo 1 della legge regionale 28 dicembre 2023, n. 24, in precedenza già " \
           "modificato dall’articolo 8, comma 1 della legge regionale 29 giugno 2021, n. 5." in cons
    assert "(3) Comma modificato dall’articolo 1, comma 2 della legge regionale 30 dicembre 2024, n. 25." in cons
    art8 = cut(lr5, "Art. 8 (Interventi in materia di qualit", "è aggiunto il seguente: “3 bis.")
    assert "Dopo il comma 3 dell’articolo 5 della legge regionale 3 agosto 2020, n.36" in art8, art8

    rows = []
    rows.append(row("cam_lr36_2020_storico", "IT72_LR36_2020_A5_C1", "LR_CAM_36_2020", "art. 5 c. 1",
                    "Regione Campania testo storico", "alimentazione esclusivamente elettrica",
                    "sono esentate dal pagamento della tassa automobilistica",
                    c1_2020 + " [...] " + entry_2020, duration="per un periodo di sette anni", years="7",
                    valid=(effective_2020, (date(2024, 1, 1) - timedelta(days=1)).isoformat()),
                    basis="STATED_ENTRY_INTO_FORCE_RULE", flag=CAMPANIA_FLAG + ";END_FROM_REPLACEMENT_LR_CAM_24_2023",
                    evidence=("cam_lr24_2023_vigente", "cam_lr5_2021_vigente", "cam_lr36_2020_vigente")))
    rows.append(row("cam_lr24_2023_vigente", "IT72_LR24_2023_A1_ART5_C1", "LR_CAM_24_2023",
                    "art. 1 (l.r. 36/2020 art. 5 c. 1, 3)", "Regione Campania testo vigente al l.r. 20/2024",
                    "alimentazione esclusivamente elettrica o ad idrogeno",
                    "sono esentate dal pagamento della tassa automobilistica",
                    c1_2024 + " [...] " + c3_2024 + " [...] " + entry_2024,
                    duration="per un periodo di otto anni (novantasei mesi)", years="8",
                    valid=("2024-01-01", ""), basis="STATED_EFFECTIVE_DATE",
                    flag=CAMPANIA_FLAG + ";ALSO_HYDROGEN;CONSOLIDATED_TO_LR_CAM_25_2024",
                    evidence=("cam_lr36_2020_vigente",)))
    events = [
        event("cam_lr36_2020_storico", "IT72_LR_36_2020", "Legge regionale 3 agosto 2020, n. 36 (Campania), art. 5",
              "2020-08-03", effective_2020, gazette_2020),
        event("cam_lr24_2023_vigente", "IT72_LR_24_2023",
              "Legge regionale 28 dicembre 2023, n. 24 (Campania), art. 1 (sostituisce l.r. 36/2020 art. 5)",
              "2023-12-28", "2024-01-01", ""),
    ]
    assert number == "157"
    return rows, events


def row(stem, code, act, provision, label, scope, value, text_original, *, duration, years, valid, basis, flag,
        evidence):
    for phrase in (scope, value, duration):
        assert phrase in text_original, (code, phrase)
    return dict(zip(v2.BENEFIT_FIELDS, [
        SOURCE_ID, sha(stem), code, "IT", "REGIONAL", "IT-72", "Regione Campania", act, provision, label,
        "OWNERSHIP_TAX_EXEMPTION", "electric", scope, value, "0", "", duration, years, "", "", "", "",
        valid[0], valid[1], basis, "CONSOLIDATED_NON_AUTHENTIC", text_original, flag, retrieved(stem, *evidence)]))


def event(stem, code, title, enacted, effective, gazette):
    return dict(zip(v2.EVENT_FIELDS, [
        SOURCE_ID, sha(stem), code, "it_regional_act", title, MANIFEST[stem]["source_url"], enacted, "", enacted,
        effective, gazette, gazette, "REGIONAL_GAZETTE" if gazette else "", sha(stem), sha(stem)]))


PIEMONTE = [("IT21_LR_9_2004", "pie_lr9_2004_act"), ("IT21_LR_18_2017", "pie_lr18_2017_act"),
            ("IT21_LR_33_2023", "pie_lr33_2023_act")]
RES_FIELDS = ["issue_id", "table", "source_id", "source_snapshot_sha256", "event_code", "field", "original_value",
              "resolved_value", "evidence_snapshot", "evidence_sha256", "quote"]


def date_resolutions():
    """DISC-EVT-010: gazette and public-known dates of the v2 Piemonte amending acts, printed by Arianna."""
    certified = {r["event_code"]: r for r in csv.DictReader(io.StringIO(
        (DS / "processed/policy_events.csv").read_text(encoding="utf-8")))}
    out = []
    for code, stem in PIEMONTE:
        r, body = certified[code], text(stem)
        found = re.findall(r"\(B\.U\. (\d{1,2} \w+ \d{4})(?:, [^)]*)?\)", body)
        assert len(found) == 1, (stem, found)
        quote = re.search(r"\(B\.U\. [^)]*\)", body)[0]
        gazette = v2.it_date(found[0])
        rule = re.search(r"entra in vigore il giorno della sua pubblicazione sul Bollettino Ufficiale", body, re.I)
        assert rule and gazette == r["effective_date"], (code, gazette, r["effective_date"])  # in force on publication
        for field, value in (("gazette_publication_date", gazette), ("public_known_date", gazette),
                             ("public_date_basis", "REGIONAL_GAZETTE")):
            assert r[field] == "", (code, field)
            out.append(dict(zip(RES_FIELDS, ["DISC-EVT-010", "wds.policy_events", v2.SOURCE_ID,
                                             r["source_snapshot_sha256"], code, field, "", value,
                                             f"gap-recovery/raw/{MANIFEST[stem]['snapshot_file']}", sha(stem), quote])))
    return out


def corrections(res):
    return json.dumps({
        "dataset": "ev-tax-benefits", "scope": "post-S09 gap recovery",
        "policy": "Exact-key NULL fills of certified v2 rows from new primary evidence, each with an issue ID in "
                  "DISCREPANCIES.md. Not applied in SQL: the v2 rows keep their stored values; the fills are a "
                  "documented condition of use.",
        "applied_in_sql": False,
        "corrections": [{"issue_id": r["issue_id"], "table": r["table"],
                         "key": {"source_id": r["source_id"], "source_snapshot_sha256": r["source_snapshot_sha256"],
                                 "event_code": r["event_code"]},
                         "field": r["field"], "original_value": None, "new_value": r["resolved_value"],
                         "evidence_file": r["evidence_snapshot"], "evidence_sha256": r["evidence_sha256"],
                         "quote": r["quote"]} for r in res]}, indent=2, ensure_ascii=False) + "\n"


def sql(benefits, events):
    stems = sorted({s for s in MANIFEST if sha(s) in {r["source_snapshot_sha256"] for r in benefits + events}}
                   | {"cam_lr5_2021_vigente", "cam_lr36_2020_vigente"})  # evidence of the unchanged comma
    snaps = "".join(
        f"IF NOT EXISTS(SELECT 1 FROM wds.source_snapshots WHERE source_id=@s AND snapshot_sha256='{sha(s)}')\n"
        f" INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES(@s,'{sha(s)}',"
        f"N'gap-recovery/raw/{MANIFEST[s]['snapshot_file']}','{retrieved(s)}');\n" for s in stems)
    return ("-- Generated by gap-recovery/build_gap_recovery.py. Insert-only; a differing stored row aborts the load.\n"
            "SET NOCOUNT ON; SET XACT_ABORT ON;\nBEGIN TRANSACTION;\n"
            f"DECLARE @s varchar(64)='{SOURCE_ID}', @n int;\n"
            "IF NOT EXISTS(SELECT 1 FROM wds.data_sources WHERE source_id=@s)\n"
            f" INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES(@s,'policies-and-incentives',"
            f"'{SLUG}','{OFFICIAL_URL}');\n" + snaps
            + v2.load_block("wds.policy_benefits", "#b", benefits, v2.BENEFIT_FIELDS,
                            ["source_id", "source_snapshot_sha256", "benefit_code"], 2)
            + v2.load_block("wds.policy_events", "#e", events, v2.EVENT_FIELDS,
                            ["source_id", "source_snapshot_sha256", "event_code"], 3)
            + "COMMIT;\n")


def build():
    benefits, events = campania()
    res = date_resolutions()
    buf = io.StringIO()
    w = csv.DictWriter(buf, RES_FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(res)
    return {"processed/gr_policy_benefits.csv": v2.csv_text(benefits, v2.BENEFIT_FIELDS),
            "processed/gr_policy_events.csv": v2.csv_text(events, v2.EVENT_FIELDS),
            "processed/gr_date_resolutions.csv": buf.getvalue(),
            "corrections.json": corrections(res),
            "load_gap_recovery_sqlserver.sql": sql(benefits, events)}


def main():
    (GR / "processed").mkdir(exist_ok=True)
    outputs = build()
    for rel, content in outputs.items():
        (GR / rel).write_text(content, encoding="utf-8", newline="")
    print({rel: content.count("\n") for rel, content in outputs.items()})


if __name__ == "__main__":
    main()
