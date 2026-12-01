# S04 Profile — ecobonus-bookings (2026-12-01)

Source: four owner screenshots of the public report ([manifest](../raw/SNAPSHOT_MANIFEST.csv)). Images have no machine-readable fields.

| Capture | Content observed | Printed values | Report date / funding year shown |
| --- | --- | --- | --- |
| 172808 | Headline and booking status | total, `Attive`, `Completate`, two percentages | `Dati aggiornati al: 01/12/2026 06:19:28`; `I dati riguardano prenotazioni su fondi 2026` |
| 172843 | `Prenotazioni per categoria` | two vehicle groups, subcategories L1-L7 and N1-N2 | none shown |
| 172901 | Regional table and map | 20 regions × `Attive`, `Completate`, `Totale` | none shown |
| 172930 | Retrofit vehicles | total, `Attiva`, `Completata`, fuel `Gpl`, `Metano` | none shown |

- **Type and unit:** non-negative integer counts of booked vehicles (`Veicoli prenotati`, `n. prenotazioni`); published percentages with one decimal. No money value is shown: no commitments, used or remaining budget.
- **Time:** one point-in-time view. No history or time axis. The report's update time has no stated time zone. Publication time is not stated.
- **Not captured:** `VAI AL DETTAGLIO` pages, toggled views, `Attive`/`Completate` filters on the category page, the information (ⓘ) panel and therefore the source definitions of the statuses.
- **Not transcribed:** colour-legend ends (`0,01K`, `8,79K`, `0,1K`, `3,71K`; rounded repeats), map pie sizes and map shading (no printed value).

## Logical model

Table `wds.incentive_utilization`, one row per printed count. DDL is applied at S07.

| Column | Source mapping |
| --- | --- |
| `source_id`, `source_snapshot_sha256` | registry ID; SHA-256 of the screenshot that prints the value |
| `observation_id` | local stable ID |
| `program_code` | `MIMIT_ECOBONUS`, the label used by ev-incentives |
| `funding_year` | 2026 only where shown or arithmetically tied to the capture that shows it; otherwise null |
| `report_scope` | `VEHICLES` or `RETROFIT` |
| `geography_level`, `geography_name` | `country`/`Italia`, or `region`/original region label |
| `dimension`, `entity_label` | `total`, `vehicle_group`, `vehicle_subcategory`, `fuel`; original label |
| `booking_status` | `all`, `active` (`Attive`, `Attiva`), `completed` (`Completate`, `Completata`) |
| `measure_code`, `value_count`, `unit` | `bookings`; printed integer; `vehicles` |
| `published_share_pct` | printed percentage, never computed |
| `report_as_of`, `report_as_of_basis` | report update time as printed (zone not stated), and how it is established |
| `retrieved_at_utc` | capture time from the file name, local zone +01:00 taken from the curating machine |
| `extraction_method`, `quality_flag` | manual transcription; flags below |

**Natural key:** source, snapshot, program, report scope, geography level and name, dimension, entity, status, measure.

**Flags:** `AS_OF_TIED_BY_TOTALS` (no date on the capture; its totals equal those of the dated one), `AS_OF_AND_FUNDING_YEAR_NOT_SHOWN` (no date, no year, no arithmetic tie).

**Information time:** a value is treated as public from `retrieved_at_utc`, the first time it is proven to have been visible. The report update time is not used as publication time.

**Shared tables:** reuses `wds.data_sources` and `wds.source_snapshots`. No existing table holds booking counts; `wds.incentive_funding` holds legal allocations and is not reused.
