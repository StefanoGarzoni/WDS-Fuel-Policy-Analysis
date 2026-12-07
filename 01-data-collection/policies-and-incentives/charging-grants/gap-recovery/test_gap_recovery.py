"""Post-S09 checks for charging-grants gap recovery. Run from the dataset folder:
    python gap-recovery/test_gap_recovery.py [--report]
--report writes gap-recovery/processed/S05_GAP_RECOVERY_QA_REPORT.json. Exit code 1 if any check fails.
"""
import csv, hashlib, io, json, re, sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

GR = Path(__file__).resolve().parent
DS = GR.parent
sys.path.insert(0, str(GR))
import build_gap_recovery as b  # noqa: E402

# Printed row totals that differ from Fondi MIT + Altre fonti in the GU table itself (CG-021); kept as printed.
PRINTED_ROW_DIFFERENCES = {"Campania": Decimal("45.00"), "Sicilia": Decimal("-0.92")}
results = []


def check(name, ok, detail=""):
    results.append({"check": name, "passed": bool(ok), "detail": str(detail)[:400]})


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rows(path):
    return list(csv.DictReader(path.open(encoding="utf-8-sig")))


def main():
    # 1. S09 v2 artifacts unchanged (CSV fingerprints are CRLF working-tree bytes, the loader LF bytes: CG-018).
    cert = dict(re.findall(r"^\| ([\w/.]+\.(?:csv|sql)) \| `([0-9a-f]{64})` \|", (DS / "CERTIFICATION.md").read_text("utf-8"), re.M))
    bad = [p for p, h in cert.items() if h not in {sha((DS / p).read_bytes()), sha((DS / p).read_bytes().replace(b"\r\n", b"\n"))}]
    check("S09 v2 fingerprinted files unchanged", len(cert) == 7 and not bad, bad or "7 files")
    check("v1 corrections.json still empty", json.loads((DS / "corrections.json").read_text("utf-8")) == [])

    # 2. P04 snapshot: every file ok and equal to its manifest SHA-256 (b.p04_manifest raises otherwise).
    check("P04 snapshot files match manifest", len(b.p04_manifest()) == 9, "9 files")

    # 3. Deterministic rebuild equals the written outputs.
    tables, resolutions, corrections = b.build()
    written = {n: (GR / "processed" / f"gr_{n}.csv").read_text("utf-8") for n in tables}
    diff = [n for n in tables if b.v1.to_csv(tables[n]) != written[n]]
    diff += ["resolutions"] if b.v1.to_csv(resolutions) != (GR / "processed" / "gr_date_resolutions.csv").read_text("utf-8") else []
    diff += ["corrections"] if json.loads((GR / "corrections.json").read_text("utf-8")) != corrections else []
    diff += ["loader"] if b.loader(tables).encode("utf-8-sig") != (GR / "load_gap_recovery_sqlserver.sql").read_bytes() else []
    check("rebuild identical to written outputs", not diff, diff)

    # 4. Evidence: every quote occurs in its raw text (asserted again here, independent of build order).
    miss = [r["key"] for r in resolutions if r["evidence_quote"] not in b.text(next(k for k in list(b.E) + list(b.v1.manifest())
                                                                                       if b.sha(k) == r["evidence_sha256"]))]
    check("every resolution quote found in its evidence", not miss, miss)
    check("30% charging-column term found in GU 80/2001", b.v1.norm(b.TERM_ROW[7]) in b.text("E000"))
    check("90-day application rule found in GU 80/2001", b.v1.norm(b.WINDOW_ROW[4]) in b.text("E000"))

    # 5. Corrections: exact keys onto existing v1 rows, original equals the stored v1 value, no key twice.
    v1 = {"wds.policy_events": ("event_code", rows(DS / "processed" / "charging_grants_events.csv")),
          "wds.incentive_application_windows": ("window_id", rows(DS / "processed" / "charging_grants_windows.csv"))}
    wrong = []
    for c in corrections:
        col, data = v1[c["table"]]
        match = [r for r in data if r[col] == c["key"][col] and r["source_snapshot_sha256"] == c["source_snapshot_sha256"]]
        if len(match) != 1 or (match[0][c["field"]] or None) != c["original"]:
            wrong.append((c["key"], c["field"]))
    keys = Counter((c["source_snapshot_sha256"], json.dumps(c["key"]), c["field"]) for c in corrections)
    check("corrections match exactly one v1 row and its original value", not wrong, wrong)
    check("no correction key repeated", max(keys.values()) == 1)
    check("every correction has an issue ID in DISCREPANCIES.md",
          {c["issue"] for c in corrections} <= set(re.findall(r"^\| (CG-\d{3}) \|", (DS / "DISCREPANCIES.md").read_text("utf-8"), re.M)))

    # 6. Additive rows: keys, lineage, arithmetic.
    f = tables["funding"]
    check("funding natural key unique", len({(r["measure_code"], r["measure_item"], r["fiscal_year"], r["funding_kind"]) for r in f}) == len(f) == 57)
    shas = {r["snapshot_sha256"] for r in tables["snapshots"]}
    check("every additive row tied to a registered snapshot",
          all(r["source_snapshot_sha256"] in shas for n in ("programs", "events", "terms", "funding", "windows") for r in tables[n]))
    by = defaultdict(dict)
    for r in f:
        by[r["measure_item"]][r["funding_kind"]] = Decimal(r["amount_eur"])
    diffs = {k: v["programme_total"] - v["mit_funds"] - v["other_sources"] for k, v in by.items()}
    diffs = {k: d for k, d in diffs.items() if d}
    check("PNIRE row totals = MIT + other sources, except the two printed differences (CG-021)",
          diffs == PRINTED_ROW_DIFFERENCES and len(by) == 19, diffs)
    check("every printed PNIRE amount found in the GU table", all(
        f" {a} " in b.text("D011") or b.text("D011").endswith(a) for _r, *am in b.pnire_table() for a in am))
    ev = rows(DS / "processed" / "charging_grants_events.csv")
    known = {r["event_code"]: r["public_known_date"] for r in ev}
    for c in corrections:
        if c["field"] == "public_known_date":
            known[c["key"]["event_code"]] = c["value"]
    check("public-known dates after resolution", sum(1 for v in known.values() if not v) == 43, sum(1 for v in known.values() if not v))
    check("no resolved date later than 2026-12-03 or earlier than 1970-01-01",
          all("1970-01-01" <= c["value"][:10] <= "2026-12-03" for c in corrections if re.match(r"\d{4}-\d\d-\d\d", str(c["value"]))))

    ok = all(r["passed"] for r in results)
    for r in results:
        print("PASS" if r["passed"] else "FAIL", r["check"], "" if r["passed"] else r["detail"])
    print(f"{sum(r['passed'] for r in results)}/{len(results)} passed")
    if "--report" in sys.argv:
        counts = {n: len(t) for n, t in tables.items()} | {"resolutions": len(resolutions), "corrections": len(corrections)}
        (GR / "processed" / "S05_GAP_RECOVERY_QA_REPORT.json").write_text(
            json.dumps({"row_counts": counts, "checks": results}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
