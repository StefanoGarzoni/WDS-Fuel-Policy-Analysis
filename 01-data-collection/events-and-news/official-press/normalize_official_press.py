"""S06: normalized, SQL-ready exports of the MIMIT press items (offline). No database, raw/ is only read.

usage:
  python -I normalize_official_press.py normalize   # writes processed/news_events.csv, news_event_act_links.csv,
                                                    # news_event_relevance.csv, source_snapshots.csv, s06_quality_report.json;
                                                    # exit code 1 (and no export written) if a check fails
  python -I normalize_official_press.py selftest    # rule asserts on inline fixtures

Inputs: raw pages through their manifest rows (re-hashed), processed/s04_items.csv, s04_relevance.csv, s05_act_links.csv,
s05_event_dates.csv, s05_relevance_v2.csv, corrections.json, manifest/github_release_assets.json (D14) and the local
release archives; the policy_events exports of policy-timeline and Category 2 are read only, to resolve link targets.
Owner decision D15 (S05_OFFICIAL_PRESS_DECISIONS_20261204.md): published_at_precision = day, usable from the next calendar
day Europe/Rome; relevance_rules_v2 adopted, v1 kept; event_date_rule_v1 accepted; only confirmed act links exported.
Source fields are verbatim (S04 parser); derived fields have explicit names. Outputs are written atomically (temp + rename).
"""
import csv, hashlib, io, json, os, sys, tarfile
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # sibling modules of this dataset (python -I does not add the script folder)
import profile_official_press as P  # noqa: E402
import validate_official_press as V  # noqa: E402

OUT = P.OUT
SOURCE_ID, PUBLISHER, COUNTRY = V.SOURCE_ID, V.PUBLISHER, "IT"
RAW_PREFIX = "01-data-collection/events-and-news/official-press/raw/"
RELEASE_MANIFEST, ASSET_DIR = HERE / "manifest" / "github_release_assets.json", HERE / "release_assets"
ADOPTED_RULE = "relevance_rules_v2"  # D15
PRECISION = "day"  # D15 (OP-006)
VERBATIM = ["og_url", "h1_title", "breadcrumb_section", "published_text", "published_datetime_attr", "modified_text",
            "modified_datetime_attr", "tags", "joomla_article_id", "body_chars", "body_text_sha256", "attachment_links"]

EVENT_COLS = ("source_id,source_snapshot_sha256,publisher,publisher_country,item_url,source_item_id,title,body_text,"
              "body_utf8_valid,section,tags,attachment_urls,published_text,published_date,published_at_source,"
              "published_at_precision,available_from_date,modified_text,modified_at_source,listing_date,"
              "listing_snapshot_sha256,event_date,event_date_status,event_date_quoted,event_date_rule_version,"
              "snapshot_file").split(",")
LINK_COLS = ("source_id,source_snapshot_sha256,item_url,citation_where,citation_kind,quoted_text,act_key,match_basis,"
             "linked_source_id,linked_source_snapshot_sha256,linked_event_code,linked_event_title,link_status,"
             "evidence_basis,evidence").split(",")
REL_COLS = ("source_id,source_snapshot_sha256,item_url,rule_version,rule_file_sha256,is_adopted_rule,relevance_class,"
            "fuel_terms,ignored_fuel_terms,energy_terms,energy_terms_body_only,matched_in,exclusion_reason,"
            "owner_review").split(",")
SNAP_COLS = ("source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at,url,kind,bytes,snapshot_manifest,"
             "release_tag,release_asset_name,release_asset_id,release_asset_sha256").split(",")
EXPORTS = {"news_events.csv": EVENT_COLS, "news_event_act_links.csv": LINK_COLS,
           "news_event_relevance.csv": REL_COLS, "source_snapshots.csv": SNAP_COLS}


def available_from(published_date):
    """A day-precision item is usable from the next calendar day (D15). published_date is already the Europe/Rome
    calendar date shown by the page, so the next Rome day is simply date + 1."""
    return (date.fromisoformat(published_date) + timedelta(days=1)).isoformat()


def apply_corrections(rows, corrections, register_text):
    """Exact-key overrides (source_snapshot_sha256 + item_url + field); each needs its issue ID in DISCREPANCIES.md
    and the original value it replaces. Returns the number applied."""
    by = {(r["source_snapshot_sha256"], r["item_url"]): r for r in rows}
    for c in corrections:
        if c["issue_id"] not in register_text:
            raise ValueError(f"correction without issue in DISCREPANCIES.md: {c['issue_id']}")
        r = by[(c["source_snapshot_sha256"], c["item_url"])]
        if r[c["field"]] != c["original"]:
            raise ValueError(f"original value differs for {c['issue_id']}")
        r[c["field"]] = c["replacement"]
    return len(corrections)


