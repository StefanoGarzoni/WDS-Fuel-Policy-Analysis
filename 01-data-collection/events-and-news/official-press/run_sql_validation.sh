#!/usr/bin/env bash
# S07 / S08 for official-press in a throwaway SQL Server 2022 container (no published port, removed on exit).
# Same pattern as ../eu-sanctions/run_sql_validation.sh and ../policy-timeline/run_sql_validation.sh (read, never changed).
# Usage (Git Bash, Docker running, MSSQL_SA_PASSWORD set in the environment):
#   ./run_sql_validation.sh [s07|s08] [image] > processed/S0x_SQL_RUN.log
# s08 runs the whole S07 proof, then loads MASE monthly (and Brent) through the certified S08-only loaders of
# eu-sanctions and policy-timeline (read only, checked by SHA-256), runs the S08 checks (validate_official_press_s08.sql,
# 072 view), compares the 072 view with values computed from the CSVs, runs the policy-timeline and eu-sanctions S08
# checks, and compares the other sources and the official-press rows again, all before the negative checks.
# The sa password is passed to the container by variable name only; it is never written to disk or printed.
# Steps: every migration in database/schema (001-071), then 071 a second time (idempotent); the 16 Category 2 loaders,
# the policy-timeline (069) and eu-sanctions (070) loaders as the baseline (their generated, certified loaders are read
# only and must have their certified SHA-256); prerequisite check before loading (every linked act already in
# wds.policy_events, from another source); official-press loader twice (the second pass must insert nothing); S07
# checks; Category 2, policy-timeline and eu-sanctions validators, row checksums and 051/069/070 objects again (must be
# unchanged); all baseline loaders rerun (official-press rows must not change); full title/body round trip; negative checks.
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
: "${MSSQL_SA_PASSWORD:?MSSQL_SA_PASSWORD is not set}"
STAGE="${1:-s07}"
[ "$STAGE" = s07 ] || [ "$STAGE" = s08 ] || { echo "stage must be s07 or s08"; exit 2; }
IMAGE="${2:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="official-press-sqlcheck-$$"
WORK="$(mktemp -d)"
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true; rm -rf "$WORK"' EXIT
wp() { if command -v cygpath >/dev/null; then cygpath -m "$1"; else echo "$1"; fi; }
PT=../policy-timeline
EUS=../eu-sanctions
P2=../../policies-and-incentives
echo "=== loader build"
python -I -B build_loader_official_press.py
echo "071 sha256 $(sha256sum ../../database/schema/071_news_events.sql | cut -c1-64)"
# Baseline loaders: generated and not in Git; they must be the certified bytes (policy-timeline / eu-sanctions CERTIFICATION.md).
check_sha() { got="$(sha256sum "$1" | cut -c1-64)"; echo "$1 sha256 $got"; [ "$got" = "$2" ] || { echo "FAIL: $1 is not the certified loader"; exit 1; }; }
check_sha "$PT/load_policy_timeline_sqlserver.sql" c8dfc7ac35a3e83dce57a6dd41029fc430d98b91d5d12c727ffc100c3517e21f
check_sha "$EUS/load_eu_sanctions_sqlserver.sql" 525e59a33454595498b5768d884752cfff8ec7fc9a1192df1fa2dd61b5bdad54
if [ "$STAGE" = s08 ]; then  # S08 partner loaders: certified bytes (eu-sanctions CERTIFICATION.md:98, policy-timeline CERTIFICATION.md:107)
  echo "072 sha256 $(sha256sum ../../database/schema/072_official_press_monthly_view.sql | cut -c1-64)"
  check_sha "$EUS/partner_s08_loader.sql" bbe7528ade112c116083708c2572ce8c1e77ace77494601aa42e0d4d6bc0e028
  check_sha "$PT/mase_monthly_s08_loader.sql" e7ec6eedf099396fa3d798e4d535dbd672349a1fefc12d34ae2cd62a2fca0b6a
