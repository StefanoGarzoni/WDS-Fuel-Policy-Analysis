-- Candidate shared fact: source snapshot + all original series dimensions + semester.
IF OBJECT_ID(N'wds.electricity_prices',N'U') IS NULL
CREATE TABLE wds.electricity_prices (
 source_id VARCHAR(64) NOT NULL,
 source_snapshot_sha256 CHAR(64) NOT NULL,
 frequency VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
 siec VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 consumption VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 unit VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 tax VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 currency VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 geo VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 period CHAR(7) COLLATE Latin1_General_100_BIN2 NOT NULL,
 period_start DATE NOT NULL,
 original_cell VARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 flag VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 value DECIMAL(19,4) NULL,
 source_row INT NOT NULL,
 source_column INT NOT NULL,
 CONSTRAINT PK_wds_electricity_prices PRIMARY KEY(source_id,source_snapshot_sha256,frequency,siec,consumption,unit,tax,currency,geo,period),
 CONSTRAINT UQ_wds_electricity_prices_cell UNIQUE(source_id,source_snapshot_sha256,source_row,source_column),
 CONSTRAINT FK_wds_electricity_prices_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_wds_electricity_prices_period CHECK(frequency='S' AND period=CONCAT(YEAR(period_start),'-S',CASE WHEN MONTH(period_start)=1 THEN '1' ELSE '2' END) AND MONTH(period_start) IN (1,7) AND DAY(period_start)=1),
 CONSTRAINT CK_wds_electricity_prices_missing CHECK((value IS NULL AND LEFT(original_cell,1)=':') OR (value IS NOT NULL AND LEFT(original_cell,1)<>':')),
 CONSTRAINT CK_wds_electricity_prices_location CHECK(source_row>=2 AND source_column>=2)
);
