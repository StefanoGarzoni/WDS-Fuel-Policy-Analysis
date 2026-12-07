# Gap recovery S05 quality report (2026-12-03)

Run: `python test_gap_recovery.py --report` ([result](GR_S05_QA_REPORT.json): 9 tests pass, 34 rows). The v1 suite `python test_ecobonus_bookings.py` still passes (8 tests).

| Check | Result |
| --- | --- |
| v1 certified artifacts byte-identical (8 SHA-256 values) | Pass |
| Raw files match the manifest; CSV and loader rebuild byte-identical | Pass |
| Each `source_text` occurs verbatim in the archived page; the printed token is in it and parses to the stored value; the approximation word precedes the figure | Pass (34 of 34) |
| Natural key and `observation_id` unique; units in domain; percentages <= 100; reference date null exactly when `NOT_STATED` | Pass |
| R1 retrofit: 1.712 + 7 = 1.719 and 684.800 + 5.600 = 690.400; electric 61,7% + 38,3% = 100; taxi 152 electric <= 155 | Pass |
| Cross-source: retrofit value = bookings x DPCM 20 May 2024 grant (ev-incentives T089 400 EUR, T090 800 EUR): 1.712 x 400 = 684.800; 7 x 800 = 5.600 | Pass |
| R1 against R2: 25.273 > "oltre 25.000". "oltre 200" and "quasi 230" milioni bound the electric allocation, and 180 M (ev-incentives F045) + 49.986.005,71 (P1 Residuo M1 2023 [0-20]) = 229.986.005,71 lies between them | Pass; a plausibility check only, nothing derived is stored |
| P1 against ev-incentives (P1 not loaded) | 2022: total = F035 base; lines = base x share to the cent. 2023: lines equal F037-F039, F041, F042 and F044 after adding back the reserves. **EBB-010**: the L line is 0,01 EUR lower; line (g) 49.993.542,50 is missing, and that is exactly the gap between the DPCM base and the P1 total |
| `corrections.json` empty | Pass |

**Not checkable:**
- R1's 61%: the denominator is not printed.
- R1's 44% and most shares: the base population is not always explicit (flagged).
- Outliers over time: two dates only.

**Transcription:** typed by an AI agent and checked against the archived text by the fragment test. No independent human review.