fi
docker run -d --name "$NAME" -e ACCEPT_EULA=Y -e MSSQL_SA_PASSWORD "$IMAGE" >/dev/null
sql() { docker exec -i "$NAME" bash -c 'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -I -b -W -f 65001 "$@"' sqlcmd "$@"; }
ready=0
for _ in $(seq 1 90); do
  if sql -Q "SELECT 1" >/dev/null 2>&1; then ready=1; break; fi
  docker exec "$NAME" sleep 2
done
[ "$ready" = 1 ] || { echo "SQL Server did not start"; exit 1; }
sql -Q "SET NOCOUNT ON; SELECT @@VERSION; SELECT CONVERT(varchar(128), SERVERPROPERTY('Collation')) AS server_collation"
sql -Q "CREATE DATABASE wds_check"
docker exec "$NAME" mkdir -p /tmp/check/schema /tmp/check/p2 /tmp/check/pt /tmp/check/eus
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
for f in load_policy_timeline_sqlserver.sql validate_policy_timeline_s07.sql; do docker cp "$PT/$f" "$NAME:/tmp/check/pt/$f"; done
for f in load_eu_sanctions_sqlserver.sql validate_eu_sanctions_s07.sql; do docker cp "$EUS/$f" "$NAME:/tmp/check/eus/$f"; done
for f in load_official_press_sqlserver.sql validate_official_press_s07.sql; do docker cp "$f" "$NAME:/tmp/check/$f"; done
if [ "$STAGE" = s08 ]; then
  docker cp validate_official_press_s08.sql "$NAME:/tmp/check/validate_official_press_s08.sql"
  for f in mase_monthly_s08_loader.sql validate_policy_timeline_s08.sql; do docker cp "$PT/$f" "$NAME:/tmp/check/pt/$f"; done
  for f in partner_s08_loader.sql validate_eu_sanctions_s08.sql; do docker cp "$EUS/$f" "$NAME:/tmp/check/eus/$f"; done
fi

echo "=== type probe: the S06 proposal item_url nvarchar(1024) inside the 071 keys (D16: types proven on this database)"
sql -d wds_check -Q "CREATE TABLE #probe (source_id varchar(64) NOT NULL, sha char(64) NOT NULL, item_url nvarchar(1024) NOT NULL,
 CONSTRAINT PK_probe PRIMARY KEY NONCLUSTERED (source_id, sha, item_url)); DROP TABLE #probe;" 2>&1

echo "=== migrations"
n=0
for f in $(docker exec "$NAME" bash -c 'ls /tmp/check/schema | sort'); do
  out="$(sql -d wds_check -i "/tmp/check/schema/$f" 2>&1)" || { echo "migration $f failed:"; echo "$out"; exit 1; }
  case "$f" in 071_news_events.sql|072_official_press_monthly_view.sql)
    [ -n "$out" ] && { echo "$f output (warnings must be empty):"; echo "$out"; exit 1; } ;; esac
  n=$((n+1))
