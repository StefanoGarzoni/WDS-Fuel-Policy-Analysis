#!/usr/bin/env bash
# P06 cumulative SQL gate in a throwaway SQL Server container (no published port, removed on exit).
# Usage (Git Bash, Docker running): ./run_sql_validation_gap_recovery.sh [image] | tee processed/P06_SQL_RUN.log
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="ev-tax-benefits-gr-sqlcheck-$$"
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
for f in ../../../database/schema/001_provenance.sql ../../../database/schema/04[89]_*.sql ../../../database/schema/05[01]_*.sql \
         ../../../database/schema/058_policy_benefits.sql ../../../database/schema/060_policy_benefits_validity_basis.sql \
         ../../ev-incentives/load_ev_incentives_sqlserver.sql ../load_ev_tax_benefits_sqlserver.sql ../validate_ev_tax_benefits_s08.sql \
         load_gap_recovery_sqlserver.sql validate_gap_recovery.sql; do
  docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"
done
run() { local db="$1"; shift; for f in "$@"; do echo "--- $f"; sql -d "$db" -i "/tmp/check/$f.sql"; done; }
echo "=== additive loader depends only on 001, 049, 058, 060"
run wds_alone 001_provenance 049_policy_events 058_policy_benefits 060_policy_benefits_validity_basis load_gap_recovery_sqlserver
for pass in 1 2; do
  echo "=== pass $pass: schema, ev-incentives, v2 and additive loads"
  run wds_check 001_provenance 048_incentive_programs 049_policy_events 050_incentive_grant_terms 051_incentive_views \
    058_policy_benefits 060_policy_benefits_validity_basis load_ev_incentives_sqlserver load_ev_tax_benefits_sqlserver \
    load_gap_recovery_sqlserver
done
echo "=== additive checks"
sql -d wds_check -i /tmp/check/validate_gap_recovery.sql
echo "=== v2 S08 checks with the additive rows present (unchanged script)"
sql -d wds_check -i /tmp/check/validate_ev_tax_benefits_s08.sql
echo "=== v2 loader rerun after the additive load"
run wds_check load_ev_tax_benefits_sqlserver
echo "=== negative check: an altered additive row must make the loader fail"
sql -d wds_check -Q "UPDATE wds.policy_benefits SET duration_years=9 WHERE source_id='POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS_GAP_RECOVERY' AND benefit_code='IT72_LR24_2023_A1_ART5_C1'"
if out=$(sql -d wds_check -i /tmp/check/load_gap_recovery_sqlserver.sql 2>&1); then echo "FAIL: loader accepted an altered row"; exit 1; fi
grep -q "reconciliation failed" <<<"$out" || { echo "FAIL: unexpected error: $out"; exit 1; }
echo "PASS: loader rejected: altered duration"
sql -d wds_check -Q "UPDATE wds.policy_benefits SET duration_years=8 WHERE source_id='POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS_GAP_RECOVERY' AND benefit_code='IT72_LR24_2023_A1_ART5_C1'"
run wds_check load_gap_recovery_sqlserver
echo "ALL CHECKS PASSED"
