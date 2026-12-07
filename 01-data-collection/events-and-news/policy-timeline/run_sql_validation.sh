#!/usr/bin/env bash
# S07 for policy-timeline in a throwaway SQL Server 2022 container (no published port, removed on exit).
# Usage (Git Bash, Docker running, MSSQL_SA_PASSWORD set in the environment):  ./run_sql_validation.sh [s07|s08] [image]
# s08 runs the whole S07 proof, then loads MASE monthly (S08-only SQL loader) and runs the S08 checks before the
# negative checks, and compares Category 2 again after S08.
# The sa password is passed to the container by variable name only; it is never written to disk or printed.
# Steps: every migration in database/schema (001-070); Category 2 policy block (16 loaders, 19 validators) and the
# eu-sanctions loader (070, read-only copy) as the baseline; policy-timeline loader twice (the second pass must insert
# nothing); S07 checks; Category 2 and eu-sanctions validators, row fingerprints, 051 views and 070 objects again (must be
# unchanged); a round-trip sample against the CSVs; three negative checks (trailing space, altered rate, rate_index 0).
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
: "${MSSQL_SA_PASSWORD:?MSSQL_SA_PASSWORD is not set}"
STAGE="${1:-s07}"
[ "$STAGE" = s07 ] || [ "$STAGE" = s08 ] || { echo "stage must be s07 or s08"; exit 2; }
IMAGE="${2:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="policy-timeline-sqlcheck-$$"
WORK="$(mktemp -d)"
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true; rm -rf "$WORK"' EXIT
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
docker exec "$NAME" mkdir -p /tmp/check/schema /tmp/check/p2
P2=../../policies-and-incentives
LOADERS="ev-incentives/load_ev_incentives_sqlserver.sql ecobonus-bookings/load_ecobonus_bookings_sqlserver.sql
environmental-regulations/load_environmental_regulations_sqlserver.sql local-emission-zones/load_local_emission_zones_sqlserver.sql
ev-tax-benefits/load_ev_tax_benefits_sqlserver.sql eu-co2-standards/load_eu_co2_standards_sqlserver.sql
afir-charging-mandates/load_afir_charging_mandates_sqlserver.sql charging-grants/load_charging_grants_sqlserver.sql
ev-incentives/gap-recovery/load_gap_recovery_sqlserver.sql ecobonus-bookings/gap-recovery/load_gap_recovery_sqlserver.sql
environmental-regulations/gap-recovery/load_gap_recovery_sqlserver.sql local-emission-zones/gap-recovery/load_gap_recovery_sqlserver.sql
ev-tax-benefits/gap-recovery/load_gap_recovery_sqlserver.sql eu-co2-standards/gap-recovery/load_gap_recovery_sqlserver.sql
afir-charging-mandates/gap-recovery/load_gap_recovery_sqlserver.sql charging-grants/gap-recovery/load_gap_recovery_sqlserver.sql"
VALIDATORS="ecobonus-bookings/validate_ecobonus_bookings_s08.sql local-emission-zones/validate_local_emission_zones_s08.sql
ev-tax-benefits/validate_ev_tax_benefits_s08.sql charging-grants/validate_charging_grants_s08.sql ev-incentives/validate_ev_incentives_s08.sql
environmental-regulations/validate_environmental_regulations_s08.sql afir-charging-mandates/validate_afir_charging_mandates_s08.sql
eu-co2-standards/validate_eu_co2_standards_s08.sql ev-incentives/gap-recovery/validate_ev_incentives_s08_source_filtered.sql
environmental-regulations/gap-recovery/validate_environmental_regulations_s08_source_filtered.sql
afir-charging-mandates/gap-recovery/validate_afir_charging_mandates_s08_source_filtered.sql ev-incentives/gap-recovery/validate_gap_recovery.sql
ecobonus-bookings/gap-recovery/validate_gap_recovery_s08.sql environmental-regulations/gap-recovery/validate_gap_recovery.sql
local-emission-zones/gap-recovery/validate_gap_recovery.sql ev-tax-benefits/gap-recovery/validate_gap_recovery.sql
eu-co2-standards/gap-recovery/validate_gap_recovery.sql afir-charging-mandates/gap-recovery/validate_gap_recovery.sql
charging-grants/gap-recovery/validate_gap_recovery.sql"
for f in ../../database/schema/[0-9][0-9][0-9]_*.sql; do docker cp "$f" "$NAME:/tmp/check/schema/"; done
for f in $LOADERS $VALIDATORS; do docker cp "$P2/$f" "$NAME:/tmp/check/p2/${f//\//__}"; done
for f in load_policy_timeline_sqlserver.sql validate_policy_timeline_s07.sql mase_monthly_s08_loader.sql validate_policy_timeline_s08.sql; do docker cp "$f" "$NAME:/tmp/check/$f"; done
EUS=../eu-sanctions  # read only: its committed loader and S07 checks, as the 070 baseline
for f in load_eu_sanctions_sqlserver.sql validate_eu_sanctions_s07.sql; do docker cp "$EUS/$f" "$NAME:/tmp/check/$f"; done
echo "070 sha256 $(sha256sum ../../database/schema/070_sanction_energy_provisions.sql | cut -c1-64); eu-sanctions loader sha256 $(sha256sum "$EUS/load_eu_sanctions_sqlserver.sql" | cut -c1-64)"

