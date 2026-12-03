#!/usr/bin/env bash
# Post-S09 P06: one cumulative SQL gate in a throwaway SQL Server container (no published port, removed on exit).
# v1 schema + loaders twice, additive loader twice, additive checks, v1 loader and v1 S08 rerun with the additive rows
# present, additive checks again, one negative check. Usage (Git Bash, Docker running): ./run_sql_validation_gap_recovery.sh [image]
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="local-emission-zones-gr-sqlcheck-$$"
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
         $S/051_incentive_views.sql $S/052_incentive_utilization.sql $S/054_access_restrictions.sql \
         ../../ev-incentives/load_ev_incentives_sqlserver.sql ../../ecobonus-bookings/load_ecobonus_bookings_sqlserver.sql \
         ../load_local_emission_zones_sqlserver.sql ../validate_local_emission_zones_s08.sql \
         load_gap_recovery_sqlserver.sql validate_gap_recovery.sql; do
  docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"
done
run() { for f in "$@"; do echo "--- $f"; sql -d wds_check -i "/tmp/check/$f.sql"; done; }
for pass in 1 2; do
  echo "=== pass $pass: schema + v1 and companion-dataset loaders"
  run 001_provenance 048_incentive_programs 049_policy_events 050_incentive_grant_terms 051_incentive_views \
    052_incentive_utilization 054_access_restrictions load_ev_incentives_sqlserver load_ecobonus_bookings_sqlserver \
    load_local_emission_zones_sqlserver
done
for pass in 1 2; do echo "=== additive loader pass $pass"; run load_gap_recovery_sqlserver; done
echo "=== additive checks"; run validate_gap_recovery
echo "=== v1 loader rerun and v1 S08 with the additive rows present"
run load_local_emission_zones_sqlserver validate_local_emission_zones_s08
echo "=== additive checks again"; run validate_gap_recovery
echo "=== negative check: an altered additive row must make the additive loader fail"
sql -d wds_check -Q "UPDATE wds.access_restrictions SET time_from='08:30' WHERE source_id='POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES_GAP_RECOVERY' AND restriction_id='G017'"
if out=$(sql -d wds_check -i /tmp/check/load_gap_recovery_sqlserver.sql 2>&1); then echo "FAIL: additive loader accepted an altered row"; exit 1; fi
grep -q "reconciliation failed" <<<"$out" || { echo "FAIL: unexpected error: $out"; exit 1; }
echo "PASS: additive loader rejected the altered row"
echo "ALL CHECKS PASSED"