done
echo "applied $n migrations, last: $(docker exec "$NAME" bash -c 'ls /tmp/check/schema | sort | tail -1')"
schema071() { sql -d wds_check -h -1 -Q "SET NOCOUNT ON; SELECT COUNT(*), CHECKSUM_AGG(CHECKSUM(o.name, o.type, ISNULL(m.definition,N''))) FROM sys.objects o
  LEFT JOIN sys.sql_modules m ON m.object_id=o.object_id WHERE o.name LIKE '%news[_]%'"; }
schema071 > "$WORK/s071_a.txt"
out="$(sql -d wds_check -i /tmp/check/schema/071_news_events.sql 2>&1)" || { echo "071 second apply failed:"; echo "$out"; exit 1; }
schema071 > "$WORK/s071_b.txt"
diff "$WORK/s071_a.txt" "$WORK/s071_b.txt" && echo "PASS: 071 applied a second time without error; its $(cut -d' ' -f1 "$WORK/s071_a.txt" | tr -d ' ') objects unchanged"

echo "=== baseline: Category 2 policy block (16 loaders), policy-timeline (069) and eu-sanctions (070) loaders"
for f in $LOADERS; do sql -d wds_check -i "/tmp/check/p2/${f//\//__}" | tail -1; done
sql -d wds_check -i /tmp/check/pt/load_policy_timeline_sqlserver.sql | tail -1
sql -d wds_check -i /tmp/check/eus/load_eu_sanctions_sqlserver.sql | tail -1

validators() {  # "<validator> <check>" for every FAIL row; a THROW after the rows is expected for allowed failures
  for f in $VALIDATORS; do
    { sql -d wds_check -i "/tmp/check/p2/${f//\//__}" 2>&1 || true; } | awk -v v="$f" '$NF=="FAIL"{print v, $1}'
  done | sort
  { sql -d wds_check -i /tmp/check/pt/validate_policy_timeline_s07.sql 2>&1 || true; } | awk '$NF=="FAIL"||$NF=="PASS"{print "policy-timeline-s07", $1, $NF}'
  { sql -d wds_check -i /tmp/check/eus/validate_eu_sanctions_s07.sql 2>&1 || true; } | awk '$NF=="FAIL"||$NF=="PASS"{print "eu-sanctions-s07", $1, $NF}'
}
state() {  # rows of every other source and the 051/069/070 objects: count + checksum, independent of official-press
  # (the Brent source row and snapshot that the s08 partner loader registers are left out; that loader checks them itself)
  sql -d wds_check -h -1 -Q "SET NOCOUNT ON;
  DECLARE @c varchar(40)='POLICIES[_]AND[_]INCENTIVES[_][_]%', @t varchar(64)='EVENTS_AND_NEWS__POLICY_TIMELINE', @e varchar(64)='EVENTS_AND_NEWS__EU_SANCTIONS', @b varchar(64)='FUEL_MARKET__BRENT_CRUDE';
  SELECT 'other_data_sources', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.data_sources WHERE source_id NOT IN ('EVENTS_AND_NEWS__OFFICIAL_PRESS',@b);
  SELECT 'other_source_snapshots', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.source_snapshots WHERE source_id NOT IN ('EVENTS_AND_NEWS__OFFICIAL_PRESS',@b);
  SELECT 'cat2_policy_events', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events WHERE source_id LIKE @c;
  SELECT 'pt_policy_events', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events WHERE source_id=@t;
  SELECT 'eus_policy_events', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events WHERE source_id=@e;
  SELECT 'policy_events_all', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events;
  SELECT 'fuel_excise_rates', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.fuel_excise_rates;
  SELECT 'sanction_energy_provisions', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(source_id,source_snapshot_sha256,event_code,provision_ref,HASHBYTES('SHA2_256',quoted_text))) FROM wds.sanction_energy_provisions;
  SELECT 'sanction_act_regimes', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.sanction_act_regimes;
  SELECT 'v_incentive_terms', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.v_incentive_terms;
  SELECT 'incentive_terms_known_at_2026_12_04', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.incentive_terms_known_at('2026-12-04');
  SELECT 'policy_timeline_events_known_at_2026_12_04', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_timeline_events_known_at('2026-12-04');
  SELECT 'sanction_events_known_at_2026_12_04', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.sanction_events_known_at('2026-12-04');
  SELECT 'module_definitions_051_069_070', COUNT(*), CHECKSUM_AGG(CHECKSUM(m.definition)) FROM sys.sql_modules m JOIN sys.objects o ON o.object_id=m.object_id
   WHERE o.name NOT LIKE '%news[_]%';"
}
ours() {  # official-press rows, long texts by SHA-256
  sql -d wds_check -h -1 -Q "SET NOCOUNT ON; DECLARE @s varchar(64)='EVENTS_AND_NEWS__OFFICIAL_PRESS';
  SELECT 'op_data_sources', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.data_sources WHERE source_id=@s;
  SELECT 'op_source_snapshots', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.source_snapshots WHERE source_id=@s;
  SELECT 'op_snapshot_lineage', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.news_snapshot_lineage WHERE source_id=@s;
  SELECT 'op_news_events', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(source_id,source_snapshot_sha256,item_url,title,published_date,available_from_date,event_date,event_date_status,HASHBYTES('SHA2_256',body_text),HASHBYTES('SHA2_256',attachment_urls))) FROM wds.news_events WHERE source_id=@s;
  SELECT 'op_act_links', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(source_id,source_snapshot_sha256,item_url,act_key,linked_source_id,linked_source_snapshot_sha256,linked_event_code,HASHBYTES('SHA2_256',evidence))) FROM wds.news_event_act_links WHERE source_id=@s;
  SELECT 'op_relevance', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.news_event_relevance WHERE source_id=@s;"
}
validators > "$WORK/fail_before.txt"; state > "$WORK/state_before.txt"
echo "Category 2 validator FAIL rows and policy-timeline / eu-sanctions S07 results before (baseline):"; cat "$WORK/fail_before.txt"
cat "$WORK/state_before.txt"

