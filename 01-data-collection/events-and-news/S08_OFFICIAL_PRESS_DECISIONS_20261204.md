# Category 5: `official-press` S08 decisions (2026-12-04)

[Category](README.md) · [official-press](official-press/README.md) · [S08 log](official-press/processed/S08_SQL_RUN.log)

**D17: settled 2026-12-04 by the project owner. These two decisions fix the scope of S09 certification.**

- **OP-014 (confirmed).** The act link to `DD_20240612` stays loaded, but it remains invisible in `news_event_act_links_known_at` until Category 2 proves a public date for that act (its `public_known_date` is NULL, `not_proven`). Category 2 is not modified. In the RQ1 joins the link stays "not classifiable".
- **OP-015 (option b).** The 30 items whose page was modified after publication are excluded from the certified scope. The same rule was applied to PT-017 in `policy-timeline`. Only the modified text is stored for these items, so their derived fields (relevance class, act links, `event_date`) may rest on text that did not exist on their `available_from_date`. The rows stay loaded and documented. The S09 certificate lists them as excluded from certified as-of use, and no new migration is written for this.
