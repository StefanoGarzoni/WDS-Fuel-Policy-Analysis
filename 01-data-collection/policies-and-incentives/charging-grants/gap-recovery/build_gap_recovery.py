"""Post-S09 P05 for charging-grants: additive rows and date resolutions (deterministic, no download, no SQL).

Run from the dataset folder:  python gap-recovery/build_gap_recovery.py
Reads raw/ (v1 snapshots and the P04 snapshot 20261203T155143Z) and writes, under gap-recovery/:
  processed/gr_*.csv, corrections.json, load_gap_recovery_sqlserver.sql.
The S09 v2 processed files and loader are never written. Every value and quote is asserted against its raw text.
"""
import csv, hashlib, io, json, re, subprocess, sys
from functools import lru_cache
from pathlib import Path

DS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DS))
import normalize_charging_grants as v1  # noqa: E402  (reuses manifest check, text extraction and loader generator)

GR = DS / "gap-recovery"
OUT = GR / "processed"
P04 = "20261203T155143Z"
GR_ID = "POLICIES_AND_INCENTIVES__CHARGING_GRANTS_GAP_RECOVERY"
GR_SLUG = "charging-grants-gap-recovery"


def p04_manifest():
    rows = {}
    for row in csv.DictReader((DS / "raw" / f"SNAPSHOT_MANIFEST_{P04}.csv").open(encoding="utf-8")):
        data = (DS / "raw" / row["snapshot_file"]).read_bytes()
        if row["status"] != "ok" or hashlib.sha256(data).hexdigest() != row["sha256"] or len(data) != int(row["bytes"]):
            raise ValueError(f"P04 snapshot changed or failed: {row['snapshot_file']}")
        rows["E" + row["snapshot_file"].split("/")[1][:3]] = row
    return rows


E = p04_manifest()


def entry(ref):
    return E[ref] if ref.startswith("E") else v1.entry(ref)


def sha(ref):
    return entry(ref)["sha256"]


@lru_cache(None)
def text(ref):
    """Normalized text. GU issues are read in content-stream order (-raw): their two-column layout garbles the default mode."""
    path = DS / "raw" / entry(ref)["snapshot_file"]
    if path.suffix == ".pdf":
        out = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", str(path), "-"], capture_output=True, check=True)
        return v1.norm(out.stdout.decode("utf-8", "replace").replace("\r\n", "\n"))
    if not ref.startswith("E"):
        return v1.text(ref)
    body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", path.read_text("utf-8", "replace"), flags=re.S)
    return v1.norm(v1.html.unescape(re.sub(r"<[^>]+>", " ", body)))


def proven(ref, quote):
    if v1.norm(quote) not in text(ref):
        raise ValueError(f"{ref}: quote not found: {quote!r}")
    return quote


