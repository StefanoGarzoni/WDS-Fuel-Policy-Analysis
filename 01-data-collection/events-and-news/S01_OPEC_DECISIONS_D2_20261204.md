# Category 5: `opec-decisions` decision D2 (2026-12-04)

[Category](README.md) · [S01/S02 category assessment (2026-12-03)](S02_CATEGORY_ASSESSMENT_20261203.md) · [opec-decisions](opec-decisions/README.md)

**D2: settled 2026-12-04 by the project owner, option (a).**

opec.org refuses automated clients: HTTP 402 on every page in the S02 desk read. No automated download, other user agent, proxy, mirror or web-archive retry is used.

- **Who acquires:** the project owner downloads the relevant OPEC press releases and decision documents manually in a browser.
- **Terms first:** before downloading, the owner reads the opec.org website terms of use and stores them as the first snapshot. If the terms forbid storage or reuse for this project, acquisition stops and the block is recorded in `DISCREPANCIES.md`.
- **Snapshots:** each file goes into `opec-decisions/raw/<UTC timestamp>/` exactly as the browser saved it. A manifest records:
  - the URL;
  - the manual retrieval time;
  - the SHA-256 and byte size;
  - the saving method;
  - the person who saved it.

  The repository scripts only hash and register these files; they never fetch from opec.org.
- **Scope:** the exact scope (which communications, period, document types) is fixed at S01 in the dataset README, together with a step-by-step manual download protocol. It needs the owner's approval before any file is saved.
