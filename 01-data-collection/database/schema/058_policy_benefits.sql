-- Vehicle ownership-tax benefits, one row per provision text version (ev-tax-benefits).
-- Depends on 001 (provenance). Values are transcriptions of the cited text; NULL means not stated or not verified.
IF OBJECT_ID(N'wds.policy_benefits',N'U') IS NULL
CREATE TABLE wds.policy_benefits (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 benefit_code varchar(64) NOT NULL,
 country_code char(2) NOT NULL,
 jurisdiction_level varchar(16) NOT NULL,
 jurisdiction_code varchar(16) NOT NULL, -- ISO 3166-1 country or ISO 3166-2 region
 authority nvarchar(64) NOT NULL,
 act_code varchar(32) NOT NULL,
 provision nvarchar(64) NOT NULL,
 text_version_label nvarchar(64) NOT NULL,
 benefit_type varchar(48) NOT NULL,
 powertrain varchar(24) NOT NULL,
 vehicle_scope_original nvarchar(256) NOT NULL,
 benefit_value_original nvarchar(256) NOT NULL,
 payable_share decimal(5,4) NULL, -- share of the ordinary tax still due (0 = exemption)
 max_reduction_pct decimal(5,2) NULL, -- ceiling of an optional reduction, as written
 duration_original nvarchar(256) NULL,
 duration_years tinyint NULL,
 duration_start_basis varchar(32) NULL,
 eligibility_from date NULL, -- registration/retrofit window stated by the text
 eligibility_to date NULL,
 benefit_end_cap date NULL,
 valid_from date NULL, -- validity of this text version; NULL when not established by the snapshot
 valid_to date NULL,
 validity_basis varchar(40) NOT NULL,
 text_status varchar(32) NOT NULL,
 text_original nvarchar(max) NOT NULL,
 quality_flag varchar(128) NULL,
 retrieved_at_utc datetime2(0) NOT NULL,
 CONSTRAINT PK_policy_benefits PRIMARY KEY(source_id,source_snapshot_sha256,benefit_code),
 CONSTRAINT UQ_policy_benefits_natural UNIQUE(source_id,jurisdiction_code,act_code,provision,text_version_label,powertrain),
 CONSTRAINT FK_policy_benefits_snapshot FOREIGN KEY(source_id,source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_policy_benefits_level CHECK(jurisdiction_level IN('NATIONAL','FEDERAL','REGIONAL','MUNICIPAL')),
 CONSTRAINT CK_policy_benefits_type CHECK(benefit_type IN('OWNERSHIP_TAX_EXEMPTION','OWNERSHIP_TAX_REDUCTION',
  'MUNICIPAL_OPTIONAL_TAX_REDUCTION_CAP')),
 CONSTRAINT CK_policy_benefits_share CHECK(payable_share IS NULL OR payable_share BETWEEN 0 AND 1),
 CONSTRAINT CK_policy_benefits_pct CHECK(max_reduction_pct IS NULL OR max_reduction_pct BETWEEN 0 AND 100),
 CONSTRAINT CK_policy_benefits_value CHECK(payable_share IS NOT NULL OR max_reduction_pct IS NOT NULL),
 CONSTRAINT CK_policy_benefits_interval CHECK(valid_to IS NULL OR (valid_from IS NOT NULL AND valid_to>=valid_from)),
 CONSTRAINT CK_policy_benefits_window CHECK(eligibility_to IS NULL OR eligibility_from IS NULL OR eligibility_to>=eligibility_from),
 CONSTRAINT CK_policy_benefits_basis CHECK(
  (validity_basis='CONSOLIDATED_CURRENT_AT_RETRIEVAL' AND valid_from IS NULL AND valid_to IS NULL) OR
  (validity_basis IN('NORMATTIVA_VERSION_INTERVAL','STATED_EFFECTIVE_DATE','BOE_FECHA_VIGENCIA') AND valid_from IS NOT NULL))
);
GO
-- Benefits whose text version is established as in force on @d (rows without a start date are excluded).
CREATE OR ALTER FUNCTION wds.policy_benefits_in_force_on(@d date) RETURNS TABLE AS RETURN
 SELECT * FROM wds.policy_benefits WHERE valid_from<=@d AND (valid_to IS NULL OR valid_to>=@d);
GO
-- Information-time view: only rows whose snapshot had been retrieved at @t (no backdating to enactment).
CREATE OR ALTER FUNCTION wds.policy_benefits_known_at(@t datetime2(0)) RETURNS TABLE AS RETURN
 SELECT * FROM wds.policy_benefits WHERE retrieved_at_utc<=@t;
GO
