# Motus-E gap recovery

[Dataset](../README.md) · [Source seeds](../source_seeds.json) · [Discrepancies](../DISCREPANCIES.md).

Discovery baseline: seven annual editions; first September 2019, irregular 2020 snapshots, then quarterly updates through at least September 2026. Actual coverage by date, metric and territory unknown until original bytes are verified. Public market/press pages and infographics can supply gaps; paid 2023 full report and purchased XLS not acquired without authorization.

After acquisition: verify manifest and source signatures; enumerate annual/quarterly reference periods and publication dates; inventory numerical tables, figures and text; compare overlapping vintages and regional sums; distinguish explicitly missing from unreported. Prioritize public primary publications for missing quarters, regional counts, motorway and activation series. Do not convert map colors into exact counts or infer unavailable history. EAFO and upcoming Eurostat remain separately sourced cross-checks, not substitutions. No acquisition before September 2019 inferred from report title.

## R2 targeted linked assets

[recover_motus_assets.py](recover_motus_assets.py) pins the verified R1 ZIP; inspects actual HTML `href`, `src`, `data-orig-src`, `data-src`, `data-lazy-src` for named statistical assets, excludes already acquired URLs and the two known PDF 404s. Offline plan PASS: 58 missing URLs, 2 historical XLSX (prioritized) and 56 PNG. Reuses R1 serial HTTPS downloader with minimum 3-second delay, Retry-After and persistent-429 stop. No new package needed. Run `python gap-recovery/recover_motus_assets.py --base <R1.zip> --out <new-directory> --delay 4`. `--plan-only` prints exact URLs and parent pages without web requests. Live R2 pending; missing other formats or newer public evidence not ruled out. After R2, review early irregular dates, all public quantitative figures and conflicts before SQL mapping.
