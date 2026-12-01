-- Source-filtered copy of ../validate_ev_incentives_s08.sql for the combined database (v1 + gap-recovery rows).
-- Only change: known_before_first_publication counts rows of the v1 source (EVI-020). The v1 file is unchanged and certified.
-- S08 same-source checks. Read-only; any failed check raises an error.
SET NOCOUNT ON;
DECLARE @s varchar(64)='POLICIES_AND_INCENTIVES__EV_INCENTIVES';
DECLARE @r TABLE(check_name varchar(80), actual bigint, expected bigint);

INSERT @r SELECT 'policy_events', COUNT(*), 28 FROM wds.policy_events WHERE source_id=@s;
INSERT @r SELECT 'grant_terms', COUNT(*), 171 FROM wds.incentive_grant_terms WHERE source_id=@s;
INSERT @r SELECT 'funding_lines', COUNT(*), 110 FROM wds.incentive_funding WHERE source_id=@s;
INSERT @r SELECT 'view_keeps_term_grain', COUNT(*), 171 FROM wds.v_incentive_terms WHERE source_id=@s;
INSERT @r SELECT 'events_without_snapshot', COUNT(*), 0 FROM wds.policy_events e
 WHERE e.source_id=@s AND NOT EXISTS(SELECT 1 FROM wds.source_snapshots x WHERE x.source_id=e.source_id AND x.snapshot_sha256=e.source_snapshot_sha256);
INSERT @r SELECT 'date_evidence_not_in_acquisition', COUNT(*), 0 FROM wds.policy_events WHERE source_id=@s AND date_evidence_sha256 IS NULL;
INSERT @r SELECT 'unsupported_announced_dates', COUNT(*), 0 FROM wds.policy_events WHERE source_id=@s AND announced_date IS NOT NULL;
-- No day may carry both the replaced 2022 terms and the 2024 terms, nor 2024 and 2026.
INSERT @r SELECT 'overlap_2022_2024', COUNT(*), 0 FROM wds.v_incentive_terms a JOIN wds.v_incentive_terms b
 ON a.measure_code='DPCM_20220406' AND b.measure_code='DPCM_20240520' AND a.applies_to>=b.valid_from;
INSERT @r SELECT 'overlap_2024_2026', COUNT(*), 0 FROM wds.v_incentive_terms a JOIN wds.v_incentive_terms b
 ON a.measure_code='DPCM_20240520' AND b.measure_code='DPCM_20260610' AND a.applies_to>=b.valid_from;
INSERT @r SELECT 'replaced_wording_still_applies', COUNT(*), 0 FROM wds.v_incentive_terms WHERE source_id=@s AND superseded_on IS NOT NULL AND applies_to>=superseded_on;
INSERT @r SELECT '2022_terms_active_before_2022', COUNT(*), 0 FROM wds.v_incentive_terms WHERE measure_code IN('DPCM_20220406','DPCM_20220804') AND applies_from<'2022-05-16';
-- Certified scope (CERTIFICATION.md): the documented SQL filter must select the certified rows.
INSERT @r SELECT 'certified_grant_terms', COUNT(*), 105 FROM wds.v_incentive_terms WHERE source_id=@s
 AND ISNULL(quality_flag,'') IN('','VALUES_BY_REFERENCE') AND measure_code NOT IN('DPCM_20260610','DD_20240923')
 AND ISNULL(superseded_on,'19000101') NOT IN('20200101','20200815');
INSERT @r SELECT 'certified_funding_lines', COUNT(*), 87 FROM wds.incentive_funding WHERE source_id=@s AND measure_code NOT IN('DPCM_20260610','DD_20240923');
-- Leakage: nothing is visible before it was public.
INSERT @r SELECT 'known_before_first_publication', COUNT(*), 0 FROM wds.incentive_terms_known_at('2018-12-30') WHERE source_id=@s;
INSERT @r SELECT 'future_decree_visible_20240524', COUNT(*), 0 FROM wds.incentive_terms_known_at('2024-05-24') WHERE measure_code IN('DPCM_20240520','DPCM_20260610');
INSERT @r SELECT 'old_terms_shortened_too_early', COUNT(*), 0 FROM wds.incentive_terms_known_at('2024-05-24') WHERE measure_code='DPCM_20220406' AND applies_to<>'2024-12-31';
INSERT @r SELECT 'old_terms_not_shortened_after', COUNT(*), 0 FROM wds.incentive_terms_known_at('2024-05-25') WHERE measure_code='DPCM_20220406' AND applies_to<>'2024-05-24';
INSERT @r SELECT 'decree_2026_visible_20260625', COUNT(*), 0 FROM wds.incentive_terms_known_at('2026-06-25') WHERE measure_code='DPCM_20260610';
INSERT @r SELECT 'funding_2022_decree_2024_total', CAST(SUM(amount_eur) AS bigint), 650000000 FROM wds.incentive_funding WHERE measure_code='DPCM_20220406' AND fiscal_year=2024;

SELECT check_name, actual, expected, IIF(actual=expected,'PASS','FAIL') AS result FROM @r;
IF EXISTS(SELECT 1 FROM @r WHERE actual<>expected OR actual IS NULL) THROW 51100, 'S08 validation failed', 1;
