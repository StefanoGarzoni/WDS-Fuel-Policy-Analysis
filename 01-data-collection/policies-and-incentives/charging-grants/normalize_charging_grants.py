"""S06: build processed/ CSVs and the SQL loader from the immutable raw snapshots.

Needs `pdftotext` on PATH. Values are transcribed from the acts; every row carries an
evidence snippet that test_charging_grants.py finds in the extracted text of the cited file.
File references: A### = raw/20261202T142548Z, B### = raw/20261202T143111Z, C### = raw/20261202T143240Z,
D### = raw/20261202T151359Z (v2 extension: business/professional bonus, PNIRE, 2024 first window).
"A072/<member>" names one PDF inside a raw .zip/.rar/.7z archive; it is read with Windows bsdtar into a
temporary folder (never into raw/) and its evidence SHA-256 is the archive's own.
"""
import csv, hashlib, html, io, os, re, subprocess, tempfile
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE / "raw"
OUT = HERE / "processed"
# shortcut: Windows bsdtar (libarchive) reads .rar/.7z; on another OS point BSDTAR at a libarchive bsdtar.
BSDTAR = os.environ.get("BSDTAR", str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tar.exe"))
FOLDERS = {"A": "20261202T142548Z", "B": "20261202T143111Z", "C": "20261202T143240Z", "D": "20261202T151359Z"}
SOURCE_ID = "POLICIES_AND_INCENTIVES__CHARGING_GRANTS"
MIMIT = "MIMIT_BONUS_COLONNINE_DOMESTICHE"
MASE = "MASE_PNRR_M2C2_I4_3"
BIZ = "MASE_BONUS_COLONNINE_IMPRESE"
PNIRE = "MIT_PNIRE"
PROGRAMS = [(MIMIT, "Bonus colonnine domestiche (MIMIT)", "https://www.mimit.gov.it/it/incentivi/bonus-colonnine-domestiche"),
            (MASE, "PNRR M2C2 Investimento 4.3 - infrastrutture di ricarica elettrica (MASE)",
             "https://www.mase.gov.it/pagina/investimento-4-3-installazione-di-infrastrutture-di-ricarica-elettrica-0"),
            (BIZ, "Bonus colonnine imprese e professionisti (MiTE/MASE, gestore Invitalia)",
             "https://www.invitalia.it/incentivi-e-strumenti/bonus-colonnine-imprese-e-professionisti"),
            (PNIRE, "Piano nazionale infrastrutturale per la ricarica (PNIRE) - fondo MIT",
             "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legge:2012-06-22;83~art17septies!vig=2013-01-01")]
PROGRAM_REF = {MIMIT: "A000", MASE: "A002", BIZ: "D000", PNIRE: "D008"}


@lru_cache(None)
def manifest():
    """Return {file ref: manifest row}, failing if any raw byte changed."""
    rows = {}
    for mark, stamp in FOLDERS.items():
        for row in csv.DictReader((RAW / f"SNAPSHOT_MANIFEST_{stamp}.csv").open(encoding="utf-8")):
            if row["status"] != "ok":
                continue
            data = (RAW / row["snapshot_file"]).read_bytes()
            if hashlib.sha256(data).hexdigest() != row["sha256"] or len(data) != int(row["bytes"]):
                raise ValueError(f"raw snapshot changed: {row['snapshot_file']}")
            rows[mark + row["snapshot_file"].split("/")[1][:3]] = row
    return rows


def norm(text):
    text = re.sub(r"-\n(?=[a-z])", "", text)
    text = text.replace("’", "'").replace(" ", " ")
    return re.sub(r"\s+", " ", text)


def entry(ref):
    """Manifest row of a file ref; an archive member ref resolves to its archive."""
    return manifest()[ref.split("/", 1)[0]]


def pdf_text(path):
    out = subprocess.run(["pdftotext", "-enc", "UTF-8", str(path), "-"], capture_output=True, check=True)
    return norm(out.stdout.decode("utf-8", "replace"))


@lru_cache(None)
def text(ref):
    path = RAW / entry(ref)["snapshot_file"]
    if "/" in ref:  # untrusted archive: extract only the named member, outside raw/, read as text only
        member = ref.split("/", 1)[1]
        with tempfile.TemporaryDirectory() as tmp:
            names = subprocess.run([BSDTAR, "-tf", str(path)], capture_output=True, check=True, text=True).stdout.splitlines()
            match = [m for m in names if m.endswith("/" + member) or m == member]
            if len(match) != 1:
                raise ValueError(f"{ref}: member not found exactly once in archive")
            subprocess.run([BSDTAR, "-xf", str(path), "-C", tmp, match[0]], check=True)
            return pdf_text(Path(tmp) / match[0])
    if path.suffix == ".pdf":
        return pdf_text(path)
    if path.suffix == ".html":
        body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", path.read_text("utf-8", "replace"), flags=re.S)
        return norm(html.unescape(re.sub(r"<[^>]+>", " ", body)))
    return ""  # archives and forms are preserved, not parsed


def sha(ref):
    return entry(ref)["sha256"]


# --- Legal events ------------------------------------------------------------------
# code, program, type, title, act file, document date, gazette date, site publication date,
# effective date, effective proof file, date proof file, date proof snippet
EVENTS = [
    ("DPCM_20220804", MIMIT, "dpcm", "DPCM 4 agosto 2022, art. 1(1)(a): art. 2(1)(f-bis) DPCM 6 aprile 2022", "C000",
     "2022-08-04", "2022-10-04", "", "", "", "C000", "DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI 4 agosto 2022. Modifiche al decreto del Presidente del Consiglio dei ministri 6 aprile 2022"),
    ("DD_20230314", MIMIT, "decreto_direttoriale", "Decreto direttoriale 14 marzo 2023 - procedure annualita 2022 e 2023", "A103",
     "2023-03-14", "2023-10-14", "", "", "", "A104", "(GU n.241 del 14-10-2023) Con decreto del direttore generale per la politica industriale, l'innovazione e le piccole e medie imprese del 14 marzo 2023"),
    ("DD_20231002_OPEN", MIMIT, "decreto_direttoriale", "Decreto direttoriale 2 ottobre 2023 - termini di apertura (installazioni 2022)", "A099",
     "2023-10-02", "", "", "", "", "A099", "Data: 02/10/2023"),
    ("DD_20231002_CHECKS", MIMIT, "decreto_direttoriale", "Decreto direttoriale 2 ottobre 2023 - controlli", "A102",
     "2023-10-02", "", "", "", "", "A102", "Data: 02/10/2023"),
    ("DD_20231031_OPEN", MIMIT, "decreto_direttoriale", "Decreto direttoriale 31 ottobre 2023 - termini di apertura (installazioni 2023)", "A096",
     "2023-10-31", "", "", "", "", "A096", "Data: 31/10/2023"),
    ("DD_20231120_GRANT", MIMIT, "decreto_concessione", "Decreto direttoriale 20 novembre 2023 - concessione ed erogazione 2022", "A090",
     "2023-11-20", "", "", "", "", "A090", "Data: 20/11/2023"),
    ("DD_20231206_GRANT", MIMIT, "decreto_concessione", "Decreto direttoriale 6 dicembre 2023 - concessione ed erogazione 2023", "A088",
     "2023-12-06", "", "", "", "", "A088", "Data: 06/12/2023"),
    ("DD_20240207_OPEN", MIMIT, "decreto_direttoriale", "Decreto direttoriale 7 febbraio 2024 - nuova apertura (installazioni 2023)", "A093",
     "2024-02-07", "", "", "", "", "A093", "Data: 07/02/2024"),
    ("DD_20240509_GRANT", MIMIT, "decreto_concessione", "Decreto direttoriale 9 maggio 2024 - concessione nuova riapertura 2023", "A086",
     "2024-05-09", "", "", "", "", "A086", "Data: 09/05/2024"),
    ("DD_20240612", MIMIT, "decreto_direttoriale", "Decreto direttoriale 12 giugno 2024 - contributi 2024", "A081",
     "2024-06-12", "", "", "", "", "A081", "Data: 12/06/2024"),
    ("DD_20240619_CHECKS", MIMIT, "decreto_direttoriale", "Decreto direttoriale 19 giugno 2024 - controlli documentali", "A092",
     "2024-06-19", "", "", "", "", "A092", "Data: 19/06/2024"),
    ("DD_20241209_GRANT", MIMIT, "decreto_concessione", "Decreto direttoriale 9 dicembre 2024 - concessione 2024", "A084",
     "2024-12-09", "", "", "", "", "A084", "09.12.2024"),
    ("DD_20250611_GRANT", MIMIT, "decreto_concessione", "Decreto direttoriale 11 giugno 2025 - concessione 2 sportello 2024", "A082",
     "2025-06-11", "", "", "", "", "A082", "11.06.2025"),
    ("DPCM_20260610", MIMIT, "dpcm", "DPCM 10 giugno 2026, art. 6", "B005",
     "2026-06-10", "2026-07-07", "2026-06-26", "2026-06-26", "B004", "A001",
     "registrato dalla Corte dei conti il 25 giugno 2026 al n. 900 e pubblicato sul sito istituzionale del Ministero delle Imprese e del Made in Italy il 26 giugno 2026. Dell'adozione del decreto"),
    ("DD_20260804", MIMIT, "decreto_direttoriale", "Decreto direttoriale 4 agosto 2026 - procedura per la concessione e l'erogazione", "B004",
     "2026-08-04", "", "", "", "", "A001", "Decreto direttoriale 4 agosto 2026"),
    ("DD_20260911_OPEN", MIMIT, "decreto_direttoriale", "Decreto direttoriale 11 settembre 2026 - termini di apertura", "B002",
     "2026-09-11", "", "", "", "", "A001", "Decreto direttoriale 11 settembre 2026 - Termini di apertura"),
    ("DD_20260911_CHECKS", MIMIT, "decreto_direttoriale", "Decreto direttoriale 11 settembre 2026 - controlli", "B003",
     "2026-09-11", "", "", "", "", "A001", "Decreto direttoriale 11 settembre 2026 - Controlli"),
    ("AVV_20261027_CLOSE", MIMIT, "avviso", "Avviso 27 ottobre 2026 - chiusura sportello annualita 2026", "B000",
     "2026-10-27", "", "", "", "", "A001", "Avviso 27 ottobre 2026 - Chiusura sportello"),
    ("DM_20230112_10", MASE, "decreto_ministeriale", "DM n. 10 del 12 gennaio 2023 - centri urbani", "A026",
     "2023-01-12", "", "", "", "", "A026", "DECRETI MINISTRO.R.0000010.12-01-2023"),
    ("DM_20230112_11", MASE, "decreto_ministeriale", "DM n. 11 del 12 gennaio 2023 - superstrade", "A027",
     "2023-01-12", "", "", "", "", "A027", "DECRETI MINISTRO.R.0000011.12-01-2023"),
    ("AVV_20230510_332", MASE, "avviso_pubblico", "Avviso pubblico n. 332 del 10 maggio 2023 - superstrade", "A030",
     "2023-05-10", "", "", "", "", "A030", "REGISTRO DECRETI.R.0000332.10-05-2023"),
    ("AVV_20230510_333", MASE, "avviso_pubblico", "Avviso pubblico n. 333 del 10 maggio 2023 - centri urbani", "A033",
     "2023-05-10", "", "", "", "", "A033", "REGISTRO DECRETI.R.0000333.10-05-2023"),
    ("DD_20230630_416", MASE, "graduatoria", "DD n. 416 del 30 giugno 2023 - graduatorie avviso 333 (centri urbani)", "A035",
     "2023-06-30", "", "", "", "", "A035", "REGISTRO DECRETI.R.0000416.30-06-2023"),
    ("DD_20230630_417", MASE, "graduatoria", "DD n. 417 del 30 giugno 2023 - graduatorie avviso 332 (superstrade)", "A032",
     "2023-06-30", "", "", "", "", "A032", "REGISTRO DECRETI.R.0000417.30-06-2023"),
    ("DM_20240318_109", MASE, "decreto_ministeriale", "DM n. 109 del 18 marzo 2024 - strade extraurbane", "A028",
     "2024-03-18", "", "", "", "", "A002", "Decreto Ministeriale n. 109 del 18 marzo 2024"),
    ("DM_20240318_110", MASE, "decreto_ministeriale", "DM n. 110 del 18 marzo 2024 - centri urbani", "A029",
     "2024-03-18", "", "", "", "", "A002", "Decreto Ministeriale n. 110 del 18 marzo 2024"),
    ("DD_20240411_152", MASE, "modifica_graduatoria", "Decreto dipartimentale n. 152 dell'11 aprile 2024 - modifica DD 416/2023", "A038",
     "2024-04-11", "", "", "", "", "A038", "REGISTRO DECRETI.R.0000152.11-04-2024"),
    ("DD_20240418_165", MASE, "modifica_graduatoria", "Decreto dipartimentale n. 165 del 18 aprile 2024 - rinuncia ambito", "A040",
     "2024-04-18", "", "", "", "", "A040", "REGISTRO DECRETI.R.0000165.18-04-2024"),
    ("AVV_20240628_105", MASE, "avviso_pubblico", "Avviso pubblico n. 105 del 28 giugno 2024 - centri urbani", "A058",
     "2024-06-28", "", "", "", "", "A058", "REGISTRO DECRETI.R.0000105.28-06-2024"),
    ("AVV_20240628_106", MASE, "avviso_pubblico", "Avviso pubblico n. 106 del 28 giugno 2024 - strade extraurbane", "A054",
     "2024-06-28", "", "", "", "", "A054", "REGISTRO DECRETI.R.0000106.28-06-2024"),
    ("AVV_20241014_142", MASE, "avviso_pubblico", "Secondo avviso pubblico 2024 n. 142 del 14 ottobre 2024 - strade extraurbane", "A062",
     "2024-10-14", "", "", "", "", "A062", "REGISTRO DECRETI.R.0000142.14-10-2024"),
    ("AVV_20241014_143", MASE, "avviso_pubblico", "Secondo avviso pubblico 2024 n. 143 del 14 ottobre 2024 - centri urbani", "A067",
     "2024-10-14", "", "", "", "", "A067", "REGISTRO DECRETI.R.0000143.14-10-2024"),
    ("DD_20241030_185", MASE, "modifica_graduatoria", "DD n. 185 del 30 ottobre 2024 - modifica DD 416/2023", "A044",
     "2024-10-30", "", "", "", "", "A044", "REGISTRO DECRETI.R.0000185.30-10-2024"),
    ("DD_20241129_248", MASE, "modifica_graduatoria", "DD n. 248 del 29 novembre 2024 - modifica DD 416/2023", "A047",
     "2024-11-29", "", "", "", "", "A047", "REGISTRO DECRETI.R.0000248.29-11-2024"),
    ("DD_20241206_275", MASE, "graduatoria", "DD n. 275 del 6 dicembre 2024 - graduatoria avviso 106/2024", "A056",
     "2024-12-06", "", "", "", "", "A056", "REGISTRO DECRETI.R.0000275.06-12-2024"),
    ("DD_20241206_276", MASE, "graduatoria", "DD n. 276 del 6 dicembre 2024 - graduatoria avviso 105/2024", "A060",
     "2024-12-06", "", "", "", "", "A060", "REGISTRO DECRETI.R.0000276.06-12-2024"),
    ("DD_20241213_309", MASE, "graduatoria", "DD n. 309 del 13 dicembre 2024 - graduatorie avviso 143/2024", "A069",
     "2024-12-13", "", "", "", "", "A069", "REGISTRO DECRETI.R.0000309.13-12-2024"),
    ("DD_20241213_310", MASE, "graduatoria", "DD n. 310 del 13 dicembre 2024 - graduatorie avviso 142/2024", "A064",
     "2024-12-13", "", "", "", "", "A064", "REGISTRO DECRETI.R.0000310.13-12-2024"),
    ("DD_20250109_3", MASE, "modifica_graduatoria", "DD n. 3 del 9 gennaio 2025", "A049",
     "2025-01-09", "", "", "", "", "A049", "REGISTRO DECRETI.R.0000003.09-01-2025"),
    ("DD_20250307_103", MASE, "modifica_graduatoria", "DD n. 103 del 7 marzo 2025", "A052",
     "2025-03-07", "", "", "", "", "A052", "REGISTRO DECRETI.R.0000103.07-03-2025"),
    ("DD_20250407_134", MASE, "modifica_graduatoria", "DD n. 134 del 7 aprile 2025", "A065",
     "2025-04-07", "", "", "", "", "A065", "REGISTRO DECRETI.R.0000134.07-04-2025"),
    ("DD_20250514_156", MASE, "modifica_graduatoria", "DD n. 156 del 14 maggio 2025", "A070",
     "2025-05-14", "", "", "", "", "A070", "REGISTRO DECRETI.R.0000156.14-05-2025"),
    ("DD_20251103_427", MASE, "modifica_graduatoria", "DD n. 427 del 3 novembre 2025 - modifica graduatoria centri urbani 2023", "A053",
     "2025-11-03", "", "", "", "", "A053", "REGISTRO DECRETI.R.0000427.03-11-2025"),
    ("DD_20251112_453", MASE, "modifica_graduatoria", "DD n. 453 del 12 novembre 2025", "A066",
     "2025-11-12", "", "", "", "", "A066", "REGISTRO DECRETI.R.0000453.12-11-2025"),
    ("DD_20251222_567", MASE, "decreto_concessione", "DD n. 567 del 22 dicembre 2025 - concessione centri urbani", "A071",
     "2025-12-22", "", "", "", "", "A071", "REGISTRO DECRETI.R.0000567.22-12-2025"),
    ("DD_20260115_2", MASE, "modifica_graduatoria", "DD n. 2 del 15 gennaio 2026 - modifica DD 275/2024", "A057",
     "2026-01-15", "", "", "", "", "A057", "REGISTRO DECRETI.R.0000002.15-01-2026"),
    ("DD_20260115_3", MASE, "modifica_graduatoria", "DD n. 3 del 15 gennaio 2026 - modifica DD 276/2024", "A061",
     "2026-01-15", "", "", "", "", "A061", "REGISTRO DECRETI.R.0000003.15-01-2026"),
    # Published inside .zip/.rar/.7z archives; read from the main decree PDF in each archive (CG-006).
    ("DD_20260326_71", MASE, "decreto_concessione", "DD n. 71 del 26.03.2026 - concessione avviso 143/2024 (centri urbani)", "A072/DECRETO DIRETTORIALE N. 71 DEL 26-03-2026.pdf",
     "2026-03-26", "", "", "", "", "A072/DECRETO DIRETTORIALE N. 71 DEL 26-03-2026.pdf", "REGISTRO DECRETI.R.0000071.26-03-2026"),
    ("DD_20260402_86", MASE, "decreto_concessione", "DD n. 86 del 02.04.2026 - concessione avviso 142/2024 (strade extraurbane)", "A073/DECRETO DIRETTORIALE N. 86 DEL 02-04-2026.pdf",
     "2026-04-02", "", "", "", "", "A073/DECRETO DIRETTORIALE N. 86 DEL 02-04-2026.pdf", "REGISTRO DECRETI.R.0000086.02-04-2026"),
    ("DD_20260424_124", MASE, "decreto_concessione", "DD n. 124 del 24.04.2026 - concessione avviso 105/2024 (centri urbani)", "A074/DECRETO DIRETTORIALE N. 124 DEL 24-04-2026.pdf",
     "2026-04-24", "", "", "", "", "A074/DECRETO DIRETTORIALE N. 124 DEL 24-04-2026.pdf", "REGISTRO DECRETI.R.0000124.24-04-2026"),
    ("DD_20260512_169", MASE, "decreto_concessione", "DD n. 169 del 12.05.2026 - concessione avviso 106/2024 (strade extraurbane)", "A075/DECRETO DIRETTORIALE n. 169 del 12.05.2026.pdf",
     "2026-05-12", "", "", "", "", "A075/DECRETO DIRETTORIALE n. 169 del 12.05.2026.pdf", "REGISTRO DECRETI.R.0000169.12-05-2026"),
    ("DD_20260630_222", MASE, "decreto_concessione", "DD n. 222 del 30.06.2026 - concessione avviso 142/2024 (strade extraurbane)", "A077/Decreto direttoriale n. 222 del 30-06-2026.pdf",
     "2026-06-30", "", "", "", "", "A077/Decreto direttoriale n. 222 del 30-06-2026.pdf", "REGISTRO DECRETI.R.0000222.30-06-2026"),
    ("DD_20260630_223", MASE, "decreto_concessione", "DD n. 223 del 30.06.2026 - concessione avviso 106/2024 (strade extraurbane)", "A078/Decreto Direttoriale n. 223 del 30-06-2026.pdf",
     "2026-06-30", "", "", "", "", "A078/Decreto Direttoriale n. 223 del 30-06-2026.pdf", "REGISTRO DECRETI.R.0000223.30-06-2026"),
    ("DD_20260702_231", MASE, "decreto_direttoriale", "DD n. 231 del 02.07.2026 - entrata in esercizio; modifiche atti d'obbligo", "A076/Decreto Direttoriale n. 231 del 02-07-2026.pdf",
     "2026-07-02", "", "", "", "", "A076/Decreto Direttoriale n. 231 del 02-07-2026.pdf", "REGISTRO DECRETI.R.0000231.02-07-2026"),
    # v2: business/professional charger bonus (CG-002) and PNIRE (CG-003), snapshot D.
    ("DL_20200814_104", BIZ, "decreto_legge", "DL 14 agosto 2020, n. 104, art. 74(3) - fondo infrastrutture di ricarica imprese e professionisti", "D003",
     "2020-08-14", "2020-08-14", "", "", "", "D003", "DECRETO-LEGGE 14 agosto 2020"),
    ("DM_20210825_358", BIZ, "decreto_ministeriale", "DM MiTE 25 agosto 2021, n. 358 - contributi infrastrutture di ricarica imprese e professionisti", "D002",
     "2021-08-25", "", "", "", "", "D002", "DECRETI MINISTRO.R.0000358.25-08-2021"),
    ("DD_20231010_160797", BIZ, "decreto_direttoriale", "DD MASE 10 ottobre 2023 prot. 160797 - termini interventi lett. a) e c)", "D004",
     "2023-10-10", "", "", "", "", "D004", "REGISTRO UFFICIALE.INTERNA.0160797.10-10-2023"),
    ("DD_20231010_160809", BIZ, "decreto_direttoriale", "DD MASE 10 ottobre 2023 prot. 160809 - termini interventi lett. b)", "D005",
     "2023-10-10", "", "", "", "", "D005", "REGISTRO UFFICIALE.INTERNA.0160809.10-10-2023"),
    ("DD_20240307_8", BIZ, "decreto_direttoriale", "DD MASE 7 marzo 2024 n. 8 - nuova apertura sportello", "D006",
     "2024-03-07", "", "", "", "", "D006", "REGISTRO DECRETI.R.0000008.07-03-2024"),
    ("L_20120807_134", PNIRE, "legge", "L. 7 agosto 2012, n. 134 (conversione DL 83/2012): art. 17-septies, PNIRE e fondo MIT", "D008",
     "2012-08-07", "2012-08-11", "", "", "", "D008",
     "Decreto-Legge convertito con modificazioni dalla L. 7 agosto 2012, n. 134 (in SO n. 171, relativo alla G.U. 11/08/2012, n. 187)"),
    ("DPCM_20140926", PNIRE, "dpcm", "DPCM 26 settembre 2014 - Piano nazionale infrastrutturale per la ricarica (PNIRE)", "D009",
     "2014-09-26", "2014-12-02", "", "", "", "D009", "DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI 26 settembre 2014"),
    # Act itself not acquired: its date and gazette issue are those cited by the 2018 gazette text (D011).
    ("DPCM_20160418", PNIRE, "dpcm", "DPCM 18 aprile 2016 - aggiornamento PNIRE (citato in GU 20-6-2018; atto non acquisito)", "D011",
     "2016-04-18", "2016-06-30", "", "", "", "D011", "del 18 aprile 2016 (G.U. Serie Generale n. 151 del 30.06.2016)"),
    ("DPCM_20180201", PNIRE, "dpcm", "DPCM 1 febbraio 2018 - approvazione accordo di programma PNIRE MIT-Regioni (Allegato A)", "D011",
     "2018-02-01", "2018-06-20", "", "", "", "D010", "DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI 1 febbraio 2018"),
]
# Gazette dates: C000 issue header (DPCM 2022), A104 GU notice (DD 14 marzo 2023), A001 page (DPCM 2026).
GAZETTE_PROOF = {"DPCM_20220804": ("C000", "4-10-2022 GAZZETTA UFFICIALE DELLA REPUBBLICA ITALIANA Serie generale - n. 232"),
                 "DD_20230314": ("A104", "(GU n.241 del 14-10-2023)"),
                 "DPCM_20260610": ("A001", "Gazzetta Ufficiale n. 155 del 7 luglio 2026"),
                 "DL_20200814_104": ("D003", "14-8-2020 Supplemento ordinario n. 30/L alla GAZZETTA UFFICIALE Serie generale - n. 203"),
                 "L_20120807_134": ("D008", "relativo alla G.U. 11/08/2012, n. 187"),
                 "DPCM_20140926": ("D009", "(GU Serie Generale n.280 del 02-12-2014)"),
                 "DPCM_20160418": ("D011", "(G.U. Serie Generale n. 151 del 30.06.2016)"),
                 "DPCM_20180201": ("D010", "(GU Serie Generale n.141 del 20-06-2018)")}
EFFECTIVE_PROOF = {"DPCM_20260610": "data di entrata in vigore del decreto del Presidente del Consiglio dei ministri 10 giugno 2026, ovvero dal 26 giugno 2026"}

# --- Grant terms -------------------------------------------------------------------
# measure, article, infrastructure, condition, beneficiary, percent, cap, eligible-cost cap,
# valid_from, valid_to, quality flag, evidence snippet (in the measure's own file)
HOME = "home charger (standard power)"
TERMS = [
    ("DPCM_20220804", "art. 2(1)(f-bis)", HOME, "purchase and installation", "natural person applicant", 80, 1500, "",
     "2022-10-04", "2022-12-31", "valid_from_from_DD_20231002_OPEN",
     "contributo pari all'80 per cento del prezzo di acquisto e posa in opera, nel limite massimo di euro 1.500 per persona fisica richiedente"),
    ("DPCM_20220804", "art. 2(1)(f-bis)", HOME, "installation on condominium common parts", "condominium", 80, 8000, "",
     "2022-10-04", "2022-12-31", "valid_from_from_DD_20231002_OPEN", "innalzato ad euro 8.000 in caso di posa in opera sulle parti comuni"),
    ("DD_20230314", "art. 3(1)(a)", HOME, "purchase and installation; annualities 2022 and 2023", "natural person applicant", 80, 1500, "",
     "2022-10-04", "2023-12-31", "", "a) 80 per cento del prezzo di acquisto e posa, nel limite massimo di euro 1.500 per persona fisica richiedente"),
    ("DD_20230314", "art. 3(1)(b)", HOME, "installation on condominium common parts; annualities 2022 and 2023", "condominium", 80, 8000, "",
     "2022-10-04", "2023-12-31", "", "il limite di spesa di cui al punto a) è innalzato a euro 8."),
    ("DD_20240612", "art. 3(1)(a)", HOME, "purchase and installation; annuality 2024", "natural person applicant", 80, 1500, "",
     "2024-01-01", "2024-12-31", "", "a) 80 per cento del prezzo di acquisto e posa, nel limite massimo di euro 1.500 per persona fisica richiedente"),
    ("DD_20240612", "art. 3(1)(b)", HOME, "installation on condominium common parts; annuality 2024", "condominium", 80, 8000, "",
     "2024-01-01", "2024-12-31", "", "innalzato a euro 8.000 in caso di posa in opera sulle parti comuni"),
    ("DPCM_20260610", "art. 6(1)", HOME, "purchase and installation", "natural person applicant", 80, 1500, "",
     "2026-06-26", "2030-03-31", "",
     "entro il 31 marzo 2030, per l'acquisto di infrastrutture per la ricarica dei veicoli alimentati ad energia elettrica da parte di utenti domestici"),
    ("DPCM_20260610", "art. 6(1)", HOME, "installation on condominium common parts", "condominium", 80, 8000, "",
     "2026-06-26", "2030-03-31", "", "Il limite di spesa"),
    ("DD_20260804", "art. 2(1)", HOME, "purchase and installation", "natural person applicant", 80, 1500, "",
     "2026-06-26", "2030-03-31", "",
     "pari all'80 per cento delle spese di acquisto e di posa in opera delle infrastrutture di ricarica, nel limite massimo di 1.500 euro per persona fisica richiedente"),
    ("DD_20260804", "art. 2(2)", HOME, "installation on condominium common parts", "condominium", 80, 8000, "",
     "2026-06-26", "2030-03-31", "", "elevato a 8.000 euro in caso di posa in opera sulle parti comuni"),
    ("DM_20230112_10", "art. 8(1); art. 7(1)(a)", "public fast charging, urban (at least 90 kW)", "maximum aid; eligible-cost cap per charging infrastructure",
     "companies or RTI selected by call", 40, "", 50000, "", "", "upper_bound_percent", "non superiore al 40% delle spese ammissibili"),
    ("DM_20230112_11", "art. 8(1); art. 7(1)(a)", "public ultra-fast charging, superstrade (at least 175 kW)", "maximum aid; eligible-cost cap per charging infrastructure",
     "companies or RTI selected by call", 40, "", 81000, "", "", "upper_bound_percent", "costo specifico massimo ammissibile pari a 81.000 euro per infrastruttura di ricarica"),
    ("DM_20240318_109", "art. 8(1); art. 7(1)(a)", "public ultra-fast charging, extra-urban roads (at least 175 kW)", "maximum aid; eligible-cost cap per charging station",
     "beneficiaries/implementers selected by call", 40, "", 81000, "", "", "upper_bound_percent", "costo specifico massimo ammissibile pari a 81.000 euro per stazione di ricarica"),
    ("DM_20240318_110", "art. 8(1); art. 7(1)(a)", "public fast charging, urban (at least 90 kW)", "maximum aid; eligible-cost cap per charging station",
     "beneficiaries/implementers selected by call", 40, "", 50000, "", "", "upper_bound_percent", "costo specifico massimo ammissibile pari a 50.000 euro per stazione di ricarica"),
]
BIZINF = "charging infrastructure (business/professional use)"
TERMS += [
    ("DM_20210825_358", "art. 7(1); art. 2(2)(a)", BIZINF, "infrastructure value below EUR 375,000", "company", 40, "", "", "", "",
     "de_minimis_limit", "un contributo in conto capitale pari al 40% delle spese ammissibili"),
    ("DM_20210825_358", "art. 7(1); art. 2(2)(b)", BIZINF, "infrastructure value EUR 375,000 or more", "company", 40, "", "", "", "",
     "de_minimis_limit", "valore complessivo pari o superiore a euro 375.000,00 da parte di imprese"),
    ("DM_20210825_358", "art. 7(1); art. 2(2)(c)", BIZINF, "any value; VAT turnover not below the infrastructure value", "professional", 40, "", "", "", "",
     "de_minimis_limit", "da parte di professionisti: 10%"),
    ("DM_20210825_358", "art. 7(1); art. 5(1)(a)", BIZINF, "flat-rate tax regime: infrastructure value capped", "professional (flat-rate regime)",
     40, "", 20000, "", "", "de_minimis_limit", "non può essere superiore a euro 20.000,00"),
    ("L_20120807_134", "art. 17-septies(9)", "public charging networks (regional and local projects)", "co-financing within programme agreements",
     "regions and local authorities", 50, "", "", "", "", "upper_bound_percent",
     "fino a un massimo del 50 per cento delle spese sostenute per l'acquisto e per l'installazione degli impianti"),
]
# Second evidence for the MASE terms' eligible-cost cap / percent.
TERM_EXTRA = {"DM_20230112_10": "costo specifico massimo ammissibile pari a 50.000 euro per infrastruttura di ricarica",
              "DM_20230112_11": "non superiore al 40% delle spese ammissibili",
              "DM_20240318_109": "non superiore al 40% delle spese ammissibili",
              "DM_20240318_110": "non superiore al 40% delle spese ammissibili",
              "DM_20210825_358": "un contributo in conto capitale pari al 40% delle spese ammissibili"}

# --- Funding -------------------------------------------------------------------------
# measure, article, item, fiscal year, kind, amount, share, evidence snippet
FUNDING = [
    ("DPCM_20220804", "art. 1(1)(c)", "f-bis", 2022, "annual_ceiling", 40000000, "", "40 milioni ai contributi di cui alla lettera f-bis)"),
    ("DD_20230314", "art. 3(1)", "f-bis", 2022, "annual_ceiling", 40000000, "", "pari a 40 milioni di euro per ciascuna delle annualit"),
    ("DD_20230314", "art. 3(1)", "f-bis", 2023, "annual_ceiling", 40000000, "", "pari a 40 milioni di euro per ciascuna delle annualit"),
    ("DD_20240612", "art. 3(1)", "f-bis", 2024, "annual_ceiling", 20000000, "", "pari a 20 milioni di euro per l"),
    ("DPCM_20260610", "art. 6(2)", "art. 6", 2025, "residual_carryover", 10000000, "", "euro 10 milioni disponibili in conto residui 2025"),
    ("DPCM_20260610", "art. 6(2)", "art. 6", 2026, "annual_ceiling", 5000000, "", "a 5 milioni per l'anno 2026"),
    *[("DPCM_20260610", "art. 6(2)", "art. 6", y, "annual_ceiling", 15000000, "", "a 15 milioni per ciascuno degli anni dal 2027 al 2029") for y in (2027, 2028, 2029)],
    ("DPCM_20260610", "art. 6(2)", "art. 6", 2030, "annual_ceiling", 8000000, "", "a euro 8 milioni per l'anno 2030"),
    ("DD_20260911_OPEN", "art. 2(1)", "window 2026", 2025, "residual_carryover", 10000000, "", "di cui 10 milioni di euro in conto residui 2025"),
    ("DD_20260911_OPEN", "art. 2(1)", "window 2026", 2026, "window_allocation", 5000000, "", "e 5 milioni di euro a valere sulle risorse"),
    ("DM_20230112_10", "art. 3(2)(a)", "centri urbani", 2023, "annual_allocation", 127116925, "", "a) anno 2023: 127.116.925euro"),
    ("DM_20230112_10", "art. 3(2)(b)", "centri urbani", 2024, "annual_allocation", 127116925, "", "b) anno 2024: 127.116.925 euro"),
    ("DM_20230112_10", "art. 3(2)(c)", "centri urbani", 2025, "annual_allocation", 98925775, "", "c) anno 2025: 98.925.775euro"),
    ("DM_20230112_11", "art. 3(2)(a)", "superstrade", 2023, "annual_allocation", 149352660, "", "a) anno 2023: 149.352.660 euro"),
    ("DM_20230112_11", "art. 3(2)(b)", "superstrade", 2024, "annual_allocation", 143017650, "", "b) anno 2024: 143.017.650 euro"),
    ("DM_20230112_11", "art. 3(2)(c)", "superstrade", 2025, "annual_allocation", 67573440, "", "c) anno 2025: 67.573.440 euro"),
    ("DM_20240318_109", "art. 3(2)(a)", "strade extraurbane", 2023, "annual_allocation", 162982530, "", "a) anno 2023: 162.982.530 euro"),
    ("DM_20240318_109", "art. 3(2)(b)", "strade extraurbane", 2024, "annual_allocation", 196961220, "", "b) anno 2024: 196.961.220 euro"),
    ("DM_20240318_110", "art. 3(2)(a)", "centri urbani", 2023, "annual_allocation", 254208175, "", "a) anno 2023: 254.208.175 euro"),
    ("DM_20240318_110", "art. 3(2)(b)", "centri urbani", 2024, "annual_allocation", 98951450, "", "b) anno 2024: 98.951.450 euro"),
    # art. 8(2) applies to each call "per ciascuna delle annualita di cui all'articolo 3, comma 2".
    *[(m, "art. 8(2)", "per beneficiary, per call", y, "beneficiary_share_cap", "", share,
       f"maggiore del {share}% dello stanziamento complessivo di ciascun bando")
      for m, share, years in (("DM_20230112_10", 30, (2023, 2024, 2025)), ("DM_20230112_11", 30, (2023, 2024, 2025)),
                              ("DM_20240318_109", 40, (2023, 2024)), ("DM_20240318_110", 40, (2023, 2024))) for y in years],
]
# Concession decrees (art. 1(2)): total aid granted by the decree, as printed in figures. fiscal_year = decree year.
CONCESSIONS = [("DD_20260326_71", "avviso 143/2024 centri urbani", "21954374.00", "ammonta a € 21.954.374,00"),
               ("DD_20260402_86", "avviso 142/2024 strade extraurbane", "14846328.00", "ammonta a € 14.846.328,00"),
               ("DD_20260424_124", "avviso 105/2024 centri urbani", "17928820.00", "ammonta a € 17.928.820,00"),
               ("DD_20260512_169", "avviso 106/2024 strade extraurbane", "10853424.90", "ammonta a € 10.853.424,90"),
               ("DD_20260630_222", "avviso 142/2024 strade extraurbane", "143977.50", "ammonta a € 143.977,50"),
               ("DD_20260630_223", "avviso 106/2024 strade extraurbane", "727056.00", "ammonta a € 727.056,00")]
FUNDING += [(m, "art. 1(2)", item, 2026, "concession_total", amount, "", snippet) for m, item, amount, snippet in CONCESSIONS]
PNIRE_FUND = "con una dotazione pari a 20 milioni di euro per l'anno 2013 e a 15 milioni di euro per ciascuno degli anni 2014 e 2015"
FUNDING += [
    ("L_20120807_134", "art. 17-septies(8)", "PNIRE fund (MIT)", 2013, "fund_endowment", 20000000, "", PNIRE_FUND),
    ("L_20120807_134", "art. 17-septies(8)", "PNIRE fund (MIT)", 2014, "fund_endowment", 15000000, "", PNIRE_FUND),
    ("L_20120807_134", "art. 17-septies(8)", "PNIRE fund (MIT)", 2015, "fund_endowment", 15000000, "", PNIRE_FUND),
    ("L_20120807_134", "art. 17-septies(10)", "urban areas with high traffic congestion", 2013, "earmark", 5000000, "",
     "per un ammontare pari a 5 milioni di euro per l'anno 2013"),
    ("DL_20200814_104", "art. 74(3)", "fund for business/professional charging", 2020, "fund_endowment", 90000000, "",
     "è istituito un fondo, con una dotazione di 90 milioni di euro per l'anno 2020"),
    # fiscal_year 2020 = year of the DL 104/2020 fund that these shares and call allocations divide.
    ("DM_20210825_358", "art. 2(2)(a)", "companies, infrastructure below EUR 375,000", 2020, "resource_share", "", 80, "da parte di imprese: 80%"),
    ("DM_20210825_358", "art. 2(2)(b)", "companies, infrastructure EUR 375,000 or more", 2020, "resource_share", "", 10, "da parte di imprese: 10%"),
    ("DM_20210825_358", "art. 2(2)(c)", "professionals", 2020, "resource_share", "", 10, "da parte di professionisti: 10%"),
    ("DD_20231010_160797", "art. 3(1)", "companies, infrastructure below EUR 375,000", 2020, "call_allocation", 70000000, "",
     "70 milioni per l'acquisto"),
    ("DD_20231010_160797", "art. 3(1)", "professionals", 2020, "call_allocation", 8750000, "",
     "8,75 milioni per l'acquisto e l'installazione di infrastrutture di ricarica da parte di professionisti"),
    ("DD_20231010_160809", "art. 3(1)", "companies, infrastructure EUR 375,000 or more", 2020, "call_allocation", 8750000, "",
     "sono definite in 8,75 milioni per gli interventi di cui alla lett. b)"),
]
# Both 2023 decrees state the EUR 87.5 M total that their call allocations must add up to (checked by the tests).
BIZ_TOTAL = (87500000, "pari ad euro 87,5 milioni")
# CG-012: DD 222 prints EUR 143.977,50 in figures but ",00" in words; its Allegato 1 confirms the figure.
ALLEGATO_PROOF = ("A077/ALLEGATO_1 al Decreto direttoriale n. 222 del 30-06-2026.pdf", "143.977,50 € 143.977,50 €")
# Stated totals each act's annual lines must add up to (checked by the tests).
TOTALS = {("DM_20230112_10", "annual_allocation"): (353159625, "complessivamente pari a 353.159.625 euro"),
          ("DM_20230112_11", "annual_allocation"): (359943750, "complessivamente pari a 359.943.750euro"),
          ("DM_20240318_109", "annual_allocation"): (359943750, "complessivamente pari a 359.943.750 euro"),
          ("DM_20240318_110", "annual_allocation"): (353159625, "complessivamente pari a 353.159.625 euro"),
          ("DD_20260911_OPEN", None): (15000000, "pari a 15 milioni di euro")}

# --- Application windows (Europe/Rome local time, as written) ---------------------------
# measure, label, installation from, to, opens, closes, closed early, rule, flag, evidence file, evidence
WINDOWS = [
    ("DD_20231002_OPEN", "installations 2022", "2022-10-04", "2022-12-31", "2023-10-19 12:00", "2023-11-02 12:00", "", "", "", "A099",
     "a partire dalle ore 12.00 del 19 ottobre 2023 e fino alle ore 12.00 del 2 novembre 2023"),
    ("DD_20231031_OPEN", "installations 2023 (first)", "2023-01-01", "2023-11-23", "2023-11-09 12:00", "2023-11-23 12:00", "", "", "", "A096",
     "a partire dalle ore 12:00 del 9 novembre 2023 e fino alle ore 12:00 del 23 novembre 2023"),
    ("DD_20240207_OPEN", "installations 2023 (reopening)", "2023-01-01", "2023-12-31", "2024-02-15 12:00", "2024-03-14 12:00", "", "", "", "A093",
     "a partire dalle ore 12.00 del 15 febbraio 2024 e fino alle ore 12.00 del 14 marzo 2024"),
    ("DD_20240612", "installations 2024 (second window)", "2024-01-01", "2024-12-31", "2025-04-29 12:00", "2025-05-27 12:00", "", "",
     "window_dates_from_mimit_page_opening_act_not_acquired", "A000",
     "a partire dalle ore 12:00 del 29 aprile 2025 e fino alle ore 12:00 del 27 maggio 2025"),
    ("DD_20260911_OPEN", "annuality 2026", "2026-06-26", "2026-12-31", "2026-09-22 12:00", "2027-01-31 12:00", "2026-10-27 12:00", "", "", "B002",
     "a partire dalle ore 12.00 del 22 settembre 2026 e fino alle ore 12.00 del 31 gennaio 2027"),
    ("AVV_20230510_332", "call 2023 superstrade", "", "", "", "",  "", "from 17:00 on the MASE site publication day to 21:59 on the 30th day after it",
     "relative_to_unproven_site_publication_date", "A030", "dalle ore 17:00 della data di pubblicazione del presente Avviso pubblico"),
    ("AVV_20230510_333", "call 2023 centri urbani", "", "", "", "", "", "from 17:00 on the MASE site publication day to 21:59 on the 30th day after it",
     "relative_to_unproven_site_publication_date", "A033", "dalle ore 17:00 della data di pubblicazione del presente Avviso pubblico"),
    ("AVV_20240628_105", "call 2024 centri urbani", "", "", "", "", "", "from 17:00 on the 24th day to 21:59 on the 100th day after MASE site publication",
     "relative_to_unproven_site_publication_date", "A058", "dalle ore 17:00 del 24"),
    ("AVV_20240628_106", "call 2024 strade extraurbane", "", "", "", "", "", "from 17:00 on the 24th day to 21:59 on the 100th day after MASE site publication",
     "relative_to_unproven_site_publication_date", "A054", "dalle ore 17:00 del 24"),
    ("AVV_20241014_142", "second call 2024 strade extraurbane", "", "", "", "", "", "from 14:00 on the 15th day to 18:00 on the 30th day after MASE site publication",
     "relative_to_unproven_site_publication_date", "A062", "dalle ore 14:00 del 15"),
    ("AVV_20241014_143", "second call 2024 centri urbani", "", "", "", "", "", "from 14:00 on the 15th day to 18:00 on the 30th day after MASE site publication",
     "relative_to_unproven_site_publication_date", "A067", "dalle ore 14:00 del 15"),
]
WINDOWS += [
    ("DD_20231010_160797", "2023 call, interventions a) and c)", "", "", "2023-11-10 10:00", "2023-11-30 17:00", "",
     "drafting from 2023-10-26 10:00; submission 10:00-17:00 on working days", "", "D004",
     "a partire dalle ore 10:00:00 del 10/11/2023, alle ore 17:00:00 del 30/11/2023"),
    ("DD_20231010_160809", "2023 call, intervention b) (by PEC)", "", "", "2023-10-26 10:00", "2023-11-30 17:00", "", "", "", "D005",
     "dalle ore 10:00:00 del 26/10/2023 alle ore 17:00:00 del 30/11/2023"),
    ("DD_20240307_8", "2024 reopening, interventions a) and c)", "", "", "2024-03-15 12:00", "2024-06-20 17:00", "",
     "only applicants absent from the 2023 calls", "", "D006",
     "a partire dalle ore 12:00:00 del 15/03/2024 e fino alle ore 17:00:00 del 20/06/2024"),
    ("DD_20240307_8", "2024 reopening, intervention b)", "", "", "2024-03-15 12:00", "2024-06-20 17:00", "",
     "only applicants absent from the 2023 calls", "", "D006",
     "a partire dalle ore 12:00:00 del 15/03/2024 e fino alle ore 17:00:00 del 20/06/2024"),
    # CG-005: the opening notice of the first 2024 window is still not acquired; only its opening day is documented.
    ("DD_20240612", "installations 2024 (first window)", "2024-01-01", "", "", "", "",
     "opened on 2024-07-08 per Invitalia FAQ and MIMIT press release; opening time, closing date and opening notice not acquired",
     "open_day_only_from_faq_and_press_release", "D013",
     "Le domande relative alle installazioni effettuate dal 1° gennaio 2024 possono essere presentate dall'8 luglio 2024"),
]
FIRST_2024_CORROBORATION = ("D012", "Dall'8 luglio, giorno di apertura dello sportello Invitalia")
CLOSED_EARLY_PROOF = ("B000", "chiuso anticipatamente alle ore 12:00 del 27 ottobre 2026")


def build():
    program_of = {e[0]: e[1] for e in EVENTS}
    events = []
    for (code, program, kind, title, ref, doc, gazette, site, eff, eff_ref, date_ref, _snippet) in EVENTS:
        known = min([d for d in (gazette, site) if d], default="")
        events.append(dict(source_id=SOURCE_ID, source_snapshot_sha256=sha(ref), event_code=code, program_code=program,
                           event_type=kind, event_title=title, event_url=entry(ref)["source_url"], document_date=doc,
                           announced_date="", enacted_date=doc if kind in ("dpcm", "decreto_ministeriale", "decreto_legge", "legge") else "",
                           effective_date=eff, gazette_publication_date=gazette, site_publication_date=site, mimit_list_date="",
                           public_known_date=known, public_date_basis=("gazette" if known == gazette else "site") if known else "not_proven",
                           date_evidence_sha256=sha(date_ref), effective_evidence_sha256=sha(eff_ref) if eff else ""))
    sha_of = {e["event_code"]: e["source_snapshot_sha256"] for e in events}
    terms = [dict(source_id=SOURCE_ID, source_snapshot_sha256=sha_of[m], term_id=f"T{i:03d}", program_code=program_of[m],
                  measure_code=m, article_ref=art, vehicle_category=infra, vehicle_condition=cond, beneficiary=ben,
                  scrappage_condition="none", component="percent_of_cost", amount_eur="", percent_value=pct, cap_eur=cap,
                  price_cap_eur=ecap, valid_from=vf, valid_to=vt, superseded_on="", quality_flag=flag)
             for i, (m, art, infra, cond, ben, pct, cap, ecap, vf, vt, flag, _e) in enumerate(TERMS, 1)]
    funding = [dict(source_id=SOURCE_ID, source_snapshot_sha256=sha_of[m], funding_id=f"F{i:03d}", program_code=program_of[m],
                    measure_code=m, article_ref=art, measure_item=item, fiscal_year=year, funding_kind=kind,
                    amount_eur=amount, share_percent=share, base_amount_eur="")
               for i, (m, art, item, year, kind, amount, share, _e) in enumerate(FUNDING, 1)]
    windows = [dict(source_id=SOURCE_ID, source_snapshot_sha256=sha_of[m], window_id=f"W{i:03d}", program_code=program_of[m],
                    measure_code=m, window_label=label, installation_from=f, installation_to=t, opens_at_local=o,
                    closes_at_local=c, closed_early_at_local=early, window_rule=rule, quality_flag=flag)
               for i, (m, label, f, t, o, c, early, rule, flag, _r, _e) in enumerate(WINDOWS, 1)]
    programs = [dict(source_id=SOURCE_ID, source_snapshot_sha256=sha(PROGRAM_REF[code]),
                     program_code=code, program_name=name, program_url=url) for code, name, url in PROGRAMS]
    used = {r["source_snapshot_sha256"] for t in (events, programs) for r in t} | {
        r[k] for r in events for k in ("date_evidence_sha256", "effective_evidence_sha256") if r[k]}
    snapshots = [dict(source_id=SOURCE_ID, snapshot_sha256=row["sha256"],
                      raw_file_path=f"01-data-collection/policies-and-incentives/charging-grants/raw/{row['snapshot_file']}",
                      retrieved_at=row["retrieved_at_utc"].replace("T", " ").rstrip("Z"))
                 for row in manifest().values() if row["sha256"] in used]
    snapshots = list({r["snapshot_sha256"]: r for r in snapshots}.values())
    return {"snapshots": snapshots, "programs": programs, "events": events, "terms": terms, "funding": funding, "windows": windows}


def to_csv(rows):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


# --- SQL loader ------------------------------------------------------------------------
TABLES = {"programs": ("wds.incentive_programs", ("program_code",)),
          "events": ("wds.policy_events", ("event_code",)),
          "terms": ("wds.incentive_grant_terms", ("term_id",)),
          "funding": ("wds.incentive_funding", ("funding_id",)),
          "windows": ("wds.incentive_application_windows", ("window_id",))}


def literal(value):
    return "NULL" if value in ("", None) else "N'" + str(value).replace("'", "''") + "'"


def loader_sql(tables):
    sql = ["-- Generated by normalize_charging_grants.py from processed/ rows. Do not edit.",
           "SET XACT_ABORT ON;\nSET NOCOUNT ON;\nBEGIN TRANSACTION;",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SOURCE_ID}')\n"
           f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{SOURCE_ID}','policies-and-incentives','charging-grants',N'{PROGRAMS[0][2]}');"]
    for row in tables["snapshots"]:
        sql.append(f"IF NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id='{SOURCE_ID}' AND snapshot_sha256='{row['snapshot_sha256']}')\n"
                   f"  INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES('{SOURCE_ID}','{row['snapshot_sha256']}',N'{row['raw_file_path']}','{row['retrieved_at']}');")
    for name, (table, keys) in TABLES.items():
        rows = tables[name]
        cols = ",".join(rows[0])
        match = " AND ".join(f"t.{k}=s.{k}" for k in ("source_id", "source_snapshot_sha256", *keys))
        sql.append(f"SELECT {cols} INTO #s_{name} FROM {table} WHERE 1=0;")
        values = ",\n".join("(" + ",".join(literal(v) for v in r.values()) + ")" for r in rows)
        sql.append(f"INSERT #s_{name}({cols}) VALUES\n{values};")
        sql.append(f"INSERT {table}({cols}) SELECT {cols} FROM #s_{name} s WHERE NOT EXISTS (SELECT 1 FROM {table} t WHERE {match});")
        target = f"SELECT {cols} FROM {table} WHERE source_id='{SOURCE_ID}'"
        sql.append(f"IF EXISTS (SELECT {cols} FROM #s_{name} EXCEPT {target})\n   OR EXISTS ({target} EXCEPT SELECT {cols} FROM #s_{name})\n"
                   f"   OR (SELECT COUNT(*) FROM {table} WHERE source_id='{SOURCE_ID}')<>{len(rows)}\n"
                   f"  THROW 51000, 'Reconciliation failed for {table}', 1;")
        sql.append(f"PRINT 'reconciled {table}: {len(rows)} rows';")
    sql.append("COMMIT TRANSACTION;\n")
    return "\n".join(sql)


def main():
    tables = build()
    OUT.mkdir(exist_ok=True)
    for name, rows in tables.items():
        (OUT / f"charging_grants_{name}.csv").write_text(to_csv(rows), encoding="utf-8")
        print(f"{name}: {len(rows)} rows")
    # utf-8 with BOM so sqlcmd reads accented text correctly.
    (HERE / "load_charging_grants_sqlserver.sql").write_bytes(loader_sql(tables).encode("utf-8-sig"))


if __name__ == "__main__":
    main()
