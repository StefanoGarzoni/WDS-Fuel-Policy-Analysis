#!/usr/bin/env python3
"""Offline verified original MIMIT 47-quarter S04 QA checks. Never asserts S09."""
import json
from pathlib import Path
root=Path(__file__).resolve().parent
qa=json.loads((root/"processed/2015_2026_full_source_s04_qa.json").read_text())
study=json.loads((root/"processed/2019_2025_research_window_source_QA.json").read_text())
manifest=json.loads((root.parent/"mimit-station-prices/manifest/github_release_assets.json").read_text())
q=qa["extra_19_quarterly_profiles"]
assert qa["source_quarter_pairs"]==47 and len(q)==19 and len(manifest["assets"])==94
assert len({(x["year"],x["quarter"]) for x in q})==19
for item in q:
    assert item["year"] not in range(2019,2026)
    for kind,key in (("prezzi","original_price_sha256"),("anagrafica","original_registry_sha256")):
        x=[a for a in manifest["assets"] if a["year"]==item["year"] and a["quarter"]==item["quarter"] and a["kind"]==kind]
        assert len(x)==1 and x[0]["sha256"]==item[key]
    assert item["original_price_rows"]>=item["unmatched_prices"]>=0
t=qa["full_source_totals"]
assert t["original_price_source_rows"]==study["totals"]["raw_price_csv_rows"]+sum(x["original_price_rows"] for x in q)
assert t["original_registry_source_rows"]==study["totals"]["raw_registry_csv_rows"]+sum(x["original_registry_rows"] for x in q)
assert t["original_price_source_rows"]==t["parseable_price_rows"]+t["unparseable_price_source_rows"]
assert t["original_registry_source_rows"]==t["structurally_parseable_registry_rows"]+t["malformed_registry_source_rows"]
assert t["parseable_price_rows"]==t["price_rows_exact_day_registry_matched"]+t["price_rows_without_same_day_registry"]
print("MIMIT_FULL_HISTORY_S04_SOURCE_QA_VERIFIED",t)
