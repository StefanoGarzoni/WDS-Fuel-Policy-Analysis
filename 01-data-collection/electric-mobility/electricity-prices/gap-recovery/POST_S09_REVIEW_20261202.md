# Eurostat electricity prices — post-S09 P01–P04 checkpoint (2026-12-02)

[Baseline certificate](../CERTIFICATION.md) · [Direct raw snapshot audit](post_s09_audit.json) · [Consolidated acquisition runner](collect_post_s09.py) · [Project protocol](../../../POST_S09_RECOVERY.md).

## P01 — Raw snapshot audit

Independent complete TSV census from Git blob `4e0668d2d1066b0dc9ef92f673810ec866d78ca4`, exact original dimensions/periods.

| Check | Result |
| --- | ---: |
| Series / physical cells | 3,105 / 239,085 |
| Numeric / missing | 83,925 / 155,160 |
| Duplicate series or malformed cells | 0 |
| Negative / zero values | 102 / 0 |
| Focus: IT, DE, FR, ES x five modern bands x three tax bases, EUR | 60 series |
| Focus 2019-S1–2026-S1 | 900/900 numeric |
| Modern 2007-S2–2026-S1 gaps in those same 60 series | 40 (all IT) |

The 40 explicit missing values are the five Italian bands in 2007-S2 (all three tax bases = 15) and five bands X_TAX for 2008-S1 through 2010-S1 (25). All four countries complete in the study period; do not treat rectangular pre-methodology nulls as missing actual observations or historical standard-consumer bands as modern equivalents. Preserve original negative values/flags. Historical IT/DC-like standard consumer 3,500 kWh and DE/FR/ES series are present from 1991, but not a spliceable modern band. Detailed inventory retained in audit.

## P02/P03 — Bounded recovery and useful additions

Eurostat [metadata](https://ec.europa.eu/eurostat/cache/metadata/en/nrg_prc_e_sims.htm) explicitly says available pre-2007 prices were added to the main datasets and mentions historical annexes. Probe legacy `nrg_pc_204_h`, `nrg_pc_205_h` and linked official historical annexes in the same acquisition; compare exact dimensions/period/values before adding. A 2009 published Eurostat household comparison (Data in Focus 25/2009, [archived copy](https://edz.bib.uni-mannheim.de/edz/pdf/eurostat/09/KS-QA-09-025-EN.PDF)) also shows Italy 2007-S2 absent for the published medium household band. This supports a source-availability limitation, not universal proof for all bands/tax bases. No expensive search through scattered historical prose for the 2008–2010 X_TAX gaps unless a compatible structured official source emerges. No filling with different tariffs, interpolation or historical reclassification.

| Official target | Why selected |
| --- | --- |
| [nrg_pc_204](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204/default/table?lang=en) | Refresh once, detect real revisions/new values; retain original vintage. Latest verified semester 2026-S1. |
| [nrg_pc_204_c](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204_c/) | Annual household price components (2017–2025 per official browser): separate energy, network, taxes, VAT, and specific levies; relevant to policy and home charging. |
| [nrg_pc_205](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_205/) | Non-household prices by consumption band/tax basis: complementary business/fleet/charging-operator cost proxy, not actual charger acquisition costs. |
| [nrg_pc_205_c](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_205_c/) | Annual non-household component decomposition; policy/network cost analysis, with source-defined tax recoverability. |
| Legacy 204_h / 205_h and official historical annexes | Check source conservation and genuinely new authentic historic periods; do not duplicate already merged legacy data. |

Official [release metadata](https://ec.europa.eu/eurostat/cache/metadata/en/nrg_prc_e_sims.htm) indicates end-April/end-October semester publication; 2026-S2 is not expected by 2026-12-02. Do not invent observations before the source's availability. Other official series [nrg_pc_204_v](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204_v/), [nrg_pc_205_v](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_205_v/) (consumption weights/volumes) and [nrg_pc_206](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_206/) (network transmission/distribution allocation) are deferred: no EV-specific consumption and no immediate need to reweight already reported aggregate prices or split total network costs; revisit if analysis requires those decompositions. HICP and alternative country tariff proxies are different measures; not substitutes for missing Eurostat cells. No full independent historic annex comparison yet.

## P04 acquisition gate

One standard-library Python collector, full unfiltered original datasets, TSV gzip primary + JSON-stat fallback on current series; source metadata and relevant official annex links, explicit failure/429 stop, per-object SHA-256, CRC. Avoid storing new identical household payloads (compare decompressed bytes, retain request evidence). Fixture self-test PASS with exact Git blob `1c3b5272aae83e5b6452f6262085564d1c5b3af2`, SHA-256 `5f877773d836f554db0a82beade83331dc7caf517441442d7043075f4e444e85`. Direct network attempt in reviewer environment failed DNS. Owner acquisition and actual payload checks pending; no fresh original or SQL claim. Inspect actual dimensions before extending ER: 030/031 preserve household baseline; non-household consumer category and annual price-component dimension must remain distinct, separate source IDs and frequency/units, no misleading household view pollution. No DDL change before source review. One cumulative real SQL test after all selected additions.
