#!/usr/bin/env bash
# Category 5 close (POST_S09_RECOVERY "Category close", database/BUILD_RESTORE.md B02-B06 shape) as a LOCAL REHEARSAL from the
# working tree: one integrated SQL build of every certified Category 5 scope plus the post-S09 additions, native backup
# WITH CHECKSUM, and an independent restore into a second, separate container. Inputs come from the local working tree,
# not from GitHub (B01 GitHub-first retrieval needs the pushed branch), so this is not a B01-B06 release proof.
# Usage (Git Bash, Docker running, MSSQL_SA_PASSWORD set in the environment):
#   ./run_category_close_sql.sh > CATEGORY_CLOSE_SQL_RUN.log
# Two throwaway SQL Server 2022 containers from the local image only (--pull never), own names, no published port,
# removed on exit. The sa password is passed by variable name only; never written to disk or printed.
# Release mode (B01-B06 from a fresh clone; gh authenticated on the private repository):
#   RELEASE_TAG=<tag> ./run_category_close_sql.sh > CATEGORY_CLOSE_RELEASE_SQL_RUN.log   (run inside the fresh clone)
# uploads the backup as a new asset of that private GitHub Release (never --clobber: an existing asset stops the run),
# checks the GitHub digest, REMOVES the build container, downloads the asset into a new directory and restores only
# from those downloaded bytes.
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
: "${MSSQL_SA_PASSWORD:?MSSQL_SA_PASSWORD is not set}"
IMAGE=mcr.microsoft.com/mssql/server:2022-latest
A="cat5-close-build-$$"; B="cat5-close-restore-$$"
WORK="$(mktemp -d)"
trap 'docker rm -f "$A" "$B" >/dev/null 2>&1 || true; rm -rf "$WORK"' EXIT
wp() { if command -v cygpath >/dev/null; then cygpath -m "$1"; else echo "$1"; fi; }
PT=../policy-timeline; EUS=../eu-sanctions; OP=../official-press; OD=../opec-decisions; P2=../../policies-and-incentives; SCHEMA=../../database/schema
DB=WDS_cat5_close
echo "Category 5 close ${RELEASE_TAG:+release }run started $(date -u +%Y-%m-%dT%H:%M:%SZ); git HEAD $(git rev-parse HEAD); ${RELEASE_TAG:+release tag $RELEASE_TAG; }tracked changes: $(git status --porcelain --untracked-files=no | tr '
' ' ')"
docker image inspect "$IMAGE" --format 'local image {{.Id}}'
check_sha() { got="$(sha256sum "$1" | cut -c1-64)"; echo "$1 sha256 $got"; [ "$got" = "$2" ] || { echo "FAIL: $1 is not the certified file"; exit 1; }; }
echo "=== loader builds (deterministic) and certified pins"
(cd "$OP" && python -I -B build_loader_official_press.py >/dev/null)
(cd "$OD" && python -I -B build_loader_opec_decisions.py build >/dev/null && python -I -B s08_opec_decisions.py eia-loader >/dev/null)
python -I -B "$PT/gap-recovery/build_loader_post_s09.py" >/dev/null; python -I -B "$EUS/gap-recovery/build_loader_post_s09.py" >/dev/null
check_sha "$PT/load_policy_timeline_sqlserver.sql" c8dfc7ac35a3e83dce57a6dd41029fc430d98b91d5d12c727ffc100c3517e21f
check_sha "$EUS/load_eu_sanctions_sqlserver.sql" 525e59a33454595498b5768d884752cfff8ec7fc9a1192df1fa2dd61b5bdad54
check_sha "$EUS/partner_s08_loader.sql" bbe7528ade112c116083708c2572ce8c1e77ace77494601aa42e0d4d6bc0e028
check_sha "$PT/mase_monthly_s08_loader.sql" e7ec6eedf099396fa3d798e4d535dbd672349a1fefc12d34ae2cd62a2fca0b6a
for f in "$OP/load_official_press_sqlserver.sql" "$OD/load_opec_decisions_sqlserver.sql" "$OD/eia_production_s08_loader.sql" \
         "$PT/gap-recovery/load_post_s09_sqlserver.sql" "$EUS/gap-recovery/load_post_s09_sqlserver.sql"; do echo "$f sha256 $(sha256sum "$f" | cut -c1-64)"; done

