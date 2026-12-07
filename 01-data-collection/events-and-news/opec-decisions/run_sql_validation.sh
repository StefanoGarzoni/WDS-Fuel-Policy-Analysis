#!/usr/bin/env bash
# S07 / S08 for opec-decisions in a throwaway SQL Server 2022 container (no published port, removed on exit).
# Same pattern as ../official-press/run_sql_validation.sh (read, never changed).
# Usage (Git Bash, Docker running, MSSQL_SA_PASSWORD set in the environment):
#   ./run_sql_validation.sh [s07|s08] [image] > processed/S0x_SQL_RUN.log
# s08 runs the whole S07 proof, then loads Brent and MASE monthly through the certified eu-sanctions S08 loader (read only,
# checked by SHA-256) and EIA production through eia_production_s08_loader.sql (s08_opec_decisions.py eia-loader, from the
# certified fuel-market/opec-production files), applies 074 and 075 a second time, runs validate_opec_decisions_s08.sql,
# compares the 074 and 075 (D23) views with values computed from the CSVs, reruns the loader (0 inserts) and compares all rows again, before the
# negative checks.
# The sa password is passed to the container by variable name only; it is never written to disk or printed.
# The container has its own name (opec-decisions-sqlcheck-<pid>); no other container is used or changed.
# Steps: every migration in database/schema (001-073), then 073 a second time (idempotent); state of all other sources;
# loader twice (the second pass must insert nothing); S07 checks; other sources unchanged; full round trip of every
# stored row against the CSVs and manifests; negative checks; loader again (0 inserts).
# 073 depends only on 001 (wds.data_sources, wds.source_snapshots); no other dataset's rows are needed for its FKs.
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
: "${MSSQL_SA_PASSWORD:?MSSQL_SA_PASSWORD is not set}"
STAGE="${1:-s07}"
[ "$STAGE" = s07 ] || [ "$STAGE" = s08 ] || { echo "stage must be s07 or s08"; exit 2; }
IMAGE="${2:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="opec-decisions-sqlcheck-$$"
WORK="$(mktemp -d)"
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true; rm -rf "$WORK"' EXIT
wp() { if command -v cygpath >/dev/null; then cygpath -m "$1"; else echo "$1"; fi; }
SRC=EVENTS_AND_NEWS__OPEC_DECISIONS
echo "=== loader build"
python -I -B build_loader_opec_decisions.py build
echo "073 sha256 $(sha256sum ../../database/schema/073_market_events.sql | cut -c1-64)"
if [ "$STAGE" = s08 ]; then
  echo "074 sha256 $(sha256sum ../../database/schema/074_opec_decisions_analysis_views.sql | cut -c1-64)"
  echo "075 sha256 $(sha256sum ../../database/schema/075_opec_target_views_v2.sql | cut -c1-64)"
  got="$(sha256sum ../eu-sanctions/partner_s08_loader.sql | cut -c1-64)"; echo "../eu-sanctions/partner_s08_loader.sql sha256 $got"
  [ "$got" = bbe7528ade112c116083708c2572ce8c1e77ace77494601aa42e0d4d6bc0e028 ] || { echo "FAIL: not the certified partner loader (eu-sanctions CERTIFICATION.md)"; exit 1; }
  python -I -B s08_opec_decisions.py selftest
  python -I -B s08_opec_decisions.py eia-loader
fi
echo "s06 inputs: $(sha256sum processed/s06_market_events.csv processed/s06_market_event_decisions.csv processed/s06_market_event_quantities.csv | cut -c1-64 | tr '\n' ' ')"
docker run -d --name "$NAME" -e ACCEPT_EULA=Y -e MSSQL_SA_PASSWORD "$IMAGE" >/dev/null
sql() { docker exec -i "$NAME" bash -c 'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -I -b -W -f 65001 "$@"' sqlcmd "$@"; }
ready=0
for _ in $(seq 1 90); do
  if sql -Q "SELECT 1" >/dev/null 2>&1; then ready=1; break; fi
  docker exec "$NAME" sleep 2
