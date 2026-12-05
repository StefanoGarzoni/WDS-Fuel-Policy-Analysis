-- P06 checks for the eu-sanctions post-S09 rows (EUS-005 / EUS-G2, rule by_reference_v1, table 076) after the v1
-- loader and load_post_s09_sqlserver.sql. One row per check: name, PASS/FAIL; any FAIL raises at the end.
SET NOCOUNT ON;
DECLARE @s varchar(64) = 'EVENTS_AND_NEWS__EU_SANCTIONS';
DECLARE @r TABLE (check_name varchar(80), result varchar(4));
DECLARE @d TABLE (d date PRIMARY KEY);
INSERT @d SELECT DISTINCT public_known_date FROM wds.policy_events WHERE source_id=@s;
-- the target of each row: text after the last "' -> " of product_terms_basis (one target per row in this export)
DECLARE @t TABLE (event_code varchar(128), provision_ref varchar(64), phrase nvarchar(1024), target_event varchar(128), target_ref varchar(64));
INSERT @t SELECT p.event_code, p.provision_ref,
  SUBSTRING(p.product_terms_basis, LEN('by_reference_v1: ''')+1, LEN(p.product_terms_basis)-LEN('by_reference_v1: ''')-k.n-5),
  LEFT(k.tgt, CHARINDEX('/', k.tgt)-1), SUBSTRING(k.tgt, CHARINDEX('/', k.tgt)+1, 64)
 FROM wds.sanction_energy_provisions_by_reference p
 CROSS APPLY (SELECT RIGHT(p.product_terms_basis, CHARINDEX(' >- ''', REVERSE(p.product_terms_basis))-1) AS tgt) t0
 CROSS APPLY (SELECT t0.tgt, LEN(t0.tgt) AS n) k;

INSERT @r SELECT 'by_reference_7_rows_v1_counts_unchanged_307_466_310',
 IIF((SELECT COUNT(*) FROM wds.sanction_energy_provisions_by_reference)=7
 AND (SELECT COUNT(*) FROM wds.sanction_energy_provisions_by_reference WHERE source_id=@s)=7
 AND (SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s)=307
 AND (SELECT COUNT(*) FROM wds.sanction_energy_provisions WHERE source_id=@s)=466
 AND (SELECT COUNT(*) FROM wds.sanction_act_regimes WHERE source_id=@s)=310,'PASS','FAIL');
INSERT @r SELECT 'every_row_joins_its_v1_event_and_registered_snapshot',
 IIF((SELECT COUNT(*) FROM wds.sanction_energy_provisions_by_reference p JOIN wds.policy_events e ON e.source_id=p.source_id
      AND e.source_snapshot_sha256=p.source_snapshot_sha256 AND e.event_code=p.event_code
      JOIN wds.source_snapshots x ON x.source_id=p.source_id AND x.snapshot_sha256=p.source_snapshot_sha256)=7,'PASS','FAIL');
INSERT @r SELECT 'the_7_eus005_acts',
 IIF((SELECT STRING_AGG(event_code, ',') WITHIN GROUP (ORDER BY event_code) FROM wds.sanction_energy_provisions_by_reference)
     ='IR:32012R1067,IR:32015D1337,IR:32015R0229,IR:32015R1328,IR:32016D0036,IR:32016R0031,RU:32024D2026','PASS','FAIL');
INSERT @r SELECT 'no_key_in_both_070_and_076',
 IIF(NOT EXISTS (SELECT 1 FROM wds.sanction_energy_provisions_by_reference p JOIN wds.sanction_energy_provisions v
      ON v.source_id=p.source_id AND v.event_code=p.event_code AND v.provision_ref=p.provision_ref),'PASS','FAIL');
-- Lineage of the rule: the reference phrase is verbatim in the quoted text; the target is a v1 provision row; the
-- product terms are the target's product terms, copied unchanged.
INSERT @r SELECT 'basis_parsed_for_every_row',
 IIF((SELECT COUNT(*) FROM @t WHERE LEN(phrase)>0 AND LEN(target_event)>0 AND LEN(target_ref)>0)=7,'PASS','FAIL');
