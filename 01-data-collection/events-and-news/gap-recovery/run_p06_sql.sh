#!/usr/bin/env bash
# P06 (post-S09): one cumulative real SQL gate for the additive rows of policy-timeline or eu-sanctions, in a throwaway
# SQL Server 2022 container from the local image only (--pull never), with its own name, no published port, removed on exit.
# Usage (Git Bash, Docker running, MSSQL_SA_PASSWORD set in the environment):
#   ./run_p06_sql.sh policy-timeline > ../policy-timeline/gap-recovery/P06_SQL_RUN.log
#   ./run_p06_sql.sh eu-sanctions    > ../eu-sanctions/gap-recovery/P06_SQL_RUN.log
# The sa password is passed to the container by variable name only; it is never written to disk or printed.
# Steps: every migration in database/schema (001-077); baseline = 16 Category 2 loaders, the certified policy-timeline
# and eu-sanctions v1 loaders and the certified Brent + MASE monthly partner loader (all checked by SHA-256); v1 and
# Category 2 validator results and row checksums of every other source before; v1 loaders again (0 inserts); post-S09
# loader twice (second pass 0 inserts); P06 checks; exact readback of every post-S09 row and column against the CSVs;
# cross-source joins; validators and checksums again (only the documented change allowed); v1 loaders again after the
# additive load (0 inserts, their count checks pass); negative checks with rollback; loader again (0 inserts).
set -Eeuo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
: "${MSSQL_SA_PASSWORD:?MSSQL_SA_PASSWORD is not set}"
DS="${1:-}"
[ "$DS" = policy-timeline ] || [ "$DS" = eu-sanctions ] || { echo "usage: $0 policy-timeline|eu-sanctions"; exit 2; }
IMAGE=mcr.microsoft.com/mssql/server:2022-latest
NAME="cat5-p06-$DS-$$"
WORK="$(mktemp -d)"
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true; rm -rf "$WORK"' EXIT
trap 'echo "ERROR: command failed at line $LINENO"; for x in "$WORK"/*.txt; do [ -f "$x" ] && { echo "--- $(basename "$x") (tail)"; tail -n 15 "$x"; }; done' ERR
wp() { if command -v cygpath >/dev/null; then cygpath -m "$1"; else echo "$1"; fi; }
PT=../policy-timeline; EUS=../eu-sanctions; P2=../../policies-and-incentives; SCHEMA=../../database/schema
echo "P06 $DS run started $(date -u +%Y-%m-%dT%H:%M:%SZ); git HEAD $(git rev-parse HEAD)"
docker image inspect "$IMAGE" --format 'local image {{.Id}}'
check_sha() { got="$(sha256sum "$1" | cut -c1-64)"; echo "$1 sha256 $got"; [ "$got" = "$2" ] || { echo "FAIL: $1 is not the certified file"; exit 1; }; }
check_sha "$PT/load_policy_timeline_sqlserver.sql" c8dfc7ac35a3e83dce57a6dd41029fc430d98b91d5d12c727ffc100c3517e21f
check_sha "$EUS/load_eu_sanctions_sqlserver.sql" 525e59a33454595498b5768d884752cfff8ec7fc9a1192df1fa2dd61b5bdad54
check_sha "$EUS/partner_s08_loader.sql" bbe7528ade112c116083708c2572ce8c1e77ace77494601aa42e0d4d6bc0e028
echo "=== post-S09 loader build and helper selftests"
python -I -B p06_compare.py selftest
python -I -B "$PT/gap-recovery/build_loader_post_s09.py" selftest
python -I -B "$PT/gap-recovery/build_loader_post_s09.py"
python -I -B "$EUS/gap-recovery/build_loader_post_s09.py" selftest
python -I -B "$EUS/gap-recovery/build_loader_post_s09.py"
GR_LOADER="../$DS/gap-recovery/load_post_s09_sqlserver.sql"; GR_CHECKS="../$DS/gap-recovery/validate_post_s09.sql"
for f in "$GR_LOADER" "$GR_CHECKS" p06_compare.py "../$DS/gap-recovery/build_loader_post_s09.py" $SCHEMA/076_sanction_provisions_by_reference.sql $SCHEMA/077_policy_timeline_monthly_view_act_key.sql; do echo "$f sha256 $(sha256sum "$f" | cut -c1-64)"; done

