# UNRAE R7 — regional CO2 and national emission-band distributions (2026-11-30)

**S06 selected candidate; real SQL and owner candidate publication pending.** [Current S09 R6](CERTIFICATION_R6.md) · [Frozen contract](recovery_20261130/r7_contract.json) · [Baseline originals](../processed/github_archive_manifest.json).

## Source and scope

Reused six exact PDF members of the 196,110,552-byte baseline Release asset 811775968. Reviewer used the hash-pinned seven-PDF textless review transport, checked source member SHA-256, inspected page renders and read native PDF words. All six selected members independently match the baseline snapshot metadata in Git. No new original, publication date, or source snapshot.

| Edition | PDF hash prefix | PDF page | Printed regional years | Regional positions | Band positions |
| --- | --- | ---: | --- | ---: | ---: |
| 2013 | 814d97e1 | 51 | 2006–2013 | 168 | 0 |
| 2014 | 65324173 | 55 | 2006–2014 | 189 | 0 |
| 2015 | 8bda8803 | 59 | 2006–2015 | 210 | 0 |
| 2016 | 9be6eb92 | 59 | 2007–2016 | 210 | 0 |
| 2020 | ba984017 | 59 | 2011–2020 | 210 | 200 |
| 2025 | 81c153ba | 57 | 2016–2025 | 210 | 220 |
| Total | Six existing PDFs | Six pages | | 1,197 | 420 |

Regional tables contain 20 regions and Italia weighted means, not population emissions or fleet totals. Keep literal region labels and separate report editions. Use g/km convention of the publication; no inferred measurement protocol for unstarred years. 2025 Book explicitly marks 2020–2025 as WLTP. No splicing or unweighted averaging of regional means.

2020 Book count/share headings disagree for three bands (61–90 versus 61–70, 91–110 versus 71–95, 111–160 versus 96–160). Preserve both labels and distinct metrics; same-label reconciliation only. 2025 Book has a visually confirmed original blank 2019 count for 1–20, overlapping <=60 subtotal and N.D.** (WLTP unavailable as printed). No imputation or assumption that bands equal powertrain categories. Six regional tables and four band tables.

## Offline QA and pending real integration

1,617 unique physical positions, 1,616 numeric and one blank. 1,616 exact coordinate/token readbacks from sorted native words; two deterministic replays, three byte-identical exports. 20 national present-value sum checks, ten <=60 subtotal checks, zero residual (including partial sums with one blank); 179 matching-label share checks within displayed rounding. 240 regional revision groups, separated by protocol-class. Three negative export hash checks passed; all three handoff scripts compile. New R7 preflight passed an offline fixture with real R7 exports and simulated prior groups, **not** a fresh complete baseline replay. Previous normalizer source inspection found no new table-key strings in baseline/R3–R6; actual combined key and lineage tests are mandatory on owner checkout. No new schema: 035/036 and common provenance reused. Expected combined 60,311 facts / 211 snapshots, 18 load groups, exact readback twice and zero repeat inserts, unchanged 464 original view rows, 40 Ember / 80 MASE pairs, 40 MIT / 51 R6 / 211 R7 grouped technical checksums and negative mutation rollback.

Owner handoff retrieves the exact original base Release from GitHub, regenerates frozen exports, runs SQL Server in an isolated container and publishes scripts, exact handoff, data and evidence on a candidate branch only on PASS. Full SQL and full original baseline normalization remain pending. The separate pinned R3 review archive is requested as reviewer transport after SQL because prior attached ZIP bytes could not be materialized from Library; original archive already retained in GitHub.

## Further recovery

No historic monthly gap closed. 223 acquired PDFs / 3,719 pages, 211 contributors, 12 unused PDFs, nine missing powertrain observation months, 21 unresolved publication hints, 25 unverified contributing publication dates, 28 topic-screened textless pages and additional tables remain open. European country-specific CO2/fuel tables are distinct from Italy: 035 currently constrains geo='IT'; do not encode foreign facts as Italian. Other segment tables with source precision exceeding decimal(19,4) need separate compatibility review before extraction. No complete source or integrated database claim.
