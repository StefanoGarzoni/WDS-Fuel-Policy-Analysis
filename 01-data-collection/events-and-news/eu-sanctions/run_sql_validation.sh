#!/usr/bin/env bash
# S07 for eu-sanctions in a throwaway SQL Server 2022 container (no published port, removed on exit).
# Same pattern as ../policy-timeline/run_sql_validation.sh (read here, never changed).
# Usage (Git Bash, Docker running, MSSQL_SA_PASSWORD set in the environment):
#   ./run_sql_validation.sh [s07|s08] [image] > processed/S0x_SQL_RUN.log
# s08 runs the whole S07 proof, then loads the certified Brent and MASE monthly CSVs (S08-only SQL loader) and runs the
# S08 checks and full view comparisons before the negative checks, and compares the other sources again after S08.
# The sa password is passed to the container by variable name only; it is never written to disk or printed.
# Steps: migrations 001-070; Category 2 policy block (16 loaders, 19 validators) and the policy-timeline loader (069)
# as the baseline; overlap check before loading (stops on any shared act); eu-sanctions loader twice (the second pass
# must insert nothing); S07 checks; Category 2, policy-timeline and 051 objects again (must be unchanged); Category 2
# loaders rerun to show they leave the eu-sanctions rows unchanged (B03D fingerprint); round-trip sample; negative checks.
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
: "${MSSQL_SA_PASSWORD:?MSSQL_SA_PASSWORD is not set}"
STAGE="${1:-s07}"
[ "$STAGE" = s07 ] || [ "$STAGE" = s08 ] || { echo "stage must be s07 or s08"; exit 2; }
IMAGE="${2:-mcr.microsoft.com/mssql/server:2022-latest}"
NAME="eu-sanctions-sqlcheck-$$"
WORK="$(mktemp -d)"
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true; rm -rf "$WORK"' EXIT
wp() { if command -v cygpath >/dev/null; then cygpath -m "$1"; else echo "$1"; fi; }
echo "=== loader build"
python -I -B build_loader_eu_sanctions.py
[ "$STAGE" = s08 ] && python -I -B build_partner_s08_loader.py
echo "070 sha256 $(sha256sum ../../database/schema/070_sanction_energy_provisions.sql | cut -c1-64)"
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
docker exec "$NAME" mkdir -p /tmp/check/schema /tmp/check/p2 /tmp/check/pt
P2=../../policies-and-incentives
PT=../policy-timeline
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
for f in load_eu_sanctions_sqlserver.sql validate_eu_sanctions_s07.sql validate_eu_sanctions_s08.sql $([ "$STAGE" = s08 ] && echo partner_s08_loader.sql); do docker cp "$f" "$NAME:/tmp/check/$f"; done

echo "=== migrations"
n=0
for f in $(docker exec "$NAME" bash -c 'ls /tmp/check/schema | sort'); do
  out="$(sql -d wds_check -i "/tmp/check/schema/$f" 2>&1)" || { echo "migration $f failed:"; echo "$out"; exit 1; }
  n=$((n+1))
done
echo "applied $n migrations, last: $(docker exec "$NAME" bash -c 'ls /tmp/check/schema | sort | tail -1')"

echo "=== baseline: Category 2 policy block (16 loaders) and policy-timeline (069 loader)"
for f in $LOADERS; do sql -d wds_check -i "/tmp/check/p2/${f//\//__}" | tail -1; done
sql -d wds_check -i /tmp/check/pt/load_policy_timeline_sqlserver.sql | tail -1

