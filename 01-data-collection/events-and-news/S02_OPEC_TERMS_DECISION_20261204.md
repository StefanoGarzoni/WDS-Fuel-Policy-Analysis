# Category 5: `opec-decisions` terms of use and storage decision (2026-12-04)

[Category](README.md) · [D2](S01_OPEC_DECISIONS_D2_20261204.md) · [D18 (O1-O7)](S01_OPEC_DECISIONS_O1_O7_20261204.md) · [opec-decisions](opec-decisions/README.md)

**D19: settled 2026-12-04 by the project owner. Option 2: OPEC documents stay local only, and only references and minimal extracted facts go to Git and SQL. It replaces D18 O6 (a).**

## What the terms say

The owner saved the opec.org Terms and Conditions on 2026-12-04. The page is kept locally, not in Git: `raw/20261204T230000Z/Organization of the Petroleum Exporting Countries.html`, 220,858 bytes, SHA-256 `298e3eab59b8261089040d43d5b5792d95ddcd674a25f79dd476991aa158d9c1`.

The points that matter here:
- **Point 6:** applies "without specific written authorization from OPEC".
  - Point 6.ii: no reproduction or distribution to third parties, "including other members of their organization".
  - Point 6.iii: "The Material must not be stored in a shared electronic archive or database".
- **Point 8:** no unauthorized copying.
- **Point 9:** "Users may include the Material in internal reports, and for educational and research purposes ... on an occasional and infrequent basis, provided that all such material is clearly attributed to OPEC, and bears a notation that it is copyrighted by OPEC."

## Basis of this decision

- The owner states that the project has a written OPEC authorization for university projects, obtained by S. Garzoni. The owner reads it as consistent with point 9.
- **The authorization text has not been seen by the curator and is not stored in the repository.** It is recorded here as an unverified owner statement.
- Point 9 does not override point 6 in the text of the terms. This decision is therefore designed to stay within point 9 on its own.

## What is stored where

- **Local only** (`opec-decisions/raw/`, excluded by `opec-decisions/.gitignore`):
  - every OPEC page, PDF and table saved by the owner;
  - the owner's save log.

  These files are never committed, uploaded as Release assets or loaded into SQL. They are not shared with other project members.
- **Git and SQL:**
  - for each document: URL, title as published, manual retrieval time, saved-by name (D18 O7 b), SHA-256 and byte size;
  - a minimal set of extracted facts per decision: meeting date, publication date, decision type, effective-from date as stated, and the production adjustment or required production as stated with its unit;
  - on every row and in every report: the attribution "Source: OPEC. © OPEC (Organization of the Petroleum Exporting Countries)". Full texts are not stored.
- **Departure from the Phase 01 archive rule:** the rule ([01-data-collection/README.md](../README.md#large-immutable-source-archives)) asks for original bytes in Git or GitHub Releases. Keeping them local is an owner-approved exception for this dataset only, because of the source's terms. The bytes can be re-obtained only by a person, in a browser, from the URLs in the manifest. The SHA-256 values show whether a later copy is identical.
- **Upgrade path:** if the written authorization is provided and allows storage in the shared repository, a later decision can move the original bytes to Git or Releases. Until then, the dataset certificate (if any) must state this restriction.
