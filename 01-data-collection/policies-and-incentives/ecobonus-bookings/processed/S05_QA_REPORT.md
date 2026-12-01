# S05 Quality report — ecobonus-bookings (2026-12-01)

Run: `python test_ecobonus_bookings.py --report` ([result](S05_QA_REPORT.json): 8 tests pass, 79 rows).

| Check | Result |
| --- | --- |
| Raw files match the [manifest](../raw/SNAPSHOT_MANIFEST.csv) SHA-256; rebuild is byte-identical | Pass |
| Natural key unique over 79 rows; counts non-negative | Pass |
| Headline: active + completed = total (9,314 + 10,253 = 19,567); both printed percentages agree to one decimal | Pass |
| Two vehicle groups sum to the total; L1-L7 and N1-N2 sum to their groups | Pass |
| 20 regions: active + completed = total on each row; each of the three columns sums to the headline | Pass |
| Retrofit: active + completed = 9,637; LPG + methane = 9,637 | Pass |
| Retrofit date and funding year left empty; other rows dated as established | Pass |

- **Transcription:** typed by an AI agent. Every vehicle and retrofit count takes part in a sum check, so a single mistyped count would break one; compensating errors and wrong labels would not necessarily be detected. No independent human review.
- **Cross-source:** done at S08 against [ev-incentives](../../ev-incentives/README.md). No independent source of these counts was acquired.
- **Gaps:** one point in time, no history; see [DISCREPANCIES.md](../DISCREPANCIES.md). Outlier analysis over time is not possible with a single snapshot.