validators() {  # "<validator> <check>" for every FAIL row; a THROW after the rows is expected for allowed failures
  for f in $VALIDATORS; do
    { sql -d wds_check -i "/tmp/check/p2/${f//\//__}" 2>&1 || true; } | awk -v v="$f" '$NF=="FAIL"{print v, $1}'
  done | sort
  { sql -d wds_check -i /tmp/check/pt/validate_policy_timeline_s07.sql 2>&1 || true; } | awk '$NF=="FAIL"||$NF=="PASS"{print "policy-timeline-s07", $1, $NF}'
}
state() {  # rows of every other source and the 051 objects: count + checksum, independent of eu-sanctions
  sql -d wds_check -h -1 -Q "SET NOCOUNT ON;
  DECLARE @c varchar(40)='POLICIES[_]AND[_]INCENTIVES[_][_]%', @t varchar(64)='EVENTS_AND_NEWS__POLICY_TIMELINE';
  SELECT 'cat2_data_sources', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.data_sources WHERE source_id LIKE @c;
  SELECT 'cat2_source_snapshots', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.source_snapshots WHERE source_id LIKE @c;
  SELECT 'cat2_policy_events', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events WHERE source_id LIKE @c;
  SELECT 'pt_data_sources', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.data_sources WHERE source_id=@t;
  SELECT 'pt_source_snapshots', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.source_snapshots WHERE source_id=@t;
  SELECT 'pt_policy_events', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events WHERE source_id=@t;
  SELECT 'pt_fuel_excise_rates', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.fuel_excise_rates;
  SELECT 'policy_events_other_sources', COUNT(*), 0 FROM wds.policy_events WHERE source_id NOT LIKE @c AND source_id NOT IN (@t,'EVENTS_AND_NEWS__EU_SANCTIONS');
  SELECT 'v_incentive_terms', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.v_incentive_terms;
  SELECT 'incentive_terms_known_at_2026_12_04', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.incentive_terms_known_at('2026-12-04');
  SELECT 'policy_timeline_events_known_at_2026_12_04', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_timeline_events_known_at('2026-12-04');"
}
ours() {  # eu-sanctions rows (B03D fingerprint: rows of non-Category 2 sources must not change when Category 2 loads)
  sql -d wds_check -h -1 -Q "SET NOCOUNT ON; DECLARE @s varchar(64)='EVENTS_AND_NEWS__EU_SANCTIONS';
  SELECT 'eus_source_snapshots', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.source_snapshots WHERE source_id=@s;
  SELECT 'eus_policy_events', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.policy_events WHERE source_id=@s;
  SELECT 'eus_provisions', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(source_id,source_snapshot_sha256,event_code,provision_ref,measure_type,product_terms,cn_codes,dated_phrases,application_date,application_date_phrase,transition_end_date,transition_end_date_phrase,HASHBYTES('SHA2_256',quoted_text))) FROM wds.sanction_energy_provisions WHERE source_id=@s;
  SELECT 'eus_regimes', COUNT(*), CHECKSUM_AGG(BINARY_CHECKSUM(*)) FROM wds.sanction_act_regimes WHERE source_id=@s;"
}
validators > "$WORK/fail_before.txt"; state > "$WORK/state_before.txt"
echo "Category 2 validator FAIL rows and policy-timeline S07 results before (baseline):"; cat "$WORK/fail_before.txt"
cat "$WORK/state_before.txt"

echo "=== overlap check before loading (stops on any act shared with another source)"
sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT source_id, event_code, event_url FROM wds.policy_events WHERE source_id<>'EVENTS_AND_NEWS__EU_SANCTIONS'" > "$WORK/other_events.txt"
python -I - "$(wp "$WORK/other_events.txt")" <<'EOF'
import csv, re, sys
ours = {r["event_code"].split(":", 1)[1] for r in csv.DictReader(open("processed/policy_events.csv", encoding="utf-8"))}
ours_eli = {(c[1:5], {"R": "reg", "D": "dec", "E": "pos"}.get(c[5], "?"), str(int(c[6:10]))) for c in ours if re.fullmatch(r"3\d{4}[RDE]\d{4}", c)}
n = hits = 0
for line in open(sys.argv[1], encoding="utf-8"):
    if not line.strip(): continue
    src, code, url = line.rstrip("\n").split("|", 2)
    n += 1
    text = code + " " + url
    celex = set(re.findall(r"3\d{4}[A-Z]\d{4}(?:R\(\d+\))?", text))
    eli = {(y, t, str(int(k))) for t, y, k in re.findall(r"eli/(reg|dec|pos)(?:_impl|_del)?/(\d{4})/(\d+)", text)}
    shared = (celex & ours) | {f"ELI {e}" for e in eli & ours_eli}
    if shared:
        hits += 1; print("SHARED", src, code, sorted(shared))