start() { docker run --pull never -d --name "$1" -e ACCEPT_EULA=Y -e MSSQL_SA_PASSWORD "$IMAGE" >/dev/null
  for _ in $(seq 1 90); do if sqlx "$1" -Q "SELECT 1" >/dev/null 2>&1; then echo "container $1 ready, published ports: $(docker port "$1" | wc -l)"; return 0; fi; docker exec "$1" sleep 2; done
  echo "SQL Server $1 did not start"; exit 1; }
sqlx() { local c="$1"; shift; docker exec -i "$c" bash -c 'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -I -b -W -f 65001 "$@"' sqlcmd "$@"; }
start "$A"
sqlx "$A" -Q "SET NOCOUNT ON; SELECT @@VERSION; SELECT CONVERT(varchar(128), SERVERPROPERTY('Collation'))"
sqlx "$A" -Q "CREATE DATABASE $DB"
docker exec "$A" mkdir -p /tmp/c/schema /tmp/c/p2 /var/opt/mssql/backup
LOADERS="ev-incentives/load_ev_incentives_sqlserver.sql ecobonus-bookings/load_ecobonus_bookings_sqlserver.sql
environmental-regulations/load_environmental_regulations_sqlserver.sql local-emission-zones/load_local_emission_zones_sqlserver.sql
ev-tax-benefits/load_ev_tax_benefits_sqlserver.sql eu-co2-standards/load_eu_co2_standards_sqlserver.sql
afir-charging-mandates/load_afir_charging_mandates_sqlserver.sql charging-grants/load_charging_grants_sqlserver.sql
ev-incentives/gap-recovery/load_gap_recovery_sqlserver.sql ecobonus-bookings/gap-recovery/load_gap_recovery_sqlserver.sql
environmental-regulations/gap-recovery/load_gap_recovery_sqlserver.sql local-emission-zones/gap-recovery/load_gap_recovery_sqlserver.sql
ev-tax-benefits/gap-recovery/load_gap_recovery_sqlserver.sql eu-co2-standards/gap-recovery/load_gap_recovery_sqlserver.sql
afir-charging-mandates/gap-recovery/load_gap_recovery_sqlserver.sql charging-grants/gap-recovery/load_gap_recovery_sqlserver.sql"
for f in $SCHEMA/[0-9][0-9][0-9]_*.sql; do docker cp "$f" "$A:/tmp/c/schema/"; done
for f in $LOADERS; do docker cp "$P2/$f" "$A:/tmp/c/p2/${f//\//__}"; done
C5="$PT/load_policy_timeline_sqlserver.sql $EUS/load_eu_sanctions_sqlserver.sql $EUS/partner_s08_loader.sql $PT/mase_monthly_s08_loader.sql
$OP/load_official_press_sqlserver.sql $OD/load_opec_decisions_sqlserver.sql $OD/eia_production_s08_loader.sql"
GR="$PT/gap-recovery/load_post_s09_sqlserver.sql $EUS/gap-recovery/load_post_s09_sqlserver.sql"
CHECKS="$PT/validate_policy_timeline_s07.sql $PT/validate_policy_timeline_s08.sql $EUS/validate_eu_sanctions_s07.sql $EUS/validate_eu_sanctions_s08.sql
$OP/validate_official_press_s07.sql $OP/validate_official_press_s08.sql $OD/validate_opec_decisions_s07.sql $OD/validate_opec_decisions_s08.sql"
for f in $C5 $CHECKS; do docker cp "$f" "$A:/tmp/c/$(basename "$f")"; done
docker cp "$PT/gap-recovery/load_post_s09_sqlserver.sql" "$A:/tmp/c/gr_policy_timeline.sql"
docker cp "$EUS/gap-recovery/load_post_s09_sqlserver.sql" "$A:/tmp/c/gr_eu_sanctions.sql"
docker cp "$PT/gap-recovery/validate_post_s09.sql" "$A:/tmp/c/gr_check_policy_timeline.sql"
docker cp "$EUS/gap-recovery/validate_post_s09.sql" "$A:/tmp/c/gr_check_eu_sanctions.sql"

