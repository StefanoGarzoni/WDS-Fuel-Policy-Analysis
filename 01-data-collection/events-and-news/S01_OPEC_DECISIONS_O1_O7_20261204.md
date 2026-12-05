# Category 5: `opec-decisions` S01 decisions O1-O7 (2026-12-04)

[Category](README.md) · [D2 decision](S01_OPEC_DECISIONS_D2_20261204.md) · [opec-decisions](opec-decisions/README.md)

**D18: settled 2026-12-04 by the project owner.** It answers questions O1-O7 of the S01 section of [opec-decisions/README.md](opec-decisions/README.md). With these answers S01 is complete. Acquisition still waits for protocol step 1: the owner saves and reads the opec.org terms (S02).

- **O1 (a):** decision series only. These are:
  - OPEC Conference meetings;
  - OPEC and non-OPEC Ministerial Meetings (ONOMM);
  - JMMC statements;
  - the voluntary-adjustment groups;
  - the Declaration of Cooperation and Charter texts.

  Every listing page is saved as well, so that non-decision releases are recorded by title.
- **O2 (b):** the source scope starts at the earliest document on the official site. Older decision texts are also saved, but only if they are OPEC-published files linked from opec.org (for example Conference resolutions). Secondary archives (MEES, NYU, government reprints) are not used. Periods with no OPEC-published document are recorded as not covered, and no row is inferred.
- **O3 (a):** production tables are in scope. They are saved as published and loaded as separate atomic facts.
- **O4 (a):** English pages only. Other language versions are aliases and are not saved.
- **O5 (a):** the MOMR, World Oil Outlook, Annual Statistical Bulletin and OPEC Bulletin are out of scope.
- **O6 (a):** the saved bytes go to Git `raw/`, provided the opec.org terms allow storage in a private repository and the total stays small. This is confirmed after protocol step 1; if the terms or the volume do not allow it, the question goes back to the owner.
- **O7 (b):** the manifest field "saved by" contains the owner's name. At the owner's request, it is stored in the repository files.
