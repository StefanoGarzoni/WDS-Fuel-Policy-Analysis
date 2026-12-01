#!/usr/bin/env bash
# S07/S08 in a throwaway SQL Server container (no published port, removed on exit).
# Usage (Git Bash, Docker running): ./run_sql_validation.sh [image]
# Stage A loads this source alone (migrations 001, 049, 055). Stage B adds the other policy sources that share
# wds.policy_events (ev-incentives, environmental-regulations) and loads this source again.
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="afir-sqlcheck-$$"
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
S=../../database/schema
for f in $S/001_provenance.sql $S/048_*.sql $S/049_*.sql $S/05[0135]_*.sql \
         ../ev-incentives/load_ev_incentives_sqlserver.sql ../environmental-regulations/load_environmental_regulations_sqlserver.sql \
         load_afir_charging_mandates_sqlserver.sql validate_afir_charging_mandates_s08.sql; do
  docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"
done
run() { for f in "$@"; do echo "--- $f"; sql -d wds_check -i "/tmp/check/$f.sql"; done; }

echo "##### STAGE A: this source alone"
for pass in 1 2; do
  echo "=== pass $pass: schema + load"
  run 001_provenance 049_policy_events 055_charging_obligations load_afir_charging_mandates_sqlserver
done
echo "=== S08 checks (stage A)"
sql -d wds_check -i /tmp/check/validate_afir_charging_mandates_s08.sql

echo "##### STAGE B: shared wds.policy_events with the other policy sources"
for pass in 1 2; do
  echo "=== pass $pass: schema + loads"
  run 001_provenance 048_incentive_programs 049_policy_events 050_incentive_grant_terms 051_incentive_views \
      053_vehicle_regulation_obligations 055_charging_obligations \
      load_ev_incentives_sqlserver load_environmental_regulations_sqlserver load_afir_charging_mandates_sqlserver
done
echo "=== S08 checks (stage B)"
sql -d wds_check -i /tmp/check/validate_afir_charging_mandates_s08.sql

echo "##### NEGATIVE CHECKS"
echo "=== negative check 1: an altered stored value must make the loader fail"
sql -d wds_check -Q "UPDATE wds.charging_obligations SET target_value=500 WHERE provision='Art. 3(4)(a)(i)' AND metric_code='POOL_POWER_OUTPUT'"
if sql -d wds_check -i /tmp/check/load_afir_charging_mandates_sqlserver.sql >/dev/null 2>&1; then
  echo "FAIL: loader accepted an altered row"; exit 1
fi
echo "PASS: loader rejected the altered row"
sql -d wds_check -Q "SET NOCOUNT ON; SELECT COUNT(*) AS rows_after_rollback FROM wds.charging_obligations; SELECT target_value AS altered_value_still_stored FROM wds.charging_obligations WHERE provision='Art. 3(4)(a)(i)' AND metric_code='POOL_POWER_OUTPUT'"
echo "=== negative check 2: a non-positive target must violate the constraint"
if sql -d wds_check -Q "UPDATE wds.charging_obligations SET target_value=-1 WHERE metric_code='MAX_DISTANCE_BETWEEN_POOLS'" >/dev/null 2>&1; then
  echo "FAIL: non-positive target accepted"; exit 1
fi
echo "PASS: non-positive target rejected"
echo "=== negative check 3: a value on a row without a metric must violate the constraint"
if sql -d wds_check -Q "UPDATE wds.charging_obligations SET target_value=1 WHERE metric_code='NONE'" >/dev/null 2>&1; then
  echo "FAIL: value without metric accepted"; exit 1
fi
echo "PASS: value without metric rejected"
echo "=== negative check 4: an obligation without its setting event must violate the foreign key"
if sql -d wds_check -Q "UPDATE wds.charging_obligations SET event_code='CELEX_00000R0000' WHERE provision='Art. 14(1)'" >/dev/null 2>&1; then
  echo "FAIL: unknown event accepted"; exit 1
fi
echo "PASS: unknown event rejected"
echo "ALL CHECKS PASSED"
