# Motus-E gap recovery

[Dataset](../README.md) · [Source seeds](../source_seeds.json) · [Discrepancies](../DISCREPANCIES.md).

Discovery baseline: seven annual editions; first September 2019, irregular 2020 snapshots, then quarterly updates through at least September 2026. Actual coverage by date, metric and territory unknown until original bytes are verified. Public market/press pages and infographics can supply gaps; paid 2023 full report and purchased XLS not acquired without authorization.

After acquisition: verify manifest and source signatures; enumerate annual/quarterly reference periods and publication dates; inventory numerical tables, figures and text; compare overlapping vintages and regional sums; distinguish explicitly missing from unreported. Prioritize public primary publications for missing quarters, regional counts, motorway and activation series. Do not convert map colors into exact counts or infer unavailable history. EAFO and upcoming Eurostat remain separately sourced cross-checks, not substitutions. No acquisition before September 2019 inferred from report title.

## R2 targeted linked assets

[recover_motus_assets.py](recover_motus_assets.py) pins the verified R1 ZIP; inspects actual HTML `href`, `src`, `data-orig-src`, `data-src`, `data-lazy-src` for named statistical assets, excludes already acquired URLs and the two known PDF 404s. Offline plan PASS: 58 missing URLs, 2 historical XLSX (prioritized) and 56 PNG. Reuses R1 serial HTTPS downloader with minimum 3-second delay, Retry-After and persistent-429 stop. No new package needed. Run `python gap-recovery/recover_motus_assets.py --base <R1.zip> --out <new-directory> --delay 4`. `--plan-only` prints exact URLs and parent pages without web requests. Live R2 58/58 PASS; missing other formats or newer public evidence not ruled out. After R2, review early irregular dates, all public quantitative figures and conflicts before SQL mapping.

## R2 result and remaining boundaries

All targeted linked assets recovered. Two prior 404s remain; forecast study outside selected historical scope. Fifth-edition full 2023 report/paywalled XLS not acquired. Public 2023 summary includes only selected explicit regional counts; no estimate from color map. Original figures, additional city/province tables and ancillary PDF/prose statistics retained in the two ZIPs; not all are semantically mapped in S06 candidate. No new original downloads required for this defined scope; revisit missing coverage only with verified new source evidence. [Normalization](../NORMALIZATION_REVIEW.md).

**S09 closure:** [certificate](../CERTIFICATION.md) covers the acquired selected quantitative subset. Historical publication-date gaps, full paid 2023 report, unmapped material and non-comparable scopes remain explicit. No second source retrieval claimed.

## Prioritized recovery checkpoint — 2026-12-01

Certified export reviewed directly (1,657 positions; 1,627 numeric). National installed point and station counts have every quarterly reference label from 2020-09 through 2026-09 (25 quarters); early dates remain irregular/ambiguous. No new historical national quarterly gap identified inside that interval. Prioritize complementary territorial series after 2022-06, installed versus active and consistent power classes, rather than duplicating national totals or chasing ancillary prose. Public-only acquisition; retain paid/404 and unverified dates as explicit limits. Reuse 326 existing distinct source objects; review source-backed tables in batches and combine SQL testing with other compatible additions. No new observations, source retrieval or certification claimed by this checkpoint.

**P01–P04:** [Consolidated post-S09 review](POST_S09_REVIEW_20261201.md). 23 targets, 20 pinned original sources and three new public leads; one acquisition package pending. No new SQL or certification.

**P05 candidate:** [192 selected additions](POST_S09_CANDIDATE_20261201.md). 23/23 acquisitions verified, two deterministic replays, five negative tests and lineage/reconstruction fixtures PASS. One cumulative SQL gate pending; no further marginal source search intended.

**P07 closed:** [additive S09 certificate](CERTIFICATION_POST_S09.md); 192 positions, 1,849 cumulative. Two independent fresh replays and final real SQL PASS. Material limits retained, no further marginal acquisition intended.
