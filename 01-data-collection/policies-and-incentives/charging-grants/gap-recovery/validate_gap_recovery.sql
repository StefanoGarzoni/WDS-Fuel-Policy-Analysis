-- Post-S09 P06: checks of the charging-grants additive rows with the S09 v2 rows present. Any failure THROWs.
SET NOCOUNT ON;
DECLARE @cg varchar(64)='POLICIES_AND_INCENTIVES__CHARGING_GRANTS',
        @gr varchar(64)='POLICIES_AND_INCENTIVES__CHARGING_GRANTS_GAP_RECOVERY', @n int, @d decimal(18,2);

-- 1. Exact row counts for both sources (v1 unchanged by the additive load).
IF (SELECT COUNT(*) FROM wds.source_snapshots WHERE source_id=@gr)<>2
 OR (SELECT COUNT(*) FROM wds.incentive_programs WHERE source_id=@gr)<>1
 OR (SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@gr)<>2
 OR (SELECT COUNT(*) FROM wds.incentive_grant_terms WHERE source_id=@gr)<>1
 OR (SELECT COUNT(*) FROM wds.incentive_funding WHERE source_id=@gr)<>57
 OR (SELECT COUNT(*) FROM wds.incentive_application_windows WHERE source_id=@gr)<>1
 THROW 53001,'Additive row counts differ from 2/1/2/1/57/1',1;
IF (SELECT COUNT(*) FROM wds.source_snapshots WHERE source_id=@cg)<>68
 OR (SELECT COUNT(*) FROM wds.incentive_programs WHERE source_id=@cg)<>4
 OR (SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@cg)<>63
 OR (SELECT COUNT(*) FROM wds.incentive_grant_terms WHERE source_id=@cg)<>19
 OR (SELECT COUNT(*) FROM wds.incentive_funding WHERE source_id=@cg)<>49
 OR (SELECT COUNT(*) FROM wds.incentive_application_windows WHERE source_id=@cg)<>16
 THROW 53002,'S09 v2 row counts changed',1;
PRINT 'GR counts 2/1/2/1/57/1; v1 counts 68/4/63/19/49/16 unchanged';

-- 2. The two sources describe the same 2018 act with the same dates.
SELECT @n=COUNT(*) FROM wds.policy_events g JOIN wds.policy_events c ON c.source_id=@cg AND c.event_code=g.event_code
 WHERE g.source_id=@gr AND c.document_date=g.document_date AND c.gazette_publication_date=g.gazette_publication_date;
IF @n<>1 THROW 53003,'DPCM_20180201 dates differ between sources',1;
PRINT 'GR DPCM 1 febbraio 2018 dates equal to the S09 v2 row';

-- 3. Regional PNIRE amounts: 19 entities, three kinds each; totals as printed, two printed row differences only.
IF (SELECT COUNT(DISTINCT measure_item) FROM wds.incentive_funding WHERE source_id=@gr)<>19 THROW 53004,'Expected 19 regions',1;
SELECT @d=SUM(amount_eur) FROM wds.incentive_funding WHERE source_id=@gr AND funding_kind='mit_funds';
IF @d<>27716455.61 THROW 53005,'Sum of Fondi MIT differs',1;
SELECT @n=COUNT(*) FROM (
 SELECT measure_item, SUM(CASE funding_kind WHEN 'programme_total' THEN amount_eur ELSE -amount_eur END) diff
 FROM wds.incentive_funding WHERE source_id=@gr GROUP BY measure_item) x
 WHERE NOT (diff=0 OR (measure_item=N'Campania' AND diff=45.00) OR (measure_item=N'Sicilia' AND diff=-0.92));
IF @n<>0 THROW 53006,'Unexpected PNIRE row arithmetic',1;
PRINT CONCAT('GR PNIRE 19 regions, Fondi MIT ',@d,'; row differences only Campania +45.00 and Sicilia -0.92 (CG-021)');

-- 4. Lineage: every fact references an event of its own source and snapshot.
SELECT @n=COUNT(*) FROM wds.incentive_funding f LEFT JOIN wds.policy_events p
 ON p.source_id=f.source_id AND p.source_snapshot_sha256=f.source_snapshot_sha256 AND p.event_code=f.measure_code
 WHERE f.source_id=@gr AND p.event_code IS NULL;
IF @n<>0 THROW 53007,'Funding row without its event',1;

-- 5. Forecast safety: the 2000 term is invisible before its gazette publication and visible from it.
SELECT @n=COUNT(*) FROM wds.incentive_terms_known_at('2001-04-04') WHERE source_id=@gr;
IF @n<>0 THROW 53008,'2000 term known before publication',1;
SELECT @n=COUNT(*) FROM wds.incentive_terms_known_at('2001-04-05') WHERE source_id=@gr;
IF @n<>1 THROW 53009,'2000 term not known at publication',1;
PRINT 'GR term known from 2001-04-05 only';

-- 6. The application window is rule text only and its act is dated.
SELECT @n=COUNT(*) FROM wds.incentive_application_windows w JOIN wds.policy_events p
 ON p.source_id=w.source_id AND p.source_snapshot_sha256=w.source_snapshot_sha256 AND p.event_code=w.measure_code
 WHERE w.source_id=@gr AND w.opens_at_local IS NULL AND w.window_rule IS NOT NULL AND p.public_known_date='2001-04-05';
IF @n<>1 THROW 53010,'2001 window not as expected',1;
PRINT 'GR ALL CHECKS PASSED';