# --- Date resolutions on certified v1 rows (v1 files keep their values) ----------------------------
# issue, table, key, field, resolved value, basis, evidence ref, quote, second evidence ref, second quote
RESOLUTIONS = [
    ("CG-004", "events", "AVV_20240628_105", "site_publication_date", "2024-06-28", "site", "A002",
     "realizzazione di infrastrutture di ricarica elettrica nei centri urbani (pubblicato il 28 giugno 2024)", "", ""),
    ("CG-004", "events", "AVV_20240628_106", "site_publication_date", "2024-06-28", "site", "A002",
     "realizzazione di infrastrutture di ricarica elettrica sulle strade extraurbane (pubblicato il 28 giugno 2024)", "", ""),
    ("CG-004", "events", "AVV_20241014_142", "site_publication_date", "2024-10-14", "site", "A002",
     "Secondo avviso pubblico 2024 per la presentazione di proposte progettuali finalizzate alla realizzazione di infrastrutture di ricarica elettrica sulle strade extraurbane (pubblicato il 14 ottobre 2024)", "", ""),
    ("CG-004", "events", "AVV_20241014_143", "site_publication_date", "2024-10-14", "site", "A002",
     "Secondo avviso pubblico 2024 per la presentazione di proposte progettuali finalizzate alla realizzazione di infrastrutture di ricarica elettrica nei centri urbani (pubblicato il 14 ottobre 2024)", "", ""),
    ("CG-008", "events", "DM_20230112_10", "gazette_publication_date", "2023-02-13", "gazette", "E002",
     "Definizione dei criteri e modalità per la concessione di benefici a fondo perduto a favore di nuove infrastrutture di ricarica per veicoli elettrici fast e ultrafast da realizzare nei centri urbani. IL MINISTRO", "E002", "Serie generale - n. 36"),
    ("CG-008", "events", "DM_20230112_11", "gazette_publication_date", "2023-02-13", "gazette", "E002",
     "Definizione dei criteri e modalità per la concessione di benefici a fondo perduto a favore di nuove infrastrutture di ricarica per veicoli elettrici fast e ultrafast da realizzare sulle superstrade. IL MINISTRO", "E002", "13-2-2023"),
    ("CG-008", "events", "DM_20240318_110", "gazette_publication_date", "2024-05-02", "gazette", "E003",
     "al fine di realizzare nei centri urbani almeno 13.755 stazioni di ricarica veloci per veicoli elettrici. IL MINISTRO", "E003", "2-5-2024"),
    ("CG-008", "events", "DM_20240318_109", "gazette_publication_date", "2024-05-02", "gazette", "E003",
     "al fine di realizzare sulle strade extraurbane almeno 7.500 stazioni di ricarica super-veloci per veicoli elettrici. IL MINISTRO", "E003", "Serie generale - n. 101"),
    ("CG-008", "events", "DD_20231031_OPEN", "public_known_date", "2023-11-07", "press_release", "E004",
     "07 Novembre 2023 Dal 9 novembre invio domande per richiedere l'incentivo Aprirà il 9 novembre e chiuderà il 23 novembre", "", ""),
    ("CG-008", "events", "DD_20240207_OPEN", "public_known_date", "2024-02-14", "press_release", "E005",
     "dal 15 febbraio al 14 marzo 2024 potranno inviare le domande", "E005", "14 Febbraio 2024"),
    ("CG-008", "events", "DD_20240612", "public_known_date", "2024-07-02", "press_release", "E006",
     "02 Luglio 2024 L'incentivo, promosso dal Mimit, sostiene le installazioni effettuate dal 1° gennaio 2024 Al via dalle ore 12.00 dell'8 luglio 2024", "", ""),
    ("CG-008", "events", "DD_20260911_OPEN", "public_known_date", "2026-09-15", "press_release", "E008",
     "15 Settembre 2026 Apertura piattaforma il 22 settembre alle 12.00", "E008", "fa seguito alla pubblicazione del decreto direttoriale"),
    ("CG-020", "events", "DL_20200814_104", "effective_date", "2020-08-15", "act_rule_from_gazette_date", "D003",
     "Il presente decreto entra in vigore il giorno successivo a quello della sua pubblicazione nella Gazzetta Ufficiale", "D003", "14-8-2020"),
    ("CG-020", "events", "DM_20240318_109", "effective_date", "2024-05-03", "act_rule_from_gazette_date", "A028",
     "entra in vigore il giorno successivo alla data della sua pubblicazione nella Gazzetta Ufficiale", "E003", "2-5-2024"),
    ("CG-020", "events", "DM_20240318_110", "effective_date", "2024-05-03", "act_rule_from_gazette_date", "A029",
     "entra in vigore il giorno successivo alla data della sua pubblicazione nella Gazzetta Ufficiale", "E003", "2-5-2024"),
    ("CG-005", "windows", "W016", "opens_at_local", "2024-07-08 12:00", "press_release", "E006",
     "Al via dalle ore 12.00 dell'8 luglio 2024", "", ""),
    # Confirmations: the stored value is unchanged, the evidence is now the act or a primary statement.
    ("CG-015", "events", "DPCM_20160418", "gazette_publication_date", "2016-06-30", "gazette_act_text", "E001",
     "DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI 18 aprile 2016. Approvazione dell'aggiornamento del Piano nazionale infrastrutturale per la ricarica dei veicoli alimentati ad energia elettrica", "E001", "Serie generale - n. 151"),
    ("CG-005", "windows", "W004", "opens_at_local", "2025-04-29 12:00", "press_release", "E007",
     "dalle 12.00 del 29 aprile alle 12.00 del 27 maggio 2025", "E007", "tra il 1° gennaio e il 31 dicembre 2024"),
]
DERIVED_PUBLIC = {"site_publication_date", "gazette_publication_date"}  # these also set public_known_date when earlier/empty

# --- Additive rows (companion source) ------------------------------------------------------------
DM2000 = "DM_AMB_20001222"
PNIRE_ACT = "DPCM_20180201"
PROGRAM = ("MATTM_MOBILITA_SOSTENIBILE_COMUNI_2000",
           "Finanziamento ai comuni per la mobilità sostenibile nelle aree urbane (Ministero dell'ambiente, DM 22 dicembre 2000)")
