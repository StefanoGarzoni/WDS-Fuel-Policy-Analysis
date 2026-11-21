# MIMIT Historical Station Prices — Source and Discrepancy Register

**Current audit:** Official metadata and archive links reviewed; **no original quarter content audited yet**. Synthetic parser tests provide software checks, not evidence of historical record quality.

| ID | Evidence / concern | Decision | Status |
| --- | --- | --- | --- |
| ACCESS-01 | Official historical [2019-Q1 price archive](https://opendatacarburanti.mise.gov.it/categorized/prezzo_alle_8/2019/2019_1_tr.tar.gz) did not respond to GitHub Actions within the connection timeout, [run #44906955340](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44906955340) | URL retained in manifest, no fake archive hash or downloaded file, online probe available via manual workflow | **Acquisition blocked in CI; not a source-data error** |
| CONTRACT-01 | Official MIMIT metadata: `prezzo` uses EUR/standard unit (litre except methane in kg); `dtComu` may precede the snapshot date | Store unit and both dates explicitly; no inferred UTC/publication timestamp | **Mapping defined; source validation pending** |
| CONTRACT-02 | Price archive lacks geographic/station-registry fields | Use stable `idimpianto` to join a matching historical `anagrafica` snapshot from the separate station-registry dataset | **Join design defined** |
| ACCESS-INDEX | GitHub-hosted runner also times out fetching the ministerial HTML archive listing; local 28-row manifest validation passes ([CI diagnostic](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44908303596)) | Keep listed URLs and sizes as ministerial published metadata; online HTML check is explicitly best-effort and not a source archive acquisition | **CI access restriction; no data sampled** |
| ACCESS-02 | A publicly indexed [educational mirror](https://garaugarau.github.io/DAEc/) is explicitly labelled a teaching sandbox with empty price files; [Palumbo 2018–2023](https://data.mendeley.com/datasets/7sx5knn6y8/1) republishes transformed data | Do not substitute either for original quarter tarballs or invent checksums; secondary academic data can be used only with distinct provenance | **Alternative-source review completed, not acquired** |
| CONTRACT-03 | Some fuel names represent different commercial qualities and may change spelling | Preserve exact raw label; initial analytic parser selects only standard `Benzina`/`Gasolio`; unmapped fuels are counted and not silently reclassified | **Mapping defined; coverage to verify** |

**No numerical outlier, duplicate-station, or missing-day claim is made until the actual archives have been read.** When a real source is available, record affected snapshot/record key, original value, independent corroboration and any exact-key correction; never edit original bytes.
