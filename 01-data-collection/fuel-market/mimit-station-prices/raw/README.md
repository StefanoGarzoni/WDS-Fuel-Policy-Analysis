# Large original MIMIT archives

Full quarterly `.tar.gz` source files are **not stored in Git**. The [official MIMIT catalog](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi) provides original archives; [`../manifest/archives_2019_2025.csv`](../manifest/archives_2019_2025.csv) enumerates official URLs. Store verified archives on reproducible external/object storage and register actual SHA-256 values in the manifest and `wds.source_snapshots` before loading. A GitHub Actions temporary download is not durable storage.

Keep snapshot dates from individual `prezzo_alle_8-YYYYMMDD.csv` members, not the archive download time. Avoid committing multi-GB source dumps or credentials.
