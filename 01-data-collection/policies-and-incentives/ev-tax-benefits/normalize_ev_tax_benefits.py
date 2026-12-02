"""S04-S06: transcribe the acquired ownership-tax benefit provisions into SQL-ready rows (stdlib + pdftotext).

Every text_original is an exact cut from one immutable snapshot; typed values are transcriptions of a phrase
that the tests require to be present in that cut. Nothing is imputed: an ambiguous or unpublished value stays
empty and carries a quality flag that points to DISCREPANCIES.md.
Outputs: processed/policy_benefits.csv, processed/policy_events.csv, load_ev_tax_benefits_sqlserver.sql.
"""
import csv
import html
import io
import json
import re
import subprocess
import zipfile
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE / "raw"
SNAPSHOT = "20261202T142812Z"  # v1 snapshot
SNAPSHOT_R2 = "20261202T151342Z"  # v2 extension: Arianna history, Valle d'Aosta, Trento, BOE metadata
SNAPSHOTS = (SNAPSHOT, SNAPSHOT_R2)
SOURCE_ID = "POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS"
OFFICIAL_URL = "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.del.presidente.della.repubblica:1953-02-05;39"
MANIFEST = {r["snapshot_file"].split("/", 1)[1].rsplit(".", 1)[0]: r for s in SNAPSHOTS
            for r in csv.DictReader((RAW / f"SNAPSHOT_MANIFEST_{s}.csv").read_text(encoding="utf-8").splitlines()) if r["status"] == "ok"}
MONTHS = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()


def sha(stem):
    return MANIFEST[stem]["sha256"]


def retrieved(stem):
    return MANIFEST[stem]["retrieved_at_utc"].replace("Z", "")


def raw_bytes(stem):
    return (RAW / MANIFEST[stem]["snapshot_file"]).read_bytes()


def text(stem):
    """Visible text of a snapshot, whitespace collapsed. Arianna serves ISO-8859-1."""
    data = raw_bytes(stem)
    if stem.endswith("_bu"):
        out = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", str(RAW / MANIFEST[stem]["snapshot_file"]), "-"],
                             capture_output=True, check=True).stdout.decode("utf-8")
        return re.sub(r"\s+", " ", out.replace("-\n", "\n"))
    try:
        body = data.decode("utf-8")
    except UnicodeDecodeError:
        body = data.decode("cp1252")
    body = re.sub(r"(?s)<(script|style)\b.*?</\1>|<[^>]+>", " ", body)
    return re.sub(r"\s+", " ", html.unescape(body)).strip()


def cut(stem, start, end, include_end=True, body=None):
    """Exact substring from start up to end; fails loudly if the anchors are missing or ambiguous."""
    body = text(stem) if body is None else body
    assert body.count(start) == 1, (stem, start, body.count(start))
    i = body.index(start)
    j = body.index(end, i + len(start))
    return body[i:j + len(end) if include_end else j].strip()


def dmy(value):
    d, m, y = re.split(r"[-/.]", value)
    return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"


def it_date(value):
    d, month, y = value.split()
    return f"{int(y):04d}-{MONTHS.index(month.lower()) + 1:02d}-{int(d.rstrip('°º')):02d}"


def in_force(stem):
    found = re.search(r"Testo in vigore dal: (\d{1,2}-\d{1,2}-\d{4})(?: al: (\d{1,2}-\d{1,2}-\d{4}))?", text(stem))
    return dmy(found[1]), dmy(found[2]) if found[2] else ""


BENEFIT_FIELDS = ["source_id", "source_snapshot_sha256", "benefit_code", "country_code", "jurisdiction_level",
                  "jurisdiction_code", "authority", "act_code", "provision", "text_version_label", "benefit_type",
                  "powertrain", "vehicle_scope_original", "benefit_value_original", "payable_share",
                  "max_reduction_pct", "duration_original", "duration_years", "duration_start_basis",
                  "eligibility_from", "eligibility_to", "benefit_end_cap", "valid_from", "valid_to", "validity_basis",
                  "text_status", "text_original", "quality_flag", "retrieved_at_utc"]