echo "=== B02 shape: every migration on a fresh database"
n=0; for f in $(docker exec "$A" bash -c 'ls /tmp/c/schema | sort'); do
  out="$(sqlx "$A" -d $DB -i "/tmp/c/schema/$f" 2>&1)" || { echo "migration $f failed:"; echo "$out"; exit 1; }; n=$((n+1)); done
echo "applied $n migrations, last $(docker exec "$A" bash -c 'ls /tmp/c/schema | sort | tail -1')"

echo "=== B03 shape: integrated load (Category 2 policy block as prerequisite, Category 5 v1 scopes and partners, post-S09 additions), each twice"
load() { out="$(sqlx "$A" -d $DB -i "/tmp/c/$1")"; echo "$1 pass $2: $(echo "$out" | grep -E 'LOADED|inserted' | tr '\n' ' ' | cut -c1-400)"
  if [ "$2" = 2 ] && echo "$out" | grep -E "inserted [a-z_]+=[1-9]" >/dev/null; then echo "FAIL: $1 inserted rows on the second pass"; exit 1; fi; }
for f in $LOADERS; do sqlx "$A" -d $DB -i "/tmp/c/p2/${f//\//__}" >/dev/null; done; echo "Category 2: 16 loaders"
for pass in 1 2; do
  for f in load_policy_timeline_sqlserver.sql load_eu_sanctions_sqlserver.sql partner_s08_loader.sql mase_monthly_s08_loader.sql \
           load_official_press_sqlserver.sql load_opec_decisions_sqlserver.sql eia_production_s08_loader.sql gr_policy_timeline.sql gr_eu_sanctions.sql; do
    load "$f" "$pass"; done
done

checks() {  # every row of the Category 5 v1 S07/S08 validators and of the two post-S09 check files: "<file> <check> <result>"
  for f in validate_policy_timeline_s07.sql validate_policy_timeline_s08.sql validate_eu_sanctions_s07.sql validate_eu_sanctions_s08.sql \
           validate_official_press_s07.sql validate_official_press_s08.sql validate_opec_decisions_s07.sql validate_opec_decisions_s08.sql \
           gr_check_policy_timeline.sql gr_check_eu_sanctions.sql; do
    { sqlx "$1" -d $DB -s "|" -i "/tmp/c/$f" 2>&1 || true; } | awk -F'|' -v v="${f%.sql}" '$NF=="FAIL"||$NF=="PASS"{print v, $1, $NF}'
  done; }
