"""S09: certified-row list for official-press-S09-v1 (offline). No database write, no change to S06 outputs, raw/ not read.

usage: python -I certify_official_press.py [certify|selftest]
Inputs: the S06 exports (checked against the hashes in processed/s06_quality_report.json), processed/s04_items.csv
(checked against s04_profile.json) and the policy_events exports of the linked sources (read only).
Rules (owner decision D17, S08_OFFICIAL_PRESS_DECISIONS_20261204.md):
- news_events: an item is excluded (OP-015, option b) when its page carries an "Ultima modifica" block
  (modified_at_source set): only the updated text is stored (OP-007), so body-derived fields may rest on text that
  was not public on available_from_date. Exactly 30 such items are expected (S05 Q08).
- news_event_act_links: not certified when the item is excluded (OP-015) or when the linked act has no public
  date in its own export (OP-014: never visible in news_event_act_links_known_at).
- news_event_relevance: only the adopted rule (relevance_rules_v2, D15) is certified, for certified items; v1 rows
  are kept as the earlier rule. D15 (keyword rule, not human-reviewed) is a restriction, not an exclusion.
Writes processed/s09_certified_rows.csv (one row per loaded row of the three tables), LF line ends, sorted.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROC = HERE / "processed"
ROOT = HERE.parent.parent  # 01-data-collection
LINKED_EXPORTS = {  # read only; the S07 loader proved each link resolves to one wds.policy_events row
    "EVENTS_AND_NEWS__POLICY_TIMELINE": ROOT / "events-and-news/policy-timeline/processed/policy_events.csv",
    "POLICIES_AND_INCENTIVES__EV_INCENTIVES": ROOT / "policies-and-incentives/ev-incentives/processed/ev_incentives_normative_events.csv",
    "POLICIES_AND_INCENTIVES__CHARGING_GRANTS": ROOT / "policies-and-incentives/charging-grants/processed/charging_grants_events.csv",
}
EXPECTED_MODIFIED = 30  # S05 Q08 items_with_modified
ADOPTED = "relevance_rules_v2"
FIELDS = ["table", "source_snapshot_sha256", "item_url", "row_key", "certified", "reason", "restrictions"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rows(p):
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def classify(events, links, relevance, public_date):
    """public_date: (linked_source_id, sha256, event_code) -> public_known_date ('' if none)."""
    excluded = {(e["source_snapshot_sha256"], e["item_url"]) for e in events if e["modified_at_source"]}
    out = []
    for e in events:
        k = (e["source_snapshot_sha256"], e["item_url"])
        out.append(dict(table="news_events", source_snapshot_sha256=k[0], item_url=k[1], row_key=e["published_date"],
                        certified="no" if k in excluded else "yes",
                        reason="OP-015 modified_after_publication" if k in excluded else "",
                        restrictions="OP-005" if e["body_utf8_valid"] == "0" else ""))
    for l in links:
        k = (l["source_snapshot_sha256"], l["item_url"])
        target = (l["linked_source_id"], l["linked_source_snapshot_sha256"], l["linked_event_code"])
        reasons = []
        if k in excluded:
            reasons.append("OP-015 item_excluded")
        if not public_date[target]:
            reasons.append("OP-014 act_public_date_not_proven")
        out.append(dict(table="news_event_act_links", source_snapshot_sha256=k[0], item_url=k[1],
                        row_key="|".join((l["act_key"],) + target[::2]), certified="no" if reasons else "yes",
                        reason="; ".join(reasons), restrictions="OP-011"))
    for r in relevance:
        k = (r["source_snapshot_sha256"], r["item_url"])
        reasons = []
        if r["rule_version"] != ADOPTED or r["is_adopted_rule"] != "1":
            reasons.append("D15 rule_not_adopted")
        if k in excluded:
            reasons.append("OP-015 item_excluded")
        out.append(dict(table="news_event_relevance", source_snapshot_sha256=k[0], item_url=k[1],
                        row_key=f"{r['rule_version']}|{r['relevance_class']}", certified="no" if reasons else "yes",
                        reason="; ".join(reasons), restrictions="D15" if r["rule_version"] == ADOPTED else ""))
    out.sort(key=lambda r: (r["table"], r["item_url"], r["row_key"], r["source_snapshot_sha256"]))
    return out, excluded


def certify():
    s06 = json.loads((PROC / "s06_quality_report.json").read_text(encoding="utf-8"))
    for name in ("news_events.csv", "news_event_act_links.csv", "news_event_relevance.csv"):
        assert sha(PROC / name) == s06["outputs"][name]["sha256"], f"{name} is not the S06 export"
    s04 = json.loads((PROC / "s04_profile.json").read_text(encoding="utf-8"))
    assert s06["result"] == "CHECKS: PASS" and not s06["failed"]
    events, links, relevance = (rows(PROC / n) for n in ("news_events.csv", "news_event_act_links.csv", "news_event_relevance.csv"))
    public_date = {}
    for src, p in LINKED_EXPORTS.items():
        for e in rows(p):
            public_date[(src, e["source_snapshot_sha256"], e["event_code"])] = e["public_known_date"]
    for l in links:
        assert (l["linked_source_id"], l["linked_source_snapshot_sha256"], l["linked_event_code"]) in public_date, l
    out, excluded = classify(events, links, relevance, public_date)
    # cross-check the 30 against the S04 evidence (verbatim "Ultima modifica" parsed from the raw pages)
    s04_path = PROC / "s04_items.csv"
    assert sha(s04_path) == s04["outputs"]["s04_items.csv"], "s04_items.csv is not the S04 output"
    s04_mod = {(i["sha256"], i["item_url"]) for i in rows(s04_path) if i["modified_text"]}
    assert s04_mod == excluded and len(excluded) == EXPECTED_MODIFIED, (len(excluded), len(s04_mod))
    assert len(out) == len(events) + len(links) + len(relevance)
    assert len({(r["table"], r["source_snapshot_sha256"], r["item_url"], r["row_key"]) for r in out}) == len(out)
    tmp = PROC / "s09_certified_rows.csv.tmp"
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    tmp.replace(PROC / "s09_certified_rows.csv")
    for t in ("news_events", "news_event_act_links", "news_event_relevance"):
        sub = [r for r in out if r["table"] == t]
        by = {}
        for r in sub:
            if r["certified"] == "no":
                by[r["reason"]] = by.get(r["reason"], 0) + 1
        print(f"{t}: rows {len(sub)} certified {sum(r['certified'] == 'yes' for r in sub)} excluded {dict(sorted(by.items()))}")
    for e in sorted((e for e in events if e["modified_at_source"]), key=lambda e: e["published_date"]):
        print(f"OP-015 {e['published_date']} modified {e['modified_at_source']} {e['item_url']}")
    print(f"s09_certified_rows.csv sha256 {sha(PROC / 's09_certified_rows.csv')}")


def selftest():
    ev = lambda u, m, utf="1": dict(source_snapshot_sha256="s" + u, item_url=u, published_date="2024-01-01",
                                    modified_at_source=m, body_utf8_valid=utf)
    events = [ev("a", ""), ev("b", "2024-01-03T10:00:00+01:00"), ev("c", "", "0")]
    lk = lambda u, code: dict(source_snapshot_sha256="s" + u, item_url=u, act_key="K", linked_source_id="X",
                              linked_source_snapshot_sha256="h", linked_event_code=code)
    links = [lk("a", "OK"), lk("a", "NOPUB"), lk("b", "OK")]
    rel = lambda u, v, a: dict(source_snapshot_sha256="s" + u, item_url=u, rule_version=v, is_adopted_rule=a, relevance_class="fuel")
    relevance = [rel("a", ADOPTED, "1"), rel("a", "relevance_rules_v1", "0"), rel("b", ADOPTED, "1")]
    out, excl = classify(events, links, relevance, {("X", "h", "OK"): "2024-01-01", ("X", "h", "NOPUB"): ""})
    got = {(r["table"], r["item_url"], r["row_key"]): (r["certified"], r["reason"], r["restrictions"]) for r in out}
    assert excl == {("sb", "b")}
    assert got[("news_events", "a", "2024-01-01")] == ("yes", "", "")
    assert got[("news_events", "b", "2024-01-01")] == ("no", "OP-015 modified_after_publication", "")
    assert got[("news_events", "c", "2024-01-01")] == ("yes", "", "OP-005")
    assert got[("news_event_act_links", "a", "K|X|OK")] == ("yes", "", "OP-011")
    assert got[("news_event_act_links", "a", "K|X|NOPUB")] == ("no", "OP-014 act_public_date_not_proven", "OP-011")
    assert got[("news_event_act_links", "b", "K|X|OK")] == ("no", "OP-015 item_excluded", "OP-011")
    assert got[("news_event_relevance", "a", f"{ADOPTED}|fuel")] == ("yes", "", "D15")
    assert got[("news_event_relevance", "a", "relevance_rules_v1|fuel")] == ("no", "D15 rule_not_adopted", "")
    assert got[("news_event_relevance", "b", f"{ADOPTED}|fuel")] == ("no", "OP-015 item_excluded", "D15")
    print("SELFTEST PASS")


if __name__ == "__main__":
    {"certify": certify, "selftest": selftest}[sys.argv[1] if len(sys.argv) > 1 else "certify"]()