print(f"other-source events compared: {n}; shared acts: {hits}")
sys.exit(1 if hits else 0)
EOF

for pass in 1 2; do
  echo "=== eu-sanctions loader pass $pass"
  sql -d wds_check -i /tmp/check/load_eu_sanctions_sqlserver.sql
done

echo "=== S07 checks"
sql -d wds_check -i /tmp/check/validate_eu_sanctions_s07.sql

echo "=== Category 2, policy-timeline and 051 objects after the load"
validators > "$WORK/fail_after.txt"; state > "$WORK/state_after.txt"
cat "$WORK/state_after.txt"
if diff "$WORK/fail_before.txt" "$WORK/fail_after.txt" && diff "$WORK/state_before.txt" "$WORK/state_after.txt"; then
  echo "PASS: Category 2 validator results, policy-timeline S07 checks, row checksums and 051 views unchanged"
else
  echo "FAIL: the eu-sanctions rows change another source's result"; exit 1
fi

echo "=== B03D fingerprint: Category 2 loaders rerun must leave eu-sanctions rows unchanged"
ours > "$WORK/ours_before.txt"; cat "$WORK/ours_before.txt"
for f in $LOADERS; do sql -d wds_check -i "/tmp/check/p2/${f//\//__}" >/dev/null; done
ours > "$WORK/ours_after.txt"
if diff "$WORK/ours_before.txt" "$WORK/ours_after.txt"; then echo "PASS: eu-sanctions rows unchanged after the 16 Category 2 loaders"; else echo "FAIL"; exit 1; fi

echo "=== round-trip sample"
sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT event_code, source_snapshot_sha256, event_type, CONVERT(varchar(10),gazette_publication_date,23),
 ISNULL(CONVERT(varchar(10),effective_date,23),'-'), public_date_basis, CONVERT(char(64),HASHBYTES('SHA2_256',event_title),2) FROM wds.policy_events
 WHERE source_id='EVENTS_AND_NEWS__EU_SANCTIONS' AND event_code IN ('RU:32014R0833','IR:32012R0267','RU:32022R0879','IR:32009R0680','RU:32024R2465')
 ORDER BY event_code" > "$WORK/sample_events.txt"
sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT TOP 5 event_code, provision_ref, ISNULL(CONVERT(varchar(10),application_date,23),'-'),
 ISNULL(CONVERT(varchar(10),transition_end_date,23),'-'), CONVERT(char(64),HASHBYTES('SHA2_256',quoted_text),2) FROM wds.sanction_energy_provisions
 WHERE source_id='EVENTS_AND_NEWS__EU_SANCTIONS' ORDER BY NEWID()" > "$WORK/sample_provisions.txt"
sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT event_code, regime, CONVERT(char(1),is_principal), basis FROM wds.sanction_act_regimes
 WHERE source_id='EVENTS_AND_NEWS__EU_SANCTIONS' AND event_code='RU:32024R2465' ORDER BY regime" > "$WORK/sample_regimes.txt"
python -I - "$(wp "$WORK/sample_events.txt")" "$(wp "$WORK/sample_provisions.txt")" "$(wp "$WORK/sample_regimes.txt")" <<'EOF'
import csv, hashlib, sys
csv.field_size_limit(10**9)
u16 = lambda s: hashlib.sha256(s.encode("utf-16-le")).hexdigest()  # nvarchar bytes; sqlcmd would truncate long columns
rd = lambda n: list(csv.DictReader(open("processed/" + n, encoding="utf-8", newline="")))
ev = {r["event_code"]: r for r in rd("policy_events.csv")}
pr = {(r["event_code"], r["provision_ref"]): r for r in rd("sanction_energy_provisions.csv")}
rg = {(r["event_code"], r["regime"]): r for r in rd("sanction_act_regimes.csv")}
lines = lambda p: [l.rstrip("\n").split("|") for l in open(p, encoding="utf-8") if l.strip()]
n = 0
for code, sha, typ, gu, eff, basis, th in lines(sys.argv[1]):
    r = ev[code]
    assert (sha, typ, gu, eff, basis, th.lower()) == (r["source_snapshot_sha256"], r["event_type"], r["gazette_publication_date"],
        r["effective_date"] or "-", r["public_date_basis"], u16(r["event_title"])), code
    n += 1
