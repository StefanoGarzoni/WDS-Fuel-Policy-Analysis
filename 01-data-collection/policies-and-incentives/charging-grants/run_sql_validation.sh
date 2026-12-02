#!/usr/bin/env bash
# S07/S08 in a throwaway SQL Server container (no published port, removed on exit).
# Usage (Git Bash, Docker running): ./run_sql_validation.sh [image]
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="charging-grants-sqlcheck-$$"
# Random password for this container only; never written to disk or printed.
export MSSQL_SA_PASSWORD="Tmp-$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')-Aa1"
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true' EXIT
docker run -d --name "$NAME" -e ACCEPT_EULA=Y -e MSSQL_SA_PASSWORD "$IMAGE" >/dev/null
sql() { docker exec -i "$NAME" bash -c 'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -I -b -W -f 65001 "$@"' sqlcmd "$@"; }
ready=0
for _ in $(seq 1 60); do
  if sql -Q "SELECT 1" >/dev/null 2>&1; then ready=1; break; fi
  docker exec "$NAME" sleep 2
done
[ "$ready" = 1 ] || { echo "SQL Server did not start"; exit 1; }
sql -Q "SET NOCOUNT ON; SELECT @@VERSION"
sql -Q "CREATE DATABASE wds_check"
docker exec "$NAME" mkdir -p /tmp/check
for f in ../../database/schema/001_provenance.sql ../../database/schema/04[89]_*.sql ../../database/schema/05[01]_*.sql \
         ../../database/schema/059_incentive_application_windows.sql load_charging_grants_sqlserver.sql validate_charging_grants_s08.sql \
         ../ev-incentives/load_ev_incentives_sqlserver.sql; do
  docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"
done
for pass in 1 2; do
  echo "=== pass $pass: schema + load"
  for f in 001_provenance 048_incentive_programs 049_policy_events 050_incentive_grant_terms 051_incentive_views \
           059_incentive_application_windows load_charging_grants_sqlserver; do
    sql -d wds_check -i "/tmp/check/$f.sql"
  done
done
echo "=== row counts"
sql -d wds_check -Q "SET NOCOUNT ON; SELECT 'snapshots',COUNT(*) FROM wds.source_snapshots WHERE source_id='POLICIES_AND_INCENTIVES__CHARGING_GRANTS' UNION ALL SELECT 'programs',COUNT(*) FROM wds.incentive_programs WHERE source_id='POLICIES_AND_INCENTIVES__CHARGING_GRANTS' UNION ALL SELECT 'events',COUNT(*) FROM wds.policy_events WHERE source_id='POLICIES_AND_INCENTIVES__CHARGING_GRANTS' UNION ALL SELECT 'terms',COUNT(*) FROM wds.incentive_grant_terms WHERE source_id='POLICIES_AND_INCENTIVES__CHARGING_GRANTS' UNION ALL SELECT 'funding',COUNT(*) FROM wds.incentive_funding WHERE source_id='POLICIES_AND_INCENTIVES__CHARGING_GRANTS' UNION ALL SELECT 'windows',COUNT(*) FROM wds.incentive_application_windows WHERE source_id='POLICIES_AND_INCENTIVES__CHARGING_GRANTS'"
echo "=== S08: load ev-incentives into the same shared tables, then cross-dataset checks"
sql -d wds_check -i /tmp/check/load_ev_incentives_sqlserver.sql
sql -d wds_check -i /tmp/check/validate_charging_grants_s08.sql
echo "=== negative check: an altered stored percent must make the loader fail"
sql -d wds_check -Q "UPDATE wds.incentive_grant_terms SET percent_value=percent_value+1 WHERE source_id='POLICIES_AND_INCENTIVES__CHARGING_GRANTS' AND term_id='T001'"
if sql -d wds_check -i /tmp/check/load_charging_grants_sqlserver.sql >/dev/null 2>&1; then
  echo "FAIL: loader accepted an altered row"; exit 1
fi
echo "PASS: loader rejected the altered row"
echo "ALL CHECKS PASSED"
