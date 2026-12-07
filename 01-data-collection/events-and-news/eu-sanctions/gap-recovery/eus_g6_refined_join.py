"""Post-S09 P03 (EUS-G6): offline join of the 307 certified sanction acts with certified CIF Med refined-product prices.

usage: python -I eus_g6_refined_join.py [selftest]
Inputs (read only, committed, certified): ../processed/policy_events.csv, ../processed/sanction_energy_provisions.csv,
../../../fuel-market/refined-wholesale/processed/wholesale_observations.csv.gz (base) and wholesale_recovery_observations.csv.gz.
Output: eus_g6_refined_join.csv, one row per act x product x series.

Series (single-valued per month, kept separate, never spliced or converted): FIGISC_MONTHLY_CIF_MED EUR/L (recovery
export, 2000-01 to 2024-05) and MIMIT_MONTHLY_CIF_MED EUR/L (base export, 2024-01 to 2026-10). The quotes are monthly
averages, so only the month before the OJ publication month is leakage-safe (`prev_month_*`); the publication-month value
averages days after publication and is descriptive only. Visibility is the OJ date (`public_known_date`), never
`effective_date`. A month with no quote stays empty: no interpolation. This is the offline P03 analysis; the SQL view
is P06 work.
"""
import csv, gzip, sys

csv.field_size_limit(2**31 - 1)  # quoted provision texts exceed the default limit
from pathlib import Path

HERE = Path(__file__).resolve().parent
DS = HERE.parent
RW = DS.parents[1] / "fuel-market" / "refined-wholesale" / "processed"
SERIES = {("FIGISC_MONTHLY_CIF_MED", "wholesale_recovery_observations.csv.gz"), ("MIMIT_MONTHLY_CIF_MED", "wholesale_observations.csv.gz")}


def prev_month(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return f"{y - (m == 1):04d}-{12 if m == 1 else m - 1:02d}"


def quotes():
    q = {}
    for series, f in sorted(SERIES):
        for r in csv.DictReader(gzip.open(RW / f, "rt", encoding="utf-8")):
            if r["series"] == series and r["frequency"] == "M" and r["unit"] == "EUR/L":
                k = (series, r["product"], r["period_start"][:7])
                assert k not in q or q[k][0] == r["value"], f"conflicting quotes {k}"
                q[k] = (r["value"], r.get("source_snapshot_sha256") or r["source_sha256"])
    return q


def join(events, energy, q):
    out = []
    for e in events:
        ym = e["public_known_date"][:7]
        for series, _ in sorted(SERIES):
            for product in ("petrol", "diesel"):
                p, c = q.get((series, product, prev_month(ym))), q.get((series, product, ym))
                out.append(dict(event_code=e["event_code"], public_known_date=e["public_known_date"],
                                has_energy_provision="yes" if e["event_code"] in energy else "no", series=series, product=product,
                                unit="EUR/L", prev_month=prev_month(ym), prev_month_value=p[0] if p else "",
                                prev_month_source_sha256=p[1] if p else "", publication_month=ym,
                                publication_month_value_descriptive=c[0] if c else "", publication_month_source_sha256=c[1] if c else ""))
    return out


def main():
    events = list(csv.DictReader((DS / "processed" / "policy_events.csv").open(encoding="utf-8")))
    energy = {r["event_code"] for r in csv.DictReader((DS / "processed" / "sanction_energy_provisions.csv").open(encoding="utf-8"))}
    out = join(events, energy, quotes())
    with (HERE / "eus_g6_refined_join.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    acts = {r["event_code"] for r in out if r["prev_month_value"]}
    en = {r["event_code"] for r in out if r["prev_month_value"] and r["has_energy_provision"] == "yes"}
    print(f"{len(events)} acts x 2 series x 2 products = {len(out)} rows; acts with a leakage-safe quote {len(acts)}"
          f" (with energy provisions {len(en)} of {len(energy & {e['event_code'] for e in events})}); rows without one"
          f" {sum(not r['prev_month_value'] for r in out)}")


def selftest():
    assert prev_month("2022-01") == "2021-12" and prev_month("2022-06") == "2022-05"
    q = {("MIMIT_MONTHLY_CIF_MED", "petrol", "2025-02"): ("0.61", "h1")}
    out = join([{"event_code": "RU:X", "public_known_date": "2025-03-04"}], {"RU:X"}, q)
    r = next(x for x in out if x["series"] == "MIMIT_MONTHLY_CIF_MED" and x["product"] == "petrol")
    assert r["prev_month_value"] == "0.61" and r["publication_month_value_descriptive"] == "" and len(out) == 4
    print("SELFTEST PASS")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["selftest"] else main()
