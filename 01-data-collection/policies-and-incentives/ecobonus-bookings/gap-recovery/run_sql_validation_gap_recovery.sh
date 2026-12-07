#!/usr/bin/env bash
# Gap recovery S07/S08 in a throwaway SQL Server container (no published port, removed on exit).
# Usage (Git Bash, Docker running): ./run_sql_validation_gap_recovery.sh [image]
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="ecobonus-gr-sqlcheck-$$"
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
sql -Q "CREATE DATABASE wds_check"
docker exec "$NAME" mkdir -p /tmp/check
S=../../../database/schema
for f in $S/001_provenance.sql $S/04[89]_*.sql $S/05[012]_*.sql $S/068_incentive_utilization_reported.sql \
         ../../ev-incentives/load_ev_incentives_sqlserver.sql ../load_ecobonus_bookings_sqlserver.sql \
         ../validate_ecobonus_bookings_s08.sql load_gap_recovery_sqlserver.sql validate_gap_recovery_s08.sql; do
  docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"
done
for pass in 1 2; do
  echo "=== pass $pass: schema + load"
  for f in 001_provenance 048_incentive_programs 049_policy_events 050_incentive_grant_terms 051_incentive_views \
           052_incentive_utilization 068_incentive_utilization_reported load_ev_incentives_sqlserver \
           load_ecobonus_bookings_sqlserver load_gap_recovery_sqlserver; do
    echo "--- $f"
    sql -d wds_check -i "/tmp/check/$f.sql"
  done
done
echo "=== v1 S08 regression (unchanged script)"
sql -d wds_check -i /tmp/check/validate_ecobonus_bookings_s08.sql
echo "=== gap-recovery S08 checks"
sql -d wds_check -i /tmp/check/validate_gap_recovery_s08.sql
echo "=== negative check 1: an altered stored value must make the gap loader fail"
sql -d wds_check -Q "UPDATE wds.incentive_utilization_reported SET value=value+1 WHERE observation_id='G001'"
if sql -d wds_check -i /tmp/check/load_gap_recovery_sqlserver.sql >/dev/null 2>&1; then
  echo "FAIL: loader accepted an altered row"; exit 1
fi
echo "PASS: loader rejected the altered row"
echo "=== negative check 2: an unknown qualifier must violate the CHECK constraint"
if sql -d wds_check -Q "UPDATE wds.incentive_utilization_reported SET value_qualifier='ABOUT' WHERE observation_id='G002'" >/dev/null 2>&1; then
  echo "FAIL: constraint accepted an unknown qualifier"; exit 1
fi
echo "PASS: constraint rejected the unknown qualifier"
echo "=== negative check 3: a reference date without basis must violate the CHECK constraint"
if sql -d wds_check -Q "UPDATE wds.incentive_utilization_reported SET reference_date='2024-07-01' WHERE observation_id='G004'" >/dev/null 2>&1; then
  echo "FAIL: constraint accepted an unstated reference date"; exit 1
fi
echo "PASS: constraint rejected the unstated reference date"
echo "ALL CHECKS PASSED"
