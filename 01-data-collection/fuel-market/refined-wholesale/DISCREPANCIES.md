# Discrepancy Register — refined-wholesale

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

## Open source audit (2026-11-24)

| ID | Issue | Required resolution | Status |
| --- | --- | --- | --- |
| CIF-SRC-01 | MIMIT indexes contain quarterly reports and monthly dashboards, not a downloadable primary quote feed; cached views differ in newest report vintage. | Freeze both actual live index HTMLs and all relevant linked originals, record exact source URL, bytes, SHA and retrieval time; compare discovered links against indexed coverage. | Open; collector prepared, real bytes pending |
| CIF-SRC-02 | FIGISC publishes retrospective annual/monthly reports attributed to commercial and public sources; reported scope does not establish full row coverage. | Inspect exact PDF tables and labels, distinguish frequency, market basis and units, document overlaps/coverage. | Open |
| CIF-RIGHTS-01 | Public access does not prove a right to redistribute third-party commercial quotations. | University authorization for academic use reported by project owner on 2026-11-24; proceed with collection for the private academic repository, preserving attribution. No independent public redistribution license asserted. | Not a collection blocker |
| CIF-EXTRACT-01 | Monthly ministerial charts contain printed rounded component labels; some other charts have unlabeled points. | Capture exact printed values with original page/label/precision; mark unlabeled points unavailable, not fabricated observations. | Open |
| CIF-UNIT-01 | EUR/litre, EUR/1000 litres, USD/tonne and USD/barrel may coexist. | Normalize equivalent volume units exactly only; no mass/volume or FX conversion without documented source methodology. Preserve original unit. | Open |

### First original handoff findings

See [source handoff audit](SOURCE_HANDOFF_AUDIT_20261124.md). CIF-SRC-01: 24 monthly report URLs 404 (Jan 2024–Dec 2025); retrospective month labels cover Jan 2024 onward in successful 2026 reports. CIF-SRC-02: two FIGISC plugin download URLs 500; direct attachment URLs found in the original HTML. CIF-UNIT-01: FIGISC annual table diesel $/LT vs EUR/L heading and matching table on p. 9 requires verification. CIF-EXTRACT-01: all PDFs have native text; graph labels require coordinate alignment, not OCR or inferred plotted values. All remain documented pending final reconciliation.

## Normalization decisions (2026-11-25)

The [README source-content audit](README.md#normalization-review--2026-11-25) is authoritative for actual report scope and handling. CIF-UNIT-01 resolved for the source header by exact 25-row corroboration between FIGISC tables 3 and 4 (diesel original $/LT header retained; canonical EUR/L). CIF-EXTRACT-01: native printed labels only; 436 quarterly quote slots not uniquely validated, union of MIMIT publication families has no month/product gaps 2022-01–2026-10. CIF-SRC-01/02 remain explicit inaccessible vintage gaps. Two cross-family quote discrepancies of EUR 0.01/L retained separately. 2024 annual partial distinguished; 4-market USD/bbl regional quotes not conflated with CIF MED. Original archive retention and real SQL passed on 2026-11-25; [S09 certificate](CERTIFICATION.md). Inaccessible source vintages remain open for future recovery, not fabricated. [QA](processed/extraction_qa.json).

## Historical expansion audit — 2026-11-25

[Historical gap recovery investigation](../gap-recovery/HISTORICAL_GAP_RECOVERY_20261125.md) identifies alternate official MIMIT URLs, additional FIGISC annual and service/network margin releases, and older OPEC/IEA spot price report candidates. Historical search plan; subsequent recovery results are tracked in the shared workspace. Prior frozen S09 scope unchanged. The 1970 horizon remains a research target, not a claim of full source coverage.

## Recovered originals and new candidate FIGISC national series — 2026-11-25

[Verified recovery handoff and extraction audit](../gap-recovery/RECOVERY_HANDOFF_REVIEW_20261125.md): 145/161 candidate PDFs, including 22/24 missing MIMIT vintages and both missing FIGISC attachments. **2,262 new candidate wholesale source cells** cover Jan 2000–May 2024 monthly and 1996–2025 full annual periods, with exact source unit/precision and table references. 1997 is present despite 2025 edition cover saying 1998; data rows govern. Prior S09 scope unchanged; retention, remaining families and real SQL validation pending. The source-gap findings above refer to the earlier frozen corpus, not the recovered candidate archive.

[Shared gap-recovery workspace](../gap-recovery/README.md) is the single location for recovery tools, candidate exports, validation evidence, source routing and outstanding gaps. Final recertified dataset outputs will live in their respective source directories; no candidate row is currently part of the certified exports.

## Historical recovery final status — 2026-11-26

[Shared recovery discrepancy register](../gap-recovery/DISCREPANCIES.md) and [final additive S09 review](../gap-recovery/README.md#final-additive-s09-review--2026-11-26) document recovered sources, still unavailable reports, semantic mismatches, exclusions and retained conflicts. The expanded original-cell scope passed real SQL Server 2022 and is certified; earlier gap descriptions refer to the frozen base corpus. No interpolation, inferred equivalence or unverified correction. See [certificate](CERTIFICATION.md#additive-recovery-certification--2026-11-26).
