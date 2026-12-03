# Discrepancy Register — ev-registrations

**S09 review, 2026-11-26.** No original values modified. [QA](processed/source_quality.json) · [methodology](raw/ember_ev_sales_methodology.pdf).

| ID | Finding | Decision |
| --- | --- | --- |
| EV-001 | Web page says 56 countries; original PDF and CSV agree on 59 + 2 regions | Scope defined by frozen originals. |
| EV-002 | National sales, registrations, wholesale/imports, vehicle classes and drivetrain definitions vary | Retain labels and national notes (PDF section 9); no forced harmonization. |
| EV-003 | Aggregate rows coexist with components | All comparable totals, EV sums and shares pass; never sum aggregates with components. |
| EV-004 | Source zeros may be provider-filled; Peru 2020-04 total zero; 1,018 regional membership fields blank per flag | Preserve zeros, nulls and original codes; do not infer true measured zeros or false memberships. |
| EV-005 | World modelled, EU may carry forward small missing markets | Retain region estimates separately from country observations. |
| EV-006 | Fleet model assumptions and gross annualized oil displacement; latest months differ | Separate table; all 61 dates match latest sales and monetary identities within source rounding bounds. No historical fleet series fabricated. |
| EV-007 | First publication timestamps unavailable; source can revise | Freeze originals; retrospective joins only. |
| EV-008 | Italy Oct 2026 BEV 8,122, PHEV 17,008, EV 25,130, total 133,715 match UNRAE; Jan–Oct Ember minus UNRAE: BEV -29, PHEV +3,080, EV +3,051, total -1,321 | [UNRAE Oct 2026 report](https://www.unrae.it/files/mercatoit_6ae8c2c8ed6cf.pdf), data as of 31 Oct, drivetrain table. Preserve both vintages; cause not established, reconcile during independent UNRAE acquisition. No correction. |
| EV-009 | Quarterly source dates denote final month of quarter, monthly metrics blank | Preserve original date and derive true quarter start; no monthly disaggregation. |

Source estimates are not certified as physical measurements. External comparison limited to reviewed UNRAE report, not all national source files. PDF screenshot service was unavailable; comparison used extracted table text.

[Certification and SQL gate results](CERTIFICATION.md). EV-008 remains a documented cross-source discrepancy, not an unresolved ingestion error.

**EV-008 follow-up (2026-11-26):** [UNRAE profiling/normalization review](../italy-registrations/NORMALIZATION_REVIEW.md) confirms 40/40 January–October 2026 monthly counts agree; Ember cumulatives equal the sum of original monthly releases, whereas UNRAE's current YTD figures differ following revisions. Administrative origin unknown; retain both vintages, no source-value correction.

## Current supplementary disposition — 2026-12-03

655 removed Brazilian keys and 1,617 changed keys retained through both source vintages; native Brazil definition changed to passenger cars. Four November monthly UNRAE matches; YTD differences preserved. [Post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md). Integrated B01–B06 pending.
