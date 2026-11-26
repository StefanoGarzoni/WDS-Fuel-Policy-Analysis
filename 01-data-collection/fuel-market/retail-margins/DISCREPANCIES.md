# Discrepancy Register — retail-margins

**Audit status: NOT YET COMPLETED.** No claim of zero discrepancies is made merely because this file is empty.

| Issue ID | Source observation / period | Field | Original | Verified replacement | Evidence URL | Status |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — | No findings entered; dataset acquisition/QA pending |

## Resolution protocol
1. Record discrepancies from source reconciliation, duplicate keys, unit/period mismatch, source revisions or invalid values.
2. Distinguish **suspected** from **independently verified**; link dated primary evidence and record exact affected key and original value.
3. Do not alter immutable files in `raw/`. Apply only reviewed, exact-key corrections to derived data via an auditable correction manifest or script.
4. Keep unresolved data clearly flagged; exclude it from affected analysis where necessary.
5. Confirm the fix with a new quality report and regression test.

## Original handoff QA — 2026-11-24

[Shared CIF MED/retail margin acquisition audit](../refined-wholesale/SOURCE_HANDOFF_AUDIT_20261124.md). Open: missing monthly report vintages (24 HTTP 404), missing FIGISC attachments (2 HTTP 500), older quarterly glossary subtraction order versus newer stated gross-margin formula, incomplete printed chart labels, and partial-year 2024 FIGISC aggregates. Keep separate source/market/service/period identifiers. No S03 or S09 promotion yet.

## Normalization decisions (2026-11-25)

[README review](README.md#normalization-review--2026-11-25): 1,157 original printed margin cells, 427 missing/ambiguous individual chart-label slots (6 monthly, 421 quarterly). Combined monthly coverage has no gaps Jan 2022–Oct 2026 for either fuel. Seven one-cent cross-family differences preserved; no inferred corrections. Earliest glossary subtraction-order inconsistency remains a documented semantic caveat; only published distribution values stored, no recomputation or sign flip. FIGISC service modes and 2024 partial period remain distinct. [Full shared QA](../refined-wholesale/processed/extraction_qa.json). Real isolated SQL passed on 2026-11-25; [S09 certificate](CERTIFICATION.md). Semantic and source-coverage limitations remain documented.

## Historical expansion audit — 2026-11-25

[Shared gap recovery investigation](../gap-recovery/HISTORICAL_GAP_RECOVERY_20261125.md): additional annual/monthly FIGISC sources and network/service-specific gross versus net-of-biofuel margins require distinct series dimensions. Historical search plan; subsequent acquisition and candidate observations are tracked in the shared workspace. Prior frozen S09 scope unchanged.

## Recovered originals and new candidate FIGISC national series — 2026-11-25

[Verified recovery handoff and extraction audit](../gap-recovery/RECOVERY_HANDOFF_REVIEW_20261125.md): **754 new candidate margin cells**, complete Jan 2000–May 2024 monthly gross margin and 1996–2025 annual industrial residual for both fuels. Industrial residual, theoretical gross margin and network net-of-biofuel margin remain independent. Petrol Jan 2002 original arithmetic residual 0.14 EUR/klt retained without correction. Network statistics and archived MIMIT charts pending normalization. Prior S09 scope unchanged until new archive retention and SQL validation.

[Shared gap-recovery workspace](../gap-recovery/README.md) is the single location for recovery tools, candidate exports, validation evidence, source routing and outstanding gaps. Final recertified dataset outputs will live in their respective source directories; no candidate row is currently part of the certified exports.

## Historical recovery final status — 2026-11-26

[Shared recovery discrepancy register](../gap-recovery/DISCREPANCIES.md) and [final additive S09 review](../gap-recovery/README.md#final-additive-s09-review--2026-11-26) document recovered sources, still unavailable reports, semantic mismatches, exclusions and retained conflicts. The expanded original-cell scope passed real SQL Server 2022 and is certified; earlier gap descriptions refer to the frozen base corpus. No interpolation, inferred equivalence or unverified correction. See [certificate](CERTIFICATION.md#additive-recovery-certification--2026-11-26).
