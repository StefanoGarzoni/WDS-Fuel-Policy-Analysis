#!/usr/bin/env bash
# S07/S08 in a throwaway SQL Server container (no published port, removed on exit).
# Usage (Git Bash, Docker running): ./run_sql_validation.sh [image]
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2025-latest}"
NAME="ev-incentives-sqlcheck-$$"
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
         load_ev_incentives_sqlserver.sql validate_ev_incentives_s08.sql; do
  docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"
done
for pass in 1 2; do
  echo "=== pass $pass: schema + load"
  for f in 001_provenance 048_incentive_programs 049_policy_events 050_incentive_grant_terms 051_incentive_views load_ev_incentives_sqlserver; do
    sql -d wds_check -i "/tmp/check/$f.sql"
  done
done
echo "=== S08 checks"
sql -d wds_check -i /tmp/check/validate_ev_incentives_s08.sql
echo "=== S08 cross-dataset join with Italian BEV registrations"
python cross_check_ev_registrations.py | docker exec -i "$NAME" bash -c 'cat > /tmp/check/cross.sql'
sql -d wds_check -i /tmp/check/cross.sql
echo "=== negative check: an altered stored amount must make the loader fail"
sql -d wds_check -Q "UPDATE wds.incentive_grant_terms SET amount_eur=amount_eur+1 WHERE term_id='T001'"
if sql -d wds_check -i /tmp/check/load_ev_incentives_sqlserver.sql >/dev/null 2>&1; then
  echo "FAIL: loader accepted an altered row"; exit 1
fi
echo "PASS: loader rejected the altered row"
echo "ALL CHECKS PASSED"
