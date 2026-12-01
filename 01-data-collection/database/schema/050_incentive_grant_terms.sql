-- Grant terms and funding lines, each tied to the legal act (policy event) that states them.
IF OBJECT_ID(N'wds.incentive_grant_terms',N'U') IS NULL
CREATE TABLE wds.incentive_grant_terms (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 term_id varchar(16) NOT NULL,
 program_code varchar(128) NOT NULL,
 measure_code varchar(128) NOT NULL,
 article_ref nvarchar(64) NOT NULL,
 vehicle_category nvarchar(64) NOT NULL,
 vehicle_condition nvarchar(256) NOT NULL,
 beneficiary nvarchar(256) NOT NULL,
 scrappage_condition nvarchar(128) NOT NULL,
 component varchar(32) NOT NULL,
 amount_eur decimal(18,2) NULL,
 percent_value decimal(9,4) NULL,
 cap_eur decimal(18,2) NULL,
 price_cap_eur decimal(18,2) NULL,
 valid_from date NULL,
 valid_to date NULL,
 superseded_on date NULL,
 quality_flag varchar(64) NULL,
 CONSTRAINT PK_incentive_grant_terms PRIMARY KEY(source_id,source_snapshot_sha256,term_id),
 CONSTRAINT FK_grant_terms_event FOREIGN KEY(source_id,source_snapshot_sha256,measure_code) REFERENCES wds.policy_events(source_id,source_snapshot_sha256,event_code),
 CONSTRAINT CK_grant_terms_measure CHECK((amount_eur IS NULL AND percent_value IS NOT NULL) OR (amount_eur IS NOT NULL AND percent_value IS NULL)),
 CONSTRAINT CK_grant_terms_nonneg CHECK(ISNULL(amount_eur,0)>=0 AND ISNULL(percent_value,0)>=0 AND ISNULL(cap_eur,0)>=0 AND ISNULL(price_cap_eur,0)>=0),
 CONSTRAINT CK_grant_terms_validity CHECK(valid_from IS NULL OR valid_to IS NULL OR valid_from<=valid_to)
);
GO
IF OBJECT_ID(N'wds.incentive_funding',N'U') IS NULL
CREATE TABLE wds.incentive_funding (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 funding_id varchar(16) NOT NULL,
 program_code varchar(128) NOT NULL,
 measure_code varchar(128) NOT NULL,
 article_ref nvarchar(64) NOT NULL,
 measure_item nvarchar(128) NOT NULL,
 fiscal_year smallint NOT NULL,
 funding_kind varchar(64) NOT NULL,
 amount_eur decimal(18,2) NULL,
 share_percent decimal(9,4) NULL,
 base_amount_eur decimal(18,2) NULL,
 CONSTRAINT PK_incentive_funding PRIMARY KEY(source_id,source_snapshot_sha256,funding_id),
 CONSTRAINT FK_funding_event FOREIGN KEY(source_id,source_snapshot_sha256,measure_code) REFERENCES wds.policy_events(source_id,source_snapshot_sha256,event_code),
 CONSTRAINT CK_funding_value CHECK(amount_eur IS NOT NULL OR share_percent IS NOT NULL)
);
GO
