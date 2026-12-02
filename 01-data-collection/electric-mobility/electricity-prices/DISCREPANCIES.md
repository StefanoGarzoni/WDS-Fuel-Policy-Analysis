# Discrepancy Register — electricity-prices

**Reviewed 2026-11-26.** No source-value corrections; all original cells conserved.

| ID | Finding | Decision |
| --- | --- | --- |
| ELEC-001 | Historical standard-consumer codes and methodology change in 2007 | Preserve original codes; analytical view restricted to modern bands and 2007-S2 onward. [Metadata](https://ec.europa.eu/eurostat/cache/metadata/en/nrg_prc_e_sims.htm) |
| ELEC-002 | 1985-S1–2026-S1, 77 period columns; earlier years have only S1; no full country coverage implied | All original columns retained, no pre-source imputation. [October 2026 navigation change](https://ec.europa.eu/eurostat/databrowser-backend/api/public/explanatory-notes/get/Info_note_NRG_20260917.pdf) no longer lists `nrg_pc_204_h` in the new tree. Former file/metadata annex not independently reconciled; S09 scope is the acquired `nrg_pc_204` snapshot only. |
| ELEC-003 | 155,160 explicit missing cells; EUR/NAC/PPS and I_TAX/X_TAX/X_VAT differ | Preserve original token, nullable numeric, dimensions and flags; no conversion to zero or currency equivalence. |
| ELEC-004 | 102 negative numeric cells (NL 96, CZ 6); no zero values | Retain exact observations; no invented explanation at cell level. Eurostat [price statistics](https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Electricity_price_statistics) discuss subsidies and tax effects. |
| ELEC-005 | Flags p=1,310, e=1,185, d=135 | Preserve all flags; analysis must respect provisional, estimated and definition-difference markers. |
| ELEC-006 | Historical first-publication times unknown | No retrospective same-semester join used as a prospective feature without publication-vintage evidence. |

[Full QA](processed/source_quality.json) · [Certificate](CERTIFICATION.md).

| ELEC-007 | Direct raw audit: 60 focus series, 900/900 study-period cells, 40 earlier Italian modern-band nulls (2007-S2 and X_TAX through 2010-S1) | [Post-S09 audit](gap-recovery/POST_S09_REVIEW_20261202.md). Probe official merged historic annexes; preserve absent source values and distinct methodology; no substitute tariffs. |
| ELEC-008 | Complementary household/non-household price components and non-household prices identified | [One acquisition batch](gap-recovery/POST_S09_REVIEW_20261202.md); preserve consumer type, tax, frequency, scope; no new DDL until actual payload review. |

ELEC-007/008 update: two legacy APIs 404; methodology HTML includes two historical `.gz` links missed by extension filter. Targeted retry pending. Three complementary datasets normalized; 3 missing DE high-band semester values, DE VAT 2017/18 missing, source-specific zeros/negatives and flags retained. [Evidence](gap-recovery/COMPLEMENTARY_CANDIDATE_20261202.md).

ELEC-007/008: historical annexes both recovered (133,800 cells); preserve legacy codes/currencies, retired geos and variant scope. Non-household diagnostic 13,608 exact matches, 14,646 absent corresponding numeric values, 3,654 variants; not an automatic merge. Household comparison pending owner replay. Modern IT gaps and other source limits retained. [Final candidate](gap-recovery/FINAL_CANDIDATE_20261202.md).

ELEC-007/008 final disposition: both historical annexes and three complementary datasets S09. 29,907 diagnostic exact matches; 23,673 absent corresponding numeric and 3,654 unmatched variants; no differing matched values. Historic/modern grains, flags, currencies and source uncertainty retained; 40 early modern Italian gaps not filled. [Certificate](gap-recovery/CERTIFICATION_POST_S09.md). No further marginal acquisition intended.
