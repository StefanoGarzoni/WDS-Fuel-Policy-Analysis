#!/usr/bin/env bash
# Post-S09 P06: one cumulative SQL gate in a throwaway SQL Server container (no published port, removed on exit).
# v1 schema+loader twice, additive loader twice, validators, v1 loader and S08 rerun with the additive rows present,
# one negative check. Usage (Git Bash, Docker running): ./run_sql_validation_gap_recovery.sh [image]
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="charging-grants-gr-sqlcheck-$$"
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
S=../../../database/schema
for f in $S/001_provenance.sql $S/048_incentive_programs.sql $S/049_policy_events.sql $S/050_incentive_grant_terms.sql \
         $S/051_incentive_views.sql $S/059_incentive_application_windows.sql ../load_charging_grants_sqlserver.sql \
         ../validate_charging_grants_s08.sql ../../ev-incentives/load_ev_incentives_sqlserver.sql \
         ../../ev-incentives/gap-recovery/validate_ev_incentives_s08_source_filtered.sql \
         load_gap_recovery_sqlserver.sql validate_gap_recovery.sql; do
  docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"
done
run() { sql -d wds_check -i "/tmp/check/$1.sql"; }
for pass in 1 2; do
  echo "=== pass $pass: schema + S09 v2 loader"
  for f in 001_provenance 048_incentive_programs 049_policy_events 050_incentive_grant_terms 051_incentive_views \
           059_incentive_application_windows load_charging_grants_sqlserver; do run "$f"; done
done
for pass in 1 2; do echo "=== additive loader pass $pass"; run load_gap_recovery_sqlserver; done
echo "=== additive checks"; run validate_gap_recovery
echo "=== S09 v2 loader rerun with the additive rows present"; run load_charging_grants_sqlserver
echo "=== S08: ev-incentives into the same tables, v1 cross-dataset checks, additive checks again"
run load_ev_incentives_sqlserver
run validate_charging_grants_s08
run validate_gap_recovery
echo "=== ev-incentives S08 (source-filtered copy) with the charging-grants additive rows present"
run validate_ev_incentives_s08_source_filtered
echo "=== interaction: rows the unfiltered ev-incentives check known_before_first_publication (2018-12-30) would count, by source"
sql -d wds_check -Q "SET NOCOUNT ON; SELECT source_id, COUNT(*) AS n FROM wds.incentive_terms_known_at('2018-12-30') GROUP BY source_id ORDER BY source_id"
echo "=== negative check: an altered additive amount must make the additive loader fail"
sql -d wds_check -Q "UPDATE wds.incentive_funding SET amount_eur=amount_eur+1 WHERE source_id='POLICIES_AND_INCENTIVES__CHARGING_GRANTS_GAP_RECOVERY' AND funding_id='FG001'"
if run load_gap_recovery_sqlserver >/dev/null 2>&1; then echo "FAIL: additive loader accepted an altered row"; exit 1; fi
echo "PASS: additive loader rejected the altered row"
echo "ALL CHECKS PASSED"
