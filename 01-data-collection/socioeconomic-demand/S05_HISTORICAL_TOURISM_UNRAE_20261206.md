# Category 4 — historical tourism and UNRAE/MASE reconciliation (2026-12-06)

**Status:** S05 selected historical tourism normalization PASS and bounded cross-category diagnostic PASS. No new S09, real SQL, or numbered migration. Main checked c1e7e1ee0607fbae1901d8ba59e99ad0962fb431.

## Historical tourism

[prepare_historical_tourism.py](prepare_historical_tourism.py), Git blob 1fb2a338e5e5a71f8d8b0bf5124dd6e0bc6a69d7, SHA256 e474ec56752b418d6cb51c0a0e35e85341fdf885d0b62c6aa423e4ce79c12089. Actual two local executions on pinned S05 owner evidence SHA 87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda. Byte-identical gzip export SHA 03e629be0635ccc5d9d675255c477d7784c01c00046260c0b9166ac823af7b93 and [QA](historical_tourism_qa.json) SHA bcbc8864668f6194135c2c033a93500983e79a438f1b8215b90574fa5fb0fa3d. Every output row exactly serialized/read back; unique physical coordinates. Original BIFF8 decode was performed by owner in preceding gate, not rerun here.

2009/2010 Tav2.1: 234 annual type/residence/measure cells. Tav2.2: 702 national month/annual/type/residence cells. Three measures arrivals, nights, mean stay, no sum of mean stay. 54 annual cross-table equal, 36 additive monthly-sum checks equal, zero discordant. Do not copy annual totals as new independent facts; retain both source references. Native labels retained; no implicit equivalence with current SDMX or other historical workbooks.

Historical editorial workbook storie-dati-turismo.xlsx sheet 1 (SHA 8e6e5609febe1a21344e550f06e9066b0d2783ac853f765d960dd08114cf83e9): 238 numeric positions, 68 absent positions on 1924–2025 axis. Original PDF page 1 SHA e52877d486dc62d8089bab2d59668a87867f887f4f3e96c8a4f7594a4c5c9421, publication 17 July 2026, explicitly describes hotel nights ~32 million in 1924, ~288 million in 2025, and comparable total 481 million in 2025 (footnote 1). Workbook anchors 32503, 288182, 481102 demonstrate workbook thousand-night scale versus displayed million-night scale; interpret *1000 as count in analytical export, retain exact native value/number format/binary64 and the conversion as derived, not additional precision claim. Foreign share in percent unchanged. 1939–1955 all blank, total accommodation absent before 1958. Coverage flags in source footnote: hotel only until 1957; 1987 exclusions, 1996 agritourism inclusion, 1999 B&B inclusion; 2025 comparable total excludes non-business private accommodation. Never equate 481m to expanded 535m total. No imputed blank or automatic time splice. Preserve pre-1970 source evidence.

Replay:
```sh
python prepare_historical_tourism.py --evidence WDS_CAT4_S05_20261206-104802_EVIDENCE.zip --out historical_tourism
```
Other historical tables/figures, especially regional detail and origin-country matrices, remain to review; no claim of complete historical source selection.

## UNRAE/MASE overlap

Actual reviewer comparison using frozen [UNRAE R6 cells](../electric-mobility/italy-registrations/gap-recovery/recovery_20261130/r6/unrae_r6_cells.csv) Git blob e78839d8eec519ee8598225cf8a1b24f21e1c52f and MASE R4 primary archive SHA ee0ff0e7a109b1c9b71f9de84146fcc0dd39478a90b85f227ca07b0ee571a996. Actual local aggregation of core_monthly.csv SHA 5bab254b36c5f50f153e8ccb9f55aa7309a66bcc118672431b1f0421119917c2; 864 monthly cells, three products, 2002–2025. Actual remote CSV read and comparison in JS with the locally calculated annual integer totals; all 114 selected source cell IDs unique, Italy national full-year as-reported scope. Compare Diesel to diesel_motors, Benzina to petrol_auto_total; 92 quantities exact, 22 growth values compared at printed one-decimal precision using half-away rounding of ratio of annual sums. 76/92 quantities equal, 16 different; 15/22 growth equal, 7 different. [Per-cell report](unrae_mase_overlap_qa.json) preserves all source cell IDs, source snapshot SHA, edition, original token, annual aggregates and comparison years. No causal inference that every difference is a revision. No source modification, no derived growth inserted as original fact.

Candidate analytical rule: use certified MASE for quantity/derived change in the fuel-demand analysis; UNRAE reported observations remain in their certified existing source as contextual evidence, not copied into Category 4 or summed with MASE. Mapping is diagnostic on reviewed annual labels and periods, not proof of exact source semantics beyond them. Do not retrospectively modify Category 3 certified facts. [Replay script](compare_unrae_mase.py) staged (Python implementation not yet executed end-to-end here; original comparison actually executed using the two environments as above). Replay with exact Git blob bytes, avoiding working-tree CRLF:
```sh
python compare_unrae_mase.py --mase WDS_MASE_PRIMARY_CANDIDATE_R4.zip --unrae unrae_r6_cells.csv --qa unrae_mase_overlap_qa.json
```
Remaining: broader document selection, filtered rights-approved source publication, physical schema and SQL gate. Category remains 1/7 S09.