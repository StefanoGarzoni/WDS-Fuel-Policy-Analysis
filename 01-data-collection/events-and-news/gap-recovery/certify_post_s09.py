"""P07 (post-S09): certified-row list for the additive policy-timeline rows and fingerprint verification of the four
Category 5 post-S09 certificates (offline; no database write, no change to v1 or post-S09 exports).

usage: python -I certify_post_s09.py selftest
       python -I certify_post_s09.py certify                    writes policy-timeline/gap-recovery/gr_s09_certified_rows.csv
       python -I certify_post_s09.py verify <dataset> | all     every fingerprint row of <dataset>/gap-recovery/CERTIFICATION_POST_S09.md
Certification rule for the post-S09 policy-timeline events: the v1 S09 rule (PT-017), already applied per text by
build_post_s09.py (`pt017_test` in gr_article_screen.csv): an event is certified only when its served text version
started no later than the act's entry into force, or within 15 days of Gazzetta publication where that is unknown.
A rate row is certified with its event. Nothing else is decided here.
"""
import csv, hashlib, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAT = HERE.parent
DATASETS = ("policy-timeline", "eu-sanctions", "official-press", "opec-decisions")
PT = CAT / "policy-timeline" / "gap-recovery"
ROW = re.compile(r"^\| `([^`]+)` \| (?:\d[\d,]* \| )?`([0-9a-f]{64})` \|")


def read(p):
    return list(csv.DictReader(p.open(encoding="utf-8", newline="")))


def certified_rows(events, screen, rates):
    test = {r["event_code"]: r for r in screen if r["new_event"] == "yes"}
    n = {}
    for r in rates:
        k = (r["source_snapshot_sha256"], r["event_code"])
        n[k] = n.get(k, 0) + 1
    out = []
    for e in events:
        s = test[e["event_code"]]
        assert s["source_snapshot_sha256"] == e["source_snapshot_sha256"], e["event_code"]
        ok = s["pt017_test"].startswith("pass")
        assert ok or s["pt017_test"].startswith("fail"), s["pt017_test"]
        out.append(dict(event_code=e["event_code"], source_snapshot_sha256=e["source_snapshot_sha256"],
                        gazette_publication_date=e["gazette_publication_date"], effective_date=e["effective_date"],
                        text_version_start=s["in_force_from"], rate_rows=n.get((e["source_snapshot_sha256"], e["event_code"]), 0),
                        certified="yes" if ok else "no", reason="" if ok else s["pt017_test"]))
    assert len(out) == len(test) == len(events), "one screen row per event"
    assert sum(r["rate_rows"] for r in out) == len(rates), "every rate row belongs to a listed event"
    return out


def certify():
    out = certified_rows(read(PT / "gr_policy_events.csv"), read(PT / "gr_article_screen.csv"), read(PT / "gr_fuel_excise_rates.csv"))
    with (PT / "gr_s09_certified_rows.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    yes = [r for r in out if r["certified"] == "yes"]
    print(f"events {len(out)}: certified {len(yes)} from {len({r['event_code'].split(':')[1] for r in yes})} acts,"
          f" rates {sum(r['rate_rows'] for r in yes)}; excluded {len(out) - len(yes)}, rates {sum(r['rate_rows'] for r in out if r['certified'] == 'no')}")


def fingerprints(text):
    """(path, sha256) rows of the '## Version fingerprints' section: `| `path` | [bytes |] `sha` |`."""
    sec = text.split("## Version fingerprints", 1)
    assert len(sec) == 2, "no fingerprint section"
    return [m.groups() for m in map(ROW.match, sec[1].splitlines()) if m]


def verify(ds):
    cert = CAT / ds / "gap-recovery" / "CERTIFICATION_POST_S09.md"
    rows = fingerprints(cert.read_text(encoding="utf-8"))
    bad = [p for p, h in rows if hashlib.sha256((cert.parent / p).read_bytes()).hexdigest() != h]
    for p in bad:
        print("MISMATCH", ds, p)
    print(f"{ds}: {len(rows)} fingerprints, VERIFY {'PASS' if rows and not bad else 'FAIL'}")
    return 0 if rows and not bad else 1


def selftest():
    ev = [dict(event_code="IT:A:1.1:v1", source_snapshot_sha256="h1", gazette_publication_date="2000-01-01", effective_date=""),
          dict(event_code="IT:B:2.1:v1", source_snapshot_sha256="h2", gazette_publication_date="2000-01-01", effective_date="2000-01-02")]
    sc = [dict(event_code="IT:A:1.1:v1", source_snapshot_sha256="h1", new_event="yes", in_force_from="2000-01-02", pt017_test="pass"),
          dict(event_code="IT:B:2.1:v1", source_snapshot_sha256="h2", new_event="yes", in_force_from="2001-01-01", pt017_test="fail: later"),
          dict(event_code="IT:C:1.1", source_snapshot_sha256="h3", new_event="no", in_force_from="", pt017_test="")]
    out = certified_rows(ev, sc, [dict(source_snapshot_sha256="h1", event_code="IT:A:1.1:v1")] * 2)
    assert [(r["certified"], r["rate_rows"]) for r in out] == [("yes", 2), ("no", 0)] and out[1]["reason"] == "fail: later"
    try:
        certified_rows(ev[:1], sc, [])
    except AssertionError:
        pass
    else:
        raise AssertionError("a missing event must fail")
    t = "x\n## Version fingerprints\n\n| File | SHA-256 |\n| --- | --- |\n| `a.csv` | `" + "0" * 64 + "` |\n| `b.sql` | 1,234 | `" + "1" * 64 + "` |\n"
    assert fingerprints(t) == [("a.csv", "0" * 64), ("b.sql", "1" * 64)]
    print("SELFTEST PASS")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["certify"]:
        certify()
    elif a == ["dispositions"]:  # every P01 target of every dataset has exactly one final disposition
        import json
        disp = json.loads((HERE / "post_s09_dispositions.json").read_text(encoding="utf-8"))["datasets"]
        ok = True
        for d in DATASETS:
            ids = [t["id"] for t in json.loads((CAT / d / "gap-recovery" / "post_s09_targets.json").read_text(encoding="utf-8"))["targets"]]
            ok &= sorted(ids) == sorted(disp[d])
            print(d, len(ids), "targets,", sorted({v["disposition"] for v in disp[d].values()}))
        print("DISPOSITIONS", "PASS" if ok and sorted(disp) == sorted(DATASETS) else "FAIL")
        sys.exit(0 if ok else 1)
    elif a[:1] == ["verify"]:
        sys.exit(max(verify(d) for d in (DATASETS if a[1] == "all" else [a[1]])))
    else:
        selftest()