def benefit(stem, code, country, level, jurisdiction, authority, act, provision, label, kind, powertrain, scope,
            value, text_original, *, payable="", max_pct="", duration="", years="", start_basis="",
            elig_from="", elig_to="", cap="", valid=("", ""), basis, status, flag="", evidence=()):
    """evidence: further snapshots a value relies on; the row is known only once the latest one was retrieved."""
    for phrase in (scope, value, duration):
        assert not phrase or phrase in text_original, (code, phrase)
    return dict(zip(BENEFIT_FIELDS, [SOURCE_ID, sha(stem), code, country, level, jurisdiction, authority, act, provision,
                                     label, kind, powertrain, scope, value, payable, max_pct, duration, years,
                                     start_basis, elig_from, elig_to, cap, valid[0], valid[1], basis, status,
                                     text_original, flag, max(retrieved(s) for s in (stem, *evidence))]))


def it_national():
    rows = []
    for v in (1, 2, 3):
        stem = f"it_DDPDR_39_1953_art20_v{v}"
        body = cut(stem, "Art. 20.", "articolo precedente", include_end=False)
        scope = {1: "autoveicoli nuovi di fabbricazione italiana azionati da motore elettrico",
                 2: "autoveicoli nuovi ((. . .)) azionati da motore elettrico",
                 3: "autoveicoli ((, i motocicli e i ciclomotori a due, tre o quattro ruote,)) nuovi azionati da motore elettrico"}[v]
        rows.append(benefit(stem, f"IT_DPR39_1953_A20_V{v}", "IT", "NATIONAL", "IT", "Stato", "DPR_39_1953", "art. 20",
                            f"Normattiva v{v}", "OWNERSHIP_TAX_EXEMPTION", "electric", scope,
                            "esenti dal pagamento della tassa di circolazione", body, payable="0",
                            duration="per il periodo di cinque anni a decorrere dalla data del collaudo", years="5",
                            start_basis="TYPE_APPROVAL_TEST_DATE", valid=in_force(stem),
                            basis="NORMATTIVA_VERSION_INTERVAL", status="CONSOLIDATED_NON_AUTHENTIC"))
    for v in range(1, 7):
        stem = f"it_L_449_1997_art17_v{v}"
        head = cut(stem, " 5. L'importo della tassa automobilistica", ":", include_end=False).strip()
        letter = re.search(r"b\) autoveicoli azionati con motore elettrico.*?n\. 39 ?\.", text(stem))[0]
        rows.append(benefit(stem, f"IT_L449_1997_A17_C5B_V{v}", "IT", "NATIONAL", "IT", "Stato", "L_449_1997",
                            "art. 17 c. 5 lett. b", f"Normattiva v{v}", "OWNERSHIP_TAX_REDUCTION", "electric",
                            "autoveicoli azionati con motore elettrico", "ridotto ad un quarto",
                            head + ": [...] " + letter, payable="0.25",
                            duration="per i periodi successivi al quinquennio di esenzione",
                            start_basis="AFTER_NATIONAL_EXEMPTION", valid=in_force(stem),
                            basis="NORMATTIVA_VERSION_INTERVAL", status="CONSOLIDATED_NON_AUTHENTIC"))
    return rows


ARIANNA = "http://arianna.cr.piemonte.it/iterlegcoordweb/"
ARIANNA_PAGE = "it_pie_lr23_2003_arianna_r2"
LEAD_IN = "2. Sono esentati dalla tassa automobilistica le seguenti categorie di veicoli"
# Letter g ends where the next letter starts ("; [n] g bis) "), not at its own reference "alla lettera g bis);".
LETTER_G_END = re.compile(r";\s*(?:\[\d+\]\s*)?(?:g bis|h)\) ")  # g bis exists only from 2008


def letter_g(stem):
    """Lead-in of art. 5 c. 2 and the whole of letter g, as two exact cuts of one Arianna page."""
    body = text(stem)
    lead = cut(stem, LEAD_IN, ":", body=body)
    i = body.index(" g) gli autoveicoli", body.index(LEAD_IN)) + 1
    j = LETTER_G_END.search(body, i).start() + 1
    return lead, body[i:j].strip()


