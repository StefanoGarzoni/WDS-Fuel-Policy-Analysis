-- EU energy-sanctions provisions whose product terms come from the provision they amend or renew (Category 5
-- eu-sanctions post-S09, EUS-005 / EUS-G2, rule by_reference_v1). Additive: 049 and 070 are unchanged. These rows are
-- kept out of wds.sanction_energy_provisions (070) because there product_terms are printed in the provision itself and
-- the certified v1 loader asserts its exact row count; here product_terms are copied from the referenced v1 provision
-- and product_terms_basis quotes the reference phrase verbatim with its target (event_code/provision_ref). The rows
-- describe certified v1 act events, so they carry the v1 source ID and act snapshot (FK to wds.policy_events).
IF OBJECT_ID(N'wds.sanction_energy_provisions_by_reference',N'U') IS NULL
CREATE TABLE wds.sanction_energy_provisions_by_reference (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 event_code varchar(128) NOT NULL,
 provision_ref varchar(64) NOT NULL,
 measure_type varchar(128) NOT NULL,
 product_terms nvarchar(512) NOT NULL,
 cn_codes nvarchar(1024) NULL,
 dated_phrases nvarchar(4000) NULL,
 application_date date NULL,
 application_date_phrase nvarchar(512) NULL,
 transition_end_date date NULL,
 transition_end_date_phrase nvarchar(512) NULL,
 quoted_text nvarchar(max) NOT NULL,
 product_terms_basis nvarchar(1024) NOT NULL, -- by_reference_v1: '<verbatim reference>' -> <event_code>/<provision_ref>[, ...]
 CONSTRAINT PK_sanction_energy_provisions_by_reference PRIMARY KEY (source_id, source_snapshot_sha256, event_code, provision_ref),
 CONSTRAINT FK_sanction_energy_provisions_by_reference_event FOREIGN KEY (source_id, source_snapshot_sha256, event_code)
  REFERENCES wds.policy_events(source_id, source_snapshot_sha256, event_code),
 CONSTRAINT CK_sanction_energy_provisions_by_reference_application CHECK ((application_date IS NULL AND application_date_phrase IS NULL)
  OR (application_date IS NOT NULL AND application_date_phrase IS NOT NULL)),
 CONSTRAINT CK_sanction_energy_provisions_by_reference_transition CHECK ((transition_end_date IS NULL AND transition_end_date_phrase IS NULL)
  OR (transition_end_date IS NOT NULL AND transition_end_date_phrase IS NOT NULL)),
 CONSTRAINT CK_sanction_energy_provisions_by_reference_text CHECK (LEN(quoted_text) > 0 AND LEN(product_terms) > 0),
 CONSTRAINT CK_sanction_energy_provisions_by_reference_basis CHECK (product_terms_basis LIKE N'by[_]reference[_]v1: ''%'' -> %')
);
GO
-- Publication-safe read, as 070's sanction_energy_provisions_known_at: visible only through an act already published.
CREATE OR ALTER FUNCTION wds.sanction_energy_provisions_by_reference_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT p.source_id, p.source_snapshot_sha256, p.event_code, p.provision_ref, p.measure_type, p.product_terms, p.cn_codes,
       p.application_date, p.application_date_phrase, p.transition_end_date, p.transition_end_date_phrase,
       p.product_terms_basis, e.gazette_publication_date AS published_date, e.public_known_date, e.effective_date
FROM wds.sanction_energy_provisions_by_reference p
JOIN wds.policy_events e ON e.source_id = p.source_id AND e.source_snapshot_sha256 = p.source_snapshot_sha256
 AND e.event_code = p.event_code
WHERE p.source_id = 'EVENTS_AND_NEWS__EU_SANCTIONS' AND e.public_known_date <= @as_of;
GO