done
[ "$ready" = 1 ] || { echo "SQL Server did not start"; exit 1; }
sql -Q "SET NOCOUNT ON; SELECT @@VERSION; SELECT CONVERT(varchar(128), SERVERPROPERTY('Collation')) AS server_collation"
sql -Q "CREATE DATABASE wds_check"
docker exec "$NAME" mkdir -p /tmp/check/schema
for f in ../../database/schema/[0-9][0-9][0-9]_*.sql; do docker cp "$f" "$NAME:/tmp/check/schema/"; done
for f in load_opec_decisions_sqlserver.sql validate_opec_decisions_s07.sql; do docker cp "$f" "$NAME:/tmp/check/$f"; done
if [ "$STAGE" = s08 ]; then
  for f in validate_opec_decisions_s08.sql eia_production_s08_loader.sql ../eu-sanctions/partner_s08_loader.sql; do docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"; done
fi
python -I -B build_loader_opec_decisions.py roundtrip-sql > "$WORK/roundtrip.sql"
docker cp "$(wp "$WORK/roundtrip.sql")" "$NAME:/tmp/check/roundtrip.sql"

echo "=== migrations"
n=0
for f in $(docker exec "$NAME" bash -c 'ls /tmp/check/schema | sort'); do
  out="$(sql -d wds_check -i "/tmp/check/schema/$f" 2>&1)" || { echo "migration $f failed:"; echo "$out"; exit 1; }
  case "$f" in 073_market_events.sql|074_opec_decisions_analysis_views.sql|075_opec_target_views_v2.sql) [ -n "$out" ] && { echo "$f output (warnings must be empty):"; echo "$out"; exit 1; } ;; esac
  n=$((n+1))
