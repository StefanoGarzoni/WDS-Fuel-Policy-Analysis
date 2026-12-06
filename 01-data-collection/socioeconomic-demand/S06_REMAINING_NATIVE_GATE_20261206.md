# Category 4 — remaining native scope owner gate (2026-12-06)

Status: candidate staged after independent [full Eurostat sequential SQL PASS](S06_BATCHED_OWNER_PASS_20261206.md). Do not rerun Eurostat. No new S09 or canonical migrations.

## One owner intervention

[run_cat4_remaining_gate.py](run_cat4_remaining_gate.py) — SHA256 f73cf9e346490efaf1cb390fa295581cf9293f87b06e684184795c2d07e12bb6, Git blob ab4fbad9072f9a988c580d74d9ae8abbbb05febd. Compiled and executed local SQLite self-test: exact native fact and response-binding reconstruction twice; exact decimal projection including zero and unrepresentable precision; rejection of altered projection, value-element presence, binding period list and response metadata; rollback preserves prior proof. Earlier partial-run fixture confirms ZIP/error packaging. No real SQL Server execution here.

Reuse four pinned existing archives, no new data retrieval. The runner stages exact Git blobs, regenerates the four previously selected exports (36,074 historical macro cells, 1,174 historical tourism cells, 260 MIT road report cells, 151,522 oil revisions) and compares frozen QA/export pins; these four are normalization replays only, not SQL gates. PyMuPDF and lxml are required in existing Python environment. Export errors recorded independently; no ANAS internal-use documents included in the output evidence.

ISTAT: five bounded normalization groups covering 19 scopes, 23 flows and 27 responses; reusable verified gzip cache. 4,965,400 unique observations, 5,499,274 reconstructed response positions, 533,874 repeated positions. Candidate tables preserve scope/response metadata, exact dimension keys, raw value token including null vs empty, attributes, value-element presence and response series/period bindings; DECIMAL(38,12) only when exact. Load each scope sequentially in one isolated disposable container/database, verify all values and source bindings twice, compare semantic and original-response fingerprints, verify FK/CHECK trust; reuse the scratch database space between scopes. This is native SQL representation proof, not integrated analytical semantics or canonical idempotency.

Capacity: 16 GiB start, 12 GiB guard; Windows backing VHDX checked; database 2 GiB and log 1 GiB caps, 3 GiB RAM / 2 CPUs. Uses only newly created uniquely named container, loopback port, no existing persistent database changes. Free-space sampling cannot guarantee all other disk consumers remain unchanged. Output evidence retained on partial failure, no automatic skip of prior successful SQL scopes.

Command:
```sh
python run_cat4_remaining_gate.py --repo <repo> --downloads <Downloads> --cache <cache>
```

Return WDS_CAT4_REMAINING_*_EVIDENCE.zip. Success CAT4_REMAINING_OWNER_PASS_REVIEW_PENDING. The owner SQL gate remains pending. Later: canonical registry/loader, broader historical and traffic semantic dispositions, filtered archive publication, oil effective overlay validation against canonical baseline, actual simultaneous integration and S09. Category 4 remains 1/7. Original Eurostat evidence ZIP independently verified but original ZIP bytes not yet published on repository. Main and colleague's migrations unchanged.

[Remaining gate R2 retry](S06_REMAINING_RETRY_R2_20261206.md): R1 three export replays PASS, oil export generated but QA filename mismatch, ISTAT blocked by missing lxml. Corrected wrapper staged with verified cache reuse; real SQL pending.
