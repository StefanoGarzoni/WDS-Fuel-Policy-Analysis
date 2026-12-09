-- OPT02 candidate; separate profile migration, not in frozen 001-081.
-- Apply only to independently identified target DB; actual SQL test pending.
SET XACT_ABORT ON;
IF SCHEMA_ID(N'wds') IS NULL THROW 51250, 'wds schema absent', 1;
BEGIN TRANSACTION;
CREATE TABLE wds.aggregation_run (
    aggregation_run_id UNIQUEIDENTIFIER NOT NULL PRIMARY KEY,
    profile VARCHAR(10) NOT NULL CHECK (profile IN ('analytical','full')),
    contract_version VARCHAR(40) NOT NULL,
    source_index_sha256 CHAR(64) NOT NULL,
    created_at_utc DATETIME2(0) NOT NULL,
    scope_start DATE NOT NULL, scope_end_exclusive DATE NOT NULL,
    CHECK (scope_end_exclusive>scope_start)
);
CREATE TABLE wds.aggregation_input (
    aggregation_run_id UNIQUEIDENTIFIER NOT NULL REFERENCES wds.aggregation_run(aggregation_run_id),
    quarter CHAR(6) NOT NULL,
    price_original_sha256 CHAR(64) NOT NULL,
    registry_original_sha256 CHAR(64) NOT NULL,
    price_normalized_sha256 CHAR(64) NOT NULL,
    registry_normalized_sha256 CHAR(64) NOT NULL,
    receipt_sha256 CHAR(64) NOT NULL,
    price_rows BIGINT NOT NULL CHECK(price_rows>=0),
    registry_rows BIGINT NOT NULL CHECK(registry_rows>=0),
    PRIMARY KEY (aggregation_run_id,quarter)
);
CREATE TABLE wds.aggregation_quality (
    aggregation_run_id UNIQUEIDENTIFIER NOT NULL REFERENCES wds.aggregation_run(aggregation_run_id),
    scope_key NVARCHAR(100) NOT NULL,
    metric VARCHAR(80) NOT NULL,
    metric_value DECIMAL(38,0) NOT NULL,
    PRIMARY KEY (aggregation_run_id,scope_key,metric)
);
CREATE TABLE wds.fuel_prices_province_daily (
    aggregation_run_id UNIQUEIDENTIFIER NOT NULL,
    group_sha256 BINARY(32) NOT NULL,
    partition_sha256 BINARY(32) NOT NULL,
    period_start DATE NOT NULL,
    province_state VARCHAR(9) NOT NULL,
    province_source NVARCHAR(10) COLLATE Latin1_General_100_BIN2 NOT NULL,
    fuel_family VARCHAR(32) NOT NULL,
    fuel_label NVARCHAR(100) COLLATE Latin1_General_100_BIN2 NOT NULL,
    price_unit VARCHAR(8) NOT NULL,
    is_self BIT NOT NULL,
    observation_count BIGINT NOT NULL,
    eligible_count BIGINT NOT NULL,
    anomaly_count BIGINT NOT NULL,
    matched_count BIGINT NOT NULL,
    station_count BIGINT NOT NULL,
    eligible_station_count BIGINT NOT NULL,
    days_covered BIGINT NOT NULL,
    eligible_days BIGINT NOT NULL,
    raw_sum_milli DECIMAL(38,0) NOT NULL,
    raw_square_sum DECIMAL(38,0) NOT NULL,
    eligible_sum_milli DECIMAL(38,0) NOT NULL,
    eligible_square_sum DECIMAL(38,0) NOT NULL,
    min_milli BIGINT NULL,
    max_milli BIGINT NULL,
    p25_milli DECIMAL(20,2) NULL,
    median_milli DECIMAL(20,2) NULL,
    p75_milli DECIMAL(20,2) NULL,
    PRIMARY KEY NONCLUSTERED (aggregation_run_id,group_sha256) WITH (DATA_COMPRESSION=PAGE),
    FOREIGN KEY (aggregation_run_id) REFERENCES wds.aggregation_run(aggregation_run_id),
    CHECK (province_state IN ('MATCHED','MISSING','UNMATCHED')),
    CHECK (observation_count>0 AND eligible_count>=0 AND anomaly_count>=0 AND observation_count=eligible_count+anomaly_count),
    CHECK (matched_count BETWEEN 0 AND observation_count AND station_count BETWEEN 1 AND observation_count AND eligible_station_count BETWEEN 0 AND eligible_count),
    CHECK (days_covered BETWEEN 1 AND observation_count AND eligible_days BETWEEN 0 AND days_covered),
    CHECK (raw_sum_milli>=eligible_sum_milli AND eligible_sum_milli>=0 AND raw_square_sum>=eligible_square_sum AND eligible_square_sum>=0),
    CHECK ((eligible_count=0 AND min_milli IS NULL AND max_milli IS NULL AND p25_milli IS NULL AND median_milli IS NULL AND p75_milli IS NULL)
        OR (eligible_count>0 AND min_milli IS NOT NULL AND max_milli IS NOT NULL AND p25_milli IS NOT NULL AND median_milli IS NOT NULL AND p75_milli IS NOT NULL AND min_milli<=p25_milli AND p25_milli<=median_milli AND median_milli<=p75_milli AND p75_milli<=max_milli))
);
CREATE UNIQUE CLUSTERED INDEX CX_opt_daily_partition ON wds.fuel_prices_province_daily(aggregation_run_id,partition_sha256,group_sha256) WITH (DATA_COMPRESSION=PAGE);
CREATE INDEX IX_opt_daily_period ON wds.fuel_prices_province_daily(period_start,fuel_family,is_self) WITH (DATA_COMPRESSION=PAGE);