for code, ref, app, tr, qh in lines(sys.argv[2]):
    r = pr[(code, ref)]
    assert (app, tr, qh.lower()) == (r["application_date"] or "-", r["transition_end_date"] or "-", u16(r["quoted_text"])), (code, ref)
    n += 1
for code, reg, p, basis in lines(sys.argv[3]):
    r = rg[(code, reg)]
    assert (p, basis) == (r["is_principal"], r["basis"]), (code, reg)
    n += 1
assert n == 12, n
print(f"PASS: round-trip sample, {n} rows equal to the CSVs (titles and provision texts by SHA-256 of UTF-16LE)")
EOF

if [ "$STAGE" = s08 ]; then
  echo "=== S08: certified Brent and MASE monthly CSVs via the S08-only SQL loader (twice)"
  for pass in 1 2; do sql -d wds_check -i /tmp/check/partner_s08_loader.sql; done
  echo "=== S08 checks"
  sql -d wds_check -i /tmp/check/validate_eu_sanctions_s08.sql
  echo "=== S08 full view comparison with the certified CSVs (Git HEAD bytes)"
  sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT event_code, CONVERT(varchar(10),published_date,23), ISNULL(CONVERT(varchar(10),brent_last_date_before,23),'-'),
   ISNULL(CONVERT(varchar(20),brent_last_usd_bbl_before),'-'), ISNULL(CONVERT(varchar(10),brent_first_date_on_or_after,23),'-'),
   ISNULL(CONVERT(varchar(20),brent_first_usd_bbl_on_or_after),'-') FROM wds.v_sanction_events_brent" > "$WORK/brent_view.txt"
  sql -d wds_check -h -1 -s "|" -Q "SET NOCOUNT ON; SELECT CONVERT(varchar(10),period_start,23), fuel_type, acts_published_before_month,
   ISNULL(energy_acts_published_before_month,0), ISNULL(CONVERT(varchar(10),last_published_before_month,23),'-'), acts_published_in_month
   FROM wds.v_sanction_monthly_mase" > "$WORK/mase_view.txt"
  python -I - "$(wp "$WORK/brent_view.txt")" "$(wp "$WORK/mase_view.txt")" <<'EOF'
import bisect, csv, io, subprocess, sys
from decimal import Decimal
csv.field_size_limit(10**9)
git = lambda p: subprocess.check_output(["git", "cat-file", "blob", "HEAD:01-data-collection/fuel-market/" + p]).decode("utf-8")
brent = sorted((r["price_date"], Decimal(r["price_usd_per_barrel"])) for r in csv.DictReader(io.StringIO(git("brent-crude/processed/brent_usd_barrel_daily_all.csv"))))
mase = list(csv.DictReader(io.StringIO(git("mase-monthly-prices/processed/fuel_prices_monthly_all.csv"))))
ev = list(csv.DictReader(open("processed/policy_events.csv", encoding="utf-8", newline="")))
energy = {r["event_code"] for r in csv.DictReader(open("processed/sanction_energy_provisions.csv", encoding="utf-8", newline=""))}
days = [d for d, _ in brent]
want = {}
for e in ev:
    p = e["public_known_date"]; i = bisect.bisect_left(days, p)
    b0 = brent[i - 1] if i > 0 else None; b1 = brent[i] if i < len(brent) else None
    want[e["event_code"]] = (p, b0[0] if b0 else "-", b0[1] if b0 else "-", b1[0] if b1 else "-", b1[1] if b1 else "-")
