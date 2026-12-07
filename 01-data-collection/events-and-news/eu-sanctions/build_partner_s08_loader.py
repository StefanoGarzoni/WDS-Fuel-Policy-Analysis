"""S08 only: generate partner_s08_loader.sql, a SQL loader of the certified Brent and MASE monthly CSVs for the join tests.

usage: python -I build_partner_s08_loader.py
Why not the certified loaders: fuel-market/brent-crude/load_brent_sqlserver.py and the MASE loader need pyodbc and ODBC
Driver 18, which are not installed here. This file is used only in the disposable S08 container; it is not a canonical
loader of either source and changes nothing in their folders. Inputs come from Git HEAD (never the working copy) and are
pinned by Git blob and raw SHA-256, as certified in each source's README / CERTIFICATION.md. Same approach as
policy-timeline/build_mase_monthly_s08_loader.py.
Brent mapping (load_brent_sqlserver.py SQL_FIELDS): price_date -> observation_date, price_unit -> quote_unit,
price_usd_per_barrel -> price_per_unit; source and snapshot registered as that loader does (retrieved/published NULL).
MASE mapping (MASE README): date -> period_start, product_code -> source_product_code, fuel_grade 'source_defined'.
"""
import csv, hashlib, io, json, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
FM = "01-data-collection/fuel-market/"
BRENT = dict(csv=FM + "brent-crude/processed/brent_usd_barrel_daily_all.csv", blob="bdc10ae7ffbd188f6ea30c4fc09a5e0ae86e3604",
             rows=9132, raw=FM + "brent-crude/raw/eia_RBRTEd_2026-11-22.xls",
             sha="099cc50c88f3f28452b597744ca4c79147211cf15f9bbe3d7e232107d4e94672", src="FUEL_MARKET__BRENT_CRUDE",
             url="https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls", qa=FM + "brent-crude/processed/validation_report.json")
MASE = dict(csv=FM + "mase-monthly-prices/processed/fuel_prices_monthly_all.csv", blob="0bba4a43ce576f79089c01663062ef964eb9dd72",
            rows=740, raw=FM + "mase-monthly-prices/raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json",
            sha="272950f39020a0a9894a7786c3300d7eaaf4316b77bfbc75a20b4e42c370ddc0", src="MASE_MONTHLY_FUEL_PRICES",
            qa=FM + "mase-monthly-prices/processed/validation_report.json")


def blob(path):
    return subprocess.check_output(["git", "-C", str(REPO), "cat-file", "blob", "HEAD:" + path])


def pinned(p):
    raw = blob(p["csv"])
    assert hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() == p["blob"], p["csv"] + ": blob changed"
    assert hashlib.sha256(blob(p["raw"])).hexdigest() == p["sha"], p["raw"] + ": raw hash"
    assert json.loads(blob(p["qa"]))["source_sha256"] == p["sha"], p["qa"]
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    assert len(rows) == p["rows"] and {r["source_id"] for r in rows} == {p["src"]}, p["csv"]
    return rows, hashlib.sha256(raw).hexdigest()


lit = lambda v: "NULL" if v == "" else "'" + v.replace("'", "''") + "'"


def load(table, cols, types, key, data, src, n, tag):
    decl = ", ".join(f"{c} {types[c]}" for c in cols)
    on = " AND ".join(f"t.{k}=s.{k}" for k in key)
    out = [f"DECLARE @{tag} TABLE ({decl});"]
    for i in range(0, len(data), 1000):
        out.append(f"INSERT @{tag} ({', '.join(cols)}) VALUES\n" + ",\n".join(
            "(" + ", ".join(lit(d[c]) for c in cols) + ")" for d in data[i:i + 1000]) + ";")
    out += [f"INSERT wds.{table} ({', '.join(cols)}) SELECT {', '.join('s.' + c for c in cols)} FROM @{tag} s",
            f" WHERE NOT EXISTS (SELECT 1 FROM wds.{table} t WHERE {on});",
            f"PRINT CONCAT('inserted {tag}=', @@ROWCOUNT);",
            f"IF EXISTS (SELECT 1 FROM @{tag} s LEFT JOIN wds.{table} t ON {on} WHERE t.source_id IS NULL OR NOT EXISTS ("
            f"SELECT {', '.join('s.' + c for c in cols)} INTERSECT SELECT {', '.join('t.' + c for c in cols)}))",
            f"  THROW 51000, 'Stored {tag} row differs from the certified CSV', 1;",
            f"IF (SELECT COUNT(*) FROM wds.{table} WHERE source_id='{src}')<>{n} THROW 51001, 'Unexpected {tag} row count', 1;"]
    return out


