"""Gap recovery S04/S06: manual transcription of the utilization figures printed in two MIMIT releases.

Every row keeps the verbatim fragment that prints it; test_gap_recovery.py checks that the fragment occurs
in the archived page and that the printed token gives the stored value. Writes processed/ CSV and the loader
only when run as a script.
"""
import csv
import hashlib
import io
import re
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASET = HERE.parent
SOURCE_ID = "POLICIES_AND_INCENTIVES__ECOBONUS_BOOKINGS"
MANIFEST = DATASET / "raw" / "SNAPSHOT_MANIFEST_20261203T155510Z.csv"
CSV_PATH = HERE / "processed" / "gr_utilization_reported.csv"
SQL_PATH = HERE / "load_gap_recovery_sqlserver.sql"
COLUMNS = ["source_id", "source_snapshot_sha256", "observation_id", "program_code", "funding_year", "scope",
           "segment", "measure_code", "value", "unit", "value_qualifier", "reference_date",
           "reference_date_basis", "published_date", "retrieved_at_utc", "source_text", "extraction_method",
           "quality_flag"]

# page role -> (published_date printed on the page, funding year named in the text or "")
PAGES = {"R1": ("2024-07-05", "2024"),  # "Il Piano Ecobonus 2024"
         "R2": ("2024-08-07", "")}      # no plan year in the text

D0702 = ("2024-07-02", "STATED_DAY_MONTH_YEAR_FROM_PAGE_DATE")  # "Al 2 luglio", year from the page date
D0703 = ("2024-07-03", "STATED_DAY_MONTH_YEAR_FROM_PAGE_DATE")  # "Al 3 luglio"
NS = ("", "NOT_STATED")