INSERT @r SELECT 'reference_phrase_verbatim_in_text',
 IIF(NOT EXISTS (SELECT 1 FROM @t t JOIN wds.sanction_energy_provisions_by_reference p ON p.event_code=t.event_code AND p.provision_ref=t.provision_ref
      WHERE CHARINDEX(t.phrase COLLATE Latin1_General_BIN2, p.quoted_text COLLATE Latin1_General_BIN2)=0),'PASS','FAIL');
INSERT @r SELECT 'target_is_v1_provision_with_same_product_terms',
 IIF((SELECT COUNT(*) FROM @t t JOIN wds.sanction_energy_provisions_by_reference p ON p.event_code=t.event_code AND p.provision_ref=t.provision_ref
      JOIN wds.sanction_energy_provisions v ON v.source_id=@s AND v.event_code=t.target_event AND v.provision_ref=t.target_ref
      WHERE v.product_terms COLLATE Latin1_General_BIN2=p.product_terms COLLATE Latin1_General_BIN2)=7,'PASS','FAIL');
INSERT @r SELECT 'dates_only_with_verbatim_phrase_3_transition_0_application',
 IIF((SELECT COUNT(transition_end_date) FROM wds.sanction_energy_provisions_by_reference)=3
 AND (SELECT COUNT(application_date) FROM wds.sanction_energy_provisions_by_reference)=0
 AND NOT EXISTS (SELECT 1 FROM wds.sanction_energy_provisions_by_reference WHERE
      (transition_end_date IS NOT NULL AND CHARINDEX(transition_end_date_phrase, quoted_text)=0)
      OR (application_date IS NOT NULL AND CHARINDEX(application_date_phrase, quoted_text)=0)),'PASS','FAIL');
-- Publication-safe read (076): nothing published on or after d is visible on d-1; on d exactly the rows up to d.
INSERT @r SELECT 'by_reference_known_at_no_leakage_every_date',
 IIF(NOT EXISTS (SELECT 1 FROM @d x CROSS APPLY wds.sanction_energy_provisions_by_reference_known_at(DATEADD(day,-1,x.d)) f WHERE f.public_known_date>=x.d)
 AND NOT EXISTS (SELECT 1 FROM @d x WHERE (SELECT COUNT(*) FROM wds.sanction_energy_provisions_by_reference_known_at(x.d))
      <>(SELECT COUNT(*) FROM wds.sanction_energy_provisions_by_reference p JOIN wds.policy_events e ON e.source_id=p.source_id
         AND e.source_snapshot_sha256=p.source_snapshot_sha256 AND e.event_code=p.event_code WHERE e.public_known_date<=x.d))
 AND (SELECT COUNT(*) FROM wds.sanction_energy_provisions_by_reference_known_at('9999-12-31'))=7,'PASS','FAIL');
INSERT @r SELECT 'v1_reads_unchanged_466_provisions_at_last_date',
 IIF((SELECT COUNT(*) FROM wds.sanction_energy_provisions_known_at((SELECT MAX(d) FROM @d)))=466,'PASS','FAIL');
INSERT @r SELECT 'constraints_present_076_and_trusted',  -- PK, 1 FK, 4 CHECK
 IIF((SELECT COUNT(*) FROM sys.objects WHERE parent_object_id=OBJECT_ID('wds.sanction_energy_provisions_by_reference') AND type IN ('PK','F','C'))=6
 AND NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)
 AND NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1),'PASS','FAIL');
SELECT check_name, result FROM @r ORDER BY check_name;
SELECT 'TARGET' AS diag, event_code, provision_ref, target_event, target_ref FROM @t ORDER BY event_code;
IF EXISTS (SELECT 1 FROM @r WHERE result='FAIL') THROW 52000, 'P06 check failed', 1;
