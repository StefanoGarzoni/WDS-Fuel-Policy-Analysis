"""Post-S09 P04/P05 (OP-G2, OP-G4, OP-G5): additive rows for items after the v1 listing read, act-citation re-match (offline).

usage: python -I build_post_s09.py [selftest]
Inputs: gap-recovery/raw manifests (re-hashed), the v1 processed exports (read only), the policy_events exports of
policy-timeline, eu-sanctions and Category 2 (v1 `loaded_events`) plus the post-S09 policy-timeline additions
(../../policy-timeline/gap-recovery/gr_policy_events.csv, if present).
Outputs (gap-recovery/):
  gr_news_events.csv, gr_news_event_relevance.csv, gr_source_snapshots.csv  new items, v1 columns and v1 rules
      (parse_item, relevance_rules_v2 adopted by D15, event_date_rule_v1, available_from = published + 1 day)
  gr_act_link_rematch.csv  the 221 v1 `unverified` citations and the citations of the new items, matched again by act
      key against every event loaded now; a match is a lead (`candidate_found`), never a confirmed link (D15)
New rows use the companion source ID <v1 ID>_GAP_RECOVERY (Category 2 precedent): the v1 S07/S08 checks count rows of
the v1 source. Nothing certified is changed; the v1 key of every new row is checked to be absent from news_events.csv.
"""
import csv, json, re, sys
from collections import defaultdict
from pathlib import Path

csv.field_size_limit(2**31 - 1)
HERE = Path(__file__).resolve().parent
DS = HERE.parent
sys.path.insert(0, str(DS))
import acquire_official_press as A  # noqa: E402
import normalize_official_press as N  # noqa: E402
import profile_official_press as P  # noqa: E402
import validate_official_press as V  # noqa: E402
SID = N.SOURCE_ID + "_GAP_RECOVERY"

RAW = HERE / "raw"
RAW_PREFIX = "01-data-collection/events-and-news/official-press/gap-recovery/raw/"
PT_GR = DS.parent / "policy-timeline" / "gap-recovery" / "gr_policy_events.csv"
REMATCH_COLS = "origin,item_url,sha256,where,kind,quoted,act_key,match_basis,v1_link_status,candidates_now,rematch_status".split(",")


def manifests():
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        for r in csv.DictReader(m.open(encoding="utf-8", newline="")):
            yield m.name, r


def read(r):
    b = (RAW / r["snapshot_file"]).read_bytes()
    assert V.sha(b) == r["sha256"], r["snapshot_file"]
    return b


