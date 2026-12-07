# Category 5 post-S09 owner handoff (2026-12-05)

[Category recovery](README.md) · [Protocol P01-P07](../../POST_S09_RECOVERY.md)

**Outcome (2026-12-05, [D24](POST_S09_DECISIONS_20261205.md)):** task 1 (OPEC save) declined, task 2 (EUR-Lex notice) not requested (EUS-002 stays open), task 3 (official-press asset upload) declined. No owner download was made; the declined items are documented limits. The text below is kept as the handoff that was offered.

This is the single owner handoff of the Category 5 post-S09 recovery. Everything that could run without the owner has run (see the dataset `gap-recovery/README.md` files). Nothing here has been done by a script. The three tasks are independent; any of them can be declined, and a declined or blocked task stays a documented limit.

## 1. OPEC releases, manual browser save (opec.org only, decisions D2 and D19)

No script, mirror, web archive or other user agent may be used: opec.org refuses automated clients (HTTP 402).

1. Create one new folder `opec-decisions/raw/<UTC timestamp>/` (format `YYYYMMDDTHHMMSSZ`). Do not touch the existing folders.
2. In a normal browser, open each URL of [../opec-decisions/DOWNLOAD_LIST_20261205_POST_S09.csv](../opec-decisions/DOWNLOAD_LIST_20261205_POST_S09.csv) (25 releases: 13 `ODG4_candidate`, 12 `ODG4_review`) and save it with Ctrl+S, **Web page, HTML only**, under the name in `save_as`. Save linked production-table PDFs as is in the same folder.
3. Work through [../opec-decisions/gap-recovery/OWNER_SEARCH_TASKS_20261205.csv](../opec-decisions/gap-recovery/OWNER_SEARCH_TASKS_20261205.csv) (35 tasks): re-save the 2026 listing and every decision-series release after 2026-11-29 (OD-G3, task 1); search each of the 33 meeting numbers (OD-G2, tasks 2-34); one bounded search of about 30 minutes for pre-2002 decision documents (OD-G1, task 35). Write the outcome in `owner_result` (file name saved, or `none found`).
4. On a captcha, refusal or error page: stop and note it in `owner_result`. Do not retry in another way.
5. Tell the curator the folder name. The curator then runs `check_saved_files.py` (it appends the owner save log), `register_opec_snapshot.py`, and the v1 S04-S06 rules on the new folder only, as additive rows; certified rows stay unchanged. By D19 the saved files stay local; only manifests go to Git.

Expected effort: about 25 page saves plus 35 searches. Titles are a keyword screen only (OD-G4): some hits will turn out not to be decisions, and they are then logged as such.

## 2. EUR-Lex legal notice, one browser save (eu-sanctions, EUS-G4 / EUS-002)

The one plain automated retry on 2026-12-05T12:05Z received the AWS WAF challenge again; it was not bypassed. Please open <https://eur-lex.europa.eu/content/legal-notice/legal-notice.html> in a normal browser, save it as **Web page, HTML only** into a new folder `eu-sanctions/gap-recovery/raw/<UTC timestamp>/` named `eurlex_legal_notice.html`, and tell the curator, who adds a manifest row (SHA-256, retrieval time) and closes EUS-002. If declined, EUS-002 stays open: the notice text is still evidenced by the Category 2 snapshot of 2026-12-01.

## 3. official-press release asset upload (optional, decision D14)

One deterministic archive was packed and verified, not uploaded: `official-press/gap-recovery/release_assets/official-press_raw_20261205T120526Z.tar.gz` (4 files, 72,405 bytes, SHA-256 `f35b24d0395d067fe3c28c8485d58af6b16c8c348a91ed8a52b57466a86ba064`), proposed release tag `official-press-raw-post-s09-20261205`. Entry with `status: pending_upload` in [../official-press/gap-recovery/github_release_assets.json](../official-press/gap-recovery/github_release_assets.json). If you want it uploaded, say so; the curator then uploads it and records the asset ID. The snapshot holds one new item, classified `not_relevant`, so the upload is optional.

## Not needed from the owner

- policy-timeline: the Normattiva run is automated (D6/D7 unchanged); no owner download.
- MIMIT attachments (OP-G5): reviewed, none downloaded (see the official-press gap-recovery README).
- Decisions that would change scope remain the owner's and are not assumed: reopening D3 (OP-G1), D6 (PT-G2, PT-G4), D22 item 2 (OD-G5), D13 (`gdelt-news`).