def split_event(candidate):
    """'<source_id>:<event_code>' -> (source_id, event_code); event codes may contain ':' (IT:26G00052:2.1)."""
    sid, code = candidate.split(":", 1)
    return sid, code


def to_csv(cols, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


def build():
    """All export rows, in memory; raw pages are re-hashed and re-parsed."""
    items = V.read_csv(OUT / "s04_items.csv")
    evd = {r["item_url"]: r for r in V.read_csv(OUT / "s05_event_dates.csv")}
    man = {}
    for s in P.SNAPSHOTS:
        for r in P.manifest(s):
            if r["status"] == "ok":
                man[r["snapshot_file"]] = dict(r, manifest=f"SNAPSHOT_MANIFEST_{s}.csv")
    events, snaps, verbatim_diff = [], {}, []
    for x in items:
        r = man[x["snapshot_file"]]
        f = P.parse_item(P.read_checked(r).decode("utf-8", "replace"), x["item_url"])
        if any(str(f[k]) != x[k] for k in VERBATIM):
            verbatim_diff.append(x["item_url"])
        e = evd[x["item_url"]]
        events.append({
            "source_id": SOURCE_ID, "source_snapshot_sha256": x["sha256"], "publisher": PUBLISHER, "publisher_country": COUNTRY,
            "item_url": x["item_url"], "source_item_id": x["joomla_article_id"], "title": x["h1_title"], "body_text": f["_text"],
            "body_utf8_valid": 1 if x["utf8_valid"] == "True" else 0, "section": x["breadcrumb_section"], "tags": x["tags"],
            "attachment_urls": x["attachment_links"], "published_text": x["published_text"], "published_date": x["published_date"],
            "published_at_source": x["published_datetime_attr"], "published_at_precision": PRECISION,
            "available_from_date": available_from(x["published_date"]), "modified_text": x["modified_text"],
            "modified_at_source": x["modified_datetime_attr"], "listing_date": x["listing_date"],
            "listing_snapshot_sha256": x["listing_sha256"], "event_date": e["event_date"], "event_date_status": e["status"],
            "event_date_quoted": e["quoted"], "event_date_rule_version": e["rule_version"], "snapshot_file": x["snapshot_file"]})
        for file in (x["snapshot_file"], x["listing_snapshot_file"]):
            m = man[file]
            snaps[m["sha256"]] = {"source_id": SOURCE_ID, "snapshot_sha256": m["sha256"], "raw_file_path": RAW_PREFIX + file,
                                  "retrieved_at": m["retrieved_at_utc"].replace("Z", ""), "published_at": "", "url": m["url"],
                                  "kind": m["kind"], "bytes": m["bytes"], "snapshot_manifest": m["manifest"]}
    register = (HERE / "DISCREPANCIES.md").read_text(encoding="utf-8")
    n_corr = apply_corrections(events, json.loads(V.CORRECTIONS.read_text(encoding="utf-8"))["corrections"], register)

    assets = json.loads(RELEASE_MANIFEST.read_text(encoding="utf-8"))
    by_folder = {a["source_folder"][len("raw/"):]: a for a in assets["assets"]}
    for s in snaps.values():
        a = by_folder[s["raw_file_path"][len(RAW_PREFIX):].split("/")[0]]
        s.update(release_tag=a["release_tag"], release_asset_name=a["asset_name"], release_asset_id=a["asset_id"],
                 release_asset_sha256=a["sha256"])

    targets = V.event_rows()
    links = []
    for l in V.read_csv(OUT / "s05_act_links.csv"):
        if l["link_status"] != "confirmed":  # D15: rejected and unverified rows are not links
            continue
        sid, code = split_event(l["candidate_event"])
        shas = sorted({r["source_snapshot_sha256"] for r, _ in targets[l["candidate_event"]]})
        links.append({"source_id": SOURCE_ID, "source_snapshot_sha256": l["sha256"], "item_url": l["item_url"],
                      "citation_where": l["where"], "citation_kind": l["kind"], "quoted_text": l["quoted"], "act_key": l["act_key"],
                      "match_basis": l["match_basis"], "linked_source_id": sid,
                      "linked_source_snapshot_sha256": shas[0] if len(shas) == 1 else "AMBIGUOUS:" + ";".join(shas),
                      "linked_event_code": code, "linked_event_title": l["candidate_title"], "link_status": l["link_status"],
                      "evidence_basis": l["evidence_basis"], "evidence": l["evidence"]})

    rel = []
    for path, rows in ((V.RULES_V1, V.read_csv(OUT / "s04_relevance.csv")), (V.RULES_V2, V.read_csv(OUT / "s05_relevance_v2.csv"))):
        rsha = V.sha(path.read_bytes())
        for r in rows:
            rel.append({"source_id": SOURCE_ID, "source_snapshot_sha256": r["sha256"], "item_url": r["item_url"],
                        "rule_version": r["rule_version"], "rule_file_sha256": rsha,
                        "is_adopted_rule": 1 if r["rule_version"] == ADOPTED_RULE else 0, "relevance_class": r["relevance_class"],
                        "fuel_terms": r["fuel_terms"], "ignored_fuel_terms": r.get("ignored_fuel_terms", ""),
                        "energy_terms": r["energy_terms"], "energy_terms_body_only": r.get("energy_terms_body_only", ""),
                        "matched_in": r["matched_in"], "exclusion_reason": r["exclusion_reason"],
                        "owner_review": "not_reviewed"})  # D15: review samples not filled in

    order = lambda *ks: (lambda r: tuple(str(r[k]) for k in ks))  # noqa: E731
    data = {"news_events.csv": sorted(events, key=order("published_date", "item_url")),
            "news_event_act_links.csv": sorted(links, key=order("item_url", "act_key", "linked_source_id", "linked_event_code")),
            "news_event_relevance.csv": sorted(rel, key=order("rule_version", "item_url")),
            "source_snapshots.csv": sorted(snaps.values(), key=order("raw_file_path"))}
    return data, {"items": items, "manifest": man, "verbatim_diff": verbatim_diff, "corrections_applied": n_corr,
                  "targets": targets, "assets": assets}


def check_all(data, ctx):
    checks = []

    def check(cid, name, ok, detail):
        checks.append({"id": cid, "check": name, "result": "PASS" if ok else "FAIL", "detail": detail})

    ev, ln, rl, sn = (data[n] for n in EXPORTS)
    s05 = json.loads((OUT / "s05_quality_report.json").read_text(encoding="utf-8"))
    prof = json.loads((OUT / "s04_profile.json").read_text(encoding="utf-8"))
    now = {n: V.sha((OUT / n).read_bytes()) for n in list(prof["outputs"]) + list(s05["outputs"])}
    check("N00", "S04/S05 inputs unchanged (hashes in s04_profile.json and s05_quality_report.json); S05 result PASS",
          now == {**prof["outputs"], **s05["outputs"]} and s05["result"] == "HARD CHECKS: PASS", {"inputs": now})

    v1 = Counter(r["relevance_class"] for r in rl if r["rule_version"] == "relevance_rules_v1")
    v2 = Counter(r["relevance_class"] for r in rl if r["rule_version"] == ADOPTED_RULE)
    es = Counter(r["event_date_status"] for r in ev)
    counts = {"news_events": len(ev), "act_links": len(ln), "relevance": len(rl), "relevance_v1": dict(v1),
              "relevance_v2": dict(v2), "event_date_status": dict(es), "source_snapshots": len(sn),
              "source_snapshots_by_kind": dict(Counter(s["kind"] for s in sn))}
    check("N01", "row counts reconcile with S04/S05 (1,799 items; 7 confirmed links; v1/v2 classes; event_date statuses)",
          len(ev) == len(ctx["items"]) == 1799 and len(ln) == s05["act_links"]["status"]["confirmed"] == 7
          and len(rl) == 2 * 1799 and dict(v1) == s05["relevance"]["v1"] and dict(v2) == s05["relevance"]["v2"]
          and dict(es) == s05["event_date"]["status"] and len(sn) == 1799 + 90, counts)

    keys = {"news_events natural key (source_id, publisher, item_url, published_date)":
            [(r["source_id"], r["publisher"], r["item_url"], r["published_date"]) for r in ev],
            "news_events primary key (source_id, source_snapshot_sha256, item_url)":
            [(r["source_id"], r["source_snapshot_sha256"], r["item_url"]) for r in ev],
            "news_event_act_links key (source_id, sha, item_url, act_key, linked_source_id, linked_event_code)":
            [(r["source_id"], r["source_snapshot_sha256"], r["item_url"], r["act_key"], r["linked_source_id"],
              r["linked_event_code"]) for r in ln],
            "news_event_relevance key (source_id, sha, item_url, rule_version)":
            [(r["source_id"], r["source_snapshot_sha256"], r["item_url"], r["rule_version"]) for r in rl],
            "source_snapshots key (source_id, snapshot_sha256)": [(r["source_id"], r["snapshot_sha256"]) for r in sn]}
    dup = {k: len(v) - len(set(v)) for k, v in keys.items()}
    check("N02", "keys unique", not any(dup.values()), {"duplicates": dup})

    item_pk = {(r["source_snapshot_sha256"], r["item_url"]) for r in ev}
    snap = {r["snapshot_sha256"] for r in sn}
    orphans = {"links": [r["item_url"] for r in ln if (r["source_snapshot_sha256"], r["item_url"]) not in item_pk],
               "relevance": [r["item_url"] for r in rl if (r["source_snapshot_sha256"], r["item_url"]) not in item_pk],
               "events_sha": [r["item_url"] for r in ev if r["source_snapshot_sha256"] not in snap],
               "events_listing_sha": [r["item_url"] for r in ev if r["listing_snapshot_sha256"] not in snap]}
    bad_target = [r["linked_event_code"] for r in ln if r["linked_source_snapshot_sha256"].startswith("AMBIGUOUS")
                  or not any(t["source_snapshot_sha256"] == r["linked_source_snapshot_sha256"]
                             for t, _ in ctx["targets"][f"{r['linked_source_id']}:{r['linked_event_code']}"])]
    check("N03", "foreign keys: links and relevance -> news_events; events -> source_snapshots; link -> one policy_events row",
          not any(orphans.values()) and not bad_target, {"orphans": orphans, "bad_link_targets": bad_target})

    man = {m["sha256"]: m for m in ctx["manifest"].values()}
    not_in_manifest = [s["raw_file_path"] for s in sn if s["snapshot_sha256"] not in man
                       or RAW_PREFIX + man[s["snapshot_sha256"]]["snapshot_file"] != s["raw_file_path"]]
    asset_issue, member_ok = [], 0
    for a in ctx["assets"]["assets"]:
        used = {s["raw_file_path"][len(RAW_PREFIX):]: s["snapshot_sha256"] for s in sn if s["release_asset_name"] == a["asset_name"]}
        if not used:
            continue
        if not a.get("asset_id") or not a["status"].startswith("uploaded_verified"):
            asset_issue.append(f"{a['asset_name']}: not uploaded")
        blob = (ASSET_DIR / a["asset_name"]).read_bytes()
        if V.sha(blob) != a["sha256"]:
            asset_issue.append(f"{a['asset_name']}: archive SHA-256 differs from manifest")
            continue
        with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
            for m in tar.getmembers():
                if m.name in used:
                    member_ok += V.sha(tar.extractfile(m).read()) == used.pop(m.name)
        asset_issue += [f"{a['asset_name']}: missing {k}" for k in used]
    check("N04", "every snapshot row is an ok manifest row and a byte-identical member of an uploaded release asset (D14)",
          not not_in_manifest and not asset_issue and member_ok == len(sn),
          {"not_in_manifest": not_in_manifest, "asset_issues": asset_issue, "members_hash_equal": member_ok,
           "assets_used": sorted({s["release_asset_name"] for s in sn})})

    check("N05", "verbatim source fields of a fresh parse equal s04_items.csv; body_text hash = body_text_sha256",
          not ctx["verbatim_diff"] and all(V.sha(r["body_text"].encode("utf-8")) == x["body_text_sha256"]
                                           for r, x in zip(sorted(ev, key=lambda r: r["item_url"]),
                                                           sorted(ctx["items"], key=lambda x: x["item_url"]))),
          {"differences": ctx["verbatim_diff"]})

    ret = {s["snapshot_sha256"]: datetime.fromisoformat(s["retrieved_at"]) for s in sn}
    future = []
    for r in ev:
        rome_day = (ret[r["source_snapshot_sha256"]] + timedelta(hours=2)).date().isoformat()  # Europe/Rome is at most UTC+2
        dates = [r["published_date"], r["listing_date"]] + ([r["event_date"]] if r["event_date"] else [])
        if max(dates) > rome_day or (r["event_date"] and r["event_date"] > r["published_date"]):
            future.append(r["item_url"])
    check("N06", "no source date after the Rome date of retrieval; event_date never after published_date", not future,
          {"violations": future, "published_min": min(r["published_date"] for r in ev),
           "published_max": max(r["published_date"] for r in ev)})

    bad_avail = [r["item_url"] for r in ev if not r["available_from_date"] > r["published_date"]
                 or r["available_from_date"] != available_from(r["published_date"]) or r["published_at_precision"] != PRECISION]
    check("N07", "available_from_date = published_date + 1 day (> published_date); precision = day (D15)", not bad_avail,
          {"violations": bad_avail, "available_after_acquisition_day": sum(r["available_from_date"] > V.SCOPE_MAX for r in ev)})

    bad_rel = [r["item_url"] for r in rl if r["is_adopted_rule"] != (1 if r["rule_version"] == ADOPTED_RULE else 0)
               or (r["relevance_class"] == "not_relevant") != bool(r["exclusion_reason"])]
    bad_link = [r["item_url"] for r in ln if r["link_status"] != "confirmed" or not r["evidence"] or not r["evidence_basis"]]
    check("N08", "relevance: v2 only adopted, reason exactly on not_relevant; links: confirmed with evidence, no date column",
          not bad_rel and not bad_link and not any("date" in c for c in LINK_COLS), {"relevance": bad_rel, "links": bad_link})

    ed = [r["item_url"] for r in ev if bool(r["event_date"]) != (r["event_date_status"] == "extracted")
          or (r["event_date"] and not r["event_date_quoted"]) or r["event_date_rule_version"] != V.EVENT_RULE]
    check("N09", "event_date set only with status extracted and its quoted caption (event_date_rule_v1, D15)", not ed,
          {"violations": ed, "set": sum(bool(r["event_date"]) for r in ev)})

    check("N10", "corrections.json applied (exact key, issue ID in DISCREPANCIES.md)", True,
          {"corrections_applied": ctx["corrections_applied"]})
    return checks, counts


def normalize():
    data, ctx = build()
    blobs = {n: to_csv(EXPORTS[n], data[n]) for n in EXPORTS}
    again = {n: to_csv(EXPORTS[n], d) for n, d in build()[0].items()}
    checks, counts = check_all(data, ctx)
    checks.append({"id": "N11", "check": "deterministic: a second build in the same run gives byte-identical exports",
                   "result": "PASS" if again == blobs else "FAIL", "detail": {}})
    failed = [c["id"] for c in checks if c["result"] == "FAIL"]
    rep = {"dataset": "official-press", "source_id": SOURCE_ID, "stage": "S06", "script": "normalize_official_press.py",
           "result": "CHECKS: FAIL" if failed else "CHECKS: PASS", "failed": failed,
           "owner_decisions": {"D14": "raw pages are GitHub Release assets (release official-press-raw-20261204)",
                               "D15": "published_at_precision = day, usable from the next calendar day Europe/Rome; "
                                      "relevance_rules_v2 adopted, v1 kept; event_date_rule_v1 accepted; only confirmed act links"},
           "counts": counts, "checks": checks,
           "outputs": {n: {"rows": len(data[n]), "sha256": V.sha(b)} for n, b in blobs.items()}}
    if not failed:  # atomic: every export goes to a temp file first, then replaces the old one
        for n, b in blobs.items():
            tmp = OUT / (n + ".tmp")
            tmp.write_bytes(b)
            os.replace(tmp, OUT / n)
    (OUT / "s06_quality_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                                                 encoding="utf-8", newline="\n")
    for c in checks:
        print(c["id"], c["result"], c["check"])
    print(json.dumps({"counts": counts, "outputs": rep["outputs"]}, ensure_ascii=True, indent=1))
    print(rep["result"])
    sys.exit(1 if failed else 0)


def selftest():
    assert available_from("2026-12-04") == "2026-12-05" and available_from("2025-12-31") == "2026-01-01"
    assert available_from("2024-02-28") == "2024-02-29" and available_from("2024-03-30") == "2024-03-31"  # leap day, DST eve
    assert split_event("EVENTS_AND_NEWS__POLICY_TIMELINE:IT:26G00052:2.1") == ("EVENTS_AND_NEWS__POLICY_TIMELINE", "IT:26G00052:2.1")
    rows = [{"source_snapshot_sha256": "a" * 64, "item_url": "u", "title": "Tittolo"}]
    assert apply_corrections(rows, [], "") == 0 and rows[0]["title"] == "Tittolo"
    c = {"issue_id": "OP-999", "source_snapshot_sha256": "a" * 64, "item_url": "u", "field": "title", "original": "Tittolo",
         "replacement": "Titolo"}
    for bad, reg in ((c, "no issue here"), (dict(c, original="x"), "OP-999")):
        try:
            apply_corrections([dict(rows[0])], [bad], reg)
            raise AssertionError("correction accepted without issue ID or with a wrong original")
        except ValueError:
            pass
    assert apply_corrections(rows, [c], "| OP-999 |") == 1 and rows[0]["title"] == "Titolo"
    assert to_csv(["a", "b"], [{"a": "x,y", "b": 'q"'}]) == b'a,b\n"x,y","q"""\n'
    print("SELFTEST PASS")


if __name__ == "__main__":
    {"normalize": normalize, "selftest": selftest}[sys.argv[1]]()
