# Gap recovery S04 profile (2026-12-03)

Snapshot `raw/20261203T155510Z/` ([manifest](../../raw/SNAPSHOT_MANIFEST_20261203T155510Z.csv)): 7 files, HTTP 200. The profile reads the visible text with `build_gap_recovery.page_text`.

| File | Content | Utilization figures | Publication / reference time |
| --- | --- | --- | --- |
| R1 release | One article. Sections: general, "AUTO ELETTRICHE", "TAXI/NCC", "BONUS RETROFIT", "IMMATRICOLAZIONI GIUGNO 2024" | 25, all in prose: counts, EUR, EUR million, percentages and the word "metà" | Page date "05 Luglio 2024". "Al 2 luglio" covers one sentence (3 figures) and "Al 3 luglio" one sentence (6 figures); neither prints a year. "Il Piano Ecobonus 2024" names the plan |
| R2 release | One article about the Tavolo Automotive | 9, all in prose: "quasi 230 milioni", "oltre 25.000", percentages and "un quarto" | Page date "07 Agosto 2024". No reference date; no plan year in the text |
| P1 portal FAQ | Section "Contributo Prenotabile", question "Quante sono le risorse stanziate dal DPCM 20 maggio 2024?". Tables "Residuo 2022" and "Residuo 2023" are headed `Fondo / Stanziamento`, followed by "Rimodulazione fondi 2024" and "Legge di Bilancio 2021 - Anno 2024" | None. These are allocation lines under art. 6 of the DPCM | "Ultimo aggiornamento: 17 Settembre 2026"; no as-of date for the tables |
| Legal notices, robots.txt | Terms evidence | — | — |

## Decision on P1 and the ev-incentives overlap (F035/F036)

The S02 research treated P1 as possible "remaining budget". The archived page prints the tables as **"risorse stanziate"** under DPCM art. 6, in a `Stanziamento` column. The 2022 lines equal ev-incentives F035/F036 (base x share) to the cent. The 2023 lines equal F037-F044 once the reserves P1 shows separately are added back. Two options were considered:

- **A.** Load P1 into the utilization table as residual amounts. The same legal allocation would then exist twice: as ev-incentives `wds.incentive_funding` lines and as utilization rows. A sum over both "funding" sources would count it twice.
- **B.** Do not load P1. It remains archived as raw evidence and is used only for the S05 cross-source checks. Allocation lines stay in ev-incentives.

**Option B is chosen** because it avoids double counting. The differences found are recorded as EBB-010.

## Logical model: `wds.incentive_utilization_reported` (DDL [068](../../../../database/schema/068_incentive_utilization_reported.sql))

The new table is needed because 052 stores only integer counts. Printed figures here carry EUR, EUR million, percentages, words and approximation words. 052 is not changed.

| Column | Mapping |
| --- | --- |
| `source_id`, `source_snapshot_sha256` | `POLICIES_AND_INCENTIVES__ECOBONUS_BOOKINGS`, reused. The v1 S08 counts only `wds.incentive_utilization`, so adding rows to the new table does not change it. SHA of the page that prints the value |
| `observation_id` | `G001`-`G034` |
| `program_code`, `funding_year` | `MIMIT_ECOBONUS`. 2024 only for R1 ("Piano Ecobonus 2024"); null for R2 |
| `scope`, `segment` | `ALL_VEHICLES`, `M1_ELECTRIC_0_20`, `TAXI_NCC`, `RETROFIT`. The segment is the population, in source wording |
| `measure_code`, `value`, `unit` | Printed number in the printed unit, never rescaled ("2,1 milioni" is `2.1` `EUR million`). Words: "metà" = 0.5, "un quarto" = 0.25 `fraction` |
| `value_qualifier` | `EXACT`, or the source's own word: `QUASI`, `OLTRE`, `CIRCA` |
| `reference_date`, `reference_date_basis` | Only for the two "Al 2/3 luglio" sentences. The year comes from the page date, so the basis is `STATED_DAY_MONTH_YEAR_FROM_PAGE_DATE`. Otherwise null and `NOT_STATED` |
| `published_date` | Page date, Europe/Rome calendar day; no time is printed |
| `retrieved_at_utc` | Manifest |
| `source_text` | Verbatim fragment that prints the value |
| `quality_flag` | `DENOMINATOR_NOT_PRINTED` (the 61%), `BASE_NOT_STATED` (the 44%), `R2_NO_REFERENCE_DATE` |

**Natural key:** source, snapshot, program, scope, segment, measure.

**Information time:** `wds.incentive_utilization_reported_known_at(@as_of_utc)` exposes a row from 00:00 UTC on the day after `published_date`.

## Excluded printed content (with reason)

- **R1** allocations "20 milioni" (taxi/NCC) and "10 milioni" (retrofit); opening date "3 giugno"; deadline "31 dicembre 2024". These are programme rules and allocations and belong to ev-incentives.
- **R1** June 2024 registrations and models (+15%, Anfia top 10, Stellantis +10,6% / 30,2%). These are market data, not incentive utilization, and belong to Electric Mobility.
- **R2** fund outlook (750 milioni 2025, un miliardo 2026-2030, 50/350 milioni supply share) is allocations; the qualitative targets are not figures.
- **P1**: see the decision above.