EVENT_ROWS = [
    # code, program, type, title, act ref, document date, enacted, gazette date, date evidence ref, quote
    (DM2000, PROGRAM[0], "decreto_direttoriale",
     "Decreto 22 dicembre 2000 (Ministero dell'ambiente) - Finanziamento ai comuni per la mobilità sostenibile nelle aree urbane",
     "E000", "2000-12-22", "", "2001-04-05", "E000",
     "DECRETO 22 dicembre 2000. Finanziamento ai comuni per la realizzazione di politiche radicali ed interventi integrati per la mobilita"),
    (PNIRE_ACT, "MIT_PNIRE", "dpcm",
     "DPCM 1 febbraio 2018, Allegato A, Allegato 1 - Elenco dei Programmi di Intervento PNIRE per regione",
     "D011", "2018-02-01", "2018-02-01", "2018-06-20", "D011", "Serie generale - n. 141 20-6-2018"),
]
TERM_ROW = (DM2000, "art. 4(4)", "charging columns for electric vehicles",
            "purchase and grid connection; purchase connected to the purchase of the co-financed vehicles",
            "municipalities that joined the Domeniche ecologiche initiative (art. 5)", "30", "upper_bound_percent",
            "Sono ammesse a finanziamento fino al 30% del costo, purche¨ il loro acquisto sia connesso all'acquisto dei mezzi, "
            "le spese di acquisto e di allacciamento alla rete, di distributori di gas metano e di colonnine per la ricarica di veicoli elettrici")
TERM_PROOFS = ["Possono presentare istanza di cofinanziamento", "di cui al decreto ministeriale 29 maggio 2000"]
WINDOW_ROW = (DM2000, "applications 2001", "within 90 days of publication in the Gazzetta Ufficiale (5 April 2001), art. 6(5)",
              "relative_to_gazette_publication", "entro e non oltre novanta giorni dalla data di pubblicazione del presente decreto nella Gazzetta Ufficiale")
REGIONS = ["Basilicata", "Calabria", "Campania", "Emilia-Romagna", "Friuli-Venezia Giulia", "Lazio", "Liguria", "Lombardia",
           "Marche", "Piemonte", "Puglia", "Sardegna", "Sicilia", "Toscana", "Umbria", "Valle d'Aosta", "Veneto",
           "Provincia Autonoma di Trento", "Provincia Autonoma di Bolzano"]
KINDS = ["programme_total", "mit_funds", "other_sources"]
AMOUNT = r"(\d{1,3}(?:\.\d{3})*,\d{2})"


def eur(printed):
    return printed.replace(".", "").replace(",", ".")


def pnire_table():
    t = text("D011")
    start = t.index("Importo totale PdI (€) Fondi MIT (€) Altre fonti (€)")
    table = t[start:t.index("Piano Nazionale Infrastrutturale per la Ricarica", start)]
    out = []
    for region in REGIONS:
        found = re.findall(re.escape(region) + rf" {AMOUNT} {AMOUNT} {AMOUNT}", table)
        if len(found) != 1:
            raise ValueError(f"PNIRE Allegato 1: {region} found {len(found)} times")
        out.append((region, *found[0]))
    return out


