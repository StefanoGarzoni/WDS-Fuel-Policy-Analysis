# R4 independent audit and primary S06 candidate (2026-12-03)

## Frozen evidence
Owner R4 PASS, SHA-256 `abeed3cb1a15000ce21b0729320a39fe269fa4650e4b813afc7b665f0d3abe55`; R3 `d36b46e47f66619f893c2e9f4ccd3147c292f65ee0005f292e983153e3c9caab`. Reviewer actual CRC, 718 URL receipts, 715 unique originals / 64,809,924 bytes, 715/715 profiles, 120,649 native rows, 1,764,141 positions, exact profile counts and native digest PASS. All 34 R4 candidates acquired, three real reference pages verified. No SQL yet.

Canonical original package contains 712 SISEN originals / 715 URLs plus indexes, references, native rows and profiles; 119,936 rows / 1,763,428 positions. Three external PDFs excluded from redistribution pending rights review, with exact original URL/size/SHA receipts retained in the package manifest; no external full text or derived fact imported in this candidate. SISEN general CC-BY 4.0 unless otherwise indicated, open-data IODL 2.0; source attribution and exceptions preserved. BEN source originals included for review, not assumed equivalent to petroleum deliveries.

## Primary normalization and duplicate-safe candidate

496 original workbooks, 956 sheets: 26 annual (24 own-year + 2 comparison), Tab.9 334, Tab.10 311, Tab.11 285. Native scope, physical coordinates, report status, source units and original tokens preserved. 980,502 positions: 956,170 numeric, 24,328 blank, 4 nonnumeric errors. All three primary annual series (petrol auto total, diesel motors, LPG autotrazione) complete 2002–2025: 864 monthly core rows; 72 comparison cells coincide, 78 monthly-vs-annual arithmetic checks exactly zero. The core CSV is a derived projection, not a second fact table. Tab.9 monthly 2014–2025 complete, 2026 Jan–Sep; Tab.10 monthly 2015–2025 complete, 2026 Jan–Sep; Tab.11 monthly 2016–2025 except July 2023, 2026 Jan–Sep. Older aggregate-only sheets remain separate. The 112 province code/name pairs include historical territories and are not an assertion of 112 current provinces.

Exact native-scope collapse: 892,140 observation keys, 893,159 distinct value/state candidates (870,501 numeric; 22,654 blank; 4 error), 980,502 evidence links, 87,343 repeated representations. 995 keys with differing numeric values and 24 mixed-state keys remain to reconcile. Decimal text retained; no arbitrary rounding of binary-derived precision or selection of latest vintage. January monthly and YTD representation kept distinct in native grain; analytical view must not double count. Totals and components, national/region/province and differing report families are not interchangeable. No publication date inferred from reference period, workbook timestamp or retrieval time.

## Dispositions and next work
- 2026 definitive placeholder excluded; 2026 preliminary actual observations separate.
- May/July 2023 Tab.11 byte alias contains internal May date; July missing, never imputed. 2025 same-period aliases stored once.
- 2022 own-year workbook lacks printed unit header; thousand-tonne basis corroborated by the 2023 workbook comparison sheet. 1,978 matched 2021/22 physical-position keys, 13 differences all 2022 row35 lubricants; preserve both versions. Unit basis explicit in evidence.
- 2014 unlabelled row9 contains two numeric positions R9C18=123 and R9C24=108; quarantine, no inferred category.
- 2024 FLUIDO 3/5 cumulative August–November cells contain #VALUE!; preserve original error token, no fabricated replacement.
- 216 canonical original objects still pending selected normalization/disposition (192 legacy HTML, 22 BEN PDFs, one BEN XLSB, one test placeholder; 712 excluded sheet/page groups including the placeholder). Historical MASE/UNEM/ISTAT candidates outside SISEN require rights and measure review. Reconcile all material gaps/overlaps before one cumulative real SQL handoff; avoid repeated micro-gates. The native source archive is not the final S09 release.

## Reproduction and publication

```powershell
python normalize_mase_primary.py --source-package WDS_MASE_SISEN_ORIGINALS_R4.zip --out primary
python deduplicate_primary_mase.py --primary primary --out candidate
```

Python 3.11 standard library for both. [build_sisen_archive.py](build_sisen_archive.py) preserves canonical original package from exact R3/R4 evidence when available. Normalization reproduced exactly from owner native export and canonical package: primary CSV SHA `2518889fe0c4b72032d38c7105633149639dba7afa05c0e2c75a91f9b6ea8c72`, core CSV `5bab254b36c5f50f153e8ccb9f55aa7309a66bcc118672431b1f0421119917c2`. Candidate and evidence SHA pinned in [publication manifest](primary_r4_artifacts.json). Full raw-to-native replay of XLS files on reviewer environment unavailable; owner R4 profile and exact native reconciliation passed. Candidate dedup performed in memory after disk-index approach timed out; physical evidence uniqueness checked. Both packages locally created and CRC verified. Binary release upload and independent retrieval pending owner; no release availability claimed before proof.

## ER logical design
Reuse source registry and snapshots (001); source ID unchanged. Propose `wds.fuel_demand` (value/state candidates by source-native scope) and `wds.fuel_demand_evidence` (physical snapshot/sheet/row/column to candidate with original token, status and unit evidence). Observation key is SHA-256 of source ID plus family, interval, grain, geo level/code/name, product code/label, channel, unit; value ID additionally includes state and exact Decimal text. Different values for same key remain candidates, not an automatic revision selection. Shared source registry and snapshots referenced with composite FKs. Core analysis view projected from candidates/evidence, not a duplicated SQL table. Existing UNRAE 035/036 and Eurostat 017/018 reused as comparison/control sources, never copied as MASE facts. No migration number reserved before final legacy review and main reconciliation; no existing DDL changed. Main verified at d2d2791, B03C, ER blob unchanged from baseline c643e4a.