# (page, scope, segment, measure, value, unit, qualifier, printed token, reference, fragment, flag)
F_TOT = "Al 2 luglio, sono 118.015 le prenotazioni totali ammesse al beneficio fiscale, per un valore complessivo pari a quasi 421 milioni di euro: la cifra corrisponde al 61% delle risorse messe a disposizione"
F_EL = "In meno di 9 ore, con 25.273 prenotazioni, sono esauriti gli oltre 200 milioni di euro stanziati"
F_TAXI = "Dal 17 di giugno, giorno di apertura della piattaforma dedicata, sono 155 le prenotazioni di vetture, di cui 152 elettriche"
F_RF = "Al 3 luglio, dopo soli 2 giorni dall'apertura della piattaforma dedicata, si registrano 1.719 prenotazioni attive per un totale di 690.400 euro, di cui: 1.712 per impianti a GPL per un totale di 684.800 euro e 7 per impianti a metano per un totale di 5.600 euro"
F_R2 = "le significative risorse messe a disposizione delle auto elettriche - quasi 230 milioni- si sono rapidamente esaurite e hanno portato a oltre 25.000 prenotazioni"
F_ISEE = "il 41% delle prenotazioni inserite da persone fisiche interessa persone a basso ISEE, per un valore pari al 49% delle risorse disponibili"
ROWS = [
    ("R1", "ALL_VEHICLES", "prenotazioni totali ammesse al beneficio fiscale", "bookings", "118015", "bookings", "EXACT", "118.015", D0702, F_TOT, ""),
    ("R1", "ALL_VEHICLES", "prenotazioni totali ammesse al beneficio fiscale", "booked_value", "421", "EUR million", "QUASI", "421", D0702, F_TOT, ""),
    ("R1", "ALL_VEHICLES", "prenotazioni totali ammesse al beneficio fiscale", "share_of_resources_made_available", "61", "percent", "EXACT", "61%", D0702, F_TOT, "DENOMINATOR_NOT_PRINTED"),
    ("R1", "ALL_VEHICLES", "richieste effettuate nei primi 30 giorni da persone fisiche", "share_of_requests", "84", "percent", "OLTRE", "84%",
     NS, "Gran parte delle richieste, oltre l’84%, sono state effettuate nei primi 30 giorni da persone fisiche", ""),
    ("R1", "ALL_VEHICLES", "prenotazioni con rottamazione", "share_of_bookings", "79", "percent", "EXACT", "79%",
     NS, "il peso delle rottamazioni è stato pari al 79% delle prenotazioni", ""),
    ("R1", "ALL_VEHICLES", "auto da Euro 0 a Euro 3", "share_base_not_stated", "44", "percent", "CIRCA", "44%",
     NS, "circa il 44% ha riguardato auto da Euro 0 a Euro 3", "BASE_NOT_STATED"),
    ("R1", "ALL_VEHICLES", "risorse richieste da soggetti con ISEE inferiore a 30 mila euro", "share_of_resources", "26.7", "percent", "EXACT", "26,7%",
     NS, "Oltre 1/4 delle risorse, il 26,7%, è stato richiesto da soggetti con ISEE inferiore a 30 mila euro", ""),
    ("R1", "M1_ELECTRIC_0_20", "prenotazioni", "bookings", "25273", "bookings", "EXACT", "25.273", NS, F_EL, ""),
    ("R1", "M1_ELECTRIC_0_20", "euro stanziati, esauriti", "exhausted_allocation", "200", "EUR million", "OLTRE", "200", NS, F_EL, ""),
    ("R1", "M1_ELECTRIC_0_20", "richieste con contestuale rottamazione", "share_of_requests", "39", "percent", "EXACT", "39%",
     NS, "Il 39% delle richieste ha previsto una contestuale rottamazione", ""),
    ("R1", "M1_ELECTRIC_0_20", "rottamazioni di auto fino a Euro 3", "share_of_scrappages", "0.5", "fraction", "EXACT", "metà",
     NS, "nella metà dei casi, ha riguardato auto fino a Euro 3", ""),
    ("R1", "M1_ELECTRIC_0_20", "prenotazioni effettuate da persone fisiche", "share_of_bookings", "61.7", "percent", "EXACT", "61,7%",
     NS, "Il 61,7% delle prenotazioni è stato effettuato da persone fisiche", ""),
    ("R1", "M1_ELECTRIC_0_20", "prenotazioni di persone fisiche: soggetti con basso ISEE", "share_of_natural_person_bookings", "25.9", "percent", "EXACT", "25,9%",
     NS, "Di queste, il 25,9% è relativo a soggetti con basso ISEE, per un valore di bonus pari al 35,6% del totale prenotato", ""),
    ("R1", "M1_ELECTRIC_0_20", "bonus di soggetti con basso ISEE", "share_of_total_booked", "35.6", "percent", "EXACT", "35,6%",
     NS, "Di queste, il 25,9% è relativo a soggetti con basso ISEE, per un valore di bonus pari al 35,6% del totale prenotato", ""),
    ("R1", "M1_ELECTRIC_0_20", "prenotazioni fatte da persone giuridiche", "share_of_bookings", "38.3", "percent", "EXACT", "38,3%",
     NS, "il restante 38,3% delle prenotazioni di vetture elettriche fatte da persone giuridiche", ""),
    ("R1", "M1_ELECTRIC_0_20", "prenotazioni di persone giuridiche: imprese di autonoleggio", "share_of_legal_person_bookings", "90", "percent", "EXACT", "90%",
     NS, "il 90% ha riguardato le imprese di autonoleggio", ""),
    ("R1", "TAXI_NCC", "bonus prenotati", "booked_value", "2.1", "EUR million", "EXACT", "2,1",
     NS, "sono stati prenotati bonus per 2,1 milioni di euro, a fronte uno stanziamento complessivo di 20 milioni", ""),
    ("R1", "TAXI_NCC", "prenotazioni di vetture", "bookings", "155", "bookings", "EXACT", "155", NS, F_TAXI, ""),
    ("R1", "TAXI_NCC", "prenotazioni di vetture elettriche", "bookings", "152", "bookings", "EXACT", "152", NS, F_TAXI, ""),
    ("R1", "RETROFIT", "prenotazioni attive", "active_bookings", "1719", "bookings", "EXACT", "1.719", D0703, F_RF, ""),
    ("R1", "RETROFIT", "prenotazioni attive", "active_booked_value", "690400", "EUR", "EXACT", "690.400", D0703, F_RF, ""),
    ("R1", "RETROFIT", "prenotazioni attive: impianti a GPL", "active_bookings", "1712", "bookings", "EXACT", "1.712", D0703, F_RF, ""),
    ("R1", "RETROFIT", "prenotazioni attive: impianti a GPL", "active_booked_value", "684800", "EUR", "EXACT", "684.800", D0703, F_RF, ""),
    ("R1", "RETROFIT", "prenotazioni attive: impianti a metano", "active_bookings", "7", "bookings", "EXACT", "7 per impianti a metano", D0703, F_RF, ""),
    ("R1", "RETROFIT", "prenotazioni attive: impianti a metano", "active_booked_value", "5600", "EUR", "EXACT", "5.600", D0703, F_RF, ""),
    ("R2", "M1_ELECTRIC_0_20", "risorse messe a disposizione, esaurite", "exhausted_allocation", "230", "EUR million", "QUASI", "230", NS, F_R2, "R2_NO_REFERENCE_DATE"),
    ("R2", "M1_ELECTRIC_0_20", "prenotazioni", "bookings", "25000", "bookings", "OLTRE", "25.000", NS, F_R2, "R2_NO_REFERENCE_DATE"),
    ("R2", "ALL_VEHICLES", "prenotazioni con contestuale rottamazione", "share_of_bookings", "83", "percent", "EXACT", "83%",
     NS, "l’83% delle prenotazioni prevede una contestuale rottamazione, di cui il 42% modelli fino a Euro 3", "R2_NO_REFERENCE_DATE"),
    ("R2", "ALL_VEHICLES", "rottamazioni di modelli fino a Euro 3", "share_of_scrappages", "42", "percent", "EXACT", "42%",
     NS, "l’83% delle prenotazioni prevede una contestuale rottamazione, di cui il 42% modelli fino a Euro 3", "R2_NO_REFERENCE_DATE"),
    ("R2", "ALL_VEHICLES", "risorse prenotate da persone fisiche", "share_of_booked_resources", "77", "percent", "EXACT", "77%",
     NS, "il 77% delle risorse prenotate riguarda le persone fisiche (72% nel caso delle auto elettriche)", "R2_NO_REFERENCE_DATE"),
    ("R2", "M1_ELECTRIC_0_20", "risorse prenotate da persone fisiche", "share_of_booked_resources", "72", "percent", "EXACT", "72%",
     NS, "il 77% delle risorse prenotate riguarda le persone fisiche (72% nel caso delle auto elettriche)", "R2_NO_REFERENCE_DATE"),
    ("R2", "ALL_VEHICLES", "risorse prenotate da persone con ISEE inferiore a 30.000 euro", "share_of_booked_resources", "0.25", "fraction", "EXACT", "un quarto",
     NS, "un quarto delle risorse prenotate è relativo a persone con ISEE inferiore a 30.000 euro", "R2_NO_REFERENCE_DATE"),
    ("R2", "M1_ELECTRIC_0_20", "prenotazioni inserite da persone fisiche: persone a basso ISEE", "share_of_natural_person_bookings", "41", "percent", "EXACT", "41%",
     NS, F_ISEE, "R2_NO_REFERENCE_DATE"),
    ("R2", "M1_ELECTRIC_0_20", "prenotazioni di persone fisiche a basso ISEE: valore", "share_of_available_resources", "49", "percent", "EXACT", "49%",
     NS, F_ISEE, "R2_NO_REFERENCE_DATE"),
]


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in ("script", "style", "noscript")
        if tag in ("p", "br", "li", "tr", "h1", "h2", "h3", "h4", "div", "td", "th"):
            self.out.append("\n")

    def handle_endtag(self, tag):
        self.skip -= tag in ("script", "style", "noscript")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def page_text(path):
    """Visible text of an archived page with runs of spaces collapsed."""
    p = _Text()
    p.feed(Path(path).read_bytes().decode("utf-8"))
    return re.sub(r"[ \t\xa0]+", " ", "".join(p.out))


