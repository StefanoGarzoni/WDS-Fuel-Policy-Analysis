# Motus-E source discovery — 2026-11-29

Seven annual landing pages and their public links reviewed; inventory records publication dates and reference-period hints. Public report links I–IV, VI–VII and V executive summary, four annual infographics, 25 selected public article seeds and one supplemental Q2 2024 PDF link. The 2024/2025 full PDFs exceeded the web preview length limit; some PDF screenshot requests returned cache misses. One 2023 public summary page and four infographic previews inspected. Reviewer HTTPS download failed DNS. No verified original binary archive yet. Standard sitemap and archive discovery probes untested live. [Acquisition](acquire_motus.py), [seed manifest](source_seeds.json).

Preliminary national reference counts (not normalized observations): September 2019 10,647; December 2020 19,324; December 2021 26,024; December 2022 36,772; December 2023 50,678; December 2024 64,391; December 2025 73,047; September 2026 88,368. Sources: annual public reports/infographics and October 26 2026 press article in seed inventory. Actual publication and observation grain to verify from acquired originals.

## Owner attempt 1 / R1 correction — 2026-11-29

Owner log: SELF_TEST_PASS; first annual landing downloaded (266,108 bytes); parser failed before first PDF because valueless HTML attributes are None. No final ZIP or manifest received. R1 corrects anchor title and image alt/title, handles malformed URL parsing, and preserves collected objects in a partial ZIP on unexpected discovery errors with nonzero exit. Eight isolated parser fixtures executed locally: 8/8 PASS. Full patched downloader and checkpoint path not yet tested against live website. S03 pending; no verified acquisition claimed.

## R1 successful capture (2026-11-29)

`WDS_MOTUS_20261129_151412.zip` (183,213,452 bytes), SHA-256 `a047561053e94895a1ae8ac75fe2e363351103a03bfe46676c8befbf19229e76`: archive CRC PASS, 301/301 reference SHA/size PASS, 294 unique objects. 7 annual landings, 142 articles, 45 indexes, 10 sitemaps, robots.txt, 96 assets (9 PDF, 16 XLSX, 71 images). All 12 seed assets acquired. Two explicit 404s: obsolete March 2020 report link (alternative acquired) and 2030 scenario report. Four unacquired article URLs differ only by trailing slash from captured URLs. Initial scanner missed lazy-loaded chart images and historical workbook links. Offline R2 plan verified 58 additional URLs (56 PNG, 2 XLSX), from actual captured HTML. No repeated full download. [Profile](PROFILE_REVIEW.md) · [R2](gap-recovery/README.md).

## R2 — verified recovery and selected extraction

`WDS_MOTUS_RECOVERY_20261129_160229.zip` SHA-256 `f68b7a85943ee67a1dd23ba0ff035d1521b75323b3c909ded0d8fe486ea10bea`: 58/58 references (2 XLSX, 56 PNG), zero failures, CRC and hashes PASS; 32 new distinct objects. Combined 359 references / 326 distinct hashes (12 workbook, 101 image, 9 PDF). 127 image occurrences, identical bytes across months retained as aliases rather than additional observations. Both original archives verified twice during full normalization. See [normalization](NORMALIZATION_REVIEW.md).

Final S09 review: both original ZIPs, 359 references and all five normalized exports reverified in full replay. No further web retrieval or rights review claimed. [Certificate](CERTIFICATION.md).
