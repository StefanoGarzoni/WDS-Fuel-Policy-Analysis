-- Additional source-native printed tokens, NOT analytical registration observations.
IF OBJECT_ID(N'wds.unrae_november_native_tokens',N'U') IS NULL
CREATE TABLE wds.unrae_november_native_tokens(
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 page int NOT NULL,
 line_no int NOT NULL,
 token_no int NOT NULL,
 family varchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_token nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 row_text nvarchar(max) COLLATE Latin1_General_100_BIN2 NOT NULL,
 bbox varchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT PK_unrae_november_native_tokens PRIMARY KEY(source_id,source_snapshot_sha256,page,line_no,token_no),
 CONSTRAINT FK_unrae_november_native_report FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.unrae_report_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_unrae_november_native_source CHECK(source_id='ELECTRIC_MOBILITY__ITALY_REGISTRATIONS'),
 CONSTRAINT CK_unrae_november_native_coordinates CHECK(page>0 AND line_no>0 AND token_no>0 AND ISJSON(bbox)=1),
 CONSTRAINT CK_unrae_november_native_content CHECK(DATALENGTH(original_token)>0 AND DATALENGTH(row_text)>0 AND family LIKE 'november[_]table[_]tokens[_]%')
);
GO
