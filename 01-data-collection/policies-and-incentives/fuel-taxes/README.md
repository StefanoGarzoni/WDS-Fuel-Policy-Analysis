# Italian Excise and VAT History

**Official historical rate source:** [Agenzia delle Dogane e dei Monopoli — historical rates](https://www.adm.gov.it/portale/-/aliquote-nazionali-anni-precedenti)
**Legal verification:** [Normattiva](https://www.normattiva.it/) and [Gazzetta Ufficiale](https://www.gazzettaufficiale.it/)

## Tracked source document
- [raw/Aliquote_nazionali_2026-11-08.pdf](raw/Aliquote_nazionali_2026-11-08.pdf): historical document moved byte-for-byte from `docs/`, titled “Aliquote nazionali – aggiornamento al 08 novembre 2026”. Exact covered rates/years require structured PDF extraction and reconciliation.

## Data to curate
Product and tax instrument, original unit (commonly EUR/1,000 L), `announced_at`, `enacted_at`, `effective_from`, `effective_until`, amount, exemptions and primary legal reference.

## Method
Build event-driven tax intervals; verify later amendments or temporary measures and convert rates only after unit checks. Join to fuel prices on product and legally effective date. **Do not double count excise or VAT already included in MASE price components.** Compare observed tax and legal rates with explicit rounding/averaging conventions.

## Quality and status
Official document tracked; harmonized dated policy table not yet built. Include source URL, checksum, retrieved-at, version and legal citations before declaring this source complete.