CREATE TABLE wds.fuel_prices_province_weekly_brand (
    aggregation_run_id UNIQUEIDENTIFIER NOT NULL,
    group_sha256 BINARY(32) NOT NULL,
    partition_sha256 BINARY(32) NOT NULL,
    period_start DATE NOT NULL,
    province_state VARCHAR(9) NOT NULL,
    province_source NVARCHAR(10) COLLATE Latin1_General_100_BIN2 NOT NULL,
    fuel_family VARCHAR(32) NOT NULL,
    fuel_label NVARCHAR(100) COLLATE Latin1_General_100_BIN2 NOT NULL,
    price_unit VARCHAR(8) NOT NULL,
    is_self BIT NOT NULL,
    observation_count BIGINT NOT NULL,
    eligible_count BIGINT NOT NULL,
    anomaly_count BIGINT NOT NULL,
    matched_count BIGINT NOT NULL,
    station_count BIGINT NOT NULL,
    eligible_station_count BIGINT NOT NULL,
    days_covered BIGINT NOT NULL,
    eligible_days BIGINT NOT NULL,
    raw_sum_milli DECIMAL(38,0) NOT NULL,
    raw_square_sum DECIMAL(38,0) NOT NULL,
    eligible_sum_milli DECIMAL(38,0) NOT NULL,
    eligible_square_sum DECIMAL(38,0) NOT NULL,
    min_milli BIGINT NULL,
    max_milli BIGINT NULL,
    p25_milli DECIMAL(20,2) NULL,
    median_milli DECIMAL(20,2) NULL,
    p75_milli DECIMAL(20,2) NULL,
    brand_source NVARCHAR(160) COLLATE Latin1_General_100_BIN2 NOT NULL,
    PRIMARY KEY NONCLUSTERED (aggregation_run_id,group_sha256) WITH (DATA_COMPRESSION=PAGE),
    FOREIGN KEY (aggregation_run_id) REFERENCES wds.aggregation_run(aggregation_run_id),
    CHECK (province_state IN ('MATCHED','MISSING','UNMATCHED')),
    CHECK (observation_count>0 AND eligible_count>=0 AND anomaly_count>=0 AND observation_count=eligible_count+anomaly_count),
    CHECK (matched_count BETWEEN 0 AND observation_count AND station_count BETWEEN 1 AND observation_count AND eligible_station_count BETWEEN 0 AND eligible_count),
    CHECK (days_covered BETWEEN 1 AND observation_count AND eligible_days BETWEEN 0 AND days_covered),
    CHECK (raw_sum_milli>=eligible_sum_milli AND eligible_sum_milli>=0 AND raw_square_sum>=eligible_square_sum AND eligible_square_sum>=0),
    CHECK ((eligible_count=0 AND min_milli IS NULL AND max_milli IS NULL AND p25_milli IS NULL AND median_milli IS NULL AND p75_milli IS NULL)
        OR (eligible_count>0 AND min_milli IS NOT NULL AND max_milli IS NOT NULL AND p25_milli IS NOT NULL AND median_milli IS NOT NULL AND p75_milli IS NOT NULL AND min_milli<=p25_milli AND p25_milli<=median_milli AND median_milli<=p75_milli AND p75_milli<=max_milli))
);
CREATE UNIQUE CLUSTERED INDEX CX_opt_weekly_brand_partition ON wds.fuel_prices_province_weekly_brand(aggregation_run_id,partition_sha256,group_sha256) WITH (DATA_COMPRESSION=PAGE);
CREATE INDEX IX_opt_weekly_brand_period ON wds.fuel_prices_province_weekly_brand(period_start,fuel_family,is_self) WITH (DATA_COMPRESSION=PAGE);