def write(name, cols, rows):
    with (HERE / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def new_items():
    rules = json.loads(V.RULES_V2.read_text(encoding="utf-8"))
    rsha = V.sha(V.RULES_V2.read_bytes())
    known = {r["item_url"] for r in V.read_csv(DS / "processed" / "news_events.csv")}
    rows = list(manifests())
    listing = {}
    for man, r in rows:
        if r["kind"] == "listing" and r["status"] == "ok":
            for href, d, *_ in P.listing_entries(read(r).decode("utf-8")):
                listing.setdefault(A.urllib.parse.urljoin(P.SITE, href), (d, r, man))
    events, rel, snaps, cits = [], [], {}, []
    for man, r in rows:
        if r["kind"] != "item" or r["status"] != "ok":
            continue
        assert r["url"] not in known, f"item already in the certified export: {r['url']}"
        b = read(r)
        h = b.decode("utf-8", "replace")
        f = P.parse_item(h, r["url"])
        dtext, lr, lman = listing[r["url"]]
        pub = P.it_date(f["published_text"])
        assert pub and pub == P.it_date(dtext), "listing date equals item date (v1 check)"
        ev = V.event_date(f["_text"], pub)
        events.append({
            "source_id": SID, "source_snapshot_sha256": r["sha256"], "publisher": N.PUBLISHER, "publisher_country": N.COUNTRY,
            "item_url": r["url"], "source_item_id": f["joomla_article_id"], "title": f["h1_title"], "body_text": f["_text"],
            "body_utf8_valid": 1, "section": f["breadcrumb_section"], "tags": f["tags"], "attachment_urls": f["attachment_links"],
            "published_text": f["published_text"], "published_date": pub, "published_at_source": f["published_datetime_attr"],
            "published_at_precision": N.PRECISION, "available_from_date": N.available_from(pub), "modified_text": f["modified_text"],
            "modified_at_source": f["modified_datetime_attr"], "listing_date": P.it_date(dtext), "listing_snapshot_sha256": lr["sha256"],
            "event_date": ev[0], "event_date_status": ev[1], "event_date_quoted": ev[3] if ev[0] else "",
            "event_date_rule_version": V.EVENT_RULE, "snapshot_file": "gap-recovery/raw/" + r["snapshot_file"]})
        cls, fuel, ign, energy, ebody, where, reason = V.relevance_v2(rules, f["h1_title"], f["_text"], f["tags"])
        rel.append({"source_id": SID, "source_snapshot_sha256": r["sha256"], "item_url": r["url"], "rule_version": rules["version"],
                    "rule_file_sha256": rsha, "is_adopted_rule": 1, "relevance_class": cls, "fuel_terms": " | ".join(fuel),
                    "ignored_fuel_terms": " | ".join(ign), "energy_terms": " | ".join(energy), "energy_terms_body_only": " | ".join(ebody),
                    "matched_in": where, "exclusion_reason": reason, "owner_review": "not_reviewed"})
        for m, x in ((man, r), (lman, lr)):
            snaps[x["sha256"]] = {"source_id": SID, "snapshot_sha256": x["sha256"], "raw_file_path": RAW_PREFIX + x["snapshot_file"],
                                  "retrieved_at": x["retrieved_at_utc"].replace("Z", ""), "published_at": "", "url": x["url"],
                                  "kind": x["kind"], "bytes": x["bytes"], "snapshot_manifest": "gap-recovery/raw/" + m,
                                  "release_tag": "", "release_asset_name": "", "release_asset_id": "", "release_asset_sha256": ""}
        for w, s in (("title", f["h1_title"]), ("body", f["_text"])):
            for kind, quoted, k in P.citations(s):
                cits.append({"origin": "new_item", "item_url": r["url"], "sha256": r["sha256"], "where": w, "kind": kind,
                             "quoted": quoted, "act_key": k, "v1_link_status": ""})
    return events, rel, list(snaps.values()), cits


def rematch(new_cits):
    keys, _, _ = P.loaded_events()
    extra = defaultdict(set)  # post-S09 policy-timeline additions, same key derivation as v1 loaded_events
    if PT_GR.exists():
        for r in csv.DictReader(PT_GR.open(encoding="utf-8")):
            for k in {k for _, _, k in P.citations(r["event_title"])} | ({P.url_key(r["event_url"])} - {""}):
                extra[k].add(f"{r['source_id']}:{r['event_code']}")
    out = []
    v1 = [dict(origin="v1_unverified", item_url=l["item_url"], sha256=l["sha256"], where=l["where"], kind=l["kind"], quoted=l["quoted"],
               act_key=l["act_key"], v1_link_status=l["link_status"])
          for l in V.read_csv(DS / "processed" / "s05_act_links.csv") if l["link_status"] == "unverified"]
    for c in v1 + new_cits:
        k = c["act_key"]
        basis = ("" if not k else "type+number, year unknown (not matched)" if k.endswith("/?") else
                 "type+date only (ambiguous)" if re.match(r"(DM|DPCM):\d{4}-", k) else "celex" if k.startswith("CELEX") else "type+number+year")
        cand = sorted(set().union(*(keys[g].get(k, set()) for g in keys), extra.get(k, set()))) if k and not k.endswith("/?") else []
        out.append({**c, "match_basis": basis, "candidates_now": " | ".join(cand),
                    "rematch_status": "candidate_found" if cand else "no_candidate"})
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    events, rel, snaps, cits = new_items()
    write("gr_news_events.csv", N.EVENT_COLS, events)
    write("gr_news_event_relevance.csv", N.REL_COLS, rel)
    write("gr_source_snapshots.csv", N.SNAP_COLS, sorted(snaps, key=lambda s: s["raw_file_path"]))
    rm = rematch(cits)
    write("gr_act_link_rematch.csv", REMATCH_COLS, rm)
    for e, r in zip(events, rel):
        print("new item:", e["published_date"], e["title"][:80], "| relevance v2:", r["relevance_class"])
    v1 = [x for x in rm if x["origin"] == "v1_unverified"]
    print(f"re-match: {len(v1)} v1 unverified citations, candidate found now {sum(x['rematch_status'] == 'candidate_found' for x in v1)};"
          f" new-item citations {len(rm) - len(v1)}")
    for x in rm:
        if x["rematch_status"] == "candidate_found":
            print("  ", x["act_key"], "->", x["candidates_now"][:120])


def selftest():
    events, rel, snaps, cits = new_items()
    assert len(events) == len(rel) and all(e["available_from_date"] > e["published_date"] for e in events)
    assert len(rematch([])) == 221, "every v1 unverified citation is re-matched"
    print("SELFTEST PASS")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["selftest"] else main()