docker run --pull never -d --name "$NAME" -e ACCEPT_EULA=Y -e MSSQL_SA_PASSWORD "$IMAGE" >/dev/null
sql() { docker exec -i "$NAME" bash -c 'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -I -b -W -f 65001 "$@"' sqlcmd "$@"; }
ready=0
for _ in $(seq 1 90); do
  if sql -Q "SELECT 1" >/dev/null 2>&1; then ready=1; break; fi
  docker exec "$NAME" sleep 2
done
[ "$ready" = 1 ] || { echo "SQL Server did not start"; exit 1; }
echo "container $NAME (no published port: $(docker port "$NAME" | wc -l) port mappings)"
sql -Q "SET NOCOUNT ON; SELECT @@VERSION; SELECT CONVERT(varchar(128), SERVERPROPERTY('Collation')) AS server_collation"
sql -Q "CREATE DATABASE wds_check"
docker exec "$NAME" mkdir -p /tmp/check/schema /tmp/check/p2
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
for f in $SCHEMA/[0-9][0-9][0-9]_*.sql; do docker cp "$f" "$NAME:/tmp/check/schema/"; done
for f in $LOADERS $VALIDATORS; do docker cp "$P2/$f" "$NAME:/tmp/check/p2/${f//\//__}"; done
for f in $PT/load_policy_timeline_sqlserver.sql $PT/validate_policy_timeline_s07.sql $PT/validate_policy_timeline_s08.sql \
         $EUS/load_eu_sanctions_sqlserver.sql $EUS/validate_eu_sanctions_s07.sql $EUS/validate_eu_sanctions_s08.sql $EUS/partner_s08_loader.sql; do
  docker cp "$f" "$NAME:/tmp/check/$(basename "$f")"; done
docker cp "$GR_LOADER" "$NAME:/tmp/check/gr_loader.sql"; docker cp "$GR_CHECKS" "$NAME:/tmp/check/gr_checks.sql"

echo "=== migrations"
n=0
for f in $(docker exec "$NAME" bash -c 'ls /tmp/check/schema | sort'); do
  out="$(sql -d wds_check -i "/tmp/check/schema/$f" 2>&1)" || { echo "migration $f failed:"; echo "$out"; exit 1; }
  n=$((n+1))
done
last="$(docker exec "$NAME" bash -c 'ls /tmp/check/schema | sort | tail -1')"
echo "applied $n migrations, last: $last"
[ "$n" = 77 ] && [ "$last" = 077_policy_timeline_monthly_view_act_key.sql ] || { echo "FAIL: expected 77 migrations ending with 077"; exit 1; }

echo "=== baseline: Category 2 (16 loaders), policy-timeline v1, eu-sanctions v1, Brent + MASE monthly partner loader"
for f in $LOADERS; do sql -d wds_check -i "/tmp/check/p2/${f//\//__}" | tail -1; done
for f in load_policy_timeline_sqlserver.sql load_eu_sanctions_sqlserver.sql partner_s08_loader.sql; do sql -d wds_check -i "/tmp/check/$f" | tail -1; done

