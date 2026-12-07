"""Post-S09 gate P01 for Category 5 (events-and-news): frozen baseline, quality/temporal audit and exact gaps.

usage: python -I p01_audit.py [run|selftest]
Offline and read only: reads the certified exports, CERTIFICATION.md fingerprint tables and Git blobs of the baseline
commit; never reads raw/ bytes (opec-decisions D19), never contacts a network, never writes outside
<dataset>/gap-recovery/. Writes, deterministically, for each certified dataset:
  <dataset>/gap-recovery/post_s09_audit.json    baseline fingerprints, row counts, coverage, nulls, duplicates
  <dataset>/gap-recovery/post_s09_targets.json  exact gaps with counts and a P02/P03 classification
A gap classification is a plan, not a claim that anything is filled.
"""
import collections
import csv
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # events-and-news/gap-recovery
CAT = HERE.parent                               # events-and-news
REPO = CAT.parent.parent
BASE = "4c08645a07b47706b8ad4f627ddaaaeede291688"  # commit "opec-decisions S01-S09 certified": all four certificates
DATASETS = {"policy-timeline": "policy-timeline-S09-v1", "eu-sanctions": "eu-sanctions-S09-v1",
            "official-press": "official-press-S09-v1", "opec-decisions": "opec-decisions-S09-v1"}
FLOOR = "1970-01-01"
LINK_ROW = re.compile(r"^\| \[[^\]]+\]\(([^)]+)\)[^|]*\| `([0-9a-f]{64})` \|", re.M)
NAMED_ROW = re.compile(r"^\| (?:Release asset )?`([^`]+)`[^|]*\| `([0-9a-f]{64})` \|", re.M)
C = collections.Counter
csv.field_size_limit(1 << 30)  # quoted provision and press texts exceed the 128 KiB default


def sha(b):
    return hashlib.sha256(b).hexdigest()


