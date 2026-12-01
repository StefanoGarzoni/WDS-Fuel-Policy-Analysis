#!/usr/bin/env bash
# S07/S08 in a throwaway SQL Server container (no published port, removed on exit).
# Usage (Git Bash, Docker running): ./run_sql_validation.sh [image]
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="local-emission-zones-sqlcheck-$$"
# Random password for this container only; never written to disk or printed.
export MSSQL_SA_PASSWORD="Tmp-$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')-Aa1"
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true' EXIT
docker run -d --name "$NAME" -e ACCEPT_EULA=Y -e MSSQL_SA_PASSWORD "$IMAGE" >/dev/null
sql() { docker exec -i "$NAME" bash -c 'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -I -b -W -f 65001 "$@"' sqlcmd "$@"; }
ready=0
for _ in $(seq 1 90); do
  if sql -Q "SELECT 1" >/dev/null 2>&1; then ready=1; break; fi
  docker exec "$NAME" sleep 2
done
[ "$ready" = 1 ] || { echo "SQL Server did not start"; exit 1; }
sql -Q "SET NOCOUNT ON; SELECT @@VERSION"
sql -Q "CREATE DATABASE wds_alone"
sql -Q "CREATE DATABASE wds_check"
docker exec "$NAME" mkdir -p /tmp/check
for f in ../../database/schema/001_provenance.sql ../../database/schema/04[89]_*.sql ../../database/schema/05[0124]_*.sql \
         ../ev-incentives/load_ev_incentives_sqlserver.sql ../ecobonus-bookings/load_ecobonus_bookings_sqlserver.sql \
         load_local_emission_zones_sqlserver.sql validate_local_emission_zones_s08.sql; do
  docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"
done
run() { local db="$1"; shift; for f in "$@"; do echo "--- $f"; sql -d "$db" -i "/tmp/check/$f.sql"; done; }
echo "=== 054 depends only on 001"
run wds_alone 001_provenance 054_access_restrictions load_local_emission_zones_sqlserver
for pass in 1 2; do
  echo "=== pass $pass: schema + load"
  run wds_check 001_provenance 048_incentive_programs 049_policy_events 050_incentive_grant_terms 051_incentive_views \
    052_incentive_utilization 054_access_restrictions load_ev_incentives_sqlserver load_ecobonus_bookings_sqlserver \
    load_local_emission_zones_sqlserver
done
echo "=== S08 checks"
sql -d wds_check -i /tmp/check/validate_local_emission_zones_s08.sql
echo "=== negative checks: an altered or extra stored row must make the loader fail"
expect_rejection() { # change, label, undo
  sql -d wds_check -Q "$1"
  if out=$(sql -d wds_check -i /tmp/check/load_local_emission_zones_sqlserver.sql 2>&1); then
    echo "FAIL: loader accepted: $2"; exit 1
  fi
  grep -q "reconciliation failed" <<<"$out" || { echo "FAIL: unexpected error: $out"; exit 1; }
  echo "PASS: loader rejected: $2"
  sql -d wds_check -Q "$3"
  sql -d wds_check -i /tmp/check/load_local_emission_zones_sqlserver.sql >/dev/null
}
expect_rejection "UPDATE wds.access_restrictions SET time_from='08:30' WHERE restriction_id='R001'" "altered hour" \
  "UPDATE wds.access_restrictions SET time_from='07:30' WHERE restriction_id='R001'"
expect_rejection "INSERT wds.access_restriction_zone_municipalities SELECT TOP 1 source_id,source_snapshot_sha256,jurisdiction_code,zone_code,999,N'Extra',province_code,list_vintage_original,zonation_act_stated,retrieved_at_utc FROM wds.access_restriction_zone_municipalities" \
  "extra municipality" "DELETE wds.access_restriction_zone_municipalities WHERE list_position=999"
echo "ALL CHECKS PASSED"
