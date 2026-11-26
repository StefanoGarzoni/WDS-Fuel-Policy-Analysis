-- Ember latest-vintage model outputs, NOT observed fleet stock or actual fuel sales.
IF OBJECT_ID(N'wds.ev_fleet_impact',N'U') IS NULL
CREATE TABLE wds.ev_fleet_impact (
 source_id VARCHAR(64) NOT NULL,
 source_snapshot_sha256 CHAR(64) NOT NULL,
 source_row INT NOT NULL,
 area NVARCHAR(100) COLLATE Latin1_General_100_BIN2 NOT NULL,
 iso3 VARCHAR(3) COLLATE Latin1_General_100_BIN2 NOT NULL,
 area_type VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 latest_date DATE NOT NULL,
 fleet_vehicles BIGINT NOT NULL,
 electricity_gwh_year DECIMAL(19,2) NOT NULL,
 oil_kboe_year DECIMAL(19,2) NOT NULL,
 oil_value_musd_year DECIMAL(19,2) NOT NULL,
 brent_usd_bbl DECIMAL(19,2) NOT NULL,
 CONSTRAINT PK_wds_ev_fleet_impact PRIMARY KEY(source_id,source_snapshot_sha256,area,area_type,latest_date),
 CONSTRAINT UQ_wds_ev_fleet_impact_row UNIQUE(source_id,source_snapshot_sha256,source_row),
 CONSTRAINT FK_wds_ev_fleet_impact_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_wds_ev_fleet_impact_values CHECK(source_row>=2 AND DAY(latest_date)=1 AND fleet_vehicles>=0 AND electricity_gwh_year>=0 AND oil_kboe_year>=0 AND oil_value_musd_year>=0 AND brent_usd_bbl>=0)
);