def arianna_timeline():
    """[(label, valid_from, valid_to)] from the timeline of the fresh l.r. 23/2003 page; '' = open end."""
    page = raw_bytes(ARIANNA_PAGE).decode("cp1252")
    found = re.findall(r'"nota":"dal (\d\d/\d\d/\d{4})(?: al (\d\d/\d\d/\d{4}))?",\s*"urn":"[^"]+@[0-9-]+"[^}]*?'
                       r'"label":"(V\d+)"', page)
    return [(label, dmy(start), dmy(end) if end else "") for start, end, label in found]


def arianna_groups():
    """Consecutive Arianna versions with the same letter g (note markers ignored) merged into one interval."""
    groups = []  # [first label, last label, valid_from, valid_to, lead, wording, key]
    for label, start, end in arianna_timeline():
        lead, wording = letter_g(f"it_pie_lr23_2003_arianna_{label}")
        key = re.sub(r"\s*\[\d+\]", "", wording)
        if groups and groups[-1][6] == key:
            groups[-1][1], groups[-1][3] = label, end
        else:
            groups.append([label, label, start, end, lead, wording, key])
    return groups


def piemonte():
    """Regional exemption: the 2016 gazette text plus every Arianna wording of letter g naming electric vehicles.

    The 2016-04-01 wording is carried by the gazette row; the tests require Arianna's text for that interval to
    equal it. Its end date comes from the Arianna timeline.
    """
    bu = "it_pie_lr31_2015_bu"
    enacted = cut(bu, "Art. 7.", "1° aprile 2016")
    assert "La norma di cui all'articolo 3, comma 3, entra in vigore il 1° aprile 2016" in enacted.replace("’", "'")
    letter = cut(bu, "3. La lettera g) del comma 2 dell’articolo 5 della l.r. 23/2003", "motore termico;”.")
    flag = "DURATION_AMBIGUOUS_DISC_EVT_001"
    groups = arianna_groups()
    gazette_group = [g for g in groups if g[2] == "2016-04-01"]
    assert len(gazette_group) == 1, gazette_group
    rows = [benefit(bu, "IT21_LR31_2015_A3C3_LETG", "IT", "REGIONAL", "IT-21", "Regione Piemonte", "LR_PIE_31_2015",
                    "art. 3 c. 3 (l.r. 23/2003 art. 5 c. 2 lett. g)", "BU52S1 2015-12-31", "OWNERSHIP_TAX_EXEMPTION",
                    "electric", "gli autoveicoli elettrici", "Sono esentati dalla tassa automobilistica",
                    cut(bu, LEAD_IN, ":") + " [...] " + letter, payable="0",
                    valid=("2016-04-01", gazette_group[0][3]), basis="STATED_EFFECTIVE_DATE",
                    status="GAZETTE_PUBLICATION", flag=flag + ";END_FROM_ARIANNA_TIMELINE",
                    evidence=(ARIANNA_PAGE,))]
    for first, last, start, end, lead, wording, _ in groups:
        if "elettric" not in wording or start == "2016-04-01":
            continue  # V0 (2003) names no electric vehicle; 2016-04-01 is the gazette row above
        stem = f"it_pie_lr23_2003_arianna_{first}"
        scope = re.search(r"gli autoveicoli(?:, i motoveicoli e ciclomotori)? elettrici", wording)[0]
        rows.append(benefit(stem, f"IT21_LR23_2003_A5C2_LETG_ARIANNA_{first}", "IT", "REGIONAL", "IT-21",
                            "Regione Piemonte", "LR_PIE_23_2003", "art. 5 c. 2 lett. g",
                            f"Arianna {first}-{last}" if first != last else f"Arianna {first}",
                            "OWNERSHIP_TAX_EXEMPTION", "electric", scope, "Sono esentati dalla tassa automobilistica",
                            lead + " [...] " + wording, payable="0", valid=(start, end),
                            basis="ARIANNA_VERSION_INTERVAL", status="CONSOLIDATED_NON_AUTHENTIC",
                            flag=flag if "cinque annualit" in wording else ""))
    arianna = "it_pie_lr23_2003_arianna"
    lead, current = letter_g(arianna)
    rows.append(benefit(arianna, "IT21_LR23_2003_A5C2_LETG_CURRENT", "IT", "REGIONAL", "IT-21", "Regione Piemonte",
                        "LR_PIE_23_2003", "art. 5 c. 2 lett. g", "Arianna consolidated text at retrieval",
                        "OWNERSHIP_TAX_EXEMPTION", "electric", "gli autoveicoli, i motoveicoli e ciclomotori elettrici",
                        "Sono esentati dalla tassa automobilistica", lead + " [...] " + current, payable="0",
                        basis="CONSOLIDATED_CURRENT_AT_RETRIEVAL", status="CONSOLIDATED_NON_AUTHENTIC", flag=flag))
    return rows