census() {  # every user table: rows and a content checksum (nvarchar(max)/varbinary columns hashed); views/functions count by name
  # STRING_AGG, not SELECT @q = @q + ... ORDER BY: that concatenation is undefined and returned one table only (fixed 2026-12-05)
  sqlx "$1" -d $DB -h -1 -s "|" -Q "SET NOCOUNT ON; DECLARE @q nvarchar(max);
  SELECT @q = STRING_AGG(CAST(N'SELECT ''' + s.name + N'.' + t.name + N''', COUNT_BIG(*), CHECKSUM_AGG(BINARY_CHECKSUM(' + c.cols + N')) FROM '
    + QUOTENAME(s.name) + N'.' + QUOTENAME(t.name) AS nvarchar(max)), N' UNION ALL ') WITHIN GROUP (ORDER BY s.name, t.name)
  FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id
  CROSS APPLY (SELECT STRING_AGG(CAST(CASE WHEN c.max_length = -1 THEN N'HASHBYTES(''SHA2_256'',CONVERT(varbinary(max),' + QUOTENAME(c.name) + N'))'
    ELSE QUOTENAME(c.name) END AS nvarchar(max)), N',') WITHIN GROUP (ORDER BY c.column_id) FROM sys.columns c WHERE c.object_id = t.object_id) c(cols);
  SET @q = @q + N' ORDER BY 1';
  EXEC (@q);
  SELECT 'objects', type, COUNT(*) FROM sys.objects WHERE is_ms_shipped = 0 GROUP BY type ORDER BY type;
  SELECT 'untrusted_or_disabled_constraints', (SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1) + (SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1);"; }
echo "=== B04 shape: validators of every Category 5 scope on the integrated database"
checks "$A" > "$WORK/checks_build.txt"; cat "$WORK/checks_build.txt"
python -I - "$(wp "$WORK/checks_build.txt")" <<'EOF'
import sys
rows = [l.split() for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
fails = [r for r in rows if r[-1] == "FAIL"]
allowed = [["validate_policy_timeline_s07", "no_act_urn_shared_with_another_source", "FAIL"]]  # companion shares v1 URNs by design (P06)
per = {}
for r in rows: per[r[0]] = per.get(r[0], 0) + 1
print("checks per file:", per)
assert len(per) == 10, "every validator file must report"
assert fails == allowed, f"unexpected FAIL rows: {fails}"
print(f"PASS: {len(rows)} check rows, {len(rows) - 1} PASS, 1 documented FAIL (v1 URN check sees the post-S09 companion; source-filtered replacement PASS)")
EOF
census "$A" > "$WORK/census_build.txt"; cat "$WORK/census_build.txt"
grep -q '^untrusted_or_disabled_constraints|0$' "$WORK/census_build.txt" || { echo "FAIL: untrusted constraints"; exit 1; }
nt="$(grep -cvE '^(objects|untrusted_or_disabled_constraints)\||^ *$' "$WORK/census_build.txt")"; nu="$(awk -F'|' '$1=="objects" && $2 ~ /^U *$/ {print $3}' "$WORK/census_build.txt")"
[ "$nt" = "$nu" ] && [ "$nt" -gt 0 ] || { echo "FAIL: census covers $nt tables, database has $nu"; exit 1; }; echo "census covers all $nt user tables"

echo "=== B05 shape: native full backup WITH CHECKSUM"
sqlx "$A" -Q "BACKUP DATABASE $DB TO DISK = N'/var/opt/mssql/backup/$DB.bak' WITH CHECKSUM, INIT, FORMAT, COPY_ONLY, STATS = 50" | tail -2
sqlx "$A" -Q "RESTORE VERIFYONLY FROM DISK = N'/var/opt/mssql/backup/$DB.bak' WITH CHECKSUM"
docker cp "$A:/var/opt/mssql/backup/$DB.bak" "$(wp "$WORK/$DB.bak")"
BAK_SHA="$(sha256sum "$WORK/$DB.bak" | cut -c1-64)"
echo "backup bytes $(wc -c < "$WORK/$DB.bak") sha256 $BAK_SHA$([ -n "${RELEASE_TAG:-}" ] || echo " (ephemeral: not stored, not uploaded)")"
RESTORE_FILE="$WORK/$DB.bak"
if [ -n "${RELEASE_TAG:-}" ]; then
  REPO=StefanoGarzoni/WDS-Fuel-Policy-Analysis; ASSET="${DB}_$(git rev-parse --short=12 HEAD)_$(date -u +%Y%m%dT%H%M%SZ).bak"  # unique per run: never replaces an asset
  mkdir "$WORK/up" && mv "$WORK/$DB.bak" "$WORK/up/$ASSET"
  gh release view "$RELEASE_TAG" -R "$REPO" >/dev/null 2>&1 || gh release create "$RELEASE_TAG" -R "$REPO" --target "$(git rev-parse HEAD)" \
    --title "Category 5 events-and-news integrated database backup ($(date -u +%Y-%m-%d))" \
    --notes "SQL Server 2022 native full backup WITH CHECKSUM (COPY_ONLY) of the Category 5 integrated build from commit $(git rev-parse HEAD). Evidence: 01-data-collection/events-and-news/gap-recovery/CATEGORY_CLOSE_RELEASE_SQL_RUN.log. Contains no OPEC original bytes (D19)." >/dev/null
  gh release upload "$RELEASE_TAG" -R "$REPO" "$(wp "$WORK/up/$ASSET")"  # no --clobber: refuses an existing asset name
  echo "uploaded: $(gh release view "$RELEASE_TAG" -R "$REPO" --json assets --jq ".assets[]|select(.name==\"$ASSET\")|\"asset \"+.name+\" size \"+(.size|tostring)+\" digest \"+.digest")"
  echo "asset id $(gh api "repos/$REPO/releases/tags/$RELEASE_TAG" --jq ".assets[]|select(.name==\"$ASSET\")|.id")"
  [ "$(gh release view "$RELEASE_TAG" -R "$REPO" --json assets --jq ".assets[]|select(.name==\"$ASSET\")|.digest")" = "sha256:$BAK_SHA" ] || { echo "FAIL: GitHub digest differs"; exit 1; }
  docker rm -f "$A" >/dev/null; rm -f "$WORK/up/$ASSET"; echo "build container $A and local backup removed; restore uses the GitHub asset only"
  mkdir "$WORK/dl"; gh release download "$RELEASE_TAG" -R "$REPO" -p "$ASSET" -D "$(wp "$WORK/dl")"
  RESTORE_FILE="$WORK/dl/$ASSET"; got="$(sha256sum "$RESTORE_FILE" | cut -c1-64)"
  echo "downloaded $ASSET bytes $(wc -c < "$RESTORE_FILE") sha256 $got"; [ "$got" = "$BAK_SHA" ] || { echo "FAIL: downloaded bytes differ"; exit 1; }
fi

echo "=== B06 shape: independent restore into a separate new container"
start "$B"
sqlx "$B" -Q "SET NOCOUNT ON; SELECT @@VERSION"
docker exec "$B" mkdir -p /var/opt/mssql/backup /tmp/c
docker cp "$(wp "$RESTORE_FILE")" "$B:/var/opt/mssql/backup/$DB.bak"
docker exec -u 0 "$B" chown mssql /var/opt/mssql/backup/$DB.bak
echo "restore copy sha256 $(docker exec "$B" sha256sum /var/opt/mssql/backup/$DB.bak | cut -c1-64)"
sqlx "$B" -Q "RESTORE VERIFYONLY FROM DISK = N'/var/opt/mssql/backup/$DB.bak' WITH CHECKSUM"
sqlx "$B" -Q "RESTORE DATABASE $DB FROM DISK = N'/var/opt/mssql/backup/$DB.bak' WITH CHECKSUM, RECOVERY" | tail -1
sqlx "$B" -Q "DBCC CHECKDB ($DB) WITH NO_INFOMSGS, ALL_ERRORMSGS" && echo "PASS: DBCC CHECKDB on the restored database, no errors"
for f in $CHECKS; do docker cp "$f" "$B:/tmp/c/$(basename "$f")"; done
docker cp "$PT/gap-recovery/validate_post_s09.sql" "$B:/tmp/c/gr_check_policy_timeline.sql"
docker cp "$EUS/gap-recovery/validate_post_s09.sql" "$B:/tmp/c/gr_check_eu_sanctions.sql"
census "$B" > "$WORK/census_restore.txt"
if diff "$WORK/census_build.txt" "$WORK/census_restore.txt"; then echo "PASS: restored census equals the build (every table: rows and content checksum; object counts; constraints trusted)"; else echo "FAIL: census differs"; exit 1; fi
checks "$B" > "$WORK/checks_restore.txt"
if diff "$WORK/checks_build.txt" "$WORK/checks_restore.txt"; then echo "PASS: every validator result on the restored database equals the build"; else echo "FAIL: validator results differ"; exit 1; fi
echo "Category 5 close ${RELEASE_TAG:+release }run ended $(date -u +%Y-%m-%dT%H:%M:%SZ)"
if [ -n "${RELEASE_TAG:-}" ]; then echo "ALL CHECKS PASSED (release mode: backup restored from the GitHub Release asset alone)"; else echo "ALL CHECKS PASSED (local rehearsal; B01 GitHub-first retrieval and Release-asset backup not part of this run)"; fi
