#!/usr/bin/env bash
# P06 cumulative SQL gate for the eu-co2-standards gap recovery, in a throwaway SQL Server container
# (no published port, random password in the container environment only, removed on exit).
# Usage (Git Bash, Docker running), from anywhere:
#   bash gap-recovery/run_sql_validation_gap_recovery.sh [image] 2>&1 | tee gap-recovery/processed/P06_SQL_RUN.log
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="euco2-gr-sqlcheck-$$"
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
date -u +"run started %Y-%m-%dT%H:%M:%SZ"
sql -Q "SET NOCOUNT ON; SELECT @@VERSION"
sql -Q "CREATE DATABASE wds_check"
docker exec "$NAME" mkdir -p /tmp/check
S=../../database/schema
FILES="$S/001_provenance.sql $S/048_incentive_programs.sql $S/049_policy_events.sql $S/050_incentive_grant_terms.sql
 $S/051_incentive_views.sql $S/053_vehicle_regulation_obligations.sql $S/055_charging_obligations.sql $S/061_fleet_co2_targets.sql
 load_eu_co2_standards_sqlserver.sql validate_eu_co2_standards_s08.sql
 gap-recovery/load_gap_recovery_sqlserver.sql gap-recovery/validate_gap_recovery.sql
 ../ev-incentives/load_ev_incentives_sqlserver.sql ../environmental-regulations/load_environmental_regulations_sqlserver.sql
 ../afir-charging-mandates/load_afir_charging_mandates_sqlserver.sql"
echo "=== input files (SHA-256)"
for f in $FILES; do sha256sum "$f"; docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"; done
run() { for f in "$@"; do echo "--- $f"; sql -d wds_check -i "/tmp/check/$f.sql"; done; }

echo "##### STAGE A: certified v1 scope alone (regression)"
for pass in 1 2; do echo "=== pass $pass"; run 001_provenance 049_policy_events 061_fleet_co2_targets load_eu_co2_standards_sqlserver; done
echo "=== v1 S08 before the additive load"
sql -d wds_check -i /tmp/check/validate_eu_co2_standards_s08.sql | grep -E "FAIL|passed"

echo "##### STAGE B: additive load twice, P06 checks"
for pass in 1 2; do echo "=== pass $pass"; run load_gap_recovery_sqlserver; done
run validate_gap_recovery
echo "=== v1 loader again with the additive rows present (must reconcile, no insert)"
run load_eu_co2_standards_sqlserver
echo "=== v1 S08 with the additive rows present: expected to fail only on no_target_attached_to_another_source_event (EUC-015)"
out=$(sql -d wds_check -i /tmp/check/validate_eu_co2_standards_s08.sql 2>&1 || true)
fails=$(printf '%s\n' "$out" | grep -E " FAIL$" || true)
printf '%s\n' "$fails"
[ "$fails" = "no_target_attached_to_another_source_event FAIL" ] || { echo "FAIL: unexpected v1 S08 result"; exit 1; }
echo "PASS: only the documented interaction check fails"

echo "##### STAGE C: other certified policy sources in the shared wds.policy_events"
run 048_incentive_programs 050_incentive_grant_terms 051_incentive_views 053_vehicle_regulation_obligations 055_charging_obligations \
    load_ev_incentives_sqlserver load_environmental_regulations_sqlserver load_afir_charging_mandates_sqlserver \
    load_eu_co2_standards_sqlserver load_gap_recovery_sqlserver validate_gap_recovery

echo "##### NEGATIVE CHECKS"
echo "=== 1: an altered additive value must make the additive loader fail and roll back"
sql -d wds_check -Q "UPDATE wds.fleet_co2_targets SET target_value=93.7 WHERE source_id='POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY' AND event_code='CELEX_32023D1623' AND vehicle_category='M1' AND period_code='Y2025'"
if sql -d wds_check -i /tmp/check/load_gap_recovery_sqlserver.sql >/dev/null 2>&1; then echo "FAIL: altered row accepted"; exit 1; fi
echo "PASS: additive loader rejected the altered row"
sql -d wds_check -Q "SET NOCOUNT ON; SELECT COUNT(*) AS additive_rows_after_rollback FROM wds.fleet_co2_targets WHERE source_id='POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY'"
echo "=== 2: an additive target pointing at the v1 event of another source must violate the foreign key"
if sql -d wds_check -Q "UPDATE wds.fleet_co2_targets SET event_code='CELEX_32023R0851' WHERE source_id='POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY' AND metric_code='SUPER_CREDIT_VEHICLE_CAP'" >/dev/null 2>&1; then
  echo "FAIL: cross-source event accepted"; exit 1
fi
echo "PASS: cross-source event rejected"
echo "=== 3: a zero multiplier must violate CK_fct_value"
if sql -d wds_check -Q "UPDATE wds.fleet_co2_targets SET target_value=0 WHERE source_id='POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY' AND metric_code='SUPER_CREDIT_CAP'" >/dev/null 2>&1; then
  echo "FAIL: zero value accepted"; exit 1
fi
echo "PASS: zero value rejected"
date -u +"run finished %Y-%m-%dT%H:%M:%SZ"
echo "ALL CHECKS PASSED"
