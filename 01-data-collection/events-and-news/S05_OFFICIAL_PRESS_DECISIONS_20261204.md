# Category 5: `official-press` S05 decisions (2026-12-04)

[Category](README.md) · [official-press](official-press/README.md) · [S05 quality report](official-press/processed/s05_quality_report.json)

**D15: settled 2026-12-04 by the project owner. The recommended option for each question of the `official-press` S05 report.** The owner also asked for the D14 Release upload, which is recorded in [D14](S03_OFFICIAL_PRESS_STORAGE_DECISION_20261204.md).

- **Publication time (OP-006):** `published_at_precision = day`. Only the visible date is used for timing. The markup `datetime` attribute stays a verbatim source field and is not used for timing. A day-only item is usable from the next calendar day in Europe/Rome.
- **Relevance (D10, OP-012):** [`relevance_rules_v2.json`](official-press/relevance_rules_v2.json) is the adopted rule:
  - `energy` applies only when a term matches in the title or the tags;
  - `fuel` is not assigned when the only fuel term is a biofuel mention.

  v1 stays stored and versioned as the earlier rule; it is not deleted. The owner did not fill in the review samples. The classes are therefore a documented keyword rule, not a human judgement.
- **`event_date` (OP-010):** `event_date_rule_v1` is accepted. The date comes only from the photo-gallery caption, and only when the caption holds one full date with no range, no later than publication and at most 31 days before it. In every other case the field is NULL, with its status recorded. The date is never inferred.
- **Date-only act links (OP-009):** the 5 links rejected at S05 stay rejected. Only `confirmed` links are exported to `news_event_act_links`.