validators() {  # "<validator> <check> <result>": FAIL rows of Category 2; every row of the four Category 5 v1 validators
  for f in $VALIDATORS; do
    { sql -d wds_check -i "/tmp/check/p2/${f//\//__}" 2>&1 || true; } | awk -v v="$f" '$NF=="FAIL"{print v, $1, "FAIL"}'
  done | sort
  for f in validate_policy_timeline_s07.sql validate_policy_timeline_s08.sql validate_eu_sanctions_s07.sql validate_eu_sanctions_s08.sql; do
    { sql -d wds_check -s "|" -i "/tmp/check/$f" 2>&1 || true; } | awk -F'|' -v v="${f%.sql}" '$NF=="FAIL"||$NF=="PASS"{print v, $1, $NF}'
  done
}
state() {  # count + checksum per table for every source except the post-S09 rows under test
  sql -d wds_check -h -1 -Q "SET NOCOUNT ON; DECLARE @g varchar(64)='EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY';
  SELECT 'data_sources', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.data_sources WHERE source_id<>@g;
  SELECT 'source_snapshots', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.source_snapshots WHERE source_id<>@g;
  SELECT 'policy_events', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events WHERE source_id<>@g;
  SELECT 'fuel_excise_rates', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.fuel_excise_rates WHERE source_id<>@g;
  SELECT 'sanction_energy_provisions', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(source_id,source_snapshot_sha256,event_code,provision_ref,measure_type,product_terms,cn_codes,dated_phrases,application_date,application_date_phrase,transition_end_date,transition_end_date_phrase,HASHBYTES('SHA2_256',quoted_text))) FROM wds.sanction_energy_provisions;
  SELECT 'sanction_act_regimes', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.sanction_act_regimes;
  SELECT 'fuel_prices', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.fuel_prices;
  SELECT 'oil_market_prices', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.oil_market_prices;
  SELECT 'v_incentive_terms', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.v_incentive_terms;
  SELECT 'incentive_terms_known_at_2026_12_04', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.incentive_terms_known_at('2026-12-04');
  SELECT 'policy_timeline_events_known_at_9999', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_timeline_events_known_at('9999-12-31');
  SELECT 'v_policy_timeline_monthly_excise', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.v_policy_timeline_monthly_excise;
  SELECT 'sanction_events_known_at_9999', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.sanction_events_known_at('9999-12-31');
  SELECT 'sanction_energy_provisions_known_at_9999', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(source_id,event_code,provision_ref,public_known_date)) FROM wds.sanction_energy_provisions_known_at('9999-12-31');
  SELECT 'v_sanction_monthly_mase', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.v_sanction_monthly_mase;
  SELECT 'v_sanction_events_brent', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.v_sanction_events_brent;"
}
echo "=== validators and state before"; validators > "$WORK/val_before.txt" || { echo "validators failed: $?"; exit 1; }; echo "validators done"; state > "$WORK/state_before.txt" || { echo "state failed"; cat "$WORK/state_before.txt"; exit 1; }
echo "validator results before (Category 2 FAIL rows are their documented baseline):"; cat "$WORK/val_before.txt"
grep -q " FAIL$" <(grep -v '^[a-z0-9-]*/' "$WORK/val_before.txt") && { echo "FAIL: a Category 5 v1 check fails before the load"; exit 1; }
cat "$WORK/state_before.txt"

zero_inserts() { out="$(sql -d wds_check -i "/tmp/check/$1")"; echo "$out" | grep -E "inserted|LOADED"; ! echo "$out" | grep -E "inserted [a-z_]+=[1-9]" >/dev/null || { echo "FAIL: $1 inserted rows on a repeat load"; exit 1; }; }
echo "=== v1 loaders again before the additive load (must insert 0)"
zero_inserts load_policy_timeline_sqlserver.sql; zero_inserts load_eu_sanctions_sqlserver.sql

if [ "$DS" = policy-timeline ]; then
  echo "=== overlap check before loading: post-S09 acts already loaded by another source (reported, not stopped: README overlap rule)"
  sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT source_id, event_code, event_url FROM wds.policy_events WHERE source_id<>'EVENTS_AND_NEWS__POLICY_TIMELINE'" > "$WORK/other.txt"
  python -I - "$(wp "$WORK/other.txt")" <<'EOF'
import csv, sys
urn = lambda u: u[u.find("urn:nir:"):] if "urn:nir:" in u else None
ours = {}
for e in csv.DictReader(open("../policy-timeline/gap-recovery/gr_policy_events.csv", encoding="utf-8")):
    if urn(e["event_url"]): ours.setdefault(urn(e["event_url"]), []).append(e["event_code"])
hits = set()
for line in open(sys.argv[1], encoding="utf-8"):
    if not line.strip(): continue
    src, code, url = line.rstrip("\n").split("|", 2)
    for u, codes in ours.items():
        if url.endswith(u) or (u in url and not url[url.find(u) + len(u):][:1].isdigit()):
            hits.add((src, code, u, tuple(codes)))
