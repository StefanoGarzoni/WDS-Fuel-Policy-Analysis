# Baseline textless page review — 2026-11-30

[Dataset recovery](README.md) · [Machine-readable evidence](recovery_20261130/textless_base_review.json) · [Pinned baseline originals](../processed/github_archive_manifest.json).

Seven original PDFs from asset 811775968; owner supplied a review transport with exact original PDF bytes. Reviewer verified ZIP CRC, full PDF SHA-256/size for all seven members, and visual inspection of all 15 requested pages plus RGB render at 2x. All had zero native text. Fourteen were entirely white (all channels minimum and maximum 255); one is a cover with title/logo and decorative word cloud, not a quantitative table.

| PDF SHA-256 prefix | One-based PDF pages | Disposition |
| --- | --- | --- |
| 3072c783 | 2 | White |
| 65324173 | 2, 123 | White |
| 814d97e1 | 1 | 2013 cover |
| 81c153ba | 2, 129 | White |
| 8bda8803 | 2, 4, 135 | White |
| 9be6eb92 | 2, 4, 130, 131 | White |
| ba984017 | 2, 131 | White |

No data rows or snapshots added. The 15-page missing-original review gate is closed; the other 28 of 43 textless pages were previously screened by topic only, not certified extraction. No claim of exhaustive source coverage. Originals already pinned in private GitHub Releases; the review transport is not a new raw source.

To reproduce, retrieve the original archive by pinned hash, use the exact member paths from the JSON, verify PDF SHA-256 and sizes, load each PDF with PyMuPDF, inspect page.get_text().strip() and render with fitz.Matrix(2, 2), alpha=False. Check the RGB extrema and visually inspect the nonwhite cover. No OCR required.