def main():
    brent, bsha = pinned(BRENT)
    mase, msha = pinned(MASE)
    B = ["source_id", "source_snapshot_sha256", "observation_date", "commodity_code", "quote_currency", "quote_unit",
         "source_quote_text", "price_per_unit"]
    bdata = [dict(source_id=r["source_id"], source_snapshot_sha256=r["source_snapshot_sha256"], observation_date=r["price_date"],
                  commodity_code=r["commodity_code"], quote_currency=r["quote_currency"], quote_unit=r["price_unit"],
                  source_quote_text=r["source_quote_text"], price_per_unit=r["price_usd_per_barrel"]) for r in brent]
    assert {d["source_snapshot_sha256"] for d in bdata} == {BRENT["sha"]}
    M = ["source_id", "source_snapshot_sha256", "country_code", "period_start", "frequency", "fuel_type", "fuel_grade",
         "service_mode", "source_product_code", "retail_price_eur_l", "net_price_eur_l", "vat_eur_l", "excise_eur_l"]
    mdata = [dict(source_id=MASE["src"], source_snapshot_sha256=MASE["sha"], country_code=r["country_code"], period_start=r["date"],
                  frequency=r["frequency"], fuel_type=r["fuel_type"], fuel_grade="source_defined", service_mode=r["service_mode"],
                  source_product_code=r["product_code"], retail_price_eur_l=r["retail_price_eur_l"], net_price_eur_l=r["net_price_eur_l"],
                  vat_eur_l=r["vat_eur_l"], excise_eur_l=r["excise_eur_l"]) for r in mase]
    s = BRENT["src"]
    sql = [f"-- Generated by build_partner_s08_loader.py from Git blobs {BRENT['blob']} (Brent) and {MASE['blob']} (MASE). S08 join tests only.",
           "SET XACT_ABORT ON;", "SET NOCOUNT ON;", "BEGIN TRANSACTION;",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{s}')",
           f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{s}','fuel-market','brent-crude',N'{BRENT['url']}');",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{s}' AND category='fuel-market' AND dataset_slug='brent-crude')",
           "  THROW 51000, 'Brent source_id collides with another dataset', 1;",
           f"IF NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id='{s}' AND snapshot_sha256='{BRENT['sha']}')",
           f"  INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at) VALUES('{s}','{BRENT['sha']}',N'{BRENT['raw']}',NULL,NULL);",
           f"IF NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id='{MASE['src']}' AND snapshot_sha256='{MASE['sha']}')",
           "  THROW 51002, 'MASE source snapshot not registered (migration 003)', 1;"]
    sql += load("oil_market_prices", B, dict(source_id="varchar(64)", source_snapshot_sha256="char(64)", observation_date="date",
                commodity_code="varchar(48)", quote_currency="char(3)", quote_unit="varchar(24)", source_quote_text="varchar(40)",
                price_per_unit="decimal(15,5)"), ["source_id", "observation_date", "commodity_code", "quote_currency", "quote_unit"],
                bdata, s, BRENT["rows"], "brent")
    sql += load("fuel_prices", M, dict(source_id="varchar(64)", source_snapshot_sha256="char(64)", country_code="char(2)", period_start="date",
                frequency="varchar(12)", fuel_type="varchar(32)", fuel_grade="varchar(32)", service_mode="varchar(24)",
                source_product_code="int", retail_price_eur_l="decimal(12,5)", net_price_eur_l="decimal(12,5)", vat_eur_l="decimal(12,5)",
                excise_eur_l="decimal(12,5)"), ["source_id", "country_code", "period_start", "frequency", "fuel_type", "fuel_grade", "service_mode"],
                mdata, MASE["src"], MASE["rows"], "mase")
    sql += ["COMMIT;", f"PRINT 'LOADED brent={len(bdata)} mase_monthly={len(mdata)}';", ""]
    out = HERE / "partner_s08_loader.sql"
    out.write_bytes("\n".join(sql).encode("utf-8"))
    print(out.name, f"brent={len(bdata)} (csv sha256 {bsha}) mase={len(mdata)} (csv sha256 {msha})",
          "sha256=" + hashlib.sha256(out.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
