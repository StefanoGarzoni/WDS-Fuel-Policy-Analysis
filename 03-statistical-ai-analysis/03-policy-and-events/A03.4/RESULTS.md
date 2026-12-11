# A03.4 — Results

**REVIEWED — 2026-12-11.** P3-S05 archive SHA-256 `576dc8035b2b0568c27f4eddb068f1eedd246397af92e548d427d664e6c72a50`.

- [P] TF-IDF balanced logistic improves held-out agreement with rule labels: macro F1 .3227→.5865; accuracy .9380→.9594.
- 1,769 certified unmodified items (62 fuel, 38 energy, 1669 other); train 833, test 936. Test support 38 fuel, 20 energy, 878 other. Fuel F1 .6897, recall .5263 (20/38); energy F1 .0909, recall .05 (1/20); other F1 .9788. Classification metrics and confusion matrices independently recalculated from predictions. Rule labels, not independent gold; no semantic validity claim. Stratified 30-item review sample blank, independent reading remains pending. Official MIMIT only, coverage 2022-10-22 to 2026-12-04; no pre-source zero. Original extension beyond literature.

[QA](outputs/qa.json) · [Manifest](outputs/run_manifest.json) · [Outputs](outputs/) · [Figures](figures/). Exact artifact publication and committed-byte verification PASS in 2e21704.