done
echo "applied $n migrations, last: $(docker exec "$NAME" bash -c 'ls /tmp/check/schema | sort | tail -1')"
schema073() { sql -d wds_check -h -1 -Q "SET NOCOUNT ON; SELECT COUNT(*), CHECKSUM_AGG(CHECKSUM(o.name, o.type, ISNULL(m.definition,N''))) FROM sys.objects o
  LEFT JOIN sys.sql_modules m ON m.object_id=o.object_id WHERE o.name LIKE '%market[_]event%'"; }
schema073 > "$WORK/s073_a.txt"
out="$(sql -d wds_check -i /tmp/check/schema/073_market_events.sql 2>&1)" || { echo "073 second apply failed:"; echo "$out"; exit 1; }
schema073 > "$WORK/s073_b.txt"
diff "$WORK/s073_a.txt" "$WORK/s073_b.txt" && echo "PASS: 073 applied a second time without error; its $(awk '{print $1}' "$WORK/s073_a.txt") objects unchanged"

state() {  # every row that is not opec-decisions (seeded by the migrations), and all modules outside 073
  sql -d wds_check -h -1 -Q "SET NOCOUNT ON; DECLARE @s varchar(64)='$SRC';
  SELECT 'other_data_sources', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.data_sources WHERE source_id<>@s;
  SELECT 'other_source_snapshots', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.source_snapshots WHERE source_id<>@s;
  SELECT 'policy_events_all', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events;
  SELECT 'module_definitions_outside_073', COUNT(*), CHECKSUM_AGG(CHECKSUM(m.definition)) FROM sys.sql_modules m JOIN sys.objects o ON o.object_id=m.object_id
   WHERE o.name NOT LIKE '%market[_]event%';"
}
ours() {  # opec-decisions rows
  sql -d wds_check -h -1 -Q "SET NOCOUNT ON; DECLARE @s varchar(64)='$SRC';
  SELECT 'od_data_sources', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.data_sources WHERE source_id=@s;
  SELECT 'od_source_snapshots', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.source_snapshots WHERE source_id=@s;
  SELECT 'od_snapshot_lineage', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.market_event_snapshot_lineage WHERE source_id=@s;
  SELECT 'od_market_events', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.market_events WHERE source_id=@s;
  SELECT 'od_market_event_decisions', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.market_event_decisions WHERE source_id=@s;
  SELECT 'od_market_event_quantities', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.market_event_quantities WHERE source_id=@s;"
}
state > "$WORK/state_before.txt"
echo "=== state of the other sources before loading"; cat "$WORK/state_before.txt"

for pass in 1 2; do
  echo "=== opec-decisions loader pass $pass"
  sql -d wds_check -i /tmp/check/load_opec_decisions_sqlserver.sql
done

echo "=== S07 checks"
sql -d wds_check -i /tmp/check/validate_opec_decisions_s07.sql

echo "=== other sources after the load"
state > "$WORK/state_after.txt"
if diff "$WORK/state_before.txt" "$WORK/state_after.txt"; then echo "PASS: other sources' rows, policy_events and modules outside 073 unchanged"
else echo "FAIL: the load changed another source"; exit 1; fi
ours > "$WORK/ours_before.txt"; cat "$WORK/ours_before.txt"

echo "=== full round trip: every stored row of the 5 tables against the CSVs and manifests (SHA-256 of all columns)"
sql -d wds_check -h -1 -i /tmp/check/roundtrip.sql > "$WORK/roundtrip.txt"
python -I -B build_loader_opec_decisions.py roundtrip "$(wp "$WORK/roundtrip.txt")"

if [ "$STAGE" = s08 ]; then
  echo "=== S08: certified Brent + MASE monthly (eu-sanctions S08 loader) and EIA production, each twice (second pass inserts 0)"
  for pass in 1 2; do sql -d wds_check -i /tmp/check/partner_s08_loader.sql; done
  for pass in 1 2; do sql -d wds_check -i /tmp/check/eia_production_s08_loader.sql; done
  partners() { sql -d wds_check -h -1 -Q "SET NOCOUNT ON;
   SELECT 'brent', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.oil_market_prices WHERE source_id='FUEL_MARKET__BRENT_CRUDE';
   SELECT 'mase_monthly', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.fuel_prices WHERE source_id='MASE_MONTHLY_FUEL_PRICES';
   SELECT 'eia_series', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.oil_production_series WHERE source_id='FUEL_MARKET__OPEC_PRODUCTION';
   SELECT 'eia_facts', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.oil_production WHERE source_id='FUEL_MARKET__OPEC_PRODUCTION';"; }
  partners > "$WORK/partners_before.txt"; cat "$WORK/partners_before.txt"
  echo "=== S08: 074 applied a second time (definitions unchanged)"
  v074() { sql -d wds_check -h -1 -Q "SET NOCOUNT ON; SELECT COUNT(*), CHECKSUM_AGG(CHECKSUM(o.name, o.type, m.definition)) FROM sys.sql_modules m
   JOIN sys.objects o ON o.object_id=m.object_id WHERE (o.name LIKE '%opec[_]decisions%' OR o.name LIKE 'v[_]opec[_]target%')
   AND o.name NOT LIKE '%[_]v2'"; }
  v074 > "$WORK/v074_a.txt"
  out="$(sql -d wds_check -i /tmp/check/schema/074_opec_decisions_analysis_views.sql 2>&1)" || { echo "074 second apply failed:"; echo "$out"; exit 1; }
  v074 > "$WORK/v074_b.txt"
  diff "$WORK/v074_a.txt" "$WORK/v074_b.txt" && echo "PASS: 074 applied a second time without error; its $(awk '{print $1}' "$WORK/v074_a.txt") objects unchanged"
  echo "=== S08: 075 applied a second time (definitions unchanged)"
  v075() { sql -d wds_check -h -1 -Q "SET NOCOUNT ON; SELECT COUNT(*), CHECKSUM_AGG(CHECKSUM(o.name, o.type, m.definition)) FROM sys.sql_modules m
   JOIN sys.objects o ON o.object_id=m.object_id WHERE o.name LIKE 'v[_]opec[_]target%[_]v2'"; }
  v075 > "$WORK/v075_a.txt"
  out="$(sql -d wds_check -i /tmp/check/schema/075_opec_target_views_v2.sql 2>&1)" || { echo "075 second apply failed:"; echo "$out"; exit 1; }
  v075 > "$WORK/v075_b.txt"
  diff "$WORK/v075_a.txt" "$WORK/v075_b.txt" && echo "PASS: 075 applied a second time without error; its $(awk '{print $1}' "$WORK/v075_a.txt") objects unchanged"
  echo "=== S08 checks and diagnostics"
  sql -d wds_check -s "|" -i /tmp/check/validate_opec_decisions_s08.sql
  echo "=== S08 full view comparison: 074 and 075 views against values computed from the S06 and EIA CSVs"
  sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT CONVERT(char(10),available_month,23), releases_available, decisions_certifiable,
   decisions_first_publication, decisions_repeat, decisions_restricted_excluded, first_increase, first_decrease, first_level, first_maintain,
   first_extension, first_compensation, first_reaffirmation, first_adjustment, CONVERT(varchar(40),signed_change_mb_d_as_printed),
   CONVERT(varchar(40),signed_change_thousand_barrels_per_day_as_printed), directed_other_unit_or_no_quantity, table_cells_certifiable,
   table_cells_restricted FROM wds.v_opec_decisions_monthly" > "$WORK/monthly.txt"
  sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT release_key, table_ref, row, col, country_code, CONVERT(char(10),target_month,23), measure,
   CONVERT(varchar(40),target_tbd_as_printed), unit, CONVERT(char(1),known_at_month_start), CONVERT(char(1),latest_known_at_month_start),
   ISNULL(CONVERT(varchar(60),eia_crude_incl_condensate_thousand_bpd),'-'), ISNULL(CONVERT(varchar(40),ratio_eia_to_target),'-')
   FROM wds.v_opec_target_vs_eia_country_month" > "$WORK/target.txt"
  sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT release_key, table_ref, row, col, country_code, CONVERT(char(10),target_month,23), measure,
   CONVERT(varchar(40),target_tbd_as_printed), unit_as_printed, CONVERT(char(1),known_at_month_start), CONVERT(char(1),latest_known_at_month_start),
   ISNULL(CONVERT(varchar(60),eia_crude_incl_condensate_thousand_bpd),'-'), ISNULL(CONVERT(varchar(40),ratio_eia_to_target),'-')
   FROM wds.v_opec_target_vs_eia_country_month_v2" > "$WORK/target_v2.txt"
  python -I -B s08_opec_decisions.py expected "$(wp "$WORK/monthly.txt")" "$(wp "$WORK/target.txt")" "$(wp "$WORK/target_v2.txt")"
  echo "=== S08: loader again (0 inserts); opec-decisions and partner rows unchanged after S08"
  sql -d wds_check -i /tmp/check/load_opec_decisions_sqlserver.sql | tail -1
  ours > "$WORK/ours_s08.txt"; partners > "$WORK/partners_after.txt"
  if diff "$WORK/ours_before.txt" "$WORK/ours_s08.txt" && diff "$WORK/partners_before.txt" "$WORK/partners_after.txt"; then
    echo "PASS: opec-decisions rows and partner rows unchanged after S08"
  else echo "FAIL: S08 changed rows"; exit 1; fi
fi

fp() { sql -d wds_check -h -1 -Q "SET NOCOUNT ON; DECLARE @s varchar(64)='$SRC';
 SELECT COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.market_event_decisions WHERE source_id=@s;
 SELECT COUNT(*) FROM wds.market_events WHERE source_id=@s; SELECT COUNT(*) FROM wds.market_event_quantities WHERE source_id=@s;
 SELECT DATALENGTH(statement_text) FROM wds.market_event_decisions WHERE source_id=@s AND release_key='146-26-jun-2002' AND decision_index=1"; }
echo "=== negative check 0: a trailing space in a stored statement must make the loader THROW and roll back"
sql -d wds_check -Q "SET NOCOUNT ON; UPDATE wds.market_event_decisions SET statement_text=statement_text+N' ' WHERE release_key='146-26-jun-2002' AND decision_index=1"
fp > "$WORK/neg0_before.txt"
if sql -d wds_check -i /tmp/check/load_opec_decisions_sqlserver.sql > "$WORK/neg0.txt" 2>&1; then echo "FAIL: loader accepted a trailing space"; exit 1; fi
grep -q "Stored row differs from normalized file: wds.market_event_decisions" "$WORK/neg0.txt" || { echo "FAIL: loader failed for another reason"; cat "$WORK/neg0.txt"; exit 1; }
fp > "$WORK/neg0_after.txt"
diff "$WORK/neg0_before.txt" "$WORK/neg0_after.txt" || { echo "FAIL: the failed load left changes"; exit 1; }
echo "PASS: loader THREW on the trailing space (wds.market_event_decisions) and rolled back (counts, checksum and the altered length unchanged)"
sql -d wds_check -Q "SET NOCOUNT ON; UPDATE wds.market_event_decisions SET statement_text=LEFT(statement_text, LEN(statement_text)) WHERE release_key='146-26-jun-2002' AND decision_index=1"

neg() {  # <n> <description> <constraint expected in the error> <sql>
  echo "=== negative check $1: $2"
  if sql -d wds_check -Q "SET NOCOUNT ON; $4" > "$WORK/neg$1.txt" 2>&1; then echo "FAIL: accepted"; exit 1; fi
  grep -q "$3" "$WORK/neg$1.txt" || { echo "FAIL: rejected for another reason"; cat "$WORK/neg$1.txt"; exit 1; }
  echo "PASS: rejected by $3"
}
neg 1 "a duplicate release key" PK_market_events \
 "INSERT wds.market_events SELECT TOP 1 * FROM wds.market_events WHERE source_id='$SRC'"
neg 2 "a second release on the same page snapshot" UQ_market_events_page \
 "INSERT wds.market_events (source_id,release_key,url,series,headline,meeting_body,meeting_number,extraordinary,published_date,available_from_date,
  event_date,event_date_phrase,event_date_rule,place,retrieved_at_utc,source_snapshot_sha256,snapshot_file,attribution)
  SELECT TOP 1 source_id,'x-'+release_key,url,series,headline,meeting_body,meeting_number,extraordinary,published_date,available_from_date,
  event_date,event_date_phrase,event_date_rule,place,retrieved_at_utc,source_snapshot_sha256,snapshot_file,attribution FROM wds.market_events WHERE source_id='$SRC'"
neg 3 "a decision without its release" FK_market_event_decisions_event \
 "INSERT wds.market_event_decisions SELECT TOP 1 source_id,'no-such-release',decision_index,decision_type,statement_text,quantity_text,unit_text,quantity_value,
  effective_from_phrase,effective_from,published_date,source_snapshot_sha256,extraction_rule,owner_review,certifiable,attribution FROM wds.market_event_decisions"
neg 4 "a table cell read from an unregistered file" FK_market_event_quantities_file \
 "UPDATE TOP (1) wds.market_event_quantities SET file_sha256=REPLICATE('0',64) WHERE source_id='$SRC'"
neg 5 "available_from_date equal to published_date (same-day use, D21)" CK_market_events_available \
 "UPDATE TOP (1) wds.market_events SET available_from_date=published_date WHERE source_id='$SRC'"
neg 6 "an event_date after publication" CK_market_events_event_date \
 "UPDATE TOP (1) wds.market_events SET event_date=DATEADD(day,1,published_date) WHERE source_id='$SRC' AND event_date IS NOT NULL"
neg 7 "an inferred unit other than tb/d (D20 item 4)" CK_market_event_quantities_unit \
 "UPDATE TOP (1) wds.market_event_quantities SET unit=N'kbd' WHERE source_id='$SRC' AND unit_source='inferred'"
neg 8 "a flagged cell marked certifiable (OD-013, OD-018)" CK_market_event_quantities_certifiable \
 "UPDATE TOP (1) wds.market_event_quantities SET certifiable=1 WHERE source_id='$SRC' AND flag IS NOT NULL"
neg 9 "a certifiable decision without the owner's review (OD-020)" CK_market_event_decisions_review \
 "UPDATE TOP (1) wds.market_event_decisions SET owner_review='not_reviewed' WHERE source_id='$SRC'"
neg 10 "a decision type outside the v2 vocabulary" CK_market_event_decisions_type \
 "UPDATE TOP (1) wds.market_event_decisions SET decision_type='cut' WHERE source_id='$SRC'"
neg 11 "a row without the OPEC attribution (D19)" CK_market_event_quantities_text \
 "UPDATE TOP (1) wds.market_event_quantities SET attribution=N'Source: OPEC' WHERE source_id='$SRC'"
neg 12 "snapshot lineage with storage other than local only (D19)" CK_market_event_snapshot_lineage_values \
 "UPDATE TOP (1) wds.market_event_snapshot_lineage SET storage='github_release' WHERE source_id='$SRC'"
neg 13 "a table period month that does not exist (2024-13)" CK_market_event_quantities_period \
 "UPDATE TOP (1) wds.market_event_quantities SET period_start='2024-13', period_end='2024-13' WHERE source_id='$SRC' AND period_start IS NOT NULL"
echo "=== after the negative checks: loader again (must reconcile with 0 inserts), rows unchanged"
sql -d wds_check -i /tmp/check/load_opec_decisions_sqlserver.sql
ours > "$WORK/ours_after.txt"
if diff "$WORK/ours_before.txt" "$WORK/ours_after.txt"; then echo "PASS: opec-decisions rows unchanged after the negative checks"; else echo "FAIL"; exit 1; fi
echo "ALL CHECKS PASSED"