def valle_daosta():
    """Three further exempt years after the national five (l.r. 16/2019 art. 12, then l.r. 28/2023 art. 9 c. 7)."""
    old, new = "it_vda_lr16_2019_storico", "it_vda_lr28_2023_vigente"
    art12 = cut(old, "Art. 12 (Esenzione dal pagamento della tassa automobilistica per i veicoli elettrici)", " Art. 13 (",
                include_end=False)
    entry = cut(old, "dichiarata urgente ai sensi", "nel Bollettino ufficiale della Regione.")
    assert "entra in vigore il giorno successivo a quello della sua pubblicazione" in entry, entry
    gazette = re.search(r"\(B\.U\. del (\d{1,2} \w+ \d{4}), n\. 48\)", text(old))[1]
    repeal = cut(new, "3. La presente legge entra in vigore il 1", "sono abrogati.")
    assert "l'articolo 12 della legge regionale 8 ottobre 2019, n. 16" in repeal, repeal
    c7 = cut(new, "7. I veicoli elettrici nuovi sono esentati", "atti impositivi divenuti definitivi.")
    assert c7 in text("it_vda_lr28_2023_storico")  # c. 7-9 unchanged since enactment
    extra = dict(payable="0", duration="per ulteriori tre anni rispetto a quelli previsti dall'articolo 20",
                 years="3", start_basis="AFTER_NATIONAL_EXEMPTION", status="CONSOLIDATED_NON_AUTHENTIC")
    effective_2019 = (date.fromisoformat(it_date(gazette)) + timedelta(days=1)).isoformat()
    return [
        benefit(old, "IT23_LR16_2019_A12_C1", "IT", "REGIONAL", "IT-23", "Regione autonoma Valle d'Aosta",
                "LR_VDA_16_2019", "art. 12 c. 1-2", "Consiglio VdA testo storico", "OWNERSHIP_TAX_EXEMPTION",
                "electric", "I veicoli elettrici nuovi, immatricolati dal 1",
                "sono esentati dal pagamento della tassa automobilistica", art12 + " [...] " + entry,
                elig_from="2019-01-01", valid=(effective_2019, "2023-12-31"), basis="STATED_ENTRY_INTO_FORCE_RULE",
                flag="END_FROM_REPEAL_LR_VDA_28_2023_ART13", evidence=(new,), **extra),
        benefit(new, "IT23_LR28_2023_A9_C7", "IT", "REGIONAL", "IT-23", "Regione autonoma Valle d'Aosta",
                "LR_VDA_28_2023", "art. 9 c. 7-9", "Consiglio VdA testo vigente", "OWNERSHIP_TAX_EXEMPTION",
                "electric", "I veicoli elettrici nuovi", "sono esentati dal pagamento della tassa automobilistica",
                c7 + " [...] " + repeal, valid=("2024-01-01", ""), basis="STATED_EFFECTIVE_DATE", **extra),
    ]


