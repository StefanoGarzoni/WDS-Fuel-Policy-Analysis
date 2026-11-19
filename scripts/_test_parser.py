"""Script di test del parser - non richiede pyodbc"""
import re

DATA_FILE = r"C:\Users\Utente\Desktop\uni\magistrale\2anno1sem\WDS\WDS-Fuel-Policy-Analysis\docs\refineries"
YEARS = [2025, 2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017, 2016, 2015, 2014, 2013, 2012, 2011, 2010, 2009]

def is_country_header(line):
    s = line.strip()
    return bool(s and not s.startswith("-") and not re.fullmatch(r"[\d.]+", s)
                and not re.fullmatch(r"\d+(\.\d+)?%", s) and s not in ("undefined","NaN"))

def to_int(v):
    try: return int(v)
    except: return None

def to_dec(v):
    if v is None: return None
    s = v.strip()
    if s.lower() == "nan": return None
    try: return float(s.replace(",","."))
    except: return None

def pct_to_dec(v):
    if v is None: return None
    try: return round(float(v.strip().rstrip("%")) / 100, 6)
    except: return None

def parse_file(path):
    lines = [l.rstrip("\r") for l in open(path, encoding="utf-8").read().splitlines()]
    country_starts = []
    for idx, line in enumerate(lines[1:], start=1):
        if is_country_header(line):
            country_starts.append((idx, line.strip()))
    country_starts.append((len(lines), "__END__"))

    records = []
    for block_idx, (start, country) in enumerate(country_starts[:-1]):
        end = country_starts[block_idx + 1][0]
        block_lines = lines[start + 1: end]
        has_bioref_col = any("Biorefin" in l for l in block_lines if l.strip().startswith("-"))
        data_lines = [l.strip() for l in block_lines if l.strip() and not l.strip().startswith("-")]
        values_per_row = 5 if has_bioref_col else 4
        for year_idx, year in enumerate(YEARS):
            row_start = year_idx * values_per_row
            if row_start >= len(data_lines): break
            chunk = data_lines[row_start: row_start + values_per_row]
            if len(chunk) < 4: break
            records.append({"country": country, "year": year,
                "refineries": to_int(chunk[0]), "kbbl": to_dec(chunk[1]),
                "mta": to_dec(chunk[2]), "pct": pct_to_dec(chunk[3])})
    return records

recs = parse_file(DATA_FILE)
countries = sorted(set(r["country"] for r in recs))
print(f"Totale record : {len(recs)}")
print(f"Paesi distinti: {len(countries)} -> {countries}")

# Check per paese
print("\nRecord per paese:")
for c in countries:
    cr = [r for r in recs if r["country"]==c]
    yrs = [r["year"] for r in cr]
    print(f"  {c}: {len(cr)} anni ({min(yrs)}-{max(yrs)})")

print("\nPrimi 6 record:")
for r in recs[:6]: print(" ", r)
print("\nSpain records:")
for r in recs:
    if r["country"]=="Spain": print(" ", r)
