import json
import pyodbc

# --- Configurazione connessione ---
SERVER   = "127.0.0.1,1433"
DATABASE = "DB_WTS1"
# Modifica le credenziali secondo il tuo ambiente:
USERNAME = "sa"
PASSWORD = "MySql123"

JSON_FILE = r"prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json"

# ------------------------------------------------

def get_connection() -> pyodbc.Connection:
    conn_str = (
        "DRIVER={SQL Server};"
        f"SERVER={SERVER};"
        f"DATABASE={DATABASE};"
        f"UID={USERNAME};"
        f"PWD={PASSWORD};"
    )
    return pyodbc.connect(conn_str)


def load_json(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def insert_fuel_prices(conn: pyodbc.Connection, records: list[dict]) -> None:
    sql = """
        INSERT INTO FuelPrices (year, month, product_code, price, iva, accisa, netto)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """

    cursor = conn.cursor()
    inserted = 0
    skipped  = 0
    errors   = 0

    for rec in records:
        try:
            year         = int(rec["ANNO"])
            month        = int(rec["CODICE_MESE"])
            product_code = int(rec["CODICE_PRODOTTO"])
            price        = float(rec["PREZZO"])
            iva          = float(rec["IVA"])
            accisa       = float(rec["ACCISA"])
            netto        = float(rec["NETTO"])

            cursor.execute(sql, (year, month, product_code, price, iva, accisa, netto))
            inserted += 1

        except pyodbc.IntegrityError as e:
            # PK duplicata o FK mancante
            skipped += 1
            print(f"[SKIP] year={rec.get('ANNO')} month={rec.get('CODICE_MESE')} "
                  f"product={rec.get('CODICE_PRODOTTO')} — {e}")

        except Exception as e:
            errors += 1
            print(f"[ERROR] record={rec} — {e}")

    conn.commit()
    cursor.close()
    print(f"\n✔  Inseriti: {inserted}  |  Saltati (duplicati/FK): {skipped}  |  Errori: {errors}")


def main() -> None:
    print(f"Lettura file JSON: {JSON_FILE} ...")
    records = load_json(JSON_FILE)
    print(f"Record trovati: {len(records)}")

    print(f"Connessione a {SERVER} / {DATABASE} ...")
    with get_connection() as conn:
        print("Connesso. Avvio inserimento...")
        insert_fuel_prices(conn, records)

    print("Done.")


if __name__ == "__main__":
    main()