echo "=== migrations"
n=0
for f in $(docker exec "$NAME" bash -c 'ls /tmp/check/schema | sort'); do sql -d wds_check -i "/tmp/check/schema/$f" >/dev/null; n=$((n+1)); done
echo "applied $n migrations, last: $(docker exec "$NAME" bash -c 'ls /tmp/check/schema | sort | tail -1')"

echo "=== Category 2 policy block (16 loaders)"
for f in $LOADERS; do sql -d wds_check -i "/tmp/check/p2/${f//\//__}" | tail -1; done
echo "=== eu-sanctions loader (070 baseline)"
sql -d wds_check -i /tmp/check/load_eu_sanctions_sqlserver.sql | tail -1

validators() {  # prints "<validator> <check>" for every FAIL row; a THROW after the rows is expected for allowed failures
  for f in $VALIDATORS; do
    { sql -d wds_check -i "/tmp/check/p2/${f//\//__}" 2>&1 || true; } | awk -v v="$f" '$NF=="FAIL"{print v, $1}'
  done | sort
  { sql -d wds_check -i /tmp/check/validate_eu_sanctions_s07.sql 2>&1 || true; } | awk '$NF=="FAIL"||$NF=="PASS"{print "eu-sanctions-s07", $1, $NF}'
}
state() {  # Category 2 rows and 051 objects: count + checksum per table, independent of the new source
  sql -d wds_check -h -1 -Q "SET NOCOUNT ON;
  SELECT 'data_sources', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.data_sources WHERE source_id LIKE 'POLICIES[_]AND[_]INCENTIVES[_][_]%';
  SELECT 'source_snapshots', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.source_snapshots WHERE source_id LIKE 'POLICIES[_]AND[_]INCENTIVES[_][_]%';
  SELECT 'policy_events', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events WHERE source_id LIKE 'POLICIES[_]AND[_]INCENTIVES[_][_]%';
  SELECT 'policy_events_non_category2', COUNT(*), 0 FROM wds.policy_events WHERE source_id NOT LIKE 'POLICIES[_]AND[_]INCENTIVES[_][_]%' AND source_id<>'EVENTS_AND_NEWS__POLICY_TIMELINE';
  SELECT 'v_incentive_terms', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.v_incentive_terms;
  SELECT 'incentive_terms_known_at_2026_12_04', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.incentive_terms_known_at('2026-12-04');
  SELECT 'eus_data_sources', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.data_sources WHERE source_id='EVENTS_AND_NEWS__EU_SANCTIONS';
  SELECT 'eus_source_snapshots', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.source_snapshots WHERE source_id='EVENTS_AND_NEWS__EU_SANCTIONS';
  SELECT 'eus_policy_events', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events WHERE source_id='EVENTS_AND_NEWS__EU_SANCTIONS';
  SELECT 'sanction_energy_provisions', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.sanction_energy_provisions;
  SELECT 'sanction_act_regimes', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.sanction_act_regimes;
  SELECT 'sanction_events_known_at_2026_12_04', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.sanction_events_known_at('2026-12-04');
  SELECT 'sanction_energy_provisions_known_at_2026_12_04', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.sanction_energy_provisions_known_at('2026-12-04');
  SELECT 'sanction_act_regimes_known_at_2026_12_04', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.sanction_act_regimes_known_at('2026-12-04');
  SELECT 'module_definitions_070', COUNT(*), CHECKSUM_AGG(CHECKSUM(m.definition)) FROM sys.sql_modules m JOIN sys.objects o ON o.object_id=m.object_id WHERE o.name LIKE '%sanction%';"
}
validators > "$WORK/fail_before.txt"; state > "$WORK/state_before.txt"
echo "Category 2 validator FAIL rows before (baseline): $(wc -l < "$WORK/fail_before.txt")"; cat "$WORK/fail_before.txt"
cat "$WORK/state_before.txt"

for pass in 1 2; do
  echo "=== policy-timeline loader pass $pass"
  sql -d wds_check -i /tmp/check/load_policy_timeline_sqlserver.sql