def rows(p):
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def git_blob(path):
    rel = path.resolve().relative_to(REPO).as_posix()
    r = subprocess.run(["git", "-C", str(REPO), "show", f"{BASE}:{rel}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def fingerprints(ds_dir, text):
    """Every fingerprint row of a certificate, checked against the working tree and the baseline Git blob."""
    out = []
    for path, want in LINK_ROW.findall(text):
        p = (ds_dir / path)
        blob = git_blob(p)
        out.append(dict(artifact=path, certified_sha256=want, working_tree_equal=p.is_file() and sha(p.read_bytes()) == want,
                        baseline_blob_equal=blob is not None and sha(blob) == want))
    for name, want in NAMED_ROW.findall(text):  # generated loaders / release assets: not in Git, checked if present
        p = next((q for q in (ds_dir / name, ds_dir / "release_assets" / name) if q.is_file()), None)
        out.append(dict(artifact=name, certified_sha256=want, in_git=False,
                        working_tree_equal=None if p is None else sha(p.read_bytes()) == want))
    return out


def key_dups(rs, cols):
    return sum(n - 1 for n in C(tuple(r[c] for c in cols) for r in rs).values() if n > 1)


def full_dups(rs):
    return sum(n - 1 for n in C(tuple(r.values()) for r in rs).values() if n > 1)


def months(a, b):
    """Inclusive list of YYYY-MM from a to b."""
    y, m, out = int(a[:4]), int(a[5:7]), []
    while f"{y:04d}-{m:02d}" <= b[:7]:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def empty_months(dates, a, b):
    seen = {d[:7] for d in dates if d}
    return [m for m in months(a, b) if m not in seen]


def by_year(dates):
    return dict(sorted(C(d[:4] for d in dates if d).items()))


def nulls(rs, cols):
    return {c: sum(1 for r in rs if not r[c]) for c in cols}


def target(tid, gap, count, unit, classification, owner_download, access, reason, evidence, items=None):
    t = dict(id=tid, gap=gap, count=count, count_unit=unit, classification=classification,
             owner_download_needed=owner_download, access=access, reason=reason, evidence=evidence)
    if items is not None:
        t["items"] = items
    return t


# --------------------------------------------------------------------------------------------------- per dataset
def policy_timeline(d):
    P = d / "processed"
    ev, rates, cert = rows(P / "policy_events.csv"), rows(P / "fuel_excise_rates.csv"), rows(P / "s09_certified_rows.csv")
    gap = rows(P / "s08_mase_excise_gap_review.csv")
    ok = {(r["source_snapshot_sha256"], r["event_code"]) for r in cert if r["certified"] == "yes"}
    cev = [e for e in ev if (e["source_snapshot_sha256"], e["event_code"]) in ok]
    crt = [r for r in rates if (r["source_snapshot_sha256"], r["event_code"]) in ok]
    excl = [r for r in cert if r["certified"] == "no"]
    acts = lambda es: len({e["event_code"].split(":")[1] for e in es})
    portal = lambda es: sum(1 for e in es if e["event_url"].rstrip("/") == "https://www.normattiva.it")
    missing = [g["period_start"][:7] for g in gap if g["classification"] == "likely_missing_act"]
    lead = {g["period_start"][:7]: g["candidate_act_lead"] for g in gap}
    gu = sorted(e["gazette_publication_date"] for e in ev)
    lire = sum(1 for r in crt if re.match(r"(lire|L\.) ", r["rate_value_as_printed"]))  # printed forms: "lire N", "L. N"
    excl_2022 = sorted({r["event_code"] for r in excl if r["gazette_publication_date"] >= "2022-01-01"})
    audit = dict(
        rows=dict(policy_events=len(ev), policy_events_certified=len(cev), fuel_excise_rates=len(rates),
                  fuel_excise_rates_certified=len(crt), acts=acts(ev), acts_certified=acts(cev)),
        coverage=dict(gazette_publication_first=gu[0], gazette_publication_last=gu[-1],
                      certified_first=min(e["gazette_publication_date"] for e in cev),
                      certified_last=max(e["gazette_publication_date"] for e in cev),
                      requested_floor=FLOOR, years_before_first_act=int(gu[0][:4]) - 1970,
                      certified_by_year=by_year(e["gazette_publication_date"] for e in cev),
                      mase_cross_check_window=[gap[0]["period_start"][:7], "2026-10"],
                      mase_cross_check_note="MASE monthly excise component starts 1996-01; earlier excise changes have no independent series in the repository"),
        nulls=dict(all=nulls(ev, ["effective_date", "document_date", "public_known_date"]),
                   certified=nulls(cev, ["effective_date", "public_known_date"]),
                   portal_home_event_url=dict(all=portal(ev), certified=portal(cev))),
        duplicates=dict(key_source_snapshot_event_code=key_dups(ev, ["source_id", "source_snapshot_sha256", "event_code"]),
                        event_code_across_snapshots=key_dups(ev, ["event_code"]), physical_rows=full_dups(ev),
                        rate_key=key_dups(rates, ["source_snapshot_sha256", "event_code", "rate_index"]),
                        rate_physical_rows=full_dups(rates)),
        exclusions=dict(PT_017=dict(events=len(excl), rate_rows=sum(int(r["rate_rows"]) for r in excl),
                                    by_reason=dict(sorted(C(r["reason"] for r in excl).items())),
                                    published_2022_or_later=len(excl_2022))),
        units=dict(certified_rate_phrases_in_lire=lire, certified_rate_unit_as_printed=dict(C(r["rate_unit_as_printed"] for r in crt).most_common())),
        mase_gap_review=dict(sorted(C(g["classification"] for g in gap).items())),
        ledger=dict(open=["PT-001", "PT-002", "PT-006", "PT-008", "PT-011", "PT-012", "PT-013", "PT-015", "PT-017"],
                    corrections_json=False, conflicting_vintages="PT-003/PT-007/PT-013: re-acquired articles; the profile keeps the latest copy, L. 244/2007 art. 1 re-acquired byte-identical"))
    targets = [
        target("PT-G1", "MASE excise-change months with no stored act, reachable on Normattiva (PT-012/PT-013 leads)",
               len([m for m in missing if m in ("1996-02", "2008-03", "2008-05", "2014-03", "2015-01")]), "months",
               "P02_search", False, "Normattiva Open Data (automated, permitted, 1 s spacing; D6/D7)",
               "2008-03/2008-05 need L. 244/2007 art. 1 c. 290-291 and 2014-03/2015-01 need L. 190/2014 art. 1 beyond comma 100: "
               "both stop at comma 100 on the endpoint used (PT-013). Bounded probe of other Normattiva Open Data routes (bulk/collection "
               "export, article-level comma requests); 1996-02 has only a weak lead (L. 549/1995). Stop at the first refusal",
               "processed/s08_mase_excise_gap_review.csv; DISCREPANCIES.md PT-012, PT-013",
               [dict(month=m, lead=lead[m]) for m in missing if m in ("1996-02", "2008-03", "2008-05", "2014-03", "2015-01")]),
        target("PT-G2", "MASE excise-change months with no stored act and no Normattiva lead (decree-set, ADM)",
               len([m for m in missing if m in ("2011-07", "2011-11", "2012-08")]), "months", "known_source_limit", False,
               "Gazzetta Ufficiale and ADM excluded by D6 (blocked / reproduction forbidden)",
               "No act lead in the stored search hits; a ministerial or ADM measure is the likely instrument and is not on Normattiva. Reopening needs an owner decision on D6",
               "processed/s08_mase_excise_gap_review.csv; DISCREPANCIES.md PT-001",
               [dict(month=m, lead=lead[m]) for m in missing if m in ("2011-07", "2011-11", "2012-08")]),
        target("PT-G3", "Events whose served article version starts after entry into force (content at publication not proven)",
               len(excl), "events", "P02_search", False, "Normattiva Open Data (automated)",
               f"{len(excl_2022)} of them published 2022 or later, including the 2022 excise-cut articles and DL 5/2023 (RQ2, RQ3). "
               "One bounded probe for an original-version (originario / dated multivigenza) request on Normattiva; the PT-013 probe "
               "'versione: 1' returned the same bytes. If no route exists, the exclusion stays a source limit",
               "processed/s09_certified_rows.csv (certified = no); DISCREPANCIES.md PT-017", excl_2022),
        target("PT-G4", "2022 excise-cut extension decrees, DL 74/2012 ADM measure, Allegato I D.Lgs. 504/1995, MIMIT decree 31 March 2023",
               None, "acts (number not asserted)", "known_source_limit", False, "Not on Normattiva; Gazzetta and ADM excluded by D6; MEF pages 404",
               "D6 search already done at S02/S03 with a documented outcome; no new evidence. Official-press items from 2022-10-22 can be read descriptively (P03), never as legal dates",
               "DISCREPANCIES.md PT-001, PT-002"),
        target("PT-G5", "Ministerial-decree events with the portal home as event_url", portal(ev), "events",
               "P05_derived", False, "Stored act JSON (no acquisition)",
               f"{portal(cev)} certified. A URN can be derived from the stored act metadata in a new S06 revision; no value is invented meanwhile",
               "DISCREPANCIES.md PT-011"),
        target("PT-G6", "Acts served only as abrogation placeholders", 17, "acts", "known_source_limit", False, "Normattiva serves no text",
               "Content reaches the dataset only through the absorbing act", "DISCREPANCIES.md PT-008"),
        target("PT-G7", "New acts published after the last snapshot (2026-12-04) and refresh of the four title searches",
               None, "acts (to be measured)", "P02_search", False, "Normattiva Open Data (automated)",
               f"Last stored in-scope act {gu[-1]}; MASE monthly shows no unexplained excise change after 2026-01 up to 2026-10. "
               "Bundle with PT-G1/PT-G3 in one acquisition run; a new act needs a new snapshot and version",
               "processed/policy_events.csv; processed/s08_mase_excise_gap_review.csv"),
        target("PT-G8", f"Requested floor {FLOOR} to first in-scope act", 0, "acts found", "no_gap_evidence", False, "-",
               f"The title searches cover the whole Normattiva corpus; the first in-scope act is {gu[0]}. Nothing before it is claimed or inferred",
               "CERTIFICATION.md (History)"),
        target("PT-G9", "Excise changes before 1996 with no independent cross-check series", 1996 - int(gu[0][:4]), "years",
               "P03_review", False, "Repository only (Category 1 read only)",
               "Check whether any certified Category 1 series gives pre-1996 Italian excise levels; otherwise keep as a documented limit",
               "processed/s08_mase_excise_gap_review.csv (starts 1996-02)"),
    ]
    return audit, targets


def eu_sanctions(d):
    P = d / "processed"
    ev, prov, reg = rows(P / "policy_events.csv"), rows(P / "sanction_energy_provisions.csv"), rows(P / "sanction_act_regimes.csv")
    rev = rows(P / "s08_open_case_review.csv")
    by_reg = collections.defaultdict(list)
    for e in ev:
        by_reg[e["event_code"][:2]].append(e["gazette_publication_date"])
    with_prov = {p["event_code"] for p in prov}
    audit = dict(
        rows=dict(policy_events=len(ev), policy_events_certified=len(ev), sanction_energy_provisions=len(prov),
                  sanction_act_regimes=len(reg), events_without_provision_row=sum(1 for e in ev if e["event_code"] not in with_prov)),
        coverage={r: dict(first=min(v), last=max(v), events=len(v), by_year=by_year(v)) for r, v in sorted(by_reg.items())}
                 | dict(requested_floor=FLOOR, last_retrieval="2026-12-04", event_types=dict(sorted(C(e["event_type"] for e in ev).items()))),
        nulls=dict(policy_events=nulls(ev, ["effective_date", "public_known_date"]),
                   provisions=nulls(prov, ["application_date", "transition_end_date", "quoted_text"])),
        duplicates=dict(key_source_snapshot_event_code=key_dups(ev, ["source_id", "source_snapshot_sha256", "event_code"]),
                        event_code=key_dups(ev, ["event_code"]), physical_rows=full_dups(ev),
                        provision_key=key_dups(prov, ["source_snapshot_sha256", "event_code", "provision_ref"]),
                        provision_physical_rows=full_dups(prov),
                        acts_in_two_regimes=sum(1 for r in reg if r["is_principal"] == "0")),
        s08_open_case_review=dict(sorted(C(f'{r["issue_id"]} needed={r["needed_for_analysis"]}' for r in rev).items())),
        ledger=dict(open=["EUS-002", "EUS-004", "EUS-005", "EUS-007"], corrections=["EUS-010"],
                    conflicting_vintages="Consolidated versions used only as cross-check (C9: 200 of 200 explained); OJ text is the date source"))
    targets = [
        target("EUS-G1", "Acts of the two regimes published in the OJ after the acquisition (last stored OJ date "
               f"{max(e['gazette_publication_date'] for e in ev)}, retrieval 2026-12-04)", None, "acts (to be measured)",
               "P02_search", False, "EUR-Lex / Cellar SPARQL (automated, permitted; method of S03)",
               "Bounded refresh of the Cellar relation lists of the 7 base acts; a new act needs a new snapshot and version",
               "CERTIFICATION.md (Certified scope)"),
        target("EUS-G2", "Acts needed for the crude-oil analysis with no provision row", 7, "acts", "P05_derived", False,
               "Stored XHTML (no acquisition)", "Energy term only in recitals or amendments by reference; needs an S06 rule change, no row is created by hand",
               "DISCREPANCIES.md EUS-005; processed/s08_open_case_review.csv"),
        target("EUS-G3", "Application / transition-end dates left NULL (several different dates in one provision)", 30, "provision columns",
               "known_limit_by_design", False, "-", "Different deadlines per contract, product or Member State; the verbatim phrases are kept, no date is chosen",
               "DISCREPANCIES.md EUS-007"),
        target("EUS-G4", "Own snapshot of the EUR-Lex legal notice (stored response was a WAF challenge)", 1, "page",
               "P02_search", False, "One plain retry; if challenged again, an owner browser save (no bypass)",
               "Reuse terms are evidenced by the Category 2 snapshot meanwhile", "DISCREPANCIES.md EUS-002"),
        target("EUS-G5", "Corrigenda without an English language version", 232, "corrigenda", "known_source_limit", False, "Cellar metadata only",
               "No English text exists; they correct other language versions", "DISCREPANCIES.md EUS-001"),
        target("EUS-G6", "Refined-product join (refined-wholesale) not run", 1, "join", "P03_review", False, "Repository only",
               "Analytical join, no acquisition; needs a SQL-only loader of the Category 1 dataset (P06 bundle)", "CERTIFICATION.md (Not covered)"),
        target("EUS-G7", f"Requested floor {FLOOR} to the first act of each regime (Iran 2007, Russia 2014)", 0, "acts found",
               "out_of_scope", False, "-", "The regimes start with their first acts; other EU regimes are outside D5", "CERTIFICATION.md (Coverage)"),
    ]
    return audit, targets


def official_press(d):
    P = d / "processed"
    ev, rel, links = rows(P / "news_events.csv"), rows(P / "news_event_relevance.csv"), rows(P / "news_event_act_links.csv")
    cert, cit = rows(P / "s09_certified_rows.csv"), rows(P / "s05_act_links.csv")
    ok = {(r["source_snapshot_sha256"], r["item_url"]) for r in cert if r["table"] == "news_events" and r["certified"] == "yes"}
    cev = [e for e in ev if (e["source_snapshot_sha256"], e["item_url"]) in ok]
    v2 = {(r["source_snapshot_sha256"], r["item_url"]): r["relevance_class"] for r in rel if r["is_adopted_rule"] == "1"}
    relevant = [e for e in cev if v2[(e["source_snapshot_sha256"], e["item_url"])] in ("fuel", "energy")]
    att = lambda es: sum(len([u for u in e["attachment_urls"].split(" | ") if u.strip()]) for e in es)
    pub = [e["published_date"] for e in ev]
    first, last = min(pub), max(pub)
    rel_by_month = C(e["published_date"][:7] for e in relevant)
    body = C(sha(e["body_text"].encode("utf-8")) for e in ev if e["body_text"])
    audit = dict(
        rows=dict(news_events=len(ev), news_events_certified=len(cev), news_event_relevance=len(rel),
                  news_event_act_links=len(links), act_links_certified=sum(1 for r in cert if r["table"] == "news_event_act_links" and r["certified"] == "yes"),
                  certified_rows_file=len(cert)),
        coverage=dict(published_first=first, published_last=last, requested_floor=FLOOR, listing_read_utc="2026-12-04T15:27Z",
                      certified_by_year=by_year(e["published_date"] for e in cev),
                      months_without_any_item=empty_months(pub, first, last),
                      certified_relevant_by_class=dict(sorted(C(v2[(e["source_snapshot_sha256"], e["item_url"])] for e in relevant).items())),
                      months_without_certified_relevant_item=len([m for m in months(first, last) if not rel_by_month[m]]),
                      months_total=len(months(first, last))),
        nulls=dict(all=nulls(ev, ["event_date", "body_text", "title", "published_date"]), certified=nulls(cev, ["event_date"]),
                   event_date_status=dict(sorted(C(e["event_date_status"] for e in ev).items()))),
        duplicates=dict(item_url=key_dups(ev, ["item_url"]), key_source_snapshot_item_url=key_dups(ev, ["source_snapshot_sha256", "item_url"]),
                        physical_rows=full_dups(ev), same_title=key_dups(ev, ["title"]), same_body_text=sum(n - 1 for n in body.values() if n > 1),
                        source_item_id=key_dups(ev, ["source_item_id"]),
                        relevance_key=key_dups(rel, ["source_snapshot_sha256", "item_url", "rule_version"])),
        citations=dict(sorted(C(r["link_status"] for r in cit).items())),
        attachments=dict(items_with_attachments=sum(1 for e in ev if e["attachment_urls"]), links=att(ev),
                         links_in_certified_relevant_items=att(relevant),
                         certified_relevant_items_with_attachments=sum(1 for e in relevant if e["attachment_urls"])),
        ledger=dict(open=["OP-005", "OP-007", "OP-010", "OP-011", "OP-012"], exclusions=["OP-014", "OP-015"], corrections_json_empty=True,
                    conflicting_vintages="Split acquisition 887 + 912 items, overlap 0 (OP-004); updated texts only in their latest version (OP-007)"))
    targets = [
        target("OP-G1", "MISE press releases before the first MIMIT archive item", None, "items (not measured)",
               "out_of_scope_by_decision", False, "Archived MISE site not searched (D3, option a)",
               f"Includes the 2022 excise-cut announcements (2022-03 to {first}), central to RQ1. Reopening D3 is a material scientific decision for the owner; no row is inferred",
               "S01_DECISIONS_OFFICIAL_PRESS_GDELT_20261204.md (D3)"),
        target("OP-G2", "Items published after the listing read of 2026-12-04T15:27Z", None, "items (to be measured)", "P02_search", False,
               "MIMIT archive (automated, HTTP 200, CC-BY 3.0)", "Low priority: a few days of items; a refresh needs a new snapshot, Release asset and version",
               "CERTIFICATION.md (Not covered)"),
        target("OP-G3", "First text version of items updated after publication", 30, "items", "known_source_limit", False,
               "Not in any snapshot; S01 acquisition limits exclude web archives and mirrors",
               "5 of them adopted fuel/energy (excluded from certification by D17). Only an owner change of the S01 limits could admit a third-party archive copy",
               "DISCREPANCIES.md OP-007, OP-015"),
        target("OP-G4", "Act citations with no candidate event (act identity unchecked)", C(r["link_status"] for r in cit)["unverified"], "citations",
               "P05_derived", False, "Stored item pages and other datasets' exports (no acquisition)",
               "Re-match against the current policy-timeline, eu-sanctions and Category 2 exports with the S05 rule; a link only on type+number+year or document-level evidence",
               "processed/s05_act_links.csv; DISCREPANCIES.md OP-009, OP-011"),
        target("OP-G5", "Attachments of certified fuel/energy items not downloaded", att(relevant), "links",
               "P03_review", False, "MIMIT (automated, CC-BY 3.0 for texts)",
               "Review titles/URLs for legal or price-monitoring documents useful to RQ1-RQ3 before any download; images and third-party content stay excluded",
               "processed/news_events.csv (attachment_urls)"),
        target("OP-G6", "Act link to Category 2 DD_20240612 never visible as-of", 1, "link", "out_of_scope", False, "Category 2 is read only",
               "Needs a proven public date in Category 2 (D17)", "DISCREPANCIES.md OP-014"),
        target("OP-G7", "Character missing in one source page", 1, "character", "known_source_limit", False, "-", "Not in any stored file", "DISCREPANCIES.md OP-005"),
    ]
    return audit, targets


def opec_decisions(d):
    P = d / "processed"
    ev, dec, q = rows(P / "s06_market_events.csv"), rows(P / "s06_market_event_decisions.csv"), rows(P / "s06_market_event_quantities.csv")
    seq, lst, cert = rows(P / "s05_sequence_gap_review.csv"), rows(P / "s04_listing_items.csv"), rows(P / "s09_certified_rows.csv")
    pub = [e["published_date"] for e in ev]
    first, last = min(pub), max(pub)
    nowhere = [r for r in seq if r["status"].startswith("not mentioned")]
    repeats = [r for r in cert if r["table"] == "market_event_decisions" and "OD-022" in r["restrictions"]]
    cq = [x for x in q if x["certifiable"] == "1"]
    conf_min = min(int(e["meeting_number"]) for e in ev if e["meeting_body"] == "conference" and e["meeting_number"].isdigit())
    audit = dict(
        rows=dict(market_events=len(ev), market_event_decisions=len(dec), decisions_certified=sum(1 for x in dec if x["certifiable"] == "1"),
                  decisions_first_publication=len(dec) - len(repeats), market_event_quantities=len(q), quantities_certified=len(cq),
                  listing_cards=len(lst), listing_cards_not_selected=sum(1 for x in lst if not x["selected_series"]),
                  production_tables=len({(x["release_key"], x["table_ref"]) for x in q})),
        coverage=dict(published_first=first, published_last=last, requested_floor=FLOOR, owner_save="2026-12-04/05",
                      by_series=dict(sorted(C(e["series"] for e in ev).items())), by_year=by_year(pub),
                      months_without_release=len(empty_months(pub, first, last)), months_total=len(months(first, last)),
                      first_conference_meeting_in_snapshot=conf_min,
                      decisions_by_type=dict(sorted(C(x["decision_type"] for x in dec).items()))),
        nulls=dict(market_events=nulls(ev, ["event_date", "published_date", "available_from_date"]),
                   decisions=nulls(dec, ["quantity_value", "effective_from"]),
                   quantities_without_period_rule=dict(all=sum(1 for x in q if not x["period_rule"]), certified=sum(1 for x in cq if not x["period_rule"])),
                   quantities_certified_unit_inferred=sum(1 for x in cq if x["unit_source"] == "inferred"),
                   quantities_zero_value=sum(1 for x in q if x["value_numeric"] not in ("", None) and float(x["value_numeric"]) == 0)),
        units_certified=dict(sorted(C(x["unit"] for x in cq).items())),
        duplicates=dict(release_key=key_dups(ev, ["release_key"]), url=key_dups(ev, ["url"]), physical_rows=full_dups(ev),
                        decision_key=key_dups(dec, ["release_key", "decision_index"]),
                        cell_key=key_dups(q, ["release_key", "table_ref", "row", "col"]), cell_physical_rows=full_dups(q),
                        repeated_decisions_flagged=len(repeats)),
        exclusions=dict(sorted(C(x["flag"].split(" ")[0] for x in q if x["certifiable"] != "1").items())),
        meeting_numbers=dict(nowhere_in_snapshot=len(nowhere), mentioned_without_release=len(seq) - len(nowhere)),
        storage="D19: raw bytes local only on the owner's PC; this audit reads processed files and manifests only",
        ledger=dict(open=["OD-001", "OD-002", "OD-003", "OD-004", "OD-005", "OD-007", "OD-008", "OD-013", "OD-014", "OD-015",
                          "OD-016", "OD-018", "OD-021", "OD-023", "OD-024"], corrections_json_empty=True,
                    conflicting_vintages="Single owner save per release; complement in its own folder (OD-017); no revised vintage stored"))
    gaps = [dict(series=r["series"], number=int(r["missing_number"])) for r in nowhere]
    targets = [
        target("OD-G1", f"Decision communications before the first stored release ({first}) back to {FLOOR}", None,
               "releases (not measured)", "P02_search", True, "opec.org, manual browser save by the owner only (D2); no script, mirror or web archive",
               f"D18 O2 (b) admits older OPEC-published decision files linked from opec.org (e.g. Conference resolutions); no such search is recorded. "
               f"The snapshot's first Conference meeting is no. {conf_min}. High value (1970s-1990s supply shocks). Bounded owner search; if opec.org links none, record as not covered",
               "CERTIFICATION.md (History); README S01 (Period); D18"),
        target("OD-G2", "Meeting numbers that appear nowhere in the snapshot", len(nowhere), "meeting numbers", "P02_search", True,
               "opec.org, manual browser search and save by the owner (D2)",
               "Look up each number on opec.org; save a release only if one exists; otherwise recorded as not covered",
               "processed/s05_sequence_gap_review.csv; DISCREPANCIES.md OD-008", gaps),
        target("OD-G3", f"Releases after the last stored release ({last})", None, "releases (to be measured)", "P02_search", True,
               "opec.org, manual browser save by the owner (D2)", "Bundle in the same owner handoff; a new save is a new snapshot and version",
               "CERTIFICATION.md (Not covered)"),
        target("OD-G4", "Listing releases not stored (known by title only; the certificate's 376 predates the 5-release complement)", sum(1 for x in lst if not x["selected_series"]), "releases",
               "P03_review", False, "Committed listing metadata (offline title review)",
               "Screen titles for decision content missed by the title rules (as OD-011 found 5); any hit goes into the OD-G1-G3 owner save",
               "processed/s04_listing_items.csv; DISCREPANCIES.md OD-005, OD-011"),
        target("OD-G5", "Transcribed cells restricted for lack of any independent check", sum(1 for x in q if x["flag"].startswith("OD-018")), "cells",
               "out_of_scope_by_decision", False, "Owner check of 6 local images", "D22 item 2: no owner sample check; only a new owner decision lifts it",
               "DISCREPANCIES.md OD-018"),
        target("OD-G6", "Internally inconsistent printed row (Iran 2016)", 3, "cells", "known_source_limit", False, "-",
               "No independent OPEC-published evidence in scope (ASB excluded by O5); kept as printed", "DISCREPANCIES.md OD-013"),
        target("OD-G7", "Certified cells without a stated period / with inferred unit",
               sum(1 for x in cq if not x["period_rule"]), "cells (certified, no period rule)", "known_limit_by_design", False, "-",
               "D20/D23: no period inference, no conversion; inferred-unit cells: "
               f"{sum(1 for x in cq if x['unit_source'] == 'inferred')}", "DISCREPANCIES.md OD-015, OD-021"),
        target("OD-G8", "Original bytes not reproducible from the repository", 5970, "files", "known_source_limit", False,
               "opec.org terms 6.ii/6.iii/8 (D19)", "Blocks B01 for this source until the written OPEC authorization is seen and allows shared storage",
               "DISCREPANCIES.md OD-001; S02_OPEC_TERMS_DECISION_20261204.md"),
    ]
    return audit, targets


BUILDERS = {"policy-timeline": policy_timeline, "eu-sanctions": eu_sanctions, "official-press": official_press,
            "opec-decisions": opec_decisions}


def dump(p, obj):
    p.parent.mkdir(exist_ok=True)
    p.write_bytes((json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=False) + "\n").encode("utf-8"))


def run():
    bad = []
    for ds, version in DATASETS.items():
        d = CAT / ds
        fp = fingerprints(d, (d / "CERTIFICATION.md").read_text(encoding="utf-8"))
        audit, targets = BUILDERS[ds](d)
        fails = [f["artifact"] for f in fp if f["working_tree_equal"] is False or f.get("baseline_blob_equal") is False]
        bad += [(ds, f) for f in fails]
        head = dict(dataset=ds, certified_version=version, gate="post-S09 P01 (POST_S09_RECOVERY.md)",
                    status="P01_COMPLETE" if not fails else "P01_BASELINE_MISMATCH", baseline_commit=BASE,
                    script="events-and-news/gap-recovery/p01_audit.py",
                    hash_method="SHA-256 of working-tree bytes and of the Git blob at baseline_commit, compared with the certificate table",
                    fingerprints_checked=len(fp), fingerprints_in_git=sum(1 for f in fp if "baseline_blob_equal" in f),
                    fingerprints_mismatched=fails,
                    fingerprints_not_present_locally=[f["artifact"] for f in fp if f["working_tree_equal"] is None])
        dump(d / "gap-recovery" / "post_s09_audit.json", head | audit | dict(fingerprints=fp))
        dump(d / "gap-recovery" / "post_s09_targets.json",
             dict(dataset=ds, status="P01_TARGETS_NOT_ACQUISITION_PROOF", baseline_commit=BASE, targets=targets,
                  summary=dict(sorted(C(t["classification"] for t in targets).items()))))
        print(f"{ds}: {len(fp)} fingerprints, mismatched {len(fails)}; targets {len(targets)} "
              f"{dict(sorted(C(t['classification'] for t in targets).items()))}")
    assert not bad, f"baseline mismatch: {bad}"
    print("P01 PASS")


def selftest():
    t = "| [a.csv](processed/a.csv) | `" + "0" * 64 + "` |\n| [b](../b.sql) (baseline only) | `" + "1" * 64 + "` |\n" \
        "| `gen.sql` (generated, not in Git) | `" + "2" * 64 + "` |\n| Release asset `x.tar.gz` (ID 1) | `" + "3" * 64 + "` |\n"
    assert LINK_ROW.findall(t) == [("processed/a.csv", "0" * 64), ("../b.sql", "1" * 64)]
    assert NAMED_ROW.findall(t) == [("gen.sql", "2" * 64), ("x.tar.gz", "3" * 64)]
    assert months("2022-11-30", "2023-02-01") == ["2022-11", "2022-12", "2023-01", "2023-02"]
    assert empty_months(["2022-11-02", "2023-01-05"], "2022-11-02", "2023-01-05") == ["2022-12"]
    rs = [dict(a="1", b="x"), dict(a="1", b="x"), dict(a="1", b="y")]
    assert key_dups(rs, ["a"]) == 2 and full_dups(rs) == 1 and key_dups(rs, ["a", "b"]) == 1
    assert nulls([dict(a=""), dict(a="v")], ["a"]) == {"a": 1}
    print("SELFTEST PASS")


if __name__ == "__main__":
    {"run": run, "selftest": selftest}[sys.argv[1] if len(sys.argv) > 1 else "run"]()
