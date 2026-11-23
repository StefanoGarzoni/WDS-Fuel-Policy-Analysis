#!/usr/bin/env python3
"""Reconcile WDS catalog ONLY with genuine full original MIMIT prices S09 proof.

No S09 status may be written based on a synthetic QA, a single test day, or a
source archive without all 47 complete real SQL Server 2022 quarter proofs.
"""
import argparse,json
from pathlib import Path

PATHS=[
"README.md",
"01-data-collection/fuel-market/README.md",
"01-data-collection/fuel-market/mimit-station-prices/README.md",
"01-data-collection/fuel-market/mimit-station-prices/DISCREPANCIES.md",
"01-data-collection/database/README.md",
"01-data-collection/database/ER.md"]
CERT="01-data-collection/fuel-market/mimit-station-prices/CERTIFICATION.md"
def make(root,evidence):
    totals=evidence.get("complete_real_original_SQL_proof",{}).get("source_totals",{})
    if not(
      evidence.get("stage")=="S09 · Analysis Ready: original MIMIT historical station prices ONLY"
      and evidence.get("original_unmodified_price_rows")==385935353
      and evidence.get("source_corrupt_tail_rows_quarantined_without_invention")==182
      and evidence.get("source_total_price_rows_quarantined")==196
      and evidence.get("source_nonphysical_price_rows_quarantined")==14
      and evidence.get("all_47_original_price_quarters_SQL2022_verified") is True
      and evidence.get("no_persistent_WDS_SQL_database_claimed") is True
      and len(evidence.get("complete_real_original_SQL_proof",{}).get("complete_original_price_SQL_evidence",[]))==47
      and totals.get("all_original_price_rows")==385935353
      and totals.get("source_quarantined_price_rows")==196
      and totals.get("verified_canonical_sql_price_rows",0)>385000000):
        raise ValueError("Refuse to promote historical prices: incomplete actual original S09 certificate")
    sql_run=evidence.get("verified_original_CI_runs",{}).get("sql47")
    base_url="https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/"
    if not (isinstance(sql_run,str) and sql_run.startswith(base_url) and sql_run[len(base_url):].isdigit()):
        raise ValueError("A successful authentic 47-quarter SQL composite run ID is required for catalog citation")
    n=totals["verified_canonical_sql_price_rows"]
    d=totals["source_identical_duplicate_price_rows"]
    if n+d+196!=385935353:raise ValueError("Original data conservation fails")
    docs={p:(root/p).read_text(encoding="utf-8") for p in PATHS}
    def sub(path,old,new):
        value=docs[path]
        count=value.count(old)
        if count!=1:raise ValueError(f"Expected one exact original docs anchor {path}: {old[:80]!r}; got {count}")
        docs[path]=value.replace(old,new)
    def paragraph(path,start,replacement):
        rows=docs[path].split("\n")
        ids=[i for i,t in enumerate(rows) if t.startswith(start)]
        if len(ids)!=1:raise ValueError(f"Expected one original catalog paragraph {path}: {start!r}; got {len(ids)}")
        rows[ids[0]]=replacement
        docs[path]="\n".join(rows)
    rootp="README.md";cat="01-data-collection/fuel-market/README.md"
    price="01-data-collection/fuel-market/mimit-station-prices/README.md"
    disc="01-data-collection/fuel-market/mimit-station-prices/DISCREPANCIES.md"
    db="01-data-collection/database/README.md";er="01-data-collection/database/ER.md"
    sub(rootp,"**10/13 datasets S09**","**11/13 datasets S09**")
    sub(rootp,"The historical MIMIT station-price dataset remains S04.",
        "The historical MIMIT station-price dataset has reached **S09** for all 47 original source quarters, with **"+f"{n:,}"+"** prices verified in SQL Server 2022, "+str(d)+" identical duplicate source rows and 182 corrupt-tail rows preserved in quarantine. [Verified historical price certificate]("+CERT+").")
    sub(rootp, "and **[MIMIT historical station registry, 2015–2026 Q3](01-data-collection/fuel-market/mimit-station-registry/CERTIFICATION.md)**.",
        "and **[MIMIT historical station registry, 2015–2026 Q3](01-data-collection/fuel-market/mimit-station-registry/CERTIFICATION.md)** plus **[MIMIT historical station prices 2015–2026 Q3]("+CERT+")**.")
    sub(cat,"10 of 13 datasets at S09","11 of 13 datasets at S09")
    sub(cat,"the remaining three datasets retain their evidenced stages.","the remaining **two** datasets (CIF MED quotations and theoretical distribution margins) retain their evidenced stages.")
    sub(cat,"and [MIMIT historical station registry 2015–2026 Q3](mimit-station-registry/CERTIFICATION.md) are certified",
        ", [MIMIT historical station registry 2015–2026 Q3](mimit-station-registry/CERTIFICATION.md) and [MIMIT full historical station prices](mimit-station-prices/CERTIFICATION.md) are certified")
    paragraph(cat,"| [\x60mimit-station-prices/\x60]",
      "| [\x60mimit-station-prices/\x60](./mimit-station-prices/README.md) | [MIMIT original historical price S09](mimit-station-prices/CERTIFICATION.md) | **"+f"{n:,}"+"** original price rows SQL-verified across 47 first-party price quarters, "+str(d)+" exact duplicate copies, 182 source-corrupt rows quarantined, all original commercial fuel labels retained. | Original daily source snapshots; 2015 Q1–2026 Q3 | **S09 · Analysis Ready** | \x60wds.station_fuel_prices\x60 (all 47 real SQL Server 2022 quarters) |")
    sub(cat,"the separate historical price series remains S04, whereas the historical station registry is independently S09.",
       "the separate historical price series and historical station registry are independently S09, each for the complete provider-available historical original period.")
    paragraph(cat,"**The historical MIMIT station registry is S09; the separate historical station-price series remains S04.**",
       "**Both original MIMIT historical datasets are independently S09:** [historical station registry](mimit-station-registry/CERTIFICATION.md) and [historical station prices](mimit-station-prices/CERTIFICATION.md), each covering all 47 original quarterly sources (2015 Q1–2026 Q3). Original 94 immutable first-party TARs remain in [GitHub Releases](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases). The 2019–2025 original source audit is separately preserved. Price S09 retains the 182 original 2022-12-27 damaged-tail rows in explicit source quarantine; no invented or silently discarded original values.")
    sub(cat,"The 2015–2026 Q3 **historical station-price observations are a separate S04 dataset**; only targeted authentic source-day price-to-registry SQL join tests are completed.",
       "the 2015–2026 Q3 **historical station-price observations are now independently S09** after every original quarter was loaded and checked in real SQL Server 2022 CI, with separate original exact-day price/registry SQL join tests also passed.")
    paragraph(price,"> **Separate dataset:**",
       "> **Historical price certification S09:** [Full original historical price certificate](CERTIFICATION.md) · [47-quarter machine-readable source and SQL proof](processed/2015_2026_historical_price_s09_evidence.json). This is distinct from the independently [certified historical station registry](../mimit-station-registry/CERTIFICATION.md) and the one-day 2026-11-22 current feed. Price S09 covers all 47 original first-party quarters with "+f"{n:,}"+" SQL-verified price facts, "+str(d)+" identical original duplicates, and 182 original damaged-tail observations preserved in source quarantine, not invented.")
    paragraph(price,"**Status: S04",
       "**Status: S09 · Analysis Ready for the full immutable 2015 Q1–2026 Q3 original price history.** "+f"{n:,}"+" genuine canonical price rows were verified field-by-field in disposable SQL Server 2022 across 47 complete quarters, with repeat imports adding 0 and deliberate corruption rollback verified. All **94 original TARs** (47 price + 47 registry) remain [SHA-pinned in GitHub Releases](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases). The 182 source-corrupt 2022-12-27 suffix rows are excluded from analytical SQL but retained in the unchanged archive and SHA/physical-line exception ledger; no geographic or missing-day imputation. [Full original certification](CERTIFICATION.md). **No permanent database deployment is claimed.**")
    sub(price,"The historical price series still has no certified complete-source S07–S09 import.",
       "The full 47-quarter historical price series has now passed complete genuine-original S07–S09 SQL verification; the cited two-day original SQL join remains a separate targeted cross-source check.")
    sub(price,"**This milestone verifies S04 source availability/profile only**: S05 quality decisions, S06 normalization and S07–S09 SQL/analysis certification are still pending.",
       "The older milestone was S04-only. **Subsequently all 47 original price quarters were S05/S06 analyzed and S07–S09 verified** against genuine SQL Server 2022. The corrupted 2022-12-27 suffix (182 original rows) is explicitly quarantined, not invented or silently corrected.")
    paragraph(disc,"**Current audit:**",
       "**Final historical price S09 audit:** [Complete genuine-original certification](CERTIFICATION.md) and [47-quarter SQL evidence](processed/2015_2026_historical_price_s09_evidence.json) verify all 47 original source prices quarters 2015 Q1–2026 Q3, totaling 385,935,353 original rows, "+f"{n:,}"+" SQL-verified canonical prices, "+str(d)+" identical source duplicates and 182 original corrupted-tail rows quarantined with immutable source provenance. 94 original source TARs remain SHA-256-pinned in GitHub Releases. The historical registry is independently S09 and unmatched prices are kept without future geography. No permanent DB deployment claimed.")
    sub(disc,"**S04 source profiling verified, S05–S09 pending**",
       "**Historical source data now S09 with all 47 original quarters and documented 182-row corruption exception**")
    docs[disc]+="\n## Final S09 original corruption decision\n\nFor original 2022-12-27, source physical damage begins near CSV line 91881 (NUL bytes, embedded headers, conflicting prices). All **182** subsequent lines are retained in an SHA-pinned original exception ledger, but not used as verified station fuel prices. The original TAR is unmodified. Date-only source communications (2015) retain their literal dates, with no invented hour; ISO timestamps (2022) were parsed as valid. All original commercial fuel names remain source-identical. No source gaps or unavailable per-station geography are filled.\n"
    sub(db,"**Scope:** historical station registry S09 only; separate historical station-price records remain S04.",
       "**Scope:** both the original historical station registry and the historical station-price records are now separately S09 for their respective 47 original source quarters.")
    sub(db,"**Historical station prices 2015–2026 Q3 remain S04, while the independent historical station registry is now S09**",
       "**Both historical station prices and the independent historical station registry 2015–2026 Q3 are S09**")
    sub(db,"full historic station-price S09 pending","full historical station-price S09 independently verified")
    sub(db,"complete historical station-price SQL work remains open","complete historical station-price SQL proof was subsequently completed across all 47 original quarters")
    heading="## MIMIT original historical station registry — S09 real-source SQL certification"
    sub(db,heading,
       "## MIMIT historical station prices — S09 full genuine-original SQL verification\n\n[Full historical price S09 certificate](../fuel-market/mimit-station-prices/CERTIFICATION.md) · [all 47 authentic original SQL quarter results]("+sql_run+"). "+f"{n:,}"+" original price records verified field by field in SQL Server 2022; "+str(d)+" identical original duplicates and 182 corrupted original 2022-12-27 suffix rows preserved in source audit. The all-label original S06 normalizations and S07–S08 repeat SQL imports/rollback were independently checked across 47 original quarterly archives. All tests ran on isolated ephemeral SQL Server instances, not a permanent WDS database. The 2019/2026 original price-to-registry temporal SQL joins remain separate cross-source checks; unmatched source prices retain NULL station metadata.\n\n"+heading)
    sub(er,"the historical station-price series is S04","the historical station-price series is independently S09")
    sub(er,"the separate original historical station-price series remains S04, without full-price SQL certification.",
       "the separate original historical station-price series is independently S09, with complete genuine-original 47-quarter SQL certification.")
    paragraph(er,"| \x60wds.station_fuel_prices\x60 |",
       "| \x60wds.station_fuel_prices\x60 | Station × original full commercial fuel label × service snapshot, original source/date SHA keys | **Historical MIMIT prices S09**; MIMIT current 2026-11-22 separately S09 | **Full original SQL Server 2022 verified** ([007](schema/007_station_fuel_prices.sql)) | "+f"{n:,}"+" accepted historic original price facts verified across all 47 first-party quarters, "+str(d)+" exact source duplicates and 182 quarantined corrupt original rows; repeat imports zero and rollback passed, no permanent WDS database |")
    paragraph(er,"| \x60wds.v_station_prices_with_registry\x60 |",
       "| \x60wds.v_station_prices_with_registry\x60 | Exact same-day LEFT JOIN, no future station metadata | Historical prices S09 + independent registry S09 | Original-source sampled SQL join tests ([009](schema/009_station_price_registry_view.sql)) | [137,247 real original prices on two dates, 133 unmatched preserved](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45158443326). Both underlying historical datasets independently S09 over all quarters; these two-day SQL joins do not assert 385m cross-source join SQL rows |")
    sub(er,"**No historic prices or anagrafiche have yet been loaded into SQL**. Both datasets remain **S04 (full 2019 examined, other 43 quarters pending)**.",
       "**Both historical price and registry original source datasets were subsequently tested and fully verified in isolated SQL Server 2022 CI across all 47 quarterly archives; no permanent project SQL database has been deployed**.")
    heading="## MIMIT historical station registry — real-original SQL S09"
    sub(er,heading,
       "## MIMIT original historical station prices — all 47 quarters genuine-original SQL S09\n\n[Verified full original price certificate](../fuel-market/mimit-station-prices/CERTIFICATION.md) · [real 47-quarter SQL Server CI]("+sql_run+"). "+f"{n:,}"+" genuine source prices verified row-by-row, all original commercial labels retained, "+str(d)+" byte-identical original duplicate price rows and 182 original 2022-12-27 corrupt-tail rows preserved in source quarantine. No source imputation, no borrowed future geographic data, no permanent DB claim.\n\n"+heading)
    return docs
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--repository-root",type=Path,required=True)
    p.add_argument("--evidence",type=Path,required=True)
    args=p.parse_args()
    docs=make(args.repository_root,json.loads(args.evidence.read_text(encoding="utf-8")))
    for name,content in docs.items():
        (args.repository_root/name).write_text(content,encoding="utf-8")
        print("UPDATED_MIMIT_PRICE_S09_CATALOG",name)
if __name__=="__main__":main()
