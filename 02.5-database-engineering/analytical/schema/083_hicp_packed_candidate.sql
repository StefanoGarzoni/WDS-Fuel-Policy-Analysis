-- 083 candidate: lossless HICP series representation for Analytical profile.
-- Does not activate or alter Phase 1 FULL scopes. Loader and SQL readback pending.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
CREATE TABLE wds.hicp_packed_scope (
    scope_id INT IDENTITY PRIMARY KEY,
    source_id VARCHAR(64) NOT NULL REFERENCES wds.data_sources(source_id),
    scope_code VARCHAR(64) NOT NULL,
    export_sha256 CHAR(64) NOT NULL,
    matrix_sha256 CHAR(64) NOT NULL,
    header_json NVARCHAR(MAX) NOT NULL CHECK(ISJSON(header_json)=1),
    expected_series BIGINT NOT NULL CHECK(expected_series>0),
    expected_numeric BIGINT NOT NULL CHECK(expected_numeric>=0),
    expected_missing BIGINT NOT NULL CHECK(expected_missing>=0),
    complete BIT NOT NULL DEFAULT 0,
    UNIQUE(source_id,scope_code,export_sha256)
);
CREATE TABLE wds.hicp_packed_original (
    scope_id INT NOT NULL REFERENCES wds.hicp_packed_scope(scope_id),
    source_id VARCHAR(64) NOT NULL,
    original_sha256 CHAR(64) NOT NULL,
    role VARCHAR(16) NOT NULL CHECK(role IN ('DATA','METADATA')),
    PRIMARY KEY(scope_id,original_sha256,role),
    FOREIGN KEY(source_id,original_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256)
);
CREATE TABLE wds.hicp_packed_axis (
    scope_id INT NOT NULL REFERENCES wds.hicp_packed_scope(scope_id),
    pos INT NOT NULL CHECK(pos>0),
    raw_period NVARCHAR(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
    PRIMARY KEY(scope_id,pos)
);
CREATE TABLE wds.hicp_packed_series (
    scope_id INT NOT NULL REFERENCES wds.hicp_packed_scope(scope_id),
    row_id INT NOT NULL CHECK(row_id>=2),
    native_key NVARCHAR(512) COLLATE Latin1_General_100_BIN2 NOT NULL,
    geo VARCHAR(32) NOT NULL,
    numeric_count BIGINT NOT NULL CHECK(numeric_count>=0),
    missing_count BIGINT NOT NULL CHECK(missing_count>=0),
    runs_payload VARBINARY(MAX) NOT NULL,
    payload_sha256 BINARY(32) NOT NULL,
    PRIMARY KEY(scope_id,row_id),
    CHECK(numeric_count+missing_count>0)
);
CREATE INDEX IX_hicp_packed_geo ON wds.hicp_packed_series(scope_id,geo);
COMMIT TRANSACTION;
-- runs_payload contract: SQL COMPRESS(NVARCHAR(MAX) JSON array of [count, original token, exact projected string/null]).
-- Hash the uncompressed UTF-16LE payload. Validate exact keys/axis/counts and reconstruct native matrix before complete=1.
-- Use a filtered inline TVF; never silently replace the native FULL view with a partial representation.
GO
CREATE OR ALTER FUNCTION wds.fn_hicp_packed_positions(@scope_code VARCHAR(64), @geo VARCHAR(32))
RETURNS TABLE AS RETURN
(
    SELECT f.scope_code,f.export_sha256,s.row_id,s.native_key,s.geo,
           a.pos,a.raw_period,r.raw_token,
           TRY_CONVERT(DECIMAL(38,12),r.projected_text) AS projected
    FROM wds.hicp_packed_scope f
    JOIN wds.hicp_packed_series s ON f.scope_id=s.scope_id
    CROSS APPLY (
        SELECT z.raw_token,z.projected_text,z.end_pos-z.run_length+1 AS first_pos,z.end_pos
        FROM (
            SELECT x.run_length,x.raw_token,x.projected_text,
                SUM(CONVERT(BIGINT,x.run_length)) OVER (ORDER BY CONVERT(INT,j.[key]) ROWS UNBOUNDED PRECEDING) AS end_pos
            FROM OPENJSON(CONVERT(NVARCHAR(MAX),DECOMPRESS(s.runs_payload))) j
            CROSS APPLY (
                SELECT CONVERT(INT,JSON_VALUE(j.value,'$[0]')) AS run_length,
                       CONVERT(NVARCHAR(128),JSON_VALUE(j.value,'$[1]')) AS raw_token,
                       CONVERT(NVARCHAR(128),JSON_VALUE(j.value,'$[2]')) AS projected_text
            ) x
        ) z
    ) r
    JOIN wds.hicp_packed_axis a ON a.scope_id=f.scope_id AND a.pos BETWEEN r.first_pos AND r.end_pos
    WHERE f.complete=1 AND f.scope_code=@scope_code AND s.geo=@geo
);
GO
