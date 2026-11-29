# Motus-E source discovery — 2026-11-29

Seven annual landing pages and their public links reviewed; inventory records publication dates and reference-period hints. Public report links I–IV, VI–VII and V executive summary, four annual infographics, 25 selected public article seeds and one supplemental Q2 2024 PDF link. The 2024/2025 full PDFs exceeded the web preview length limit; some PDF screenshot requests returned cache misses. One 2023 public summary page and four infographic previews inspected. Reviewer HTTPS download failed DNS. No verified original binary archive yet. Standard sitemap and archive discovery probes untested live. [Acquisition](acquire_motus.py), [seed manifest](source_seeds.json).

Preliminary national reference counts (not normalized observations): September 2019 10,647; December 2020 19,324; December 2021 26,024; December 2022 36,772; December 2023 50,678; December 2024 64,391; December 2025 73,047; September 2026 88,368. Sources: annual public reports/infographics and October 26 2026 press article in seed inventory. Actual publication and observation grain to verify from acquired originals.

## Owner attempt 1 / R1 correction — 2026-11-29

Owner log: SELF_TEST_PASS; first annual landing downloaded (266,108 bytes); parser failed before first PDF because valueless HTML attributes are None. No final ZIP or manifest received. R1 corrects anchor title and image alt/title, handles malformed URL parsing, and preserves collected objects in a partial ZIP on unexpected discovery errors with nonzero exit. Eight isolated parser fixtures executed locally: 8/8 PASS. Full patched downloader and checkpoint path not yet tested against live website. S03 pending; no verified acquisition claimed.
