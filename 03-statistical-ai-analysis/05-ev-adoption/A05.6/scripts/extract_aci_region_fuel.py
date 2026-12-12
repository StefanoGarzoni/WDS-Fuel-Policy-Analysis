"""Extract ACI passenger cars by region and fuel (2019-2025) from the project's frozen ACI source-row export.

Input: aci_source_rows.csv.gz, asset of release `electric-mobility-aci-fleet-archive-20261129` (SHA-256 checked), plus the
sheet index tracked in 01-data-collection. Usage:
    gh release download electric-mobility-aci-fleet-archive-20261129 -p "*aci_source_rows.csv.gz" -D <dir>
    python extract_aci_region_fuel.py <dir>/<asset>.csv.gz
Output: inputs/aci_region_fuel.csv (year, basis, region, fuel, cars) and inputs/aci_region_fuel_source.json.
"""
import csv, gzip, hashlib, io, json, os, subprocess, sys
import pandas as pd
csv.field_size_limit(10**9)
SHA = "e47bbc80dccbd0196839"   # first 20 hex digits, as in the release asset name
HERE = os.path.dirname(os.path.abspath(__file__)); TASK = os.path.dirname(HERE); REPO = os.path.abspath(os.path.join(TASK, "..", "..", ".."))
asset = sys.argv[1]
h = hashlib.sha256()
with open(asset, "rb") as f:
    for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
assert h.hexdigest().startswith(SHA), "unexpected source asset"
blob = subprocess.run(["git", "-C", REPO, "show", "HEAD:01-data-collection/electric-mobility/aci-fleet/processed/aci_sheets.csv"], capture_output=True, check=True).stdout
sheets = pd.read_csv(io.BytesIO(blob), dtype=str, encoding="utf-8-sig")
pick = {}
for y in range(2019, 2026):
    fmt = "ods" if y <= 2023 else "xlsx"
    m = sheets[(sheets.edition_or_stock_year == str(y)) & (sheets.format == fmt) & sheets.member_path.str.contains("Copert", case=False)
               & sheets.sheet_name.str.replace("_", " ").str.lower().str.endswith("av per regione")]
    for r in m.itertuples():
        basis = "user" if "UTILIZZATORE" in r.member_path.upper() else "owner"
        assert (y, basis) not in pick.values()
        pick[r.sheet_id] = (y, basis)
assert sorted(pick.values()) == sorted([(y, "owner") for y in range(2019, 2026)] + [(2025, "user")])
rows = {s: [] for s in pick}
with gzip.open(asset, "rt", encoding="utf-8", newline="") as f:
    for r in csv.DictReader(f):
        if r["sheet_id"] in rows:
            rows[r["sheet_id"]].append((int(r["row_no"]), {c[0]: c[2] for c in json.loads(r["cells_json"])}))
out, src = [], []
for s, (year, basis) in sorted(pick.items(), key=lambda kv: kv[1]):
    uniq = {}
    for n, d in rows[s]:
        assert uniq.setdefault(n, d) == d, ("conflicting duplicate row", year, n)   # some exports repeat identical rows
    data = sorted(uniq.items())
    head = next(d for _, d in data if str(d.get(1, "")).upper().startswith("REGIONE"))
    last = max(k for k, v in head.items() if str(v).strip())                      # total column
    region = fuel = None; detail = {}; national = None
    for n, d in data:
        c1, c2, c3 = (str(d.get(k, "") or "").strip() for k in (1, 2, 3))
        if c1.upper().startswith("TOTALE NAZ"): national = float(d[last]); continue
        if c1 and not c1.upper().startswith(("TOTALE", "REGIONE", "AUTOVETTURE")) and not c1.upper().endswith("TOTALE"): region = c1.upper()
        if region and region.startswith(("ITALIA", "RIEPILOGO")): continue        # trailing national summary block
        if c2 and c2.upper() != "ALIMENTAZIONE" and not c2.upper().endswith("TOTALE"): fuel = " ".join(c2.upper().split())
        # keep displacement-band detail rows only, so subtotals are never double counted
        if region and fuel and c3 and c3.upper() not in ("TOTALE", "FASCIA") and not c2.upper().endswith("TOTALE") and d.get(last) not in (None, ""):
            detail[(region, fuel)] = detail.get((region, fuel), 0.0) + float(d[last])
    total = sum(detail.values())
    assert national is not None and abs(total - national) < 0.5, (year, basis, total, national)
    out += [dict(year=year, basis=basis, region=r, fuel=fu, cars=int(round(v))) for (r, fu), v in detail.items()]
    m = sheets[sheets.sheet_id == s].iloc[0]
    src.append(dict(year=year, basis=basis, member_path=m.member_path, member_sha256=m.member_sha256, sheet=m.sheet_name, national_total=int(national), rows_reconciled=True))
t = pd.DataFrame(out).sort_values(["year", "basis", "region", "fuel"])
os.makedirs(os.path.join(TASK, "inputs"), exist_ok=True)
t.to_csv(os.path.join(TASK, "inputs", "aci_region_fuel.csv"), index=False, lineterminator="\n")
json.dump(dict(release="electric-mobility-aci-fleet-archive-20261129", asset_sha256=h.hexdigest(), licence="ACI open data, CC BY 4.0", sheets=src),
          open(os.path.join(TASK, "inputs", "aci_region_fuel_source.json"), "w"), indent=2)
print(t.groupby(["year", "basis"]).region.nunique().to_string()); print(sorted(t.region.unique())); print(sorted(t.fuel.unique()))
print(t[t.fuel.str.startswith("ELETTRIC")].groupby(["year", "basis", "fuel"]).cars.sum().to_string())
