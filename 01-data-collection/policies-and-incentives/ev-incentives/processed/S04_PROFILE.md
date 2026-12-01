# S04 Profile — ev-incentives (revised 2026-12-01)

Replaces the 29 November profile of the landing page only.

| Source structure | Observed fields | Target |
| --- | --- | --- |
| Act pages and updates list (HTML) | title, list date, "published on site" or gazette statement, PDF link | `wds.policy_events` |
| Decree articles (PDF prose) | beneficiary, vehicle category, CO2 band, price cap, scrappage class, amount or percent, cap, validity | `wds.incentive_grant_terms` |
| Commercial-vehicle tables (DPCM 2024 art. 2(1)(e), DPCM 2026 art. 3(1)) | mass band, powertrain, with or without scrappage, amount | `wds.incentive_grant_terms` |
| Funding articles | year, amount or share of a stated base, reservations | `wds.incentive_funding` |

- Amounts are EUR as published; shares and percentages keep their own columns. No funding amount is derived from a share.
- The PDFs have no machine-readable grant fields, so values are transcribed in `normalize_ev_incentives.py` and checked against extracted text.
- Keys, columns and constraints: [README](../README.md#sql-mapping--provenance), migrations 048-051.
- `wds.policy_events` no longer requires an incentive program, so other sources can share it.
- Acquired act dates run from 2018-12-30 to 2026-07-27. Budget-law and amendment values are read from specific commi and pages of large Gazette issues. Each wording of a changed grant is a separate row with `superseded_on`.
