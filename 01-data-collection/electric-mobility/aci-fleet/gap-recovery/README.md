# ACI fleet — historical recovery

[Dataset](../README.md) · [Discrepancies](../DISCREPANCIES.md).

| Source / coverage | Status |
| --- | --- |
| Indexed Autoritratto 2002–2025 | 24/24 original annual owner-based stock archives acquired |
| [ACI 2006 methodological note](https://aci.gov.it/app/uploads/2025/02/Nota_Metodologica_e_considerazioni_2006.pdf), p.7 table 3 | Verified original national passenger-car fuel table 1997–2006; SHA-256 `0ce10848b31dfdb1242a9820c61f652529fb734ac90916222e4e9145911da7d7`; 3 exact arithmetic discrepancies retained |
| [ACI 1921–2011 historical workbook](https://www.aci.it/fileadmin/documenti/studi_e_ricerche/dati_statistiche/Serie_Storica_Veicoli_1921-2011.xls) | Acquired and verified; 45 years, 1921–2011, continuous 1978–2011; six gaps from 1970 to 1977; two stock sheets extracted |
| [ACI historical catalogue 2007](https://aci.gov.it/app/uploads/2025/02/Ulteriori_pubblicazioni_di_settore_2007.pdf) | Acquired and verified; no exact detailed 2000/2001 archive URL confirmed |
| [ISPRA 2013](https://www.isprambiente.gov.it/files/pubblicazioni/statoambiente/stato_ambiente_45_2013.pdf), PDF p.415, table 8.1.13 | Acquired; decadal increments 1951–2011, not an exact annual stock table. Separate provenance, no interpolation |
| [ISTAT historical series](https://seriestoriche.istat.it/) | [ISTAT historical compendium, table 14.4 p.276](https://www.istat.it/it/files/2011/03/sommariostatistichestoriche1926-1985_pp201-300.pdf) located, annual tax-paid stock through 1984; PDF acquired (separate tax-paid definition) |
| [ACI transparency metadata](https://trasparenza.aci.it/media/vco/file_archive/altri_contenuti/autoritratto.pdf) | Acquired: CC BY 3.0 for Autoritratto and Annuario; verify applicability separately to historical and third-party material |

[recover_aci_historical.py](recover_aci_historical.py) requests the exact historical workbook, catalogue and rights PDF, plus separately identified xlrd 2.0.2 wheel (pinned official PyPI SHA-256) for offline reviewer use. No dependency installation on owner PC. Owner execution PASS, 4/4 files verified. Historical extraction is a verified intermediate result, not SQL-certified. Earlier national fuel detail, territorial detail, and date completeness remain to profile. No additional dataset count.

## Remaining identified historical sources (2026-11-27)

Primary historical ACI workbook lacks 1970, 1972, 1973, 1974, 1976, 1977; annual national totals continuous 1978–2025 via overlapping owner matrices (not a claim of identical geography throughout). Acquired 2004 DOC methodological note, table 3, identifies detailed fuel counts 1995–2004. Regional Annuario count tables include 1990, 1995, 2000, 2003 and 2005 onward. Earlier detailed primary fleet fuel observations still incomplete. [MIT CNIT 2004 table II.1.2](https://www.mit.gov.it/nfsmitgov/files/media/pubblicazioni/2018-08/CNIT___Conto_nazionale_Infrastrutture_e_Anno_2004_intero.pdf) corroborates national totals but fuel distributions differ between vintages. ISTAT tax-paid counts are distinct from modern PRA stock; maintain separate provenance and methodology. Direct binary download fails DNS in reviewer environment; web text visible, screenshot retrieval failed. [recover_aci_early_comparison.py](recover_aci_early_comparison.py) is a targeted acquisition helper (executed; ISTAT PASS, MIT TLS failure). No imputation or assertion that the six PRA gaps are solved.

## Early comparison round result

ISTAT original acquired: `WDS_ACI_EARLY_COMPARISON_20261127_093221.zip` (SHA-256 `9ce86cf6be7c4c26283dc59b98763aaddb9766524cbf2993b9f143483751d5b5`). PDF table 14.4 printed p.276 / PDF p.90, verified from rendered scan; [manual transcription script](profile_istat_tax.py), [QA summary](../processed/territorial_profile_summary.json). 558 cells, 548 numeric and ten dashes, six decade rows plus 56 annual rows; gaps 1943–1945. Six missing ACI years have tax-paid car counts: 1970 10,181,192; 1972 12,483,380; 1973 13,424,690; 1974 14,303,761; 1976 15,925,097; 1977 16,466,239. These are **not** PRA observations and do not close the six PRA gaps. Historical fuel distributions still incomplete. Transcription removes thousands separators; four arithmetic residuals retained. Secondary visual verification beyond arithmetic/targeted checks and rights review pending.

MIT CNIT 2004 original failed TLS certificate verification; [official publication page](https://mit.gov.it/index.php/node/8682) and online [table II.1.2](https://www.mit.gov.it/nfsmitgov/files/media/pubblicazioni/2018-08/CNIT___Conto_nazionale_Infrastrutture_e_Anno_2004_intero.pdf) still support national-total comparison. Web PDF screenshot fetch failed (cache miss); no verified original file. No insecure TLS bypass; not required to re-run acquisition at this checkpoint. Revisit if needed as a separate source.

The 2004 DOC and 2006 PDF table 3 are now transcribed (140 source positions, 1995–2004 and 1997–2006). Six printed total residuals retained. The 2005 image-only note is not extracted. Six PRA-year gaps remain; no artificial splice. See [normalization](../NORMALIZATION_REVIEW.md).

**S09 closure:** [certificate](../CERTIFICATION.md) covers the defined stock subset only. Earlier PRA gaps and omitted complementary tables remain open as documented, not imputed. Keep the three original ZIPs (exact filenames and SHA-256 in [manifest](../processed/sql_candidate_manifest.json)) in durable project storage and retain the verified normalized exports separately. No additional dataset count.

## Post-S09 bounded continuation — 2026-12-02

[Review and consolidated owner acquisition](POST_S09_REVIEW_20261202.md). Reuse archived annual radiazioni and Annuario chapter 4, acquire selected Auto-Trend reports. Six early gaps remain, no imputation. Direct owner core audit and actual source inspection pending; no S09 increment.

## ACI turnover candidate

[Final scope and SQL gate](TURNOVER_FINAL_CANDIDATE_20261202.md). 49/49 objects verified; local 409-sheet selected normalization complete, owner xlrd replay and actual SQL pending. One exact Auto-Trend supplement attempted in same final gate. Six historical PRA gaps retained.

**Final P07:** [certificate](CERTIFICATION_POST_S09.md), 93,031 typed additions, 25 complete monthly series. No further marginal acquisition intended.
