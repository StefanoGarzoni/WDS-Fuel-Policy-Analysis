#!/usr/bin/env bash
# Post-S09 P06: one cumulative SQL gate in a throwaway SQL Server container (no published port, removed on exit).
# v1 schema + loaders twice and v1 S08 before the additive rows; additive loader twice; additive checks; v1 loader
# rerun; measured v1 S08 interaction; source-filtered v1 S08; negative checks.
# Usage (Git Bash, Docker running): ./run_sql_validation_gap_recovery.sh [image]
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="env-regs-gr-sqlcheck-$$"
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
for f in $S/001_provenance.sql $S/048_incentive_programs.sql $S/049_policy_events.sql $S/050_incentive_grant_terms.sql \
         $S/051_incentive_views.sql $S/053_vehicle_regulation_obligations.sql ../../ev-incentives/load_ev_incentives_sqlserver.sql \
         ../load_environmental_regulations_sqlserver.sql ../validate_environmental_regulations_s08.sql \
         load_gap_recovery_sqlserver.sql validate_gap_recovery.sql validate_environmental_regulations_s08_source_filtered.sql; do
  docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"
done
run() { sql -d wds_check -i "/tmp/check/$1.sql"; }
for pass in 1 2; do
  echo "=== pass $pass: schema + ev-incentives and S09 v1 loaders"
  for f in 001_provenance 048_incentive_programs 049_policy_events 050_incentive_grant_terms 051_incentive_views \
           053_vehicle_regulation_obligations load_ev_incentives_sqlserver load_environmental_regulations_sqlserver; do run "$f"; done
done
echo "=== S09 v1 S08 checks before the additive rows (regression)"; run validate_environmental_regulations_s08
for pass in 1 2; do echo "=== additive loader pass $pass"; run load_gap_recovery_sqlserver; done
echo "=== additive checks"; run validate_gap_recovery
echo "=== S09 v1 loader rerun with the additive rows present"; run load_environmental_regulations_sqlserver
echo "=== interaction: unfiltered v1 S08 with the additive rows present (expected to fail on its three unfiltered checks)"
if run validate_environmental_regulations_s08; then echo "UNEXPECTED: unfiltered v1 S08 passed"; else echo "MEASURED: unfiltered v1 S08 failed as expected"; fi
echo "=== v1 S08 (source-filtered copy) with the additive rows present"; run validate_environmental_regulations_s08_source_filtered
echo "=== negative check 1: an altered additive application date must make the additive loader fail"
sql -d wds_check -Q "UPDATE wds.vehicle_regulation_obligations SET application_date='19751002' WHERE source_id='POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY' AND application_date='19751001'"
if run load_gap_recovery_sqlserver >/dev/null 2>&1; then echo "FAIL: additive loader accepted an altered row"; exit 1; fi
echo "PASS: additive loader rejected the altered row"
sql -d wds_check -Q "SET NOCOUNT ON; SELECT COUNT(*) AS additive_rows_after_rollback FROM wds.vehicle_regulation_obligations WHERE source_id='POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY'"
echo "=== negative check 2: an obligation whose setting event is missing must violate the foreign key"
if sql -d wds_check -Q "UPDATE wds.vehicle_regulation_obligations SET event_code='CELEX_NOT_LOADED' WHERE source_id='POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY' AND act_code='IT_DLGS_187_2021'" >/dev/null 2>&1; then
  echo "FAIL: dangling setting event accepted"; exit 1
fi
echo "PASS: dangling setting event rejected"
echo "ALL CHECKS PASSED"