CREATE TABLE wds.fuel_prices_province_monthly (
    aggregation_run_id UNIQUEIDENTIFIER NOT NULL,
    group_sha256 BINARY(32) NOT NULL,
    partition_sha256 BINARY(32) NOT NULL,
    period_start DATE NOT NULL,
    province_state VARCHAR(9) NOT NULL,
    province_source NVARCHAR(10) COLLATE Latin1_General_100_BIN2 NOT NULL,
    fuel_family VARCHAR(32) NOT NULL,
    fuel_label NVARCHAR(100) COLLATE Latin1_General_100_BIN2 NOT NULL,
    price_unit VARCHAR(8) NOT NULL,
    is_self BIT NOT NULL,
    observation_count BIGINT NOT NULL,
    eligible_count BIGINT NOT NULL,
    anomaly_count BIGINT NOT NULL,
    matched_count BIGINT NOT NULL,
    station_count BIGINT NOT NULL,
    eligible_station_count BIGINT NOT NULL,
    days_covered BIGINT NOT NULL,
    eligible_days BIGINT NOT NULL,
    raw_sum_milli DECIMAL(38,0) NOT NULL,
    raw_square_sum DECIMAL(38,0) NOT NULL,
    eligible_sum_milli DECIMAL(38,0) NOT NULL,
    eligible_square_sum DECIMAL(38,0) NOT NULL,
    min_milli BIGINT NULL,
    max_milli BIGINT NULL,
    p25_milli DECIMAL(20,2) NULL,
    median_milli DECIMAL(20,2) NULL,
    p75_milli DECIMAL(20,2) NULL,
    PRIMARY KEY NONCLUSTERED (aggregation_run_id,group_sha256) WITH (DATA_COMPRESSION=PAGE),
    FOREIGN KEY (aggregation_run_id) REFERENCES wds.aggregation_run(aggregation_run_id),
    CHECK (province_state IN ('MATCHED','MISSING','UNMATCHED')),
    CHECK (observation_count>0 AND eligible_count>=0 AND anomaly_count>=0 AND observation_count=eligible_count+anomaly_count),
    CHECK (matched_count BETWEEN 0 AND observation_count AND station_count BETWEEN 1 AND observation_count AND eligible_station_count BETWEEN 0 AND eligible_count),
    CHECK (days_covered BETWEEN 1 AND observation_count AND eligible_days BETWEEN 0 AND days_covered),
    CHECK (raw_sum_milli>=eligible_sum_milli AND eligible_sum_milli>=0 AND raw_square_sum>=eligible_square_sum AND eligible_square_sum>=0),
    CHECK ((eligible_count=0 AND min_milli IS NULL AND max_milli IS NULL AND p25_milli IS NULL AND median_milli IS NULL AND p75_milli IS NULL)
        OR (eligible_count>0 AND min_milli IS NOT NULL AND max_milli IS NOT NULL AND p25_milli IS NOT NULL AND median_milli IS NOT NULL AND p75_milli IS NOT NULL AND min_milli<=p25_milli AND p25_milli<=median_milli AND median_milli<=p75_milli AND p75_milli<=max_milli))
);
CREATE UNIQUE CLUSTERED INDEX CX_opt_monthly_partition ON wds.fuel_prices_province_monthly(aggregation_run_id,partition_sha256,group_sha256) WITH (DATA_COMPRESSION=PAGE);
CREATE INDEX IX_opt_monthly_period ON wds.fuel_prices_province_monthly(period_start,fuel_family,is_self) WITH (DATA_COMPRESSION=PAGE);
CREATE TABLE wds.opt_mimit_receipt (
    aggregation_run_id UNIQUEIDENTIFIER NOT NULL REFERENCES wds.aggregation_run(aggregation_run_id),
    grain VARCHAR(8) NOT NULL CHECK(grain IN ('daily','weekly','monthly')),
    partition_sha256 BINARY(32) NOT NULL,
    relative_path NVARCHAR(256) NOT NULL,
    source_rows BIGINT NOT NULL CHECK(source_rows>=0),
    observation_count BIGINT NOT NULL CHECK(observation_count>=0),
    PRIMARY KEY (aggregation_run_id,grain,partition_sha256)
);
COMMIT TRANSACTION;
