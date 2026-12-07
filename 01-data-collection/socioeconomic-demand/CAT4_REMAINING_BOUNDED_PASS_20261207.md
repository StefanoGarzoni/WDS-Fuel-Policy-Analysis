# Cat4 — remaining canonical native gate R2 independent review (2026-12-07)

**PASS for the executed scope. M1.1 closed; S09 still 1/7.** Owner evidence WDS_CAT4_REMAINING_BOUNDED_20261207-161102-065976_EVIDENCE.zip, 385767 bytes, SHA-256 `4410bd4777e9e525baf2d7139a9cbae93bcb1c3a68c856e6dfcc35a444e473cd`. Independent CRC, 36 unique members, 35/35 output byte sizes and SHA-256, eight PASS gates, no errors. Terminal exit 0. Reviewer independently inspected all 23 scope reports and 65 batch reports: committed replay zero, physical row parity, exact stage/canonical double readback, contiguous batch ordinals, unchanged schema signature; all HICP partial-scope invisibility checks PASS. SQL execution is owner evidence, not an independent rerun.

| Scope | Numeric | Missing | Gate |
|---|---:|---:|---|
| 18 ISTAT economic flows | 4285171 | 54682 | 18 full scopes individually |
| HICP mv12r | 3315923 | 2616625 | 4 batches |
| HICP manr | 3511040 | 2659348 | 5 batches |
| HICP mmor | 3706469 | 2659319 | 5 batches |
| HICP midx | 7699058 | 2893942 | 8 batches |
| HICP minr | 22578262 | 14603358 | 25 batches |
| Total | 45095923 | 25487274 | 65 batches |

229181 native series. Alongside previous seven-scope proof, 30/30 native statistical scopes have canonical coverage, 47522741 numeric and 27360381 missing positions. HICP simultaneous persistence not proved; final integrated build remains mandatory.

Independent recomputation from all seven SQL comparison extracts: GDP 12969 common keys, all numeric equal, 12615 exact payloads; four HICP comparisons exactly reproduced (1440/1392/1436/1348 common numeric), 75/68/78/28 study-window differences respectively. No splice across classifications or rates, no automatic merger of GDP source scopes. Preserve source-specific metadata and editions.

Historical inventory: 113 workbooks, 526 sheets, 368779 nonempty physical cells, 79758 selected positions in 70 sheets. Unselected 289021 includes labels/axes and other measures, not a missing fact count. Residual acquisition: 137 objects from 149 OK receipts, 16 failed receipts; 81 selected published, 8 earlier S03 support objects, 9 ANAS and 2 CNIT rights holds, 37 other objects. Frozen oil originals separate. Owner previous numbered evidence archival at 5b6a8710ca72cb7ee1db80580e8fcac5b2e41738 independently verified directory entry blob 689c2eebfcd97d6f05dee595fc963bcec189567d, 15251 bytes. Current evidence original archival pending next owner review. Main unchanged at 2083a2ab1ef28c2cb18389fa78153bd759888a25. Do not repeat this gate without a material code or input change. Next [M1.2 targeted material review](CAT4_MATERIAL_REVIEW_20261207.md).