def trento():
    """Provincial extension of the national five-year exemption to vehicles first registered abroad."""
    stem = "it_tn_lp10_1998_testo"
    body = cut(stem, "6 duodecies. A decorrere dal 1", "dalla data di prima immatricolazione.")
    assert text(stem).startswith("Testo aggiornato al 01 gennaio 2026 LEGGE PROVINCIALE 11 settembre 1998, n. 10")
    return [benefit(stem, "ITTN_LP10_1998_A4_C6DUODECIES", "IT", "REGIONAL", "IT-TN", "Provincia autonoma di Trento",
                    "LP_TN_10_1998", "art. 4 c. 6 duodecies", "Codice provinciale, testo al 2026-01-01",
                    "OWNERSHIP_TAX_EXEMPTION", "electric", "in caso di prima immatricolazione estera",
                    "l'esenzione quinquennale prevista dall'articolo 20", body, payable="0",
                    duration="l'esenzione quinquennale", years="5", start_basis="FIRST_REGISTRATION",
                    valid=("2025-01-01", ""), basis="STATED_EFFECTIVE_DATE", status="CONSOLIDATED_NON_AUTHENTIC",
                    flag="POWERTRAIN_BY_REFERENCE_TO_DPR39_ART20")]


def kraftstg():
    stem = "de_kraftstg_xml"
    with zipfile.ZipFile(io.BytesIO(raw_bytes(stem))) as archive:
        xml = archive.read(archive.namelist()[0]).decode("utf-8")
    body = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", xml)))
    para = cut(stem, "§ 3d Steuerbefreiung für Elektrofahrzeuge (1) Von der Steuer", "(+++", include_end=False, body=body)
    first = cut(stem, "(1) Von der Steuer befreit", "(2)", include_end=False, body=para)
    fourth = cut(stem, "(4) Die Absätze 1 bis 3", "als erfüllt feststellt.", body=para)
    common = dict(basis="CONSOLIDATED_CURRENT_AT_RETRIEVAL", status="CONSOLIDATED_NON_AUTHENTIC",
                  flag="EARLIER_VERSIONS_NOT_ACQUIRED_DISC_EVT_002")
    return [
        benefit(stem, "DE_KRAFTSTG_3D_ABS1_CURRENT", "DE", "FEDERAL", "DE", "Bund", "KRAFTSTG_2002", "§ 3d Abs. 1",
                "Stand G v. 22.12.2025 I Nr. 342", "OWNERSHIP_TAX_EXEMPTION", "electric",
                "Elektrofahrzeugen im Sinne des § 9 Absatz 2", "Von der Steuer befreit", first, payable="0",
                duration="für zehn Jahre ab dem Tag der erstmaligen Zulassung", years="10",
                start_basis="FIRST_REGISTRATION", elig_from="2011-05-18", elig_to="2030-12-31", cap="2035-12-31",
                **common),
        # Abs. 4 applies Abs. 1-3 by reference: the duration and cap are not restated, so they stay empty.
        benefit(stem, "DE_KRAFTSTG_3D_ABS4_CURRENT", "DE", "FEDERAL", "DE", "Bund", "KRAFTSTG_2002", "§ 3d Abs. 4",
                "Stand G v. 22.12.2025 I Nr. 342", "OWNERSHIP_TAX_EXEMPTION", "electric_retrofit",
                "nachträglich zu einem Elektrofahrzeug im Sinne des § 9 Absatz 2 umgerüstet",
                "Die Absätze 1 bis 3 gelten entsprechend", fourth, payable="0",
                start_basis="RETROFIT_APPROVAL_DATE", elig_from="2016-05-18", elig_to="2030-12-31", **common),
    ], body