def snapshots():
    """role -> manifest row, after re-hashing the raw bytes."""
    out = {}
    with open(MANIFEST, encoding="utf-8", newline="") as f:
        for m in csv.DictReader(f):
            if hashlib.sha256((DATASET / m["raw_file_path"]).read_bytes()).hexdigest() != m["sha256"]:
                raise SystemExit(f"raw file changed: {m['raw_file_path']}")
            out.setdefault(m["role"], m)
    return out


def build():
    snap = snapshots()
    rows = []
    for i, (page, scope, segment, measure, value, unit, qual, _printed, (ref, basis), frag, flag) in enumerate(ROWS, 1):
        published, year = PAGES[page]
        rows.append(dict(zip(COLUMNS, [
            SOURCE_ID, snap[page]["sha256"], f"G{i:03d}", "MIMIT_ECOBONUS", year, scope, segment, measure, value,
            unit, qual, ref, basis, published, snap[page]["retrieved_at_utc"].replace("T", " ").rstrip("Z"), frag,
            "MANUAL_TRANSCRIPTION_FROM_HTML", flag])))
    return rows


def csv_text(rows):
    out = io.StringIO()
    w = csv.DictWriter(out, COLUMNS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


def lit(value):
    return "NULL" if value == "" else "N'" + value.replace("'", "''") + "'"


def sql_text(rows):
    cols = ",".join(COLUMNS)
    values = ",\n".join("(" + ",".join(lit(r[c]) for c in COLUMNS) + ")" for r in rows)
    snap = snapshots()
    snaps = "\n".join(
        f"IF NOT EXISTS(SELECT 1 FROM wds.source_snapshots WHERE source_id=@s AND snapshot_sha256='{m['sha256']}')\n"
        f" INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES(@s,'{m['sha256']}',"
        f"{lit(m['raw_file_path'])},'{m['retrieved_at_utc'].rstrip('Z')}');"
        for m in (snap["R1"], snap["R2"]))
    return f"""-- Generated by gap-recovery/build_gap_recovery.py. Insert-only; a differing stored row aborts the load.
-- Needs 001 and 068. Registers the source row only if the v1 loader has not done so.
SET NOCOUNT ON; SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @s varchar(64)='{SOURCE_ID}';
IF NOT EXISTS(SELECT 1 FROM wds.data_sources WHERE source_id=@s)
 INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES(@s,'policies-and-incentives','ecobonus-bookings','https://ecobonus.mimit.gov.it/dati-e-numeri');
{snaps}
SELECT TOP 0 {cols} INTO #in FROM wds.incentive_utilization_reported;
INSERT #in({cols}) VALUES
{values};
INSERT wds.incentive_utilization_reported({cols})
SELECT {cols} FROM #in i WHERE NOT EXISTS(SELECT 1 FROM wds.incentive_utilization_reported t
 WHERE t.source_id=i.source_id AND t.source_snapshot_sha256=i.source_snapshot_sha256 AND t.observation_id=i.observation_id);
PRINT CONCAT('inserted=',@@ROWCOUNT);
-- full-column reconciliation in both directions (EXCEPT treats NULLs as equal)
IF EXISTS(SELECT {cols} FROM #in EXCEPT SELECT {cols} FROM wds.incentive_utilization_reported WHERE source_id=@s)
 OR EXISTS(SELECT {cols} FROM wds.incentive_utilization_reported WHERE source_id=@s EXCEPT SELECT {cols} FROM #in)
 THROW 51201, 'ecobonus-bookings gap-recovery reconciliation failed', 1;
DECLARE @n int=(SELECT COUNT(*) FROM #in);
PRINT CONCAT('reconciled=',@n);
COMMIT;
"""


if __name__ == "__main__":
    data = build()
    CSV_PATH.parent.mkdir(exist_ok=True)
    CSV_PATH.write_bytes(csv_text(data).encode("utf-8"))
    SQL_PATH.write_bytes(sql_text(data).encode("utf-8"))
    print(len(data), "rows")
