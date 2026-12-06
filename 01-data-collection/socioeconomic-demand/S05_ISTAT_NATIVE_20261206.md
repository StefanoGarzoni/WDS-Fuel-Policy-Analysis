# Category 4 — ISTAT SDMX native normalization (2026-12-06)

**Status:** selected native SDMX representation and physical response reconstruction PASS. S05 partial for Economic Controls and Tourism Seasonality; no S06/S09 or SQL Server execution. Historical semantic selection, traffic documents, cross-flow/cross-provider selection and real SQL still pending.

## Input and reproduction

[prepare_istat_native.py](prepare_istat_native.py), Git blob f0036c1d8243bc370fe48c524debc2fa865e1d28, SHA-256 b2386b04fb2b3b35d5d3df4f1525b96dc2a0795d493dacbec3adbb6f8061e635. Python 3.11+ and lxml; actual reviewer Linux runtime. Pins three immutable originals (economic baseline 66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47, employment recovery 8c7dc01c3ab51149c9fcff9ecd614ec3a845cf4eea9d0b4c43d111f60736fb74, tourism R1 629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b). Each raw data and DSD object verified against size and SHA; receipt/manifest equality, exact flow identity, referenced DSD dimension code membership, native frequency/period, series/period uniqueness and owner census verified.

Actual full selected scope executed in five disjoint groups after monolithic runtime limit. All 19 normalized scopes, all 23 flows and all 27 physical responses covered. First 11 scopes also repeated byte-identically against prior partial run. Remaining eight scopes passed one complete encode/decode physical reconstruction; do not claim a second full run. [Manifest](istat_native_normalization_qa.json) records every output pin, semantic hash, counts, five report SHA pins and exact replay groups, not the original full group report bytes. Original detailed per-response fingerprints reproduced by the runner. [Synthetic tests](test_istat_native.py), SHA-256 6c5a5fd28bfb89a48edee43da6ee61fe968af24ebac7d2205a584ff631ace24c, 11/11 actual PASS, including exact duplicate merge, value/flag conflict, missing element vs empty value, duplicate period, invalid dimension code, bad period, bad numeric token and unexpected child.

```sh
python test_istat_native.py
python prepare_istat_native.py --economic WDS_CAT4_ISTAT_CONTROLS_20261204-210312_EVIDENCE.zip --employment WDS_CAT4_ISTAT_EMPLOYMENT_R3_20261205-150811_EVIDENCE.zip --tourism WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip --out native_istat
```
For bounded execution add `--scopes` and the scopes in one manifest replay group, use separate output directory per group. Compare exact report SHA (same gzip/runtime), output hashes and semantic hashes. Full originals retained unchanged. Tourism R1 publication remains pending rights/scope disposition; the output is reconstructible from pinned selected source bytes, not a local-only canonical dependency.

## Actual counts

| Scope | Physical positions | Unique native positions | Repeats |
| --- | ---: | ---: | ---: |
| Economic baseline + employment windows | 4389173 | 4339853 | 49320 |
| Tourism five flows | 1110101 | 625547 | 484554 |
| Total | 5499274 | 4965400 | 533874 |

Physical numeric 5441252, missing 58022; unique numeric 4907527, missing 57873; 58320 native series across 19 scope namespaces. 34,334,831 bytes of compressed JSONL. Repeats are 533725 numeric and 149 missing. No conflicting shared observation accepted. All other economic flow scopes distinct, including four index bases, 59 labour editions and two overlapping quarterly account flows. The 12969 proven common GDP values remain independently represented at the native scope layer until the explicit analytical equivalence rule is implemented. No cross-provider dedup, rounding-based match or count of final independent analytical facts.

## Representation and provenance

Each file header carries source ID, scope and exact response data SHA, flow, DSD identity and metadata SHA. Each subsequent record is [sorted native dimension pairs, period-keyed payloads, physical bindings]. Payload is [exact XML value token or null, sorted series attributes, sorted observation attributes, value-element presence]. Bindings are [response SHA, 1-based series ordinal, original observation period sequence], preserving original observation ordinal and allowing reconstruction of each physical response's ordered series/obs payload. Observation key includes scope and native series/period. Group only the employment windows under the same flow and the five tourism flows under the shared DSD, rejecting any differing payload at a common native key. Source raw XML carries full header, namespace, attribute order and original bytes; canonical fingerprints cover normalized dimension/attribute pairs and ordered series/observations, not original XML serialization. No blanket validation of attribute code semantics claimed; exact native attributes retained. Every source series fingerprint reconstructed from written export, every fact referenced, no orphan binding, no duplicate ordinal within response, exact semantic output fingerprint. This is a local roundtrip proof, not SQL integrity or complete analytical reconciliation.

Candidate SQL factoring: store native scope/dimension key and shared attributes once per series or attribute-set identity; store per-period payload and exact value-element presence, physical source locator/binding with referenced response. Preserve all facts including missing tokens and flags. Compare SQL physical storage and query plans before final schema. No new numbered migration. Main checked c1e7e1ee0607fbae1901d8ba59e99ad0962fb431, no main edits. Isolated MASE migration reconciliation pending. Category remains 1/7 S09. Next: reviewed remaining historical tables and quantitative traffic extraction, cross-provider/UNRAE overlap, physical SQL and cumulative owner gate.