CREATE TABLE wds.cat4_oil_revision_pairs(pair_key CHAR(64) PRIMARY KEY, source_id VARCHAR(64) NOT NULL CHECK(source_id='FUEL_MARKET__OIL_IMPORTS_STOCKS'), dataset_code VARCHAR(16) NOT NULL CHECK(dataset_code IN ('nrg_stk_oilm','nrg_ti_oilm')), old_sha CHAR(64) NOT NULL, new_sha CHAR(64) NOT NULL, expected_rows INT NOT NULL, additions INT NOT NULL, revisions INT NOT NULL, status VARCHAR(16) NOT NULL CHECK(status='CANDIDATE'), UNIQUE(source_id,dataset_code,old_sha,new_sha), FOREIGN KEY(source_id,old_sha) REFERENCES wds.source_snapshots(source_id,snapshot_sha256), FOREIGN KEY(source_id,new_sha) REFERENCES wds.source_snapshots(source_id,snapshot_sha256), CHECK(old_sha<>new_sha AND additions>=0 AND revisions>=0 AND expected_rows=additions+revisions))
GO
CREATE TABLE wds.cat4_oil_revisions(revision_key CHAR(64) PRIMARY KEY, pair_key CHAR(64) NOT NULL REFERENCES wds.cat4_oil_revision_pairs(pair_key), original_series_key VARCHAR(140) COLLATE Latin1_General_BIN2 NOT NULL, period_start DATE NOT NULL, change_kind VARCHAR(32) NOT NULL CHECK(change_kind IN ('missing_to_numeric','numeric_value_change')), raw_token NVARCHAR(128) NOT NULL, quantity_thousand_tonnes DECIMAL(30,6) NOT NULL, payload NVARCHAR(4000) NOT NULL, payload_sha CHAR(64) NOT NULL, UNIQUE(pair_key,original_series_key,period_start), CHECK(DAY(period_start)=1))
GO
-- Explicit candidate vintage only. The certified Category 1 view 018 is unchanged.
-- Requires complete delta and certified full baseline before analytical use.
CREATE OR ALTER VIEW wds.v_cat4_oil_supply_candidate AS
WITH complete_pair AS (
    SELECT p.pair_key,p.source_id,p.dataset_code,p.old_sha,p.new_sha
    FROM wds.cat4_oil_revision_pairs p
    JOIN (
        SELECT pair_key,COUNT_BIG(*) AS n,
            SUM(CONVERT(bigint,CASE WHEN change_kind='missing_to_numeric' THEN 1 ELSE 0 END)) AS additions,
            SUM(CONVERT(bigint,CASE WHEN change_kind='numeric_value_change' THEN 1 ELSE 0 END)) AS revisions
        FROM wds.cat4_oil_revisions GROUP BY pair_key
    ) c ON c.pair_key=p.pair_key
       AND c.n=p.expected_rows AND c.additions=p.additions AND c.revisions=p.revisions
    WHERE p.status='CANDIDATE'
)
SELECT p.pair_key,p.new_sha AS effective_snapshot_sha256,
    b.source_id,b.source_snapshot_sha256,b.dataset_code,b.original_series_key COLLATE Latin1_General_BIN2 AS original_series_key,
    b.period_start,b.geo_code,b.product_code,b.unit_code,b.stock_flow_code,b.partner_code,
    b.quantity_thousand_tonnes,b.original_numeric_text,b.original_flag,b.original_tsv_row,b.storage_kind
FROM complete_pair p
JOIN wds.v_oil_supply_all_observed b
    ON b.source_id=p.source_id AND b.dataset_code=p.dataset_code AND b.source_snapshot_sha256=p.old_sha
WHERE NOT EXISTS (
    SELECT 1 FROM wds.cat4_oil_revisions r
    WHERE r.pair_key=p.pair_key AND r.original_series_key=b.original_series_key COLLATE Latin1_General_BIN2
      AND r.period_start=b.period_start
)
UNION ALL
SELECT p.pair_key,p.new_sha,p.source_id,p.new_sha,p.dataset_code,r.original_series_key COLLATE Latin1_General_BIN2,
    r.period_start,CONVERT(varchar(16),JSON_VALUE(r.payload,'$.geo_code')),
    CONVERT(varchar(24),JSON_VALUE(r.payload,'$.product_code')),
    CONVERT(varchar(16),JSON_VALUE(r.payload,'$.unit_code')),
    CONVERT(varchar(40),JSON_VALUE(r.payload,'$.stock_flow_code')),
    CONVERT(varchar(24),JSON_VALUE(r.payload,'$.partner_code')),
    r.quantity_thousand_tonnes,CONVERT(varchar(40),JSON_VALUE(r.payload,'$.new_numeric_text')),
    CONVERT(varchar(8),JSON_VALUE(r.payload,'$.new_flag')),
    CONVERT(int,JSON_VALUE(r.payload,'$.new_tsv_row')),CAST('revision_candidate' AS varchar(20))
FROM complete_pair p JOIN wds.cat4_oil_revisions r ON r.pair_key=p.pair_key;
