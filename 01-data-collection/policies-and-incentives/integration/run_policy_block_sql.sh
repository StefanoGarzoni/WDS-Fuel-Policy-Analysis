#!/usr/bin/env bash
# B03D preparation: the whole policy block on the complete canonical schema, in a throwaway SQL Server container
# (no published port, random password never written, removed on exit). Not the persistent integrated build.
# All canonical migrations 001..N in order; the 8 v1 and 8 gap-recovery policy loaders twice (second pass must
# change no count); census by table and source; every policy validator (four unfiltered v1 checks are expected to
# fail once companion rows are present); negative checks. Usage (Git Bash, Docker): ./run_policy_block_sql.sh [image]
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
IMAGE="${1:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="policy-block-sqlcheck-$$"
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
docker exec "$NAME" mkdir -p /tmp/m /tmp/l /tmp/v
P=..
S=../../database/schema
LOADERS="ev-incentives/load_ev_incentives_sqlserver.sql ecobonus-bookings/load_ecobonus_bookings_sqlserver.sql
environmental-regulations/load_environmental_regulations_sqlserver.sql local-emission-zones/load_local_emission_zones_sqlserver.sql
ev-tax-benefits/load_ev_tax_benefits_sqlserver.sql eu-co2-standards/load_eu_co2_standards_sqlserver.sql
afir-charging-mandates/load_afir_charging_mandates_sqlserver.sql charging-grants/load_charging_grants_sqlserver.sql
ev-incentives/gap-recovery/load_gap_recovery_sqlserver.sql ecobonus-bookings/gap-recovery/load_gap_recovery_sqlserver.sql
environmental-regulations/gap-recovery/load_gap_recovery_sqlserver.sql local-emission-zones/gap-recovery/load_gap_recovery_sqlserver.sql
ev-tax-benefits/gap-recovery/load_gap_recovery_sqlserver.sql eu-co2-standards/gap-recovery/load_gap_recovery_sqlserver.sql
afir-charging-mandates/gap-recovery/load_gap_recovery_sqlserver.sql charging-grants/gap-recovery/load_gap_recovery_sqlserver.sql"
# Every policy validator, with the exact set of checks allowed to fail once the whole block is loaded ("-" = none).
# Allowed failures are unfiltered checks written for a single-dataset database (EVI-020, ENV-017, AFIR-010,
# eu-co2-standards v1, and absolute table totals in two gap-recovery scripts); see ../README.md.
VALIDATORS="
ecobonus-bookings/validate_ecobonus_bookings_s08.sql=-
local-emission-zones/validate_local_emission_zones_s08.sql=-
ev-tax-benefits/validate_ev_tax_benefits_s08.sql=-
charging-grants/validate_charging_grants_s08.sql=-
ev-incentives/validate_ev_incentives_s08.sql=known_before_first_publication
environmental-regulations/validate_environmental_regulations_s08.sql=no_obligation_attached_to_another_source,nothing_known_before_first_publication,shared_policy_events_sources_isolated
afir-charging-mandates/validate_afir_charging_mandates_s08.sql=no_obligation_attached_to_another_source
eu-co2-standards/validate_eu_co2_standards_s08.sql=no_target_attached_to_another_source_event
ev-incentives/gap-recovery/validate_ev_incentives_s08_source_filtered.sql=-
environmental-regulations/gap-recovery/validate_environmental_regulations_s08_source_filtered.sql=-
afir-charging-mandates/gap-recovery/validate_afir_charging_mandates_s08_source_filtered.sql=-
ev-incentives/gap-recovery/validate_gap_recovery.sql=-
ecobonus-bookings/gap-recovery/validate_gap_recovery_s08.sql=-
environmental-regulations/gap-recovery/validate_gap_recovery.sql=v1_and_ev_incentives_counts_unchanged
local-emission-zones/gap-recovery/validate_gap_recovery.sql=-
ev-tax-benefits/gap-recovery/validate_gap_recovery.sql=-
eu-co2-standards/gap-recovery/validate_gap_recovery.sql=-
afir-charging-mandates/gap-recovery/validate_gap_recovery.sql=v1_and_other_sources_counts_unchanged
charging-grants/gap-recovery/validate_gap_recovery.sql=-"
i=0; for f in $S/[0-9][0-9][0-9]_*.sql; do docker cp "$f" "$NAME:/tmp/m/$(basename "$f")"; i=$((i+1)); done
echo "=== canonical migrations: $i files"
cp_rel() { docker cp "$P/$1" "$NAME:/tmp/$2/$(echo "$1" | tr '/' '_')"; }
for f in $LOADERS; do cp_rel "$f" l; done
for x in $VALIDATORS; do cp_rel "${x%%=*}" v; done
for f in $(docker exec "$NAME" bash -c 'ls /tmp/m'); do sql -d wds_check -i "/tmp/m/$f" >/dev/null || { echo "MIGRATION FAILED: $f"; exit 1; }; done
echo "=== migrations applied in order"
census() { sql -d wds_check -Q "SET NOCOUNT ON; DECLARE @q nvarchar(max)=N''; SELECT @q=@q+CASE WHEN @q=N'' THEN N'' ELSE N' UNION ALL ' END+N'SELECT '''+t.name+N''' AS tbl, source_id, COUNT_BIG(*) AS n FROM wds.'+QUOTENAME(t.name)+N' WHERE source_id LIKE ''POLICIES[_]AND[_]INCENTIVES[_][_]%'' GROUP BY source_id' FROM sys.tables t WHERE t.schema_id=SCHEMA_ID('wds') AND EXISTS (SELECT 1 FROM sys.columns c WHERE c.object_id=t.object_id AND c.name='source_id') ORDER BY t.name; SET @q=@q+N' ORDER BY tbl, source_id'; EXEC(@q);"; }
for pass in 1 2; do
  echo "=== loader pass $pass"
  for f in $LOADERS; do echo "--- $f"; sql -d wds_check -i "/tmp/l/$(echo "$f" | tr '/' '_')"; done
  census > "/tmp/census_$$_$pass.txt"