done

echo "=== S07 checks"
sql -d wds_check -i /tmp/check/validate_policy_timeline_s07.sql

echo "=== Category 2 after the load"
validators > "$WORK/fail_after.txt"; state > "$WORK/state_after.txt"
cat "$WORK/state_after.txt"
if diff "$WORK/fail_before.txt" "$WORK/fail_after.txt" && diff "$WORK/state_before.txt" "$WORK/state_after.txt"; then
  echo "PASS: Category 2 and eu-sanctions validator results, row checksums, 051 views and 070 objects unchanged"
else
  echo "FAIL: the policy-timeline rows change a Category 2 result"; exit 1
fi

echo "=== round-trip sample"
sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT event_code, source_snapshot_sha256, event_type, CONVERT(varchar(10),gazette_publication_date,23),
 ISNULL(CONVERT(varchar(10),effective_date,23),'-'), public_date_basis, CONVERT(char(64),HASHBYTES('SHA2_256',event_title),2) FROM wds.policy_events
 WHERE source_id='EVENTS_AND_NEWS__POLICY_TIMELINE' AND event_code IN ('IT:000G0325:2.1','IT:22G00032:1.1','IT:23G00007:1.1','IT:095G0523:21.1','IT:26G00181:1.1','IT:011G0247:15.1','IT:006G0282:2.1')
 ORDER BY event_code" > "$WORK/sample_events.txt"
sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT TOP 5 event_code, rate_index, rate_value_as_printed, rate_unit_as_printed FROM wds.fuel_excise_rates
 WHERE source_id='EVENTS_AND_NEWS__POLICY_TIMELINE' ORDER BY NEWID()" > "$WORK/sample_rates.txt"
# MSYS_NO_PATHCONV=1 also stops Git Bash converting these paths for a Windows Python: convert explicitly
wp() { if command -v cygpath >/dev/null; then cygpath -m "$1"; else echo "$1"; fi; }
python -I - "$(wp "$WORK/sample_events.txt")" "$(wp "$WORK/sample_rates.txt")" <<'EOF'
import csv, hashlib, sys
ev ={r["event_code"]: r for r in csv.DictReader(open("processed/policy_events.csv", encoding="utf-8"))}
rt = {(r["event_code"], r["rate_index"]): r for r in csv.DictReader(open("processed/fuel_excise_rates.csv", encoding="utf-8"))}
n = 0
for line in open(sys.argv[1], encoding="utf-8"):
    if not line.strip(): continue
    code, sha, typ, gu, eff, basis, title_sha = line.rstrip("\n").split("|")
    r = ev[code]  # title compared by SHA-256 of its UTF-16LE bytes (nvarchar): sqlcmd would truncate long columns
    assert (sha, typ, gu, eff, basis, title_sha.lower()) == (r["source_snapshot_sha256"], r["event_type"], r["gazette_publication_date"],
        r["effective_date"] or "-", r["public_date_basis"], hashlib.sha256(r["event_title"].encode("utf-16-le")).hexdigest()), code
    n += 1
for line in open(sys.argv[2], encoding="utf-8"):
    if not line.strip(): continue
    code, idx, val, unit = line.rstrip("\n").split("|")
    r = rt[(code, idx)]
    assert (val, unit) == (r["rate_value_as_printed"], r["rate_unit_as_printed"]), (code, idx)
    n += 1
print(f"PASS: round-trip sample, {n} rows equal to the CSV")
EOF

if [ "$STAGE" = s08 ]; then
  echo "=== S08: MASE monthly via the S08-only SQL loader (twice)"
  for pass in 1 2; do sql -d wds_check -i /tmp/check/mase_monthly_s08_loader.sql; done
  sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT CONVERT(varchar(10),period_start,23), fuel_type, CONVERT(varchar(20),retail_price_eur_l),
   CONVERT(varchar(20),net_price_eur_l), CONVERT(varchar(20),vat_eur_l), CONVERT(varchar(20),excise_eur_l) FROM wds.fuel_prices
   WHERE source_id='MASE_MONTHLY_FUEL_PRICES' AND period_start IN ('1996-01-01','2002-01-01','2012-12-01','2022-04-01','2026-10-01') ORDER BY 1,2" > "$WORK/sample_mase.txt"
  python -I - "$(wp "$WORK/sample_mase.txt")" <<'EOF'