def boe():
    stem = "es_rdl2_2004_a95"
    xml = raw_bytes(stem).decode("utf-8")
    versions = re.findall(r'<version id_norma="([^"]+)" fecha_publicacion="(\d{8})" fecha_vigencia="(\d{8})">', xml)
    assert versions == [("BOE-A-2004-4214", "20040309", "20040310")], versions
    body = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", xml)))
    head = cut(stem, "6. Las ordenanzas fiscales podrán regular", "bonificaciones:", body=body)
    rows = []
    for letter, scope, start, end in (
            ("a", "en función de la clase de carburante que consuma el vehículo", "a) Una bonificación", "medio ambiente."),
            ("b", "en función de las características de los motores de los vehículos", "b) Una bonificación", "medio ambiente.")):
        part = cut(stem, start, end, body=body)
        rows.append(benefit(stem, f"ES_RDL2_2004_A95_6{letter.upper()}", "ES", "NATIONAL", "ES", "Estado",
                            "RDL_2_2004", f"art. 95.6 {letter})", "BOE consolidated version 2004-03-10",
                            "MUNICIPAL_OPTIONAL_TAX_REDUCTION_CAP", "not_specified", scope,
                            "hasta el 75 por ciento", head + " [...] " + part, max_pct="75",
                            valid=("2004-03-10", ""), basis="BOE_FECHA_VIGENCIA", status="OFFICIAL_API_CONSOLIDATED",
                            flag="NOT_EV_SPECIFIC_ENABLING_RULE"))
    return rows


EVENT_FIELDS = ["source_id", "source_snapshot_sha256", "event_code", "event_type", "event_title", "event_url",
                "document_date", "announced_date", "enacted_date", "effective_date", "gazette_publication_date",
                "public_known_date", "public_date_basis", "date_evidence_sha256", "effective_evidence_sha256"]


def event(stem, code, kind, title, url, enacted, effective, gazette, effective_stem, basis="OFFICIAL_JOURNAL"):
    return dict(zip(EVENT_FIELDS, [SOURCE_ID, sha(stem), code, kind, title, url, enacted, "", enacted, effective,
                                   gazette, gazette, basis if gazette else "", sha(stem),
                                   sha(effective_stem) if effective else ""]))


def events(de_body):
    out = []
    for stem, code, url in (("it_DDPDR_39_1953_act", "IT_DPR_39_1953", "decreto.del.presidente.della.repubblica:1953-02-05;39"),
                            ("it_L_449_1997_act", "IT_L_449_1997", "legge:1997-12-27;449")):
        body = text(stem)
        title = re.search(r"((?:DECRETO DEL PRESIDENTE DELLA REPUBBLICA|LEGGE) \d{1,2} \w+ \d{4}, n\. \d+)", body)[1]
        gazette = dmy(re.search(r"\(GU n\.\d+ del (\d\d-\d\d-\d{4})", body)[1])
        first = "it_DDPDR_39_1953_art20_v1" if "39" in code else "it_L_449_1997_art17_v1"
        out.append(event(stem, code, "it_act", title, "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:" + url,
                         it_date(re.search(r"(\d{1,2} \w+ \d{4}), n\.", title)[1]), in_force(first)[0], gazette, first))
    for v in (2, 3):
        stem = f"it_DDPDR_39_1953_art20_v{v}_updates"
        note = re.search(r"La LEGGE (\d{1,2} \w+ \d{4}), n\. (\d+) \((?:in SO n\.\d+, relativo alla )?(?:in )?G\.U\. "
                         r"(\d\d/\d\d/\d{4})", text(stem))
        out.append(event(stem, f"IT_L_{note[2]}_{note[1][-4:]}", "it_amending_act",
                         f"LEGGE {note[1]}, n. {note[2]} (modifica art. 20 DPR 39/1953)",
                         "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:" + it_date(note[1]) + ";" + note[2],
                         it_date(note[1]), in_force(f"it_DDPDR_39_1953_art20_v{v}")[0], dmy(note[3]),
                         f"it_DDPDR_39_1953_art20_v{v}"))
    bu = "it_pie_lr31_2015_bu"
    head = text(bu)[:200]
    assert "REGIONE PIEMONTE BU52S1 31/12/2015" in head and "Legge regionale 30 dicembre 2015, n. 31." in head
    out.append(event(bu, "IT21_LR_31_2015", "it_regional_act",
                     "Legge regionale 30 dicembre 2015, n. 31 (Piemonte), art. 3 c. 3",
                     MANIFEST[bu]["source_url"], "2015-12-30", "2016-04-01", "2015-12-31", bu,
                     basis="REGIONAL_GAZETTE"))
    stand = re.search(r"zuletzt geändert durch Art\. 1 G v\. (\d{1,2}\.\d{1,2}\.\d{4}) I Nr\. (\d+)", de_body)
    out.append(event("de_kraftstg_xml", f"DE_KRAFTSTG_AMEND_{dmy(stand[1]).replace('-', '')}", "de_amending_act",
                     f"Art. 1 G v. {stand[1]} BGBl. I Nr. {stand[2]} (Änderung KraftStG)",
                     MANIFEST["de_kraftstg_xml"]["source_url"], dmy(stand[1]), "", "", ""))
    meta = raw_bytes("es_rdl2_2004_metadatos").decode("utf-8")  # BOE official metadata: all three dates

    def boe_date(tag):
        value = re.search(rf"<{tag}>(\d{{8}})</{tag}>", meta)[1]
        return f"{value[:4]}-{value[4:6]}-{value[6:]}"
    assert "<identificador>BOE-A-2004-4214</identificador>" in meta
    out.append(event("es_rdl2_2004_metadatos", "ES_RDL_2_2004", "es_act",
                     "Real Decreto Legislativo 2/2004 (BOE-A-2004-4214)", "https://www.boe.es/eli/es/rdlg/2004/03/05/2/con",
                     boe_date("fecha_disposicion"), boe_date("fecha_vigencia"), boe_date("fecha_publicacion"),
                     "es_rdl2_2004_metadatos"))
    return out + regional_events()