done
echo "=== census after pass 1 (table, source_id, rows)"; cat "/tmp/census_$$_1.txt"
if diff -q "/tmp/census_$$_1.txt" "/tmp/census_$$_2.txt" >/dev/null; then echo "PASS: second pass changed no count"; else echo "FAIL: second pass changed counts"; diff "/tmp/census_$$_1.txt" "/tmp/census_$$_2.txt"; exit 1; fi
rm -f "/tmp/census_$$_1.txt" "/tmp/census_$$_2.txt"
echo "=== validators: failing checks must equal the allowed set"
bad=0
for x in $VALIDATORS; do
  f="${x%%=*}"; allow="${x#*=}"
  if sql -d wds_check -i "/tmp/v/$(echo "$f" | tr '/' '_')" > /tmp/out_$$.txt 2>&1; then rc=0; else rc=1; fi
  failed=$( (grep -E ' FAIL$' /tmp/out_$$.txt || true) | awk '{print $1}' | sort | tr '
' ',' | sed 's/,$//')
  [ -n "$failed" ] || failed=-
  npass=$(grep -cE ' PASS$' /tmp/out_$$.txt || true)
  want_rc=1; [ "$allow" = - ] && want_rc=0
  if [ "$failed" = "$allow" ] && [ "$rc" = "$want_rc" ]; then echo "PASS $f rc=$rc pass_rows=$npass allowed_failures=$failed"
  else echo "FAIL $f rc=$rc failed=$failed allowed=$allow"; cat /tmp/out_$$.txt; bad=1; fi
done
[ $bad = 0 ] || exit 1
rm -f /tmp/out_$$.txt
echo "=== negative check: an altered gap-recovery value must make its loader fail and roll back"
sql -d wds_check -Q "UPDATE wds.charging_obligations SET target_value=4 WHERE source_id='POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES_GAP_RECOVERY' AND metric_code='MAX_DISTANCE_FROM_TERMINAL'"
if sql -d wds_check -i "/tmp/l/afir-charging-mandates_gap-recovery_load_gap_recovery_sqlserver.sql" >/dev/null 2>&1; then echo "FAIL: altered row accepted"; exit 1; fi
echo "PASS: loader rejected the altered row"
echo "=== constraints"
sql -d wds_check -Q "SET NOCOUNT ON; SELECT (SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1) AS untrusted_fk, (SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1) AS untrusted_check, (SELECT COUNT(*) FROM sys.tables WHERE schema_id=SCHEMA_ID('wds')) AS wds_tables"
echo "ALL CHECKS PASSED"