echo "=== prerequisite and overlap check before loading: every linked act must already be in wds.policy_events (another source)"
sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT source_id, source_snapshot_sha256, event_code, ISNULL(CONVERT(varchar(10),public_known_date,23),'-'),
 ISNULL(CONVERT(varchar(10),effective_date,23),'-') FROM wds.policy_events" > "$WORK/policy_events.txt"
python -I - "$(wp "$WORK/policy_events.txt")" <<'EOF'
import csv, sys
pe = {}
for line in open(sys.argv[1], encoding="utf-8"):
    if line.strip():
        src, sha, code, pub, eff = line.rstrip("\n").split("|")
        pe.setdefault((src, sha, code), []).append((pub, eff))
assert not any(k[0] == "EVENTS_AND_NEWS__OFFICIAL_PRESS" for k in pe), "official-press rows already in wds.policy_events"
links = list(csv.DictReader(open("processed/news_event_act_links.csv", encoding="utf-8", newline="")))
missing = 0
for r in links:
    k = (r["linked_source_id"], r["linked_source_snapshot_sha256"], r["linked_event_code"])
    hit = pe.get(k, [])
    print("LINK", r["act_key"], "->", k[0], k[2], f"found={len(hit)}", f"public_known={hit[0][0] if hit else '-'}", f"effective={hit[0][1] if hit else '-'}")
    missing += len(hit) != 1
print(f"policy_events rows: {sum(map(len, pe.values()))}; link targets: {len(links)}; found exactly once: {len(links) - missing}; official-press rows in policy_events: 0")
sys.exit(1 if missing else 0)
EOF

for pass in 1 2; do
  echo "=== official-press loader pass $pass"
  sql -d wds_check -i /tmp/check/load_official_press_sqlserver.sql
done

echo "=== S07 checks"
sql -d wds_check -i /tmp/check/validate_official_press_s07.sql

echo "=== Category 2, policy-timeline, eu-sanctions and 051/069/070 objects after the load"
validators > "$WORK/fail_after.txt"; state > "$WORK/state_after.txt"
cat "$WORK/state_after.txt"
if diff "$WORK/fail_before.txt" "$WORK/fail_after.txt" && diff "$WORK/state_before.txt" "$WORK/state_after.txt"; then
  echo "PASS: other sources' validator results, row checksums, policy_events and 051/069/070 objects unchanged"
else
  echo "FAIL: the official-press rows change another source's result"; exit 1
fi

