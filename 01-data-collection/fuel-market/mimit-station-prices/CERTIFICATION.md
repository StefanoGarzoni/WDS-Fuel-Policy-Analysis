# MIMIT historical station prices — S09 · Analysis Ready

**Certified 2026-11-24.** Scope: all 47 available original price archives, 2015 Q1–2026 Q3, separately from the historical station registry and current 2026-11-22 daily snapshot. **No GitHub Actions compute was needed for the five recovery tests or this certification.**

## Source and complete SQL row conservation

| Measure | Verified |
| --- | ---: |
| Original source price archives | 47 |
| Original price observations | **385,935,353** |
| Original canonical price facts verified field-by-field in SQL Server 2022 | **385,935,154** |
| Source rows quarantined (182 corrupt suffix + 14 nonphysical prices) | **196** |
| Identical original duplicates | **3** |
| Unexplained difference | **0** |
| Original source days with price data verified in SQL | **4,277** |
| Verified original SQL quarters | **47/47** |

All original commercial labels are retained. The 98,394,059 canonical rows with labels lacking a validated family/unit mapping retain NULL canonical classifications; 196,517 low-price flags are retained without automatically discarding observations. Original date-only communication values are not assigned invented times. No missing source day is imputed. All 94 price and registry original TARs are retained in [GitHub Releases](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases), with [SHA-256 inventory](manifest/github_release_assets.json). The [S06 source ledger](processed/2015_2026_all_fuel_original_price_s06_qa.json) is unchanged.

## Genuine SQL verification and provenance

**42 historic successful hosted jobs** and **5 local successful SQL Server 2022 Developer quarter proofs**; all 47 have complete canonical source-count and per-field SQL comparison proof, second import zero new rows, intentional alteration detected and rollback. The new local tests used day-bounded staging, verified the exact original commercial-label binary SHA-256 key, and cleaned up the disposable database.

| Original SQL run | Selected quarters | Run status / job status | Tested commit |
| --- | ---: | --- | --- |
| [45190269813](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45190269813) | 36 | failure; selected jobs all success | `29e631b7fb63820a5ef831fa01636c431753fe4e` |
| [45203451590](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45203451590) | 3 | success; selected jobs all success | `6b691eccf09754cc867f91ceb7b92ecca91e862c` |
| [45203594473](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45203594473) | 2 | failure; selected jobs all success | `c36a0ebcbd402c62a93961a7328862a1e317df62` |
| [45210145501](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45210145501) | 1 | failure; selected jobs all success | `760d9b033044e591cd89fbbd789e8db6ce8009e5` |

Only individually successful jobs with original published artifacts are included; a failed aggregate workflow is not treated as successful. All 42 selected job results, tested code revisions and artifact metadata were independently checked through GitHub. Artifact contents are the owner-downloaded original artifacts preserved in the supplied handoff; they were not independently redownloaded byte-for-byte. The five local executions are owner-run and reviewed, not independently rerun.

| Local source quarter | Canonical rows | Verified source days | Execution |
| --- | ---: | ---: | --- |
| 2020 Q4 | 9,120,825 | 91 | SQL Server 2022 Developer local |
| 2025 Q4 | 8,549,398 | 92 | SQL Server 2022 Developer local |
| 2026 Q1 | 8,336,057 | 90 | SQL Server 2022 Developer local |
| 2026 Q2 | 8,469,976 | 91 | SQL Server 2022 Developer local |
| 2026 Q3 | 8,478,146 | 91 | SQL Server 2022 Developer local |
| **Total local** | **42,954,402** | **455** | **5/5** |

The original Windows checkout SHA-256 values of the normalizer and verifier match the committed code with CRLF line endings. See [machine-readable S09 evidence](processed/2015_2026_historical_price_s09_evidence.json) and [local execution procedure](LOCAL_SQL_S09_HANDOFF.md).

## Independent review and immutable proof archive

[Original 47-quarter handoff ZIP](processed/WDS_MIMIT_47_ORIGINAL_SQL_S08_HANDOFF.zip), preserved byte-for-byte, SHA-256:

```text
1ec230256d15123381eacbe9d56eecdb36036cdeeb766d3782aed4340be96ac1
```

All **196** listed file checksums verified. The complete 47-quarter S06 reconciliation is identical to the preexisting committed ledger, the original source archive SHA values match the Release inventory, each source/SQL report and exception ledger matches its source hashes and row counts, and the five local attestations match the tested code and SQL Server 2022 major version. The archive contains the unmodified S08 reports, local attestations, original source exception ledgers and 47-quarter provenance. S08 did not self-certify S09; this review is the separate lifecycle decision.

Reverify the archive without a hosted runner from repository root:

```powershell
python 01-data-collection/fuel-market/mimit-station-prices/verify_offline_s09_handoff.py
```

Add `--check-github` to independently recheck the historical run, job and artifact metadata through authenticated GitHub CLI while the original artifacts remain available. The read-only verifier accepted the authentic ZIP and rejected modified ZIP bytes and a changed S06 ledger during review.

## Scope and limitations

- Shared canonical [station-price DDL 007](../../database/schema/007_station_fuel_prices.sql), [binary original-label key migration 025](../../database/schema/025_mimit_price_original_fuel_binary_key.sql), and [same-day view 009](../../database/schema/009_station_price_registry_view.sql). SQL proofs establish real isolated test integration, **not a persistent production WDS database**.
- The independently certified [historical registry](../mimit-station-registry/CERTIFICATION.md) comprises 94,609,790 unique original station-day records. S04 full-source exact-day QA documented 992,350 original source-price rows without matching same-day registry data; no future metadata is inferred. [Real SQL cross-source join tests](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45158443326) verified 137,247 original price records on two dates, preserving 133 unmatched. **This is not a full-history SQL cross-source join test.**
- Source vintages are not silently expanded. The 1970 acquisition floor applies only where original observations exist. 2026 Q4 is not part of this certified vintage.
- Original TARs, normalizers, exact hashes, source reports and real SQL evidence allow reproducing the normalized full-source exports. Large normalized CSVs are not all committed to Git; no permanent database deployment is claimed.

**Lifecycle: S09 for this original source vintage.** Category 1: 11/13 datasets S09; CIF MED refined wholesale quotations and theoretical retail distribution margins remain S02.