for h in sorted(hits): print("SHARED", *h)
acts = {h[2] for h in hits}
print(f"post-S09 act URNs: {len(ours)}; shared with another loaded source: {len(acts)} {sorted(acts)}")
assert acts == {"urn:nir:stato:legge:2014-12-23;190"}, "unexpected overlap"
print("PASS: the only overlap is L. 190/2014 (PT-015, Category 2 environmental-regulations); distinct article-level events, nothing of Category 2 reloaded")
EOF
fi

for pass in 1 2; do
  echo "=== post-S09 loader pass $pass"
  out="$(sql -d wds_check -i /tmp/check/gr_loader.sql)"; echo "$out"
  if [ "$pass" = 2 ] && echo "$out" | grep -E "inserted [a-z_]+=[1-9]" >/dev/null; then echo "FAIL: second pass inserted rows"; exit 1; fi
done
echo "PASS: second pass inserted 0 rows"

echo "=== P06 checks"
sql -d wds_check -s "|" -i /tmp/check/gr_checks.sql

echo "=== exact readback of every post-S09 row and column"
readback() { python -I -B p06_compare.py query "$1" > "$WORK/q.sql"; docker cp "$(wp "$WORK/q.sql")" "$NAME:/tmp/check/q.sql"
  sql -d wds_check -h -1 -s "|" -i /tmp/check/q.sql > "$WORK/$1.txt"; python -I -B p06_compare.py check "$1" "$(wp "$WORK/$1.txt")"; }
if [ "$DS" = policy-timeline ]; then
  readback pt_events; readback pt_rates
  echo "=== PT-011 lineage (derived act-page URLs stay a lineage file; v1 rows keep the portal URL)"
  python -I -B "$PT/gap-recovery/build_loader_post_s09.py" lineage-sql > "$WORK/lineage.sql"
  docker cp "$(wp "$WORK/lineage.sql")" "$NAME:/tmp/check/lineage.sql"
  sql -d wds_check -h -1 -s "|" -i /tmp/check/lineage.sql | tee "$WORK/lineage.txt"
  [ "$(grep -c '|PASS$' "$WORK/lineage.txt")" = 2 ] || { echo "FAIL: PT-011 lineage"; exit 1; }
  echo "=== cross-source join: MASE monthly x policy-timeline v1 + post-S09 excise acts, by publication date only"
  sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON;
  SELECT CONVERT(varchar(10),p.period_start,23), p.fuel_type, g.n, ISNULL(CONVERT(varchar(10),g.last,23),'-'), c.n
  FROM wds.fuel_prices p
  OUTER APPLY (SELECT COUNT(DISTINCT LEFT(e.event_code, CHARINDEX(':', e.event_code + ':', 4) - 1)) AS n, MAX(e.public_known_date) AS last FROM wds.policy_events e
    WHERE e.source_id='EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY' AND e.public_known_date<p.period_start AND e.event_type IN ('excise_rate_change','excise_rate_reduction')) g
  OUTER APPLY (SELECT COUNT(DISTINCT LEFT(e.event_code, CHARINDEX(':', e.event_code + ':', 4) - 1)) AS n FROM wds.policy_events e
    WHERE e.source_id IN ('EVENTS_AND_NEWS__POLICY_TIMELINE','EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY') AND e.public_known_date<p.period_start
      AND e.event_type IN ('excise_rate_change','excise_rate_reduction')) c
  WHERE p.source_id='MASE_MONTHLY_FUEL_PRICES' AND p.frequency='month' ORDER BY 1,2" > "$WORK/mase.txt"
  awk -F'|' '$4!="-" && $4>=$1 {bad++} END {print (bad? "FAIL: leakage rows " bad : "PASS: no post-S09 act published on or after the month start is counted")}' "$WORK/mase.txt" | tee "$WORK/leak.txt"
  grep -q '^PASS' "$WORK/leak.txt" || exit 1
  python -I -B p06_compare.py check-pt-mase "$(wp "$WORK/mase.txt")"