def regional_events():
    """Valle d'Aosta acts (dates printed in the act page) and the Piemonte acts that changed letter g for EVs.

    Piemonte: the amending act is named by the Arianna note of the version it opens; its date comes from the act
    URN linked in that page; the effective date is the version start in the Arianna timeline. Gazette dates of
    these acts are not acquired and stay empty.
    """
    out = []
    for stem, code, number, year in (("it_vda_lr16_2019_storico", "IT23_LR_16_2019", 16, 2019),
                                     ("it_vda_lr28_2023_vigente", "IT23_LR_28_2023", 28, 2023)):
        body = text(stem)
        head = re.search(rf"Legge regionale (\d{{1,2}} \w+ {year}), n\. {number} .{{0,400}}?\(B\.U\. del "
                         rf"(\d{{1,2}} \w+ {year}), n\. \d+\)", body)
        enacted, gazette = it_date(head[1]), it_date(head[2])
        effective = ((date.fromisoformat(gazette) + timedelta(days=1)).isoformat() if number == 16 else "2024-01-01")
        assert number == 16 or "La presente legge entra in vigore il 1" in body
        out.append(event(stem, code, "it_regional_act", f"Legge regionale {head[1]}, n. {number} (Valle d'Aosta)",
                         MANIFEST[stem]["source_url"], enacted, effective, gazette, stem, basis="REGIONAL_GAZETTE"))
    starts = {label: start for label, start, _ in arianna_timeline()}
    for label, note, number, year in (("V1", r"\[5\] La lettera g del comma 2 dell'articolo 5", 9, 2004),
                                      ("V9", r"\[7\] Nella lettera g\) del comma 2 dell'articolo 5", 18, 2017),
                                      ("V13", r"Nella lettera g\) del comma 2 dell'articolo 5 le parole \"per l'anno", 33, 2023)):
        stem = f"it_pie_lr23_2003_arianna_{label}"
        found = re.search(note + r"[^\[]*?legge regionale (\d+) del (\d{4})", text(stem))
        assert found and (int(found[1]), int(found[2])) == (number, year), (label, found)
        urn = re.search(rf"urn:nir:regione\.piemonte:legge:({year}-\d\d-\d\d);{number}\b", raw_bytes(stem).decode("cp1252"))
        out.append(event(stem, f"IT21_LR_{number}_{year}", "it_regional_amending_act",
                         f"Legge regionale {number}/{year} (Piemonte), modifica l.r. 23/2003 art. 5 c. 2 lett. g",
                         ARIANNA + "dettaglioLegge.do?urnLegge=" + urn[0], urn[1], starts[label], "", stem))
    return out


def csv_text(rows, fields):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def literal(value):
    return "NULL" if value == "" else "N'" + str(value).replace("'", "''") + "'"


