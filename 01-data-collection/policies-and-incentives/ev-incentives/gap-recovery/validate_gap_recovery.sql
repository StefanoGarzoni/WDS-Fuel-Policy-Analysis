-- Gap-recovery same-source and regression checks. Read-only; any failed check raises an error.
SET NOCOUNT ON;
DECLARE @s varchar(64)='POLICIES_AND_INCENTIVES__EV_INCENTIVES_GAP_RECOVERY';
DECLARE @b varchar(64)='POLICIES_AND_INCENTIVES__EV_INCENTIVES';
DECLARE @r TABLE(check_name varchar(80), actual bigint, expected bigint);

INSERT @r SELECT 'gr_policy_events', COUNT(*), 4 FROM wds.policy_events WHERE source_id=@s;
INSERT @r SELECT 'gr_grant_terms', COUNT(*), 18 FROM wds.incentive_grant_terms WHERE source_id=@s;
INSERT @r SELECT 'gr_funding_lines', COUNT(*), 9 FROM wds.incentive_funding WHERE source_id=@s;
INSERT @r SELECT 'gr_view_keeps_term_grain', COUNT(*), 18 FROM wds.v_incentive_terms WHERE source_id=@s;
INSERT @r SELECT 'gr_snapshots_registered', COUNT(*), 5 FROM wds.source_snapshots WHERE source_id=@s;
INSERT @r SELECT 'gr_events_without_snapshot', COUNT(*), 0 FROM wds.policy_events e
 WHERE e.source_id=@s AND NOT EXISTS(SELECT 1 FROM wds.source_snapshots x WHERE x.source_id=e.source_id AND x.snapshot_sha256=e.source_snapshot_sha256);
INSERT @r SELECT 'gr_date_evidence_missing', COUNT(*), 0 FROM wds.policy_events WHERE source_id=@s AND date_evidence_sha256 IS NULL;
INSERT @r SELECT 'gr_announced_dates', COUNT(*), 0 FROM wds.policy_events WHERE source_id=@s AND announced_date IS NOT NULL;
-- Three wordings of one band never apply on the same day.
INSERT @r SELECT 'gr_wording_overlap', COUNT(*), 0 FROM wds.v_incentive_terms a JOIN wds.v_incentive_terms b2
 ON a.source_id=@s AND b2.source_id=@s AND a.article_ref=b2.article_ref AND a.term_id<b2.term_id
 AND a.valid_to>=a.valid_from AND b2.valid_to>=b2.valid_from
 AND ISNULL(a.applies_from,'19000101')<=b2.applies_to AND b2.applies_from<=a.applies_to
 AND a.applies_to>=ISNULL(a.applies_from,'19000101') AND b2.applies_to>=b2.applies_from;
-- The first wording is replaced the day it would start, so it never applies.
INSERT @r SELECT 'gr_first_wording_never_applies', COUNT(*), 0 FROM wds.v_incentive_terms WHERE measure_code='LAW_20120807_134' AND applies_to>=valid_from;
INSERT @r SELECT 'gr_replaced_wording_still_applies', COUNT(*), 0 FROM wds.v_incentive_terms WHERE source_id=@s AND superseded_on IS NOT NULL AND applies_to>=superseded_on;
-- Leakage: nothing is visible before its Gazette publication.
INSERT @r SELECT 'gr_known_before_first_publication', COUNT(*), 0 FROM wds.incentive_terms_known_at('2012-08-10') WHERE measure_code LIKE 'LAW_2012%' OR measure_code LIKE 'LAW_2014%';
INSERT @r SELECT 'gr_l164_not_visible_20141110', COUNT(*), 0 FROM wds.incentive_terms_known_at('2014-11-10') WHERE measure_code='LAW_20141111_164';
INSERT @r SELECT 'gr_l164_visible_20141111', COUNT(*), 6 FROM wds.incentive_terms_known_at('2014-11-11') WHERE measure_code='LAW_20141111_164';
INSERT @r SELECT 'gr_l228_terms_end_before_l164', COUNT(*), 0 FROM wds.incentive_terms_known_at('2014-11-11') WHERE measure_code='LAW_20121224_228' AND applies_to<>'2014-11-11';
INSERT @r SELECT 'gr_funding_2013_split', SUM(amount_eur), 50000000 FROM wds.incentive_funding WHERE measure_code='LAW_20120807_134' AND fiscal_year=2013 AND measure_item IN ('2a','2b');
-- Regression: the base source is untouched by the additive set.
INSERT @r SELECT 'base_policy_events', COUNT(*), 28 FROM wds.policy_events WHERE source_id=@b;
INSERT @r SELECT 'base_grant_terms', COUNT(*), 171 FROM wds.incentive_grant_terms WHERE source_id=@b;
INSERT @r SELECT 'base_funding_lines', COUNT(*), 110 FROM wds.incentive_funding WHERE source_id=@b;
INSERT @r SELECT 'base_certified_grant_terms', COUNT(*), 105 FROM wds.v_incentive_terms WHERE source_id=@b
 AND ISNULL(quality_flag,'') IN('','VALUES_BY_REFERENCE') AND measure_code NOT IN('DPCM_20260610','DD_20240923')
 AND ISNULL(superseded_on,'19000101') NOT IN('20200101','20200815');
-- Rows added to the certificate by this step (EVI-003, EVI-017): same filter, only the two acts.
INSERT @r SELECT 'additional_certified_grant_terms', COUNT(*), 21 FROM wds.v_incentive_terms WHERE source_id=@b
 AND ISNULL(quality_flag,'') IN('','VALUES_BY_REFERENCE') AND measure_code IN('DPCM_20260610','DD_20240923');
INSERT @r SELECT 'additional_certified_funding_lines', COUNT(*), 23 FROM wds.incentive_funding WHERE source_id=@b AND measure_code IN('DPCM_20260610','DD_20240923');

SELECT check_name, actual, expected, IIF(actual=expected,'PASS','FAIL') AS result FROM @r;
IF EXISTS(SELECT 1 FROM @r WHERE actual<>expected OR actual IS NULL) THROW 51200, 'Gap-recovery validation failed', 1;