else
  readback eus_by_reference
  echo "=== cross-source join EUS-G6: sanction acts x certified CIF Med refined-product quotes (Category 1), in SQL"
  python -I -B "$EUS/gap-recovery/build_loader_post_s09.py" g6-sql > "$WORK/g6.sql"
  docker cp "$(wp "$WORK/g6.sql")" "$NAME:/tmp/check/g6.sql"
  sql -d wds_check -h -1 -s "|" -i /tmp/check/g6.sql > "$WORK/g6.txt"
  python -I -B p06_compare.py check-eus-g6 "$(wp "$WORK/g6.txt")"
fi

echo "=== validators and other sources after the additive load"
validators > "$WORK/val_after.txt"; state > "$WORK/state_after.txt"
if diff "$WORK/state_before.txt" "$WORK/state_after.txt"; then echo "PASS: rows, checksums and views of every other source unchanged"; else echo "FAIL: another source changed"; exit 1; fi
if [ "$DS" = policy-timeline ]; then  # the v1 S07 URN check counts the companion as "another source": documented, replaced by a source-filtered check
  if diff <(grep -v 'no_act_urn_shared_with_another_source' "$WORK/val_before.txt") <(grep -v 'no_act_urn_shared_with_another_source' "$WORK/val_after.txt") \
     && grep -q '^validate_policy_timeline_s07 no_act_urn_shared_with_another_source PASS$' "$WORK/val_before.txt" \
     && grep -q '^validate_policy_timeline_s07 no_act_urn_shared_with_another_source FAIL$' "$WORK/val_after.txt"; then
    echo "PASS: every validator result unchanged except validate_policy_timeline_s07 no_act_urn_shared_with_another_source (PASS -> FAIL: the"
    echo "      companion carries the same act URNs by design; replaced by v1_no_act_urn_shared_except_with_gr_companion PASS above)"
  else diff "$WORK/val_before.txt" "$WORK/val_after.txt"; echo "FAIL: unexpected validator change"; exit 1; fi
else
  if diff "$WORK/val_before.txt" "$WORK/val_after.txt"; then echo "PASS: every validator result unchanged"; else echo "FAIL: unexpected validator change"; exit 1; fi
fi
echo "=== v1 loaders again after the additive load (must insert 0; their count checks must still pass)"
zero_inserts load_policy_timeline_sqlserver.sql; zero_inserts load_eu_sanctions_sqlserver.sql

echo "=== negative checks (each must fail and leave no change)"
fp() { sql -d wds_check -h -1 -Q "SET NOCOUNT ON; SELECT COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events; SELECT COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.fuel_excise_rates;
  SELECT COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(source_id,event_code,provision_ref,product_terms,HASHBYTES('SHA2_256',quoted_text),product_terms_basis)) FROM wds.sanction_energy_provisions_by_reference; SELECT COUNT(*) FROM wds.source_snapshots"; }
must_fail() {  # $1 label, $2 SQL; the statement must raise
  if sql -d wds_check -Q "$2" > "$WORK/neg.txt" 2>&1; then echo "FAIL: $1 accepted"; exit 1; fi
  echo "PASS: $1 rejected ($(grep -oE "(FOREIGN KEY|CHECK|PRIMARY KEY) constraint [\"'][A-Za-z_]+[\"']" "$WORK/neg.txt" | head -1 || true))"; }
loader_rejects() {  # $1 label, $2 mutation; the loader must THROW and roll back, then the mutation is undone with $3
  sql -d wds_check -Q "$2"; fp > "$WORK/fp_before.txt"
  if sql -d wds_check -i /tmp/check/gr_loader.sql > "$WORK/neg.txt" 2>&1; then echo "FAIL: loader accepted $1"; exit 1; fi
  grep -q "Stored row differs from normalized file" "$WORK/neg.txt" || { echo "FAIL: loader failed for another reason"; cat "$WORK/neg.txt"; exit 1; }
  fp > "$WORK/fp_after.txt"; diff "$WORK/fp_before.txt" "$WORK/fp_after.txt" || { echo "FAIL: the failed load left changes"; exit 1; }
  echo "PASS: loader THREW on $1 and rolled back (counts and checksums unchanged)"; sql -d wds_check -Q "$3"; }