def load_block(table, temp, rows, fields, keys, number):
    cols = ",".join(fields)
    values = ",\n".join("(" + ",".join(literal(r[f]) for f in fields) + ")" for r in rows)
    match = " AND ".join(f"t.{k}=i.{k}" for k in keys)
    return f"""SELECT TOP 0 {cols} INTO {temp} FROM {table};
INSERT {temp}({cols}) VALUES
{values};
INSERT {table}({cols})
SELECT {cols} FROM {temp} i WHERE NOT EXISTS(SELECT 1 FROM {table} t WHERE {match});
PRINT CONCAT('{table} inserted=',@@ROWCOUNT);
IF EXISTS(SELECT {cols} FROM {temp} EXCEPT SELECT {cols} FROM {table} WHERE source_id=@s)
 OR EXISTS(SELECT {cols} FROM {table} WHERE source_id=@s EXCEPT SELECT {cols} FROM {temp})
 THROW 5160{number}, 'ev-tax-benefits reconciliation failed: {table}', 1;
SET @n=(SELECT COUNT(*) FROM {table} WHERE source_id=@s);
IF @n<>{len(rows)} THROW 5161{number}, 'ev-tax-benefits row count differs: {table}', 1;
PRINT CONCAT('{table} reconciled=',@n);
"""


def sql_text(benefits, evts):
    stems = sorted({s for s in MANIFEST if MANIFEST[s]["sha256"] in
                    {r["source_snapshot_sha256"] for r in benefits + evts} |
                    {r[k] for r in evts for k in ("date_evidence_sha256", "effective_evidence_sha256") if r[k]}})
    snaps = "".join(
        f"IF NOT EXISTS(SELECT 1 FROM wds.source_snapshots WHERE source_id=@s AND snapshot_sha256='{sha(s)}')\n"
        f" INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES(@s,'{sha(s)}',"
        f"N'raw/{MANIFEST[s]['snapshot_file']}','{retrieved(s)}');\n" for s in stems)
    return ("-- Generated by normalize_ev_tax_benefits.py. Insert-only; a differing stored row aborts the load.\n"
            "SET NOCOUNT ON; SET XACT_ABORT ON;\nBEGIN TRANSACTION;\n"
            f"DECLARE @s varchar(64)='{SOURCE_ID}', @n int;\n"
            "IF NOT EXISTS(SELECT 1 FROM wds.data_sources WHERE source_id=@s)\n"
            f" INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES(@s,'policies-and-incentives',"
            f"'ev-tax-benefits','{OFFICIAL_URL}');\n" + snaps
            + "-- full-column reconciliation in both directions (EXCEPT treats NULLs as equal)\n"
            + load_block("wds.policy_benefits", "#b", benefits, BENEFIT_FIELDS,
                         ["source_id", "source_snapshot_sha256", "benefit_code"], 0)
            + load_block("wds.policy_events", "#e", evts, EVENT_FIELDS,
                         ["source_id", "source_snapshot_sha256", "event_code"], 1)
            + "COMMIT;\n")


def build():
    de_rows, de_body = kraftstg()
    benefits = it_national() + piemonte() + valle_daosta() + trento() + de_rows + boe()
    evts = events(de_body)
    corrections = json.loads((HERE / "corrections.json").read_text(encoding="utf-8"))
    assert corrections["corrections"] == [], "no correction is verified; extend build() before adding one"
    return benefits, evts


def main():
    benefits, evts = build()
    (HERE / "processed").mkdir(exist_ok=True)
    (HERE / "processed" / "policy_benefits.csv").write_text(csv_text(benefits, BENEFIT_FIELDS), encoding="utf-8", newline="")
    (HERE / "processed" / "policy_events.csv").write_text(csv_text(evts, EVENT_FIELDS), encoding="utf-8", newline="")
    (HERE / "load_ev_tax_benefits_sqlserver.sql").write_text(sql_text(benefits, evts), encoding="utf-8", newline="")
    print(f"benefits={len(benefits)} events={len(evts)}")


if __name__ == "__main__":
    main()