echo "=== fingerprint: all 18 baseline loaders rerun must leave official-press rows unchanged"
ours > "$WORK/ours_before.txt"; cat "$WORK/ours_before.txt"
for f in $LOADERS; do sql -d wds_check -i "/tmp/check/p2/${f//\//__}" >/dev/null; done
sql -d wds_check -i /tmp/check/pt/load_policy_timeline_sqlserver.sql >/dev/null
sql -d wds_check -i /tmp/check/eus/load_eu_sanctions_sqlserver.sql >/dev/null
ours > "$WORK/ours_after.txt"
if diff "$WORK/ours_before.txt" "$WORK/ours_after.txt"; then echo "PASS: official-press rows unchanged after the 18 baseline loaders"; else echo "FAIL"; exit 1; fi

echo "=== full round trip: title, body and evidence of every row by SHA-256 of UTF-16LE (sqlcmd would truncate long columns)"
sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT item_url, CONVERT(char(64),HASHBYTES('SHA2_256',title),2), CONVERT(char(64),HASHBYTES('SHA2_256',body_text),2),
 DATALENGTH(body_text), CONVERT(varchar(10),published_date,23), CONVERT(varchar(10),available_from_date,23) FROM wds.news_events
 WHERE source_id='EVENTS_AND_NEWS__OFFICIAL_PRESS'" > "$WORK/rt_events.txt"
sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT item_url, linked_event_code, CONVERT(char(64),HASHBYTES('SHA2_256',evidence),2) FROM wds.news_event_act_links
 WHERE source_id='EVENTS_AND_NEWS__OFFICIAL_PRESS'" > "$WORK/rt_links.txt"
python -I - "$(wp "$WORK/rt_events.txt")" "$(wp "$WORK/rt_links.txt")" <<'EOF'
import csv, hashlib, sys
csv.field_size_limit(10**9)
u16 = lambda s: hashlib.sha256(s.encode("utf-16-le")).hexdigest()
ev = {r["item_url"]: r for r in csv.DictReader(open("processed/news_events.csv", encoding="utf-8", newline=""))}
lk = {(r["item_url"], r["linked_event_code"]): r for r in csv.DictReader(open("processed/news_event_act_links.csv", encoding="utf-8", newline=""))}
lines = lambda p: [l.rstrip("\n").split("|") for l in open(p, encoding="utf-8") if l.strip()]
got = 0
for url, th, bh, blen, pub, avail in lines(sys.argv[1]):
    r = ev[url]
    assert (th.lower(), bh.lower(), int(blen), pub, avail) == (u16(r["title"]), u16(r["body_text"]), len(r["body_text"].encode("utf-16-le")),
        r["published_date"], r["available_from_date"]), url
    got += 1
assert got == len(ev) == 1799, got
for url, code, eh in lines(sys.argv[2]):
    assert eh.lower() == u16(lk[(url, code)]["evidence"]), (url, code)
    got += 1
assert got == 1799 + 7, got
print(f"PASS: round trip, {got} rows equal to the CSVs (1,799 titles and bodies, 7 evidence texts)")
EOF

