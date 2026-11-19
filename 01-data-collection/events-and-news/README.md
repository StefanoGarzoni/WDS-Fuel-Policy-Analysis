# News, Political Events & External Shocks

Curates source-backed timelines of OPEC decisions, sanctions, legislation, fiscal announcements and news coverage. Distinguishes published_at, event_at and effective_at.

## Dataset cards
- [policy-timeline](./policy-timeline/README.md)
- [geopolitical-news](./geopolitical-news/README.md)

## Category workflow
1. Inspect the official source and confirm historical availability, terms and schema.
2. Save an immutable snapshot or documented download query; normalize to the shared data contract.
3. Verify units, primary keys, gaps, date/release chronology, source revisions and comparable measures.
4. Publish validated atomic records with provenance, then derive period-aligned analytical views.

Never create empty `raw/` folders solely for decoration; add them with the first actual snapshot.
