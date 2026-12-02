-- S08: cross-dataset and temporal checks. Expects charging-grants and ev-incentives loaded. Any failure THROWs.
SET NOCOUNT ON;
DECLARE @cg varchar(64)='POLICIES_AND_INCENTIVES__CHARGING_GRANTS', @ev varchar(64)='POLICIES_AND_INCENTIVES__EV_INCENTIVES', @n int;

-- 1. The same act in the shared policy_events table carries the same legal dates in both sources.
SELECT @n=COUNT(*) FROM wds.policy_events c JOIN wds.policy_events e ON e.source_id=@ev AND e.event_code=c.event_code
 WHERE c.source_id=@cg AND (c.document_date<>e.document_date OR c.gazette_publication_date<>e.gazette_publication_date);
IF @n<>0 THROW 52001,'Shared acts disagree on dates between charging-grants and ev-incentives',1;
SELECT @n=COUNT(*) FROM wds.policy_events c JOIN wds.policy_events e ON e.source_id=@ev AND e.event_code=c.event_code WHERE c.source_id=@cg;
PRINT CONCAT('S08 shared acts with ev-incentives, dates equal: ',@n);
IF @n<2 THROW 52002,'Expected DPCM_20220804 and DPCM_20260610 in both sources',1;

-- 2. Same home-charger percent and caps for DPCM 4 agosto 2022 in both sources (vehicle_category differs by label only).
SELECT @n=COUNT(*) FROM (
 SELECT percent_value,cap_eur FROM wds.incentive_grant_terms WHERE source_id=@cg AND measure_code='DPCM_20220804'
 EXCEPT SELECT percent_value,cap_eur FROM wds.incentive_grant_terms WHERE source_id=@ev AND measure_code='DPCM_20220804' AND vehicle_category=N'home charger') d;
IF @n<>0 THROW 52003,'DPCM 4 agosto 2022 home-charger terms differ from ev-incentives',1;
PRINT 'S08 DPCM 4 agosto 2022 home-charger terms equal across sources';

-- 3. No information leakage: no window opens, and no term starts, before the act that sets it exists.
SELECT @n=COUNT(*) FROM wds.incentive_application_windows w JOIN wds.policy_events p
 ON p.source_id=w.source_id AND p.source_snapshot_sha256=w.source_snapshot_sha256 AND p.event_code=w.measure_code
 WHERE w.source_id=@cg AND CAST(w.opens_at_local AS date)<p.document_date;
IF @n<>0 THROW 52004,'A window opens before its act is dated',1;
-- Terms may cover installations completed before the act (2022 installs were paid by a 2023 decree), so only the
-- act's own public date is used for forecasting: every term must have a known act date.
SELECT @n=COUNT(*) FROM wds.incentive_grant_terms t JOIN wds.policy_events p
 ON p.source_id=t.source_id AND p.source_snapshot_sha256=t.source_snapshot_sha256 AND p.event_code=t.measure_code
 WHERE t.source_id=@cg AND p.document_date IS NULL;
IF @n<>0 THROW 52005,'A term has no dated act',1;
PRINT 'S08 no window opens before its act; every term has a dated act';

-- 4. Mixed grains stay separate: monthly calendar join counts open MIMIT windows per month without summing funding kinds.
WITH m AS (SELECT CAST('2022-10-01' AS date) d UNION ALL SELECT DATEADD(month,1,d) FROM m WHERE d<'2027-01-01')
SELECT @n=COUNT(*) FROM m JOIN wds.incentive_application_windows w
 ON w.source_id=@cg AND w.program_code='MIMIT_BONUS_COLONNINE_DOMESTICHE' AND w.opens_at_local IS NOT NULL
 AND w.opens_at_local<DATEADD(month,1,m.d) AND COALESCE(w.closed_early_at_local,w.closes_at_local)>=m.d
OPTION (MAXRECURSION 100);
PRINT CONCAT('S08 month x open-window rows: ',@n);
IF @n<>9 THROW 52006,'Unexpected month x window count',1;

-- 5. Funding kinds are not summable: annual allocations of each MASE decree reconcile to their stated totals.
IF EXISTS (SELECT measure_code FROM wds.incentive_funding WHERE source_id=@cg AND funding_kind='annual_allocation'
 GROUP BY measure_code HAVING SUM(amount_eur) NOT IN (353159625,359943750))
 THROW 52007,'MASE annual allocations do not reconcile',1;
PRINT 'S08 MASE annual allocations reconcile to stated totals';
PRINT 'S08 ALL CHECKS PASSED';
