# Category 4 — remaining native SQL owner PASS (2026-12-06)

**PASS: nine owner gates and independent evidence review. Not a new dataset S09 or cumulative database build.** Original owner ZIP WDS_CAT4_REMAINING_20261206-184204-115168_EVIDENCE.zip (16776 bytes), SHA256 ab62f1397716f1766fc41e8e89506cdf63224dbd8b21f07bfa12481d09511ddc. CRC, unique inventory and all 16 output member SHA256/size checks PASS; gate report SHA256 543f648382433fa2333fc97467af30c94198924d4d27a009a04a8aa1f1f709a7; SQL report SHA256 47058d0a71802d93fc69a556661b4b0fee1163692c6a922e4da3147545454e36. Original ZIP publication pending; do not imply remote original availability. Owner commit 958a21e2201c44c3b36bc26cb434ffd5cdb6dc7b, runner SHA256 24a303911c224d94212c030e7b8d041f9a1874f1ea149ebbcc183b866d65a0e4.

## Verified counts

| Measure | Result |
| --- | ---: |
| Normalization groups | 5 |
| Native scopes / flows / responses | 19 / 23 / 27 |
| Series | 58320 |
| Physical numeric / missing | 5441252 / 58022 |
| Unique numeric / missing | 4907527 / 57873 |
| Physical total / unique total / repeats | 5499274 / 4965400 / 533874 |
| Unprojectable DECIMAL(38,12) | 0 |
| SQL double readback | 19/19 |
| Measured SQL scope seconds (load + verification) | 646.016 |
| Min sampled host free bytes | 22172504064 |

Five actual group QA SHA256 equal all frozen replay group pins in istat_native_normalization_qa.json: e7daa86f6a085352f2e2ad6eb05719bfd069acdd5a257c097bc3f1112f8dd203; 098ea0a93de95e550efeceb5219aaefcee1b637b271c8054e024929a3d01b398; b3fbcd96c80cd2bd44b27175c56ee9e522cef85a9afe6912201c53ae19699eae; 66855f281b6eca9dacbb49a3c7003ce61bb872dddb97deda2beeb1ac1fdc3276; 067fc321665624bc2f339a5a43633427b4cd7909aaf55c628aaec51f6908ca3a. Each SQL scope matches group semantic SHA, series count, both state censuses and every physical response fingerprint. All double_readback flags true. SQL Server 16.0.4325.4, image sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f; Python 3.11.4, lxml 6.2.1, PyMuPDF 1.26.7, pyodbc 5.2.0. Actual SQL performed by owner, not independently rerun. Scope-by-scope isolation, not simultaneous storage.

## Selected residual export replays

All four verified cache reuses, exact frozen export pins: historical macro 36074 cells (373128d7774b8add0ce01b249a1c1ee51496baec70412fec6f60395c84f459d6); historical tourism 1174 cells (03e629be0635ccc5d9d675255c477d7784c01c00046260c0b9166ac823af7b93); MIT 260 cells (4e0705bf6476e1f784e8012d73a1243fdc9157c48b103c8597d5f09b25b6c668); oil 151522 revisions (4faf9c2965c984989fd1d8d6fdd382e0a1969c68df6d768662f54e4437dcbe24). These are replay proofs, not new SQL verification. Earlier R1 path/dependency failures resolved.

## Next

Both native formats now have full actual sequential SQL proof (Eurostat 11/11, ISTAT 19/19). Do not rerun without material change. Promote only after canonical registry/loader, document and oil SQL proof, semantic/disposition audit, rights-filtered publication, and integration. Category remains 1/7 S09. Main at 620d4c1a2777bd465a64d82b15332081785868be, schema 001–077; no main edits. MASE 069 collision still pending.
