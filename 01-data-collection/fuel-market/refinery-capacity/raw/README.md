# Raw refinery capacity sources — immutable origin and exclusions

## Certified source: first-party United Nations Statistics Division / UNdata

**S09-certified source vintage:** [original UNdata ZIP](undata_refinery_capacity_2026-11-23.zip), [original acquisition manifest](undata_refinery_capacity_2026-11-23_manifest.json).

- **Official data page:** https://data.un.org/legacy/Data.aspx?d=EDATA&f=cmID%3ACR%3BtrID%3A131
- **Official full exported ZIP endpoint:** https://data.un.org/legacy/Handlers/DownloadHandler.ashx?DataFilter=cmID%3ACR%3BtrID%3A131&DataMartId=EDATA&Format=csv
- **Original captured** 2026-11-23, 09:31:57 UTC.
- **Original ZIP SHA-256:** `2cbe427064dc46dba5f48d367d41df49cf0c95b5a1f10b7c00e73c3a1b447aa1`, 19,118 bytes.
- **CSV member:** `UNdata_Export_20261123_093156431.csv`, original SHA-256 `fe537c06d04975329601d5953f551d47ef84145e19f45119ddd7009f5cc76555`, 394,947 bytes.
- **Complete original source measure:** `Crude petroleum - refinery capacity`, `Metric tons,  thousand`; **4,045** country/area/year numeric facts across **1990–2024**, **685** source footnote `Estimate`, **10** numeric zeros; **2024 only 27** area reports.

**Preserve the original compressed ZIP bytes permanently.** All future source exports, which might differ in data or original ZIP member filename, require new date-specific archived filenames and SHA fingerprints, exact comparison of individual original area-year facts and re-certification. Never silently overwrite this original.

## Retained but excluded old raw files

- `dashboard_data_EU.xlsx`: forensic inspection showed **EV charging and TEN-T data**, not refinery capacity ([source investigation](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45063335622)). Leave untouched for separate provenance examination and proper Electric Mobility transfer.
- `refineries_extracted.txt`: a legacy text extraction apparently associated with the Concawe refinery map, but it lacks a verified source-download method and original source checksum. **Not certified as first-party original**; preserved unchanged, never used as UNdata source or compared as matching quantitative evidence.

The original [Concawe map](https://www.concawe.eu/refineries-map/) includes counts/locations/biorefineries absent from the UNSD original national capacity series and cannot be automatically scraped without a permitted use agreement. These are still *not certified* under the UNdata source S09. See [complete original-source certificate](../CERTIFICATION.md) and [discrepancies](../DISCREPANCIES.md).
