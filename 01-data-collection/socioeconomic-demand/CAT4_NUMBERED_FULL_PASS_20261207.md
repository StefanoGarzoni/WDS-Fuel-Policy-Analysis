# Category 4 — numbered integration independent evidence review (2026-12-07)

**PASS for the executed bounded scope; S09 remains 1/7.** Owner evidence WDS_CAT4_NUMBERED_FULL_20261207-150422-273832_EVIDENCE.zip, 15,251 bytes, SHA-256 `eb54fbaf3ee4e029a7b250c827f6f2394d4a94063144b14b85a9c2348163ea84`. Independent CRC, 5 unique members and all four manifest output byte sizes/SHA-256 PASS. Terminal exit 0. SQL Server 16.0.4325.4, pinned image sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f. 81 migrations and 677 wds objects reported; trusted schema, all seven scopes coexist in isolated SQL, no stage residue, unchanged schema, per-batch committed replay zero.

| Scope | Series | Numeric | Missing |
| --- | ---: | ---: | ---: |
| nama_10r_2hhinc | 12372 | 276008 | 33292 |
| road_go_ta_tott | 3636 | 67673 | 30499 |
| road_go_tq_tott | 3636 | 267171 | 260049 |
| tour_occ_arm | 2030 | 305015 | 592245 |
| tour_occ_nim | 2026 | 311871 | 581595 |
| tour_occ_nin2m | 158160 | 576724 | 372236 |
| tourism | 11851 | 622356 | 3191 |
| Total | 193711 | 2426818 | 1873107 |

2,789,783 inserted canonical physical rows across the seven scope data tables; compressed missing-run counts are not missing positions. Twelve exact national tourism mappings, 1,008 provider pairs with complete 84-month 2019–2025 coverage, 168 MASE petrol/diesel price-to-national-nights joins. ISTAT primary only for verified mapping, Eurostat reference, no provider sum or release-date inference. Evidence reports exact stage/canonical double readback; not a new independent execution. Previous oil ZIP confirmed remote blob 0114dd1e4b5ef45b418d656edb074f2efb7a5f25 in 15cbc4cafbb5389ee938cd5e47afc10a4316608b. Current numbered ZIP byte publication pending owner-side exact archival, included in next gate.

Remote branch 15cbc4cafbb5389ee938cd5e47afc10a4316608b, main 2083a2ab1ef28c2cb18389fa78153bd759888a25, branch ahead 66 / behind 0; compare shows only additive 078–081 migrations, no edits to 001–077. No main modifications. No repeated oil or seven-scope full SQL gate. See [remaining gate](CAT4_REMAINING_CANONICAL_GATE_20261207.md).
