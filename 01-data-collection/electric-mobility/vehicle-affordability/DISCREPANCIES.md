# Discrepancy Register — IEA Vehicle Affordability

**S03 acquisition and native profiling checkpoint; semantic QA pending.** [Acquisition evidence](processed/acquisition_checkpoint.json).

| Issue | Finding | Decision |
| --- | --- | --- |
| AFF-01 | No direct chart CSV downloads; 33 HTML pages acquired | Native embedded attributes recovered: 29 CSV matrices, four options-only charts, one mixed chart. Keep original HTML and exact attribute tokens; no fabricated original CSV download. |
| AFF-02 | Chart matrices/options may have mixed units, duplicate labels, ragged rows, missing entries, compound points and projections | Preserve coordinates and original options; do not infer units or periods from titles alone. Separate semantic QA before SQL. |
| AFF-03 | Core 2020 prices absent; national coverage varies | Preserve original gaps; complementary aggregate charts are not direct country-price substitutes. |
| AFF-04 | API-only price-sales records and missing geography | Preserve original tokens and blank geography, distinguish price sample from national registrations; quantify and validate in S04. |
| AFF-05 | Acquired PDFs and chart payloads not yet fully normalized; rights vary by product and third-party inputs | Retain local originals, document durable storage and complete source inventory; no complete historical or blanket redistribution claim. |