import csv, io, subprocess, sys
from decimal import Decimal
raw = subprocess.check_output(["git", "cat-file", "blob", "HEAD:01-data-collection/fuel-market/mase-monthly-prices/processed/fuel_prices_monthly_all.csv"])
rows = {(r["date"], r["fuel_type"]): r for r in csv.DictReader(io.StringIO(raw.decode("utf-8")))}
n = 0
for line in open(sys.argv[1], encoding="utf-8"):
    if not line.strip(): continue
    d, fuel, *vals = line.rstrip("\n").split("|")
    r = rows[(d, fuel)]
    assert [Decimal(v) for v in vals] == [Decimal(r[k]) for k in ("retail_price_eur_l", "net_price_eur_l", "vat_eur_l", "excise_eur_l")], (d, fuel)
    n += 1
assert n == 10, n
print(f"PASS: MASE round-trip sample, {n} rows equal to the certified CSV (Git HEAD bytes)")
EOF
  echo "=== S08 checks and diagnostics"
  sql -d wds_check -s "|" -i /tmp/check/validate_policy_timeline_s08.sql
  echo "=== Category 2 after S08"
  validators > "$WORK/fail_s08.txt"; state > "$WORK/state_s08.txt"
  if diff "$WORK/fail_before.txt" "$WORK/fail_s08.txt" && diff "$WORK/state_before.txt" "$WORK/state_s08.txt"; then
    echo "PASS: Category 2 and eu-sanctions validator results, row checksums, 051 views and 070 objects unchanged after S08"
  else
    echo "FAIL: S08 objects or MASE rows change a Category 2 result"; exit 1
  fi
fi

echo "=== negative check 0: a trailing space in a stored text must make the loader fail and roll back"
# the first S07 proof compared text with '=' / INTERSECT only, which ignores trailing spaces even under a binary collation
sql -d wds_check -h -1 -Q "SET NOCOUNT ON; SELECT CONCAT('trailing space ignored by INTERSECT: ', IIF(EXISTS (SELECT N'a' COLLATE Latin1_General_BIN2 INTERSECT SELECT N'a ' COLLATE Latin1_General_BIN2),'yes','no'))"
sql -d wds_check -Q "UPDATE wds.policy_events SET event_title=event_title+N' ' WHERE source_id='EVENTS_AND_NEWS__POLICY_TIMELINE' AND event_code='IT:011G0247:15.1'"
fp() { sql -d wds_check -h -1 -Q "SET NOCOUNT ON; SELECT COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events; SELECT COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.fuel_excise_rates; SELECT COUNT(*) FROM wds.source_snapshots; SELECT DATALENGTH(event_title) FROM wds.policy_events WHERE event_code='IT:011G0247:15.1'"; }
fp > "$WORK/neg0_before.txt"
if sql -d wds_check -i /tmp/check/load_policy_timeline_sqlserver.sql > "$WORK/neg0.txt" 2>&1; then echo "FAIL: loader accepted a trailing space"; exit 1; fi
grep -q "Stored row differs from normalized file: wds.policy_events" "$WORK/neg0.txt" || { echo "FAIL: loader failed for another reason"; cat "$WORK/neg0.txt"; exit 1; }
fp > "$WORK/neg0_after.txt"
diff "$WORK/neg0_before.txt" "$WORK/neg0_after.txt" || { echo "FAIL: the failed load left changes"; exit 1; }
echo "PASS: loader THREW on the trailing space (wds.policy_events) and rolled back (counts, checksums and the altered title length unchanged)"
sql -d wds_check -Q "UPDATE wds.policy_events SET event_title=LEFT(event_title, LEN(event_title)) WHERE source_id='EVENTS_AND_NEWS__POLICY_TIMELINE' AND event_code='IT:011G0247:15.1'"
sql -d wds_check -i /tmp/check/load_policy_timeline_sqlserver.sql | tail -1
echo "=== negative check 1: an altered stored rate must make the loader fail and roll back"
sql -d wds_check -Q "UPDATE TOP (1) wds.fuel_excise_rates SET rate_value_as_printed=N'lire 0' WHERE source_id='EVENTS_AND_NEWS__POLICY_TIMELINE'"
if sql -d wds_check -i /tmp/check/load_policy_timeline_sqlserver.sql >/dev/null 2>&1; then echo "FAIL: loader accepted an altered row"; exit 1; fi
echo "PASS: loader rejected the altered row"
echo "=== negative check 2: rate_index 0 must violate CK_fuel_excise_rates_index"
if sql -d wds_check -Q "INSERT wds.fuel_excise_rates SELECT TOP 1 source_id,source_snapshot_sha256,event_code,0,rate_value_as_printed,rate_unit_as_printed,context_as_printed FROM wds.fuel_excise_rates" >/dev/null 2>&1; then
  echo "FAIL: rate_index 0 accepted"; exit 1
fi
echo "PASS: rate_index 0 rejected"
echo "ALL CHECKS PASSED"