fp > "$WORK/fp0.txt"
if [ "$DS" = policy-timeline ]; then
  G="source_id='EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY'"
  C="$(head -1 "$WORK/pt_events.txt" | cut -d'|' -f3)"
  loader_rejects "a trailing space in a post-S09 title" "UPDATE wds.policy_events SET event_title=event_title+N' ' WHERE $G AND event_code='$C'" \
    "UPDATE wds.policy_events SET event_title=LEFT(event_title, LEN(event_title)) WHERE $G AND event_code='$C'"
  R="$(head -1 "$WORK/pt_rates.txt" | cut -d'|' -f3,4)"
  loader_rejects "an altered post-S09 rate" "UPDATE wds.fuel_excise_rates SET rate_unit_as_printed=rate_unit_as_printed+N'x' WHERE $G AND event_code='${R%|*}' AND rate_index=${R#*|}" \
    "UPDATE wds.fuel_excise_rates SET rate_unit_as_printed=LEFT(rate_unit_as_printed, LEN(rate_unit_as_printed)-1) WHERE $G AND event_code='${R%|*}' AND rate_index=${R#*|}"
  must_fail "a post-S09 rate without its event (FK_fuel_excise_rates_event)" "INSERT wds.fuel_excise_rates SELECT TOP 1 source_id,source_snapshot_sha256,'IT:XXXX:0.0',1,rate_value_as_printed,rate_unit_as_printed,context_as_printed FROM wds.fuel_excise_rates WHERE $G"
  must_fail "an effective date without evidence (CK_policy_events_effective)" "UPDATE TOP (1) wds.policy_events SET effective_evidence_sha256=NULL WHERE $G AND effective_date IS NOT NULL"
  must_fail "rate_index 0 (CK_fuel_excise_rates_index)" "INSERT wds.fuel_excise_rates SELECT TOP 1 source_id,source_snapshot_sha256,event_code,0,rate_value_as_printed,rate_unit_as_printed,context_as_printed FROM wds.fuel_excise_rates WHERE $G"
  must_fail "a duplicate post-S09 event key (PK_policy_events)" "INSERT wds.policy_events SELECT TOP 1 * FROM wds.policy_events WHERE $G"
else
  T=wds.sanction_energy_provisions_by_reference
  loader_rejects "an altered by-reference product term" "UPDATE $T SET product_terms=product_terms+N' ' WHERE event_code='IR:32015R0229'" \
    "UPDATE $T SET product_terms=LEFT(product_terms, LEN(product_terms)) WHERE event_code='IR:32015R0229'"
  must_fail "a by-reference row without its event (FK)" "INSERT $T SELECT source_id,source_snapshot_sha256,'XX:00000X0000',provision_ref,measure_type,product_terms,cn_codes,dated_phrases,application_date,application_date_phrase,transition_end_date,transition_end_date_phrase,quoted_text,product_terms_basis FROM $T WHERE event_code='IR:32015R0229'"
  must_fail "a basis without the by_reference_v1 form (CK basis)" "UPDATE $T SET product_terms_basis=N'typed by hand' WHERE event_code='IR:32015R0229'"
  must_fail "a transition date without its phrase (CK transition)" "UPDATE $T SET transition_end_date_phrase=NULL WHERE event_code='IR:32012R1067'"
  must_fail "a duplicate key (PK)" "INSERT $T SELECT * FROM $T WHERE event_code='IR:32015R0229'"
fi
fp > "$WORK/fp1.txt"; if diff "$WORK/fp0.txt" "$WORK/fp1.txt"; then echo "PASS: no negative check left a change"; else echo "FAIL: a negative check left a change"; exit 1; fi
echo "=== post-S09 loader again after the negative checks (must insert 0 and pass)"
zero_inserts gr_loader.sql
state > "$WORK/state_end.txt"; if diff "$WORK/state_before.txt" "$WORK/state_end.txt"; then echo "PASS: every other source unchanged at the end"; else echo "FAIL: another source changed"; exit 1; fi
echo "P06 $DS run ended $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "ALL CHECKS PASSED"
