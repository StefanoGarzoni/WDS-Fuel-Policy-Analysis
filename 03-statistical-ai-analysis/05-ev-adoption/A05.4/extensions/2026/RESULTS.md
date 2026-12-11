Status: BLOCKED (EAFO 2026 quarters flagged partial/unverified; not run)

# A05.4 2026 extension - BLOCKED
EAFO 2026 quarters in `wds.v_eafo_quarterly_public_points` carry the quality flag `2026_partial_or_unverified_cutoff` (all four countries, Q1-Q4 2026), include a Q4 2026 that cannot be complete, and the French Q4 2026 value equals Q3 (203,950). They are excluded (`mobility_country_quarterly_2026.parquet` keeps charging columns as missing with `eafo_status`). Without a verified stock the 2026 regression cannot be extended; the main 2020Q1-2025Q4 result is unchanged. Ember Q1-Q3 2026 shares are in that panel for A05.1/A06 use.
