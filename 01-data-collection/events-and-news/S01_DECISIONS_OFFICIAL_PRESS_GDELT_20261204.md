# Category 5 — S01 decisions for `official-press` and `gdelt-news` (2026-12-04)

[Category](README.md) · [S01/S02 category assessment (2026-12-03)](S02_CATEGORY_ASSESSMENT_20261203.md) · [official-press](official-press/README.md) · [gdelt-news](gdelt-news/README.md)

This file records owner decisions taken on 2026-12-04 on the options written in the two dataset READMEs (S01, 2026-12-04). It does not change the earlier assessment files. D2 (`opec-decisions`) stays open.

## `official-press`

- **D3 — settled 2026-12-04 by the project owner: option (a).** The documented source scope starts at the earliest item of the MIMIT press archive (2022-10-22 in the S02 desk read, to be confirmed from the S03 snapshot). The earlier period is recorded as not covered by this source. The archived MISE site is not searched, and no pre-2022 row is inferred.
- **D8 — EU press, settled 2026-12-04: option (a).** MIMIT only. The dataset is retitled "MIMIT press releases" in the catalogue. EU legal acts stay in `eu-sanctions`; Commission and Council press are not acquired.
- **D9 — other Italian publishers, settled 2026-12-04: option (a).** MIMIT only (no MEF, MASE or Presidency of the Council releases).
- **D10 — topical filter, settled 2026-12-04: option (a).** Every archive item is acquired (listing and item pages). Fuel and energy relevance is decided at S04 from the item text, with every exclusion listed with a reason.

With D3, D8 and D9 the selected source is the MIMIT archive alone, which S02 already assessed (CC-BY 3.0, HTTP 200). The next step is S03.

## `gdelt-news`

**D11 — GDELT filter, settled 2026-12-04: the recommended option of each item (G1-G6 in [gdelt-news/README.md](gdelt-news/README.md)).**
- **G1 (a):** GDELT 1.0 Events from 1979-01-01 to 2015-02-18, then GDELT 2.0 Events from 2015-02-19, plus GKG 2.x from its first available file.
- **G2 (a):** F1 = the sanction/embargo event codes `163`, `1312`, `085`, `0254`, `0354`, `1054`, `1244` with an actor country `RUS` or `IRN`, plus every event with an actor known-group code `OPC` or `APE`.
- **G3 (a):** filtered extracts and a per-file hash manifest in Git; original zips only in a local working cache, re-obtainable from GDELT by URL and checked by SHA-256. **This is an owner-approved exception** to the Phase 01 archive rule ([01-data-collection/README.md](../README.md#large-immutable-source-archives): original bytes in Git or GitHub Releases), because the unfiltered GDELT feed is of terabyte scale. It applies to this dataset only.
- **G4 (a):** F2 = GKG records with at least one of the themes `FUELPRICES`, `ECON_GASOLINEPRICE`, `ECON_DIESELPRICE`, `WB_1815_FUEL_TAXES`, `ECON_OILPRICE`, and a location with FIPS country code `IT`.
- **G5 (a):** the Mentions table only for the `GLOBALEVENTID`s kept by F1.
- **G6 (a):** the translated feed (`masterfilelist-translation.txt`) is included.

The filter is fixed for S01, but still subject to S02. Field names, location syntax and the GKG start date are confirmed from the GKG V2.1 codebook at S02. If a confirmed fact makes part of the filter impossible to apply as written, it goes back to the owner; it is not silently changed. Acquisition starts only after S02, with a bounded volume pilot.
