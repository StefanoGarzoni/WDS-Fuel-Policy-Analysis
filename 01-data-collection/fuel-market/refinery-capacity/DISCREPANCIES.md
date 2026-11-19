# Discrepancy Register — European Refinery Capacity

**Status: OPEN DATA QUALITY ITEMS (not yet fully audited)**

| Issue | Affected data | Description | Required validation | Decision |
| --- | --- | --- | --- | --- |
| REF-001 | Trailing `undefined` group | The original extracted text ends in an invalid/non-country header. | Compare source workbook country labels and trailing cells; determine whether it is a scrape artifact or a missing country code. | Excluded from parser as an invalid header; raw text preserved. |
| REF-002 | Workbook origin | The upstream source/version and sheet structure of `dashboard_data_EU.xlsx` have not been independently documented. | Inspect Excel metadata and official provider's original release. | Data not certified for modeling. |
| REF-003 | Optional biorefinery field | Some country blocks contain 5 columns, others 4. | Verify original year-to-column alignment and missing values. | Parser smoke-tested structurally, not independently source-validated. |

Record future anomalies with original values, dates, source URLs and disposition before approving corrections.