if [ "$STAGE" = s08 ]; then
  echo "=== S08: certified Brent + MASE monthly (eu-sanctions S08 loader, twice), then the policy-timeline MASE loader (must insert 0)"
  for pass in 1 2; do sql -d wds_check -i /tmp/check/eus/partner_s08_loader.sql; done
  sql -d wds_check -i /tmp/check/pt/mase_monthly_s08_loader.sql
  echo "=== S08: 072 applied a second time (definition unchanged)"
  v072() { sql -d wds_check -h -1 -Q "SET NOCOUNT ON; SELECT COUNT(*), CHECKSUM_AGG(CHECKSUM(m.definition)) FROM sys.sql_modules m WHERE m.object_id=OBJECT_ID('wds.v_official_press_monthly_mase')"; }
  v072 > "$WORK/v072_a.txt"
  out="$(sql -d wds_check -i /tmp/check/schema/072_official_press_monthly_view.sql 2>&1)" || { echo "072 second apply failed:"; echo "$out"; exit 1; }
  v072 > "$WORK/v072_b.txt"
  diff "$WORK/v072_a.txt" "$WORK/v072_b.txt" && echo "PASS: 072 applied a second time without error; v_official_press_monthly_mase unchanged"
  echo "=== S08 checks and diagnostics (official-press)"
  sql -d wds_check -s "|" -i /tmp/check/validate_official_press_s08.sql
  echo "=== S08 full view comparison: v_official_press_monthly_mase against values computed from the CSVs (MASE from Git HEAD bytes)"
  sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT CONVERT(varchar(10),period_start,23), fuel_type, CONVERT(varchar(20),retail_price_eur_l),
   CONVERT(varchar(1),press_prev_month_covered), ISNULL(CONVERT(varchar(8),fuel_items_prev_month),'-'), ISNULL(CONVERT(varchar(8),energy_items_prev_month),'-'),
   ISNULL(CONVERT(varchar(10),last_relevant_published_date,23),'-') FROM wds.v_official_press_monthly_mase" > "$WORK/press_view.txt"
  python -I - "$(wp "$WORK/press_view.txt")" <<'EOF'
import csv, io, subprocess, sys
from datetime import date, timedelta
from decimal import Decimal
csv.field_size_limit(10**9)
raw = subprocess.check_output(["git", "cat-file", "blob", "HEAD:01-data-collection/fuel-market/mase-monthly-prices/processed/fuel_prices_monthly_all.csv"])
mase = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
pub = {r["item_url"]: date.fromisoformat(r["published_date"]) for r in csv.DictReader(open("processed/news_events.csv", encoding="utf-8", newline=""))}
cls = {r["item_url"]: r["relevance_class"] for r in csv.DictReader(open("processed/news_event_relevance.csv", encoding="utf-8", newline="")) if r["is_adopted_rule"] == "1"}
assert len(pub) == len(cls) == 1799 and set(cls.values()) == {"fuel", "energy", "not_relevant"}
first, last = min(pub.values()), max(pub.values())
want = {}
for r in mase:
    m = date.fromisoformat(r["date"]); prev = date(m.year - (m.month == 1), (m.month - 2) % 12 + 1, 1)
    covered = prev >= first and m - timedelta(days=1) <= last
    inprev = [u for u, d in pub.items() if prev <= d < m]  # published in the previous month = available by the month's first day
    rel = [d for u, d in pub.items() if d < m and cls[u] != "not_relevant"]
    want[(r["date"], r["fuel_type"])] = (Decimal(r["retail_price_eur_l"]), "1" if covered else "0",
        str(sum(cls[u] == "fuel" for u in inprev)) if covered else "-", str(sum(cls[u] == "energy" for u in inprev)) if covered else "-",
        max(rel).isoformat() if rel else "-")
got = {}
for l in open(sys.argv[1], encoding="utf-8"):
    if not l.strip(): continue
    m, fuel, price, cov, f, e, lastrel = l.rstrip("\n").split("|")
    got[(m, fuel)] = (Decimal(price), cov, f, e, lastrel)
assert len(got) == 740 and got == want, [k for k in want if got.get(k) != want[k]][:5]
print(f"PASS: v_official_press_monthly_mase equals the values computed from the CSVs for all {len(got)} MASE rows"
      f" (covered: {sum(v[1] == '1' for v in got.values())}; with a fuel item in the previous month: {sum(v[1] == '1' and v[2] != '0' for v in got.values())})")