got = {}
for l in open(sys.argv[1], encoding="utf-8"):
    if not l.strip(): continue
    code, p, d0, v0, d1, v1 = l.rstrip("\n").split("|")
    got[code] = (p, d0, Decimal(v0) if v0 != "-" else "-", d1, Decimal(v1) if v1 != "-" else "-")
assert got == want, [k for k in want if got.get(k) != want[k]][:5]
nb = sum(1 for v in want.values() if v[1] == "-"); na = sum(1 for v in want.values() if v[3] == "-")
print(f"PASS: v_sanction_events_brent equals the Brent CSV for all {len(got)} acts (no quote before: {nb}; no quote on/after: {na})")
wm = {}
for r in mase:
    m = r["date"]; end = m[:8] + "31"  # month end as an upper bound on ISO strings (no day > 31)
    before = [e for e in ev if e["public_known_date"] < m]
    wm[(m, r["fuel_type"])] = (len(before), sum(e["event_code"] in energy for e in before),
                               max((e["public_known_date"] for e in before), default="-"),
                               sum(m <= e["public_known_date"] <= end for e in ev))
gm = {}
for l in open(sys.argv[2], encoding="utf-8"):
    if not l.strip(): continue
    m, fuel, a, en, last, inm = l.rstrip("\n").split("|")
    gm[(m, fuel)] = (int(a), int(en), last, int(inm))
assert gm == wm, [k for k in wm if gm.get(k) != wm[k]][:5]
print(f"PASS: v_sanction_monthly_mase equals the values computed from the CSVs for all {len(gm)} MASE months"
      f" (months with acts published before: {sum(v[0] > 0 for v in gm.values())})")
EOF
  echo "=== other sources after S08"
  validators > "$WORK/fail_s08.txt"; state > "$WORK/state_s08.txt"
  if diff "$WORK/fail_before.txt" "$WORK/fail_s08.txt" && diff "$WORK/state_before.txt" "$WORK/state_s08.txt"; then
    echo "PASS: Category 2 validator results, policy-timeline S07 checks, row checksums and 051 views unchanged after S08"
  else
    echo "FAIL: S08 objects or partner rows change another source's result"; exit 1
  fi
fi

echo "=== negative check 1: an altered stored provision text must make the loader fail and roll back"
sql -d wds_check -Q "UPDATE TOP (1) wds.sanction_energy_provisions SET quoted_text=quoted_text+N' ' WHERE source_id='EVENTS_AND_NEWS__EU_SANCTIONS'"
if sql -d wds_check -i /tmp/check/load_eu_sanctions_sqlserver.sql >/dev/null 2>&1; then echo "FAIL: loader accepted an altered row"; exit 1; fi
echo "PASS: loader rejected the altered row"
echo "=== negative check 2: a date without its phrase must violate CK_sanction_energy_provisions_application"
if sql -d wds_check -Q "UPDATE TOP (1) wds.sanction_energy_provisions SET application_date_phrase=NULL WHERE application_date IS NOT NULL" >/dev/null 2>&1; then
  echo "FAIL: date without phrase accepted"; exit 1
fi
echo "PASS: date without phrase rejected"
echo "=== negative check 3: a second principal regime for one event must violate UX_sanction_act_regimes_principal"
if sql -d wds_check -Q "UPDATE wds.sanction_act_regimes SET is_principal=1, basis='principal' WHERE event_code='RU:32024R2465' AND regime='IR'" >/dev/null 2>&1; then
  echo "FAIL: second principal accepted"; exit 1
fi
echo "PASS: second principal regime rejected"
echo "=== negative check 4: a provision without its event must violate FK_sanction_energy_provisions_event"
if sql -d wds_check -Q "INSERT wds.sanction_energy_provisions (source_id,source_snapshot_sha256,event_code,provision_ref,measure_type,product_terms,quoted_text)
 SELECT TOP 1 source_id,source_snapshot_sha256,'XX:00000X0000','art_1','other',N'oil',N'x' FROM wds.sanction_energy_provisions" >/dev/null 2>&1; then
  echo "FAIL: orphan provision accepted"; exit 1
fi
echo "PASS: orphan provision rejected"
echo "ALL CHECKS PASSED"