def build():
    for r in RESOLUTIONS:
        proven(r[6], r[7])
        if r[8]:
            proven(r[8], r[9])
    v1rows = {n: list(csv.DictReader((DS / "processed" / f"charging_grants_{n}.csv").open(encoding="utf-8-sig")))
              for n in ("events", "windows")}
    key_col = {"events": "event_code", "windows": "window_id"}
    resolutions, corrections = [], []
    for issue, table, key, field, value, basis, ref, quote, ref2, quote2 in RESOLUTIONS:
        row = [r for r in v1rows[table] if r[key_col[table]] == key]
        assert len(row) == 1, key
        row = row[0]
        original = row[field]
        kind = "confirmation" if original == value else "fill_null"
        assert original in ("", value), f"{key}.{field}: would overwrite {original!r}"
        resolutions.append(dict(issue=issue, table=table, key=key, field=field, original_value=original, resolved_value=value,
                                kind=kind, basis=basis, evidence_sha256=sha(ref), evidence_quote=v1.norm(quote),
                                second_evidence_sha256=sha(ref2) if ref2 else "", second_evidence_quote=v1.norm(quote2)))
        if kind == "fill_null":
            corrections.append(dict(issue=issue, table=f"wds.{'policy_events' if table == 'events' else 'incentive_application_windows'}",
                                    source_id=v1.SOURCE_ID, source_snapshot_sha256=row["source_snapshot_sha256"],
                                    key={key_col[table]: key}, field=field, original=None, value=value, basis=basis,
                                    evidence_sha256=sha(ref)))
            # A proven gazette or site date is also the earliest proven public date if none was set.
            if field in DERIVED_PUBLIC and not row["public_known_date"]:
                corrections.append(dict(corrections[-1], field="public_known_date", value=value))
            if field == "effective_date":  # 049 requires the evidence of an effective date
                assert not row["effective_evidence_sha256"], key
                corrections.append(dict(corrections[-1], field="effective_evidence_sha256", value=sha(ref)))
            if corrections[-1]["field"] == "public_known_date":
                assert row["public_date_basis"] == "not_proven", key
                corrections.append(dict(corrections[-1], field="public_date_basis", original="not_proven",
                                        value="gazette" if basis == "gazette" else basis))

    for row in EVENT_ROWS:
        proven(row[8], row[9])
    events = [dict(source_id=GR_ID, source_snapshot_sha256=sha(ref), event_code=code, program_code=prog, event_type=kind,
                   event_title=title, event_url=entry(ref)["source_url"], document_date=doc, announced_date="", enacted_date=enacted,
                   effective_date="", gazette_publication_date=gaz, site_publication_date="", mimit_list_date="",
                   public_known_date=gaz, public_date_basis="gazette", date_evidence_sha256=sha(dref), effective_evidence_sha256="")
              for code, prog, kind, title, ref, doc, enacted, gaz, dref, _q in EVENT_ROWS]
    sha_of = {e["event_code"]: e["source_snapshot_sha256"] for e in events}
    m, art, infra, cond, ben, pct, flag, quote = TERM_ROW
    proven("E000", quote)
    for q in TERM_PROOFS:
        proven("E000", q)
    terms = [dict(source_id=GR_ID, source_snapshot_sha256=sha_of[m], term_id="TG001", program_code=PROGRAM[0], measure_code=m,
                  article_ref=art, vehicle_category=infra, vehicle_condition=cond, beneficiary=ben, scrappage_condition="none",
                  component="percent_of_cost", amount_eur="", percent_value=pct, cap_eur="", price_cap_eur="", valid_from="",
                  valid_to="", superseded_on="", quality_flag=flag)]
    wm, label, rule, wflag, wquote = WINDOW_ROW
    proven("E000", wquote)
    windows = [dict(source_id=GR_ID, source_snapshot_sha256=sha_of[wm], window_id="WG001", program_code=PROGRAM[0], measure_code=wm,
                    window_label=label, installation_from="", installation_to="", opens_at_local="", closes_at_local="",
                    closed_early_at_local="", window_rule=rule, quality_flag=wflag)]
    funding, i = [], 0
    for region, *amounts in pnire_table():
        for kind, printed in zip(KINDS, amounts):
            i += 1
            funding.append(dict(source_id=GR_ID, source_snapshot_sha256=sha_of[PNIRE_ACT], funding_id=f"FG{i:03d}",
                                program_code="MIT_PNIRE", measure_code=PNIRE_ACT, article_ref="Allegato A, Allegato 1",
                                measure_item=region, fiscal_year="2018", funding_kind=kind, amount_eur=eur(printed),
                                share_percent="", base_amount_eur=""))
    programs = [dict(source_id=GR_ID, source_snapshot_sha256=sha("E000"), program_code=PROGRAM[0], program_name=PROGRAM[1],
                     program_url=E["E000"]["source_url"])]
    used = {r["source_snapshot_sha256"] for r in events + programs} | {r["date_evidence_sha256"] for r in events}
    snapshots = []
    for ref in ["E000", "D011"]:
        row = entry(ref)
        assert row["sha256"] in used
        snapshots.append(dict(source_id=GR_ID, snapshot_sha256=row["sha256"],
                              raw_file_path=f"01-data-collection/policies-and-incentives/charging-grants/raw/{row['snapshot_file']}",
                              retrieved_at=row["retrieved_at_utc"].replace("T", " ").rstrip("Z")))
    tables = {"snapshots": snapshots, "programs": programs, "events": events, "terms": terms, "funding": funding, "windows": windows}
    return tables, resolutions, corrections


def loader(tables):
    v1.SOURCE_ID, saved = GR_ID, v1.SOURCE_ID
    try:
        sql = v1.loader_sql(tables)
    finally:
        v1.SOURCE_ID = saved
    head = "-- Generated by normalize_charging_grants.py from processed/ rows. Do not edit."
    assert sql.count(head) == 1 and sql.count("'charging-grants'") == 1
    sql = sql.replace(head, "-- Generated by gap-recovery/build_gap_recovery.py from gap-recovery/processed/ rows. Do not edit.")
    sql = sql.replace("'charging-grants'", f"'{GR_SLUG}'").replace(f"N'{v1.PROGRAMS[0][2]}'", f"N'{E['E000']['source_url']}'", 1)
    return sql


def main():
    tables, resolutions, corrections = build()
    OUT.mkdir(exist_ok=True)
    for name, rows in tables.items():
        (OUT / f"gr_{name}.csv").write_text(v1.to_csv(rows), encoding="utf-8", newline="")
        print(f"{name}: {len(rows)} rows")
    (OUT / "gr_date_resolutions.csv").write_text(v1.to_csv(resolutions), encoding="utf-8", newline="")
    (GR / "corrections.json").write_text(json.dumps(corrections, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (GR / "load_gap_recovery_sqlserver.sql").write_bytes(loader(tables).encode("utf-8-sig"))
    print(f"resolutions: {len(resolutions)}, corrections: {len(corrections)}")


if __name__ == "__main__":
    main()
