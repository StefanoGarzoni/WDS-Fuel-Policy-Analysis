"""S05/S06 checks for charging-grants. Run: python test_charging_grants.py [--report]

Every transcribed value must appear in the extracted text of its cited raw file; processed/
must equal a fresh rebuild; keys unique; stated totals reconcile; values agree with ev-incentives.
"""
import csv, json, sys
from collections import Counter
from pathlib import Path

import normalize_charging_grants as n

HERE = Path(__file__).parent
results = []


def check(name, ok, detail=""):
    results.append({"check": name, "passed": bool(ok), "detail": detail})


def main():
    n.manifest()  # raises if any raw byte changed
    check("raw snapshots match manifest SHA-256 and size", True, f"{len(n.manifest())} files")
    tables = n.build()

    missing = [e[0] for e in n.EVENTS if e[11] not in n.text(e[10])]
    missing += [f"gazette {c}" for c, (ref, s) in n.GAZETTE_PROOF.items() if s not in n.text(ref)]
    missing += [f"effective {c}" for c, s in n.EFFECTIVE_PROOF.items() if s not in n.text(next(e[9] for e in n.EVENTS if e[0] == c))]
    check("every event date is in its proof file", not missing, ", ".join(missing))
    gaz = {e[0] for e in n.EVENTS if e[6]}
    check("every gazette date has a proof", gaz == set(n.GAZETTE_PROOF), str(gaz ^ set(n.GAZETTE_PROOF)))

    act = {e[0]: e[4] for e in n.EVENTS}
    bad = [f"{t[0]} {t[1]}" for t in n.TERMS if t[11] not in n.text(act[t[0]])]
    bad += [m for m, s in n.TERM_EXTRA.items() if s not in n.text(act[m])]
    check("every grant term is in its act", not bad, ", ".join(bad))
    bad = [f"{f[0]} {f[3]} {f[4]}" for f in n.FUNDING if f[7] not in n.text(act[f[0]])]
    check("every funding line is in its act", not bad, ", ".join(bad))
    bad = [m for m, _i, amount, s in n.CONCESSIONS
           if float(amount) != float(s.rsplit("€ ", 1)[1].replace(".", "").replace(",", "."))]
    check("concession totals equal the printed figure", not bad, ", ".join(bad))
    check("DD 222 concession figure confirmed by its Allegato 1 (CG-012)", n.ALLEGATO_PROOF[1] in n.text(n.ALLEGATO_PROOF[0]))
    unread = [e[0] for e in n.EVENTS if n.entry(e[4])["snapshot_file"].endswith((".zip", ".rar", ".7z")) and "/" not in e[4]]
    check("no archive event left unparsed (CG-006)", not unread, ", ".join(unread))
    bad = [w[1] for w in n.WINDOWS if w[10] not in n.text(w[9])]
    bad += [] if n.CLOSED_EARLY_PROOF[1] in n.text(n.CLOSED_EARLY_PROOF[0]) else ["early closure"]
    check("every application window is in its proof file", not bad, ", ".join(bad))

    for (measure, kind), (total, snippet) in n.TOTALS.items():
        lines = [f[5] for f in n.FUNDING if f[0] == measure and (kind is None or f[4] == kind) and f[5] != ""]
        check(f"{measure} annual lines add up to the stated total", sum(lines) == total and snippet in n.text(act[measure]),
              f"{sum(lines)} vs {total}")

    keys = {"events": ("event_code",), "terms": ("measure_code", "article_ref", "vehicle_category", "vehicle_condition", "beneficiary", "valid_from"),
            "funding": ("measure_code", "measure_item", "fiscal_year", "funding_kind"), "windows": ("measure_code", "window_label")}
    for name, cols in keys.items():
        dup = [k for k, c in Counter(tuple(r[x] for x in cols) for r in tables[name]).items() if c > 1]
        check(f"natural key unique: {name}", not dup, str(dup))
    events = {e["event_code"]: e for e in tables["events"]}
    orphan = [r["measure_code"] for t in ("terms", "funding", "windows") for r in tables[t]
              if events[r["measure_code"]]["source_snapshot_sha256"] != r["source_snapshot_sha256"]]
    check("every fact is tied to its act's snapshot", not orphan, str(orphan))
    # A cap is stored only where the act states one (PNIRE and DM 358 percentages have none).
    check("percent within 0-100 and stated caps positive",
          all(0 < float(t["percent_value"]) <= 100 and all(not c or float(c) > 0 for c in (t["cap_eur"], t["price_cap_eur"]))
              for t in tables["terms"]))
    total, snippet = n.BIZ_TOTAL
    calls = sum(f[5] for f in n.FUNDING if f[4] == "call_allocation")
    check("2023 business-bonus call allocations add up to the stated EUR 87.5 M",
          calls == total and all(snippet in n.text(act[m]) for m in ("DD_20231010_160797", "DD_20231010_160809")), f"{calls} vs {total}")
    shares = sum(f[6] for f in n.FUNDING if f[4] == "resource_share")
    check("DM 358 resource shares add up to 100%", shares == 100, str(shares))
    check("first 2024 window opening day corroborated by MIMIT press release (CG-005)",
          n.FIRST_2024_CORROBORATION[1] in n.text(n.FIRST_2024_CORROBORATION[0]))
    check("validity and window order",
          all(not (t["valid_from"] and t["valid_to"]) or t["valid_from"] <= t["valid_to"] for t in tables["terms"])
          and all(not w["opens_at_local"] or w["opens_at_local"] < w["closes_at_local"] for w in tables["windows"])
          and all(not w["closed_early_at_local"] or w["opens_at_local"] <= w["closed_early_at_local"] <= w["closes_at_local"] for w in tables["windows"]))
    check("dates fall within the 1970-to-present policy",
          all("1970-01-01" <= e["document_date"] <= "2026-12-31" for e in tables["events"]))

    stale = [name for name, rows in tables.items()
             if (HERE / "processed" / f"charging_grants_{name}.csv").read_text(encoding="utf-8") != n.to_csv(rows)]
    check("processed/ equals a fresh rebuild from raw", not stale, str(stale))
    corrections = json.loads((HERE / "corrections.json").read_text(encoding="utf-8"))
    check("no corrections applied (corrections.json empty)", corrections == [], str(corrections))

    # Cross-source: ev-incentives transcribes the same DPCM 4 agosto 2022 home-charger terms and the f-bis budgets.
    ev = HERE.parent / "ev-incentives" / "processed"
    ev_terms = [r for r in csv.DictReader((ev / "ev_incentives_grant_terms.csv").open(encoding="utf-8"))
                if r["vehicle_category"] == "home charger"]
    ours = sorted((float(t["percent_value"]), float(t["cap_eur"])) for t in tables["terms"] if t["measure_code"] == "DPCM_20220804")
    theirs = sorted((float(t["percent_value"]), float(t["cap_eur"])) for t in ev_terms if t["measure_code"] == "DPCM_20220804")
    check("DPCM 4 agosto 2022 home-charger terms agree with ev-incentives", ours == theirs, f"{ours} vs {theirs}")
    ev_fund = {(r["fiscal_year"], r["measure_item"]): float(r["amount_eur"]) for r in csv.DictReader((ev / "ev_incentives_funding.csv").open(encoding="utf-8"))
               if r["measure_item"] == "f-bis" and r["funding_kind"] == "annual_ceiling"}
    ours = {str(f["fiscal_year"]): float(f["amount_eur"]) for f in tables["funding"] if f["measure_item"] == "f-bis" and f["measure_code"] == "DD_20230314"}
    agree = all(ev_fund.get((y, "f-bis")) == v for y, v in ours.items())
    check("f-bis 2022/2023 ceilings agree with ev-incentives", agree, f"{ours} vs {ev_fund}")

    failed = [r for r in results if not r["passed"]]
    for r in results:
        print("PASS" if r["passed"] else "FAIL", r["check"], r["detail"] if not r["passed"] else "")
    print(f"{len(results) - len(failed)}/{len(results)} checks passed")
    if "--report" in sys.argv:
        counts = {k: len(v) for k, v in tables.items()}
        (HERE / "processed" / "S05_QA_REPORT.json").write_text(json.dumps({"row_counts": counts, "checks": results}, indent=1), encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
