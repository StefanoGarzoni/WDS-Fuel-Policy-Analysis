#!/usr/bin/env bash
# Gap-recovery SQL gate in a throwaway SQL Server container (no published port, removed on exit).
# Usage (Git Bash, Docker running): ./run_sql_validation_gap_recovery.sh [image]
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2025-latest}"
NAME="ev-incentives-gr-sqlcheck-$$"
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
for f in ../../../database/schema/001_provenance.sql ../../../database/schema/04[89]_*.sql ../../../database/schema/05[01]_*.sql \
         ../load_ev_incentives_sqlserver.sql ../validate_ev_incentives_s08.sql load_gap_recovery_sqlserver.sql validate_gap_recovery.sql validate_ev_incentives_s08_source_filtered.sql; do
  docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"
done
schema() { for f in 001_provenance 048_incentive_programs 049_policy_events 050_incentive_grant_terms 051_incentive_views; do sql -d wds_check -i "/tmp/check/$f.sql"; done; }
echo "=== base v1: schema, loader twice, S08 (unchanged certified scripts)"
schema
for pass in 1 2; do sql -d wds_check -i /tmp/check/load_ev_incentives_sqlserver.sql; done
sql -d wds_check -i /tmp/check/validate_ev_incentives_s08.sql
echo "=== base cross-dataset join with Italian BEV registrations (before the additive set)"
(cd .. && python cross_check_ev_registrations.py) | docker exec -i "$NAME" bash -c 'cat > /tmp/check/cross.sql'
sql -d wds_check -i /tmp/check/cross.sql
echo "=== additive set: loader twice (second run must change nothing)"
for pass in 1 2; do sql -d wds_check -i /tmp/check/load_gap_recovery_sqlserver.sql; done
echo "=== gap-recovery checks and base regression"
sql -d wds_check -i /tmp/check/validate_gap_recovery.sql
echo "=== base loader again with the additive set present (must still reconcile)"
sql -d wds_check -i /tmp/check/load_ev_incentives_sqlserver.sql
echo "=== base cross join again with the additive set present"
sql -d wds_check -i /tmp/check/cross.sql
echo "=== combined database: source-filtered copy of the v1 S08 (all checks must pass; the unmodified v1 S08 applies only before the additive load)"
sql -d wds_check -i /tmp/check/validate_ev_incentives_s08_source_filtered.sql
sql -d wds_check -Q "SET NOCOUNT ON; SELECT COUNT(*) AS gr_terms_visible_20181230 FROM wds.incentive_terms_known_at('2018-12-30') WHERE source_id='POLICIES_AND_INCENTIVES__EV_INCENTIVES_GAP_RECOVERY'"
echo "=== negative check: an altered stored percent must make the additive loader fail"
sql -d wds_check -Q "UPDATE wds.incentive_grant_terms SET percent_value=percent_value+1 WHERE term_id='G001' AND source_id='POLICIES_AND_INCENTIVES__EV_INCENTIVES_GAP_RECOVERY'"
if sql -d wds_check -i /tmp/check/load_gap_recovery_sqlserver.sql >/dev/null 2>&1; then
  echo "FAIL: loader accepted an altered row"; exit 1
fi
echo "PASS: loader rejected the altered row"
echo "ALL CHECKS PASSED"
