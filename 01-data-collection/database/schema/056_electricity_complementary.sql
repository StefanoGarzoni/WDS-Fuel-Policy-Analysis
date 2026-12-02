-- Separate source-defined grains; immutable household 030/031 remain unchanged.
IF OBJECT_ID(N'wds.electricity_nonhousehold_prices',N'U') IS NULL
CREATE TABLE wds.electricity_nonhousehold_prices (
 source_id VARCHAR(64) NOT NULL, source_snapshot_sha256 CHAR(64) NOT NULL,
 frequency VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
 siec VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 consumption VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 unit VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 tax VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 currency VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 geo VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 period VARCHAR(7) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_cell VARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 flag VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL, value DECIMAL(19,4) NULL,
 source_row INT NOT NULL, source_column INT NOT NULL,
 CONSTRAINT PK_elec_nonhouse PRIMARY KEY(source_id,source_snapshot_sha256,frequency,siec,consumption,unit,tax,currency,geo,period),
 CONSTRAINT UQ_elec_nonhouse_cell UNIQUE(source_id,source_snapshot_sha256,source_row,source_column),
 CONSTRAINT FK_elec_nonhouse_snap FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_elec_nonhouse_period CHECK(frequency='S' AND LEN(period)=7 AND period LIKE '[12][0-9][0-9][0-9]-S[12]'),
 CONSTRAINT CK_elec_nonhouse_cell CHECK(((value IS NULL AND LEFT(original_cell,1)=':') OR (value IS NOT NULL AND LEFT(original_cell,1)<>':')) AND source_row>=2 AND source_column>=2)
);
IF OBJECT_ID(N'wds.electricity_price_components',N'U') IS NULL
CREATE TABLE wds.electricity_price_components (
 source_id VARCHAR(64) NOT NULL, source_snapshot_sha256 CHAR(64) NOT NULL,
 frequency VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
 consumption VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 component VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 currency VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 geo VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 period VARCHAR(7) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_cell VARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 flag VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL, value DECIMAL(19,4) NULL,
 source_row INT NOT NULL, source_column INT NOT NULL,
 CONSTRAINT PK_elec_components PRIMARY KEY(source_id,source_snapshot_sha256,frequency,consumption,component,currency,geo,period),
 CONSTRAINT UQ_elec_components_cell UNIQUE(source_id,source_snapshot_sha256,source_row,source_column),
 CONSTRAINT FK_elec_components_snap FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_elec_components_period CHECK(frequency='A' AND LEN(period)=4 AND period LIKE '[12][0-9][0-9][0-9]'),
 CONSTRAINT CK_elec_components_cell CHECK(((value IS NULL AND LEFT(original_cell,1)=':') OR (value IS NOT NULL AND LEFT(original_cell,1)<>':')) AND source_row>=2 AND source_column>=2)
);
IF OBJECT_ID(N'wds.electricity_historical_annex',N'U') IS NULL
CREATE TABLE wds.electricity_historical_annex (
 source_id VARCHAR(64) NOT NULL, source_snapshot_sha256 CHAR(64) NOT NULL,
 frequency VARCHAR(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
 product VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 consom VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 unit VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 tax VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 currency VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 geo VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 period VARCHAR(7) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_cell VARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 flag VARCHAR(16) COLLATE Latin1_General_100_BIN2 NOT NULL, value DECIMAL(19,4) NULL,
 source_row INT NOT NULL, source_column INT NOT NULL,
 CONSTRAINT PK_elec_annex PRIMARY KEY(source_id,source_snapshot_sha256,frequency,product,consom,unit,tax,currency,geo,period),
 CONSTRAINT UQ_elec_annex_cell UNIQUE(source_id,source_snapshot_sha256,source_row,source_column),
 CONSTRAINT FK_elec_annex_snap FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_elec_annex_period CHECK(frequency='S' AND LEN(period)=7 AND period LIKE '[12][0-9][0-9][0-9]-S[12]' AND period<='2007-S2'),
 CONSTRAINT CK_elec_annex_cell CHECK(((value IS NULL AND LEFT(original_cell,1)=':') OR (value IS NOT NULL AND LEFT(original_cell,1)<>':')) AND source_row>=2 AND source_column>=2)
);
