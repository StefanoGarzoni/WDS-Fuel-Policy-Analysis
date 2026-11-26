# ACI fleet — historical recovery

[Dataset](../README.md) · [Discrepancies](../DISCREPANCIES.md).

| Source / coverage | Status |
| --- | --- |
| Indexed Autoritratto 2002–2025 | 24/24 original annual owner-based stock archives acquired |
| [ACI 2006 methodological note](https://aci.gov.it/app/uploads/2025/02/Nota_Metodologica_e_considerazioni_2006.pdf), p.7 table 3 | Verified original national passenger-car fuel table 1997–2006; SHA-256 `0ce10848b31dfdb1242a9820c61f652529fb734ac90916222e4e9145911da7d7`; 3 exact arithmetic discrepancies retained |
| [ACI 1921–2011 historical workbook](https://www.aci.it/fileadmin/documenti/studi_e_ricerche/dati_statistiche/Serie_Storica_Veicoli_1921-2011.xls) | Exact URL cited in published research; web probe reports Excel content type, binary fetch failed. Actual years/dimensions not yet verified |
| [ACI historical catalogue 2007](https://aci.gov.it/app/uploads/2025/02/Ulteriori_pubblicazioni_di_settore_2007.pdf) | Mentions Autoritratto 2000 and 2001; no exact original detailed archive URL confirmed |
| [ISPRA 2013](https://www.isprambiente.gov.it/files/pubblicazioni/statoambiente/stato_ambiente_45_2013.pdf), PDF p.415, table 8.1.13 | Acquired; decadal increments 1951–2011, not an exact annual stock table. Separate provenance, no interpolation |
| [ISTAT historical series](https://seriestoriche.istat.it/) | Transport-series index fetch failed; exact historical tables unverified |
| [ACI transparency metadata](https://trasparenza.aci.it/media/vco/file_archive/altri_contenuti/autoritratto.pdf) | Explicit CC BY 3.0 statement, applicability by publication to verify |

[recover_aci_historical.py](recover_aci_historical.py) requests the exact historical workbook, catalogue and rights PDF, plus separately identified xlrd 2.0.2 wheel (pinned official PyPI SHA-256) for offline reviewer use. No dependency installation on owner PC. Local fixture self-test passed; network execution pending. Historical candidates are not certified observations. Earlier national fuel detail, territorial detail, and date completeness remain to profile. No additional dataset count.