EOF
  echo "=== S08 checks of policy-timeline and eu-sanctions (read-only copies; must all PASS with official-press and 072 present)"
  { sql -d wds_check -i /tmp/check/pt/validate_policy_timeline_s08.sql 2>&1 || true; } | awk '$NF=="FAIL"||$NF=="PASS"{print "policy-timeline-s08", $1, $NF}' | tee "$WORK/pt_s08.txt"
  { sql -d wds_check -i /tmp/check/eus/validate_eu_sanctions_s08.sql 2>&1 || true; } | awk '$NF=="FAIL"||$NF=="PASS"{print "eu-sanctions-s08", $1, $NF}' | tee "$WORK/eus_s08.txt"
  if [ "$(grep -c ' PASS$' "$WORK/pt_s08.txt")" = 8 ] && [ "$(grep -c ' PASS$' "$WORK/eus_s08.txt")" = 10 ] && ! grep -q ' FAIL$' "$WORK/pt_s08.txt" "$WORK/eus_s08.txt"; then
    echo "PASS: policy-timeline 8/8 and eu-sanctions 10/10 S08 checks"
  else
    echo "FAIL: a policy-timeline or eu-sanctions S08 check"; exit 1
  fi
  echo "=== other sources and official-press rows after S08"
  validators > "$WORK/fail_s08.txt"; state > "$WORK/state_s08.txt"; ours > "$WORK/ours_s08.txt"
  if diff "$WORK/fail_before.txt" "$WORK/fail_s08.txt" && diff "$WORK/state_before.txt" "$WORK/state_s08.txt" && diff "$WORK/ours_before.txt" "$WORK/ours_s08.txt"; then
    echo "PASS: other sources' validator results, row checksums, policy_events and 051/069/070 objects, and official-press rows unchanged after S08"
  else
    echo "FAIL: S08 objects or partner rows change a result"; exit 1
  fi
fi

fp() { sql -d wds_check -h -1 -Q "SET NOCOUNT ON; SELECT COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(source_id,source_snapshot_sha256,item_url,title)) FROM wds.news_events;
 SELECT COUNT(*) FROM wds.news_event_relevance; SELECT COUNT(*) FROM wds.news_event_act_links; SELECT COUNT(*) FROM wds.source_snapshots;
 SELECT DATALENGTH(title) FROM wds.news_events WHERE item_url=N'$1'"; }
U1=https://www.mimit.gov.it/it/notizie-stampa/mimit-riunita-commissione-allerta-rapida-prezzi-su-carburanti-e-inflazione-con-sottosegretario-bizzotto-e-garante
echo "=== negative check 0: a trailing space in a stored title must make the loader THROW and roll back"
sql -d wds_check -h -1 -Q "SET NOCOUNT ON; SELECT CONCAT('trailing space ignored by INTERSECT: ', IIF(EXISTS (SELECT N'a' COLLATE Latin1_General_BIN2 INTERSECT SELECT N'a ' COLLATE Latin1_General_BIN2),'yes','no'))"
sql -d wds_check -Q "SET NOCOUNT ON; UPDATE wds.news_events SET title=title+N' ' WHERE item_url=N'$U1'"
fp "$U1" > "$WORK/neg0_before.txt"
if sql -d wds_check -i /tmp/check/load_official_press_sqlserver.sql > "$WORK/neg0.txt" 2>&1; then echo "FAIL: loader accepted a trailing space"; exit 1; fi
grep -q "Stored row differs from normalized file: wds.news_events" "$WORK/neg0.txt" || { echo "FAIL: loader failed for another reason"; cat "$WORK/neg0.txt"; exit 1; }
fp "$U1" > "$WORK/neg0_after.txt"
diff "$WORK/neg0_before.txt" "$WORK/neg0_after.txt" || { echo "FAIL: the failed load left changes"; exit 1; }
echo "PASS: loader THREW on the trailing space (wds.news_events) and rolled back (counts, checksum and the altered title length unchanged)"
sql -d wds_check -Q "SET NOCOUNT ON; UPDATE wds.news_events SET title=LEFT(title, LEN(title)) WHERE item_url=N'$U1'"
sql -d wds_check -i /tmp/check/load_official_press_sqlserver.sql | tail -1

neg() {  # <n> <description> <constraint expected in the error> <sql>
  echo "=== negative check $1: $2"
  if sql -d wds_check -Q "SET NOCOUNT ON; $4" > "$WORK/neg$1.txt" 2>&1; then echo "FAIL: accepted"; exit 1; fi
  grep -q "$3" "$WORK/neg$1.txt" || { echo "FAIL: rejected for another reason"; cat "$WORK/neg$1.txt"; exit 1; }
  echo "PASS: rejected by $3"
}
neg 1 "a duplicate key in wds.news_events (same primary and natural key)" "PK_news_events\|UQ_news_events_natural" \
 "INSERT wds.news_events SELECT TOP 1 * FROM wds.news_events WHERE source_id='EVENTS_AND_NEWS__OFFICIAL_PRESS'"
neg 2 "a duplicate natural key (same item, date and publisher under another snapshot)" UQ_news_events_natural \
 "INSERT wds.news_events (source_id,source_snapshot_sha256,publisher,publisher_country,item_url,source_item_id,title,body_text,body_utf8_valid,section,
  published_text,published_date,published_at_source,published_at_precision,available_from_date,listing_date,listing_snapshot_sha256,event_date_status,
  event_date_rule_version,snapshot_file)
  SELECT TOP 1 source_id,listing_snapshot_sha256,publisher,publisher_country,item_url,source_item_id,title,body_text,body_utf8_valid,section,
  published_text,published_date,published_at_source,published_at_precision,available_from_date,listing_date,listing_snapshot_sha256,'none',
  event_date_rule_version,snapshot_file FROM wds.news_events WHERE source_id='EVENTS_AND_NEWS__OFFICIAL_PRESS'"
