#!/usr/bin/env bash
# S07/S08 in a throwaway SQL Server container (no published port, removed on exit).
# Usage (Git Bash, Docker running): ./run_sql_validation.sh [image]
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="ev-tax-benefits-sqlcheck-$$"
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
for f in ../../database/schema/001_provenance.sql ../../database/schema/04[89]_*.sql ../../database/schema/05[01]_*.sql ../../database/schema/058_policy_benefits.sql ../../database/schema/060_policy_benefits_validity_basis.sql \
         ../ev-incentives/load_ev_incentives_sqlserver.sql load_ev_tax_benefits_sqlserver.sql validate_ev_tax_benefits_s08.sql; do
  docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"
done
run() { local db="$1"; shift; for f in "$@"; do echo "--- $f"; sql -d "$db" -i "/tmp/check/$f.sql"; done; }
echo "=== 058+060 depend only on 001 and 049"
run wds_alone 001_provenance 049_policy_events 058_policy_benefits 060_policy_benefits_validity_basis load_ev_tax_benefits_sqlserver
for pass in 1 2; do
  echo "=== pass $pass: schema + load"
  run wds_check 001_provenance 048_incentive_programs 049_policy_events 050_incentive_grant_terms 051_incentive_views \
    058_policy_benefits 060_policy_benefits_validity_basis load_ev_incentives_sqlserver load_ev_tax_benefits_sqlserver
done
echo "=== S08 checks"
sql -d wds_check -i /tmp/check/validate_ev_tax_benefits_s08.sql
echo "=== negative checks: an altered or extra stored row must make the loader fail"
expect_rejection() { # change, label, undo
  sql -d wds_check -Q "$1"
  if out=$(sql -d wds_check -i /tmp/check/load_ev_tax_benefits_sqlserver.sql 2>&1); then
    echo "FAIL: loader accepted: $2"; exit 1
  fi
  grep -q "reconciliation failed" <<<"$out" || { echo "FAIL: unexpected error: $out"; exit 1; }
  echo "PASS: loader rejected: $2"
  sql -d wds_check -Q "$3"
  sql -d wds_check -i /tmp/check/load_ev_tax_benefits_sqlserver.sql >/dev/null
}
expect_rejection "UPDATE wds.policy_benefits SET payable_share=0.5 WHERE benefit_code='IT_L449_1997_A17_C5B_V6'" "altered share" \
  "UPDATE wds.policy_benefits SET payable_share=0.25 WHERE benefit_code='IT_L449_1997_A17_C5B_V6'"
expect_rejection "UPDATE wds.policy_events SET effective_date='2016-01-01' WHERE event_code='IT21_LR_31_2015'" "altered effective date" \
  "UPDATE wds.policy_events SET effective_date='2016-04-01' WHERE event_code='IT21_LR_31_2015'"
echo "ALL CHECKS PASSED"