neg 3 "a link to an act that is not in wds.policy_events" FK_news_event_act_links_act \
 "INSERT wds.news_event_act_links SELECT TOP 1 source_id,source_snapshot_sha256,item_url,citation_where,citation_kind,quoted_text,act_key,match_basis,
  linked_source_id,linked_source_snapshot_sha256,'NO_SUCH_EVENT',linked_event_title,link_status,evidence_basis,evidence FROM wds.news_event_act_links"
neg 4 "a relevance row without its press item" FK_news_event_relevance_item \
 "INSERT wds.news_event_relevance SELECT TOP 1 source_id,source_snapshot_sha256,N'https://example.invalid/x',rule_version,rule_file_sha256,
  is_adopted_rule,relevance_class,fuel_terms,ignored_fuel_terms,energy_terms,energy_terms_body_only,matched_in,exclusion_reason,owner_review FROM wds.news_event_relevance"
neg 5 "available_from_date equal to published_date (same-day use)" CK_news_events_available \
 "UPDATE TOP (1) wds.news_events SET available_from_date=published_date"
neg 6 "a publication precision other than day" CK_news_events_precision \
 "UPDATE TOP (1) wds.news_events SET published_at_precision='second'"
neg 7 "an event_date after the publication date" CK_news_events_event_date \
 "UPDATE TOP (1) wds.news_events SET event_date=DATEADD(day,1,published_date) WHERE event_date IS NOT NULL"
neg 8 "a second adopted rule for one item" UX_news_event_relevance_adopted \
 "UPDATE wds.news_event_relevance SET is_adopted_rule=1 WHERE rule_version='relevance_rules_v1' AND item_url=N'$U1'"
neg 9 "a link with a status other than confirmed" CK_news_event_act_links_status \
 "UPDATE TOP (1) wds.news_event_act_links SET link_status='rejected'"
neg 10 "a lineage row of another kind" CK_news_snapshot_lineage_kind \
 "UPDATE TOP (1) wds.news_snapshot_lineage SET kind='robots'"
echo "=== after the negative checks: loader again (must reconcile with 0 inserts)"
sql -d wds_check -i /tmp/check/load_official_press_sqlserver.sql
echo "ALL CHECKS PASSED"
