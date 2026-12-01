"""S08 cross-dataset join check: Italian monthly BEV registrations (read-only Ember export,
S09) against incentive terms public at each month start. Prints SQL for the disposable DB."""
import csv, gzip, sys
from pathlib import Path

REG = Path(__file__).parents[2] / "electric-mobility" / "ev-registrations" / "processed" / "ev_registrations_all.csv.gz"
rows = [r for r in csv.DictReader(gzip.open(REG, "rt", encoding="utf-8-sig"))
        if r["iso3"] == "ITA" and r["frequency"] == "Monthly" and r["drivetrain"] == "Battery electric"]
assert rows and len({r["period_start"] for r in rows}) == len(rows), "expected one Italian BEV row per month"

out = ["SET NOCOUNT ON;",
       "CREATE TABLE #bev(country char(3) NOT NULL, period_start date PRIMARY KEY, registrations bigint NULL);"]
for start in range(0, len(rows), 500):
    out.append("INSERT #bev VALUES " + ",".join(
        f"('ITA','{r['period_start']}',{r['registrations'] or 'NULL'})" for r in rows[start:start + 500]) + ";")
out.append(f"""
-- LEFT JOIN, aggregated to the registration grain. NULL (not 0) terms = no act in the acquired scope.
SELECT b.period_start, b.registrations, p.m1_electric_terms, p.old_and_new
INTO #joined
FROM #bev b
OUTER APPLY (SELECT NULLIF(COUNT(*),0) AS m1_electric_terms,
                    IIF(COUNT(DISTINCT CASE WHEN k.measure_code IN ('DPCM_20220406','DPCM_20240520') THEN k.measure_code END)>1,1,0) AS old_and_new
             FROM wds.incentive_terms_known_at(b.period_start) k
             WHERE b.country='ITA' AND k.vehicle_category='M1 new' AND k.vehicle_condition LIKE 'CO2 0-20%'
               AND b.period_start BETWEEN k.applies_from AND k.applies_to) p;
DECLARE @r TABLE(check_name varchar(80), actual bigint, expected bigint);
INSERT @r SELECT 'join_keeps_registration_grain', COUNT(*), {len(rows)} FROM #joined;
INSERT @r SELECT 'join_keeps_registration_total', SUM(registrations), {sum(int(r['registrations'] or 0) for r in rows)} FROM #joined;
INSERT @r SELECT 'months_before_first_act_with_terms', COUNT(*), 0 FROM #joined WHERE period_start<'2019-03-01' AND m1_electric_terms IS NOT NULL;
INSERT @r SELECT 'months_mixing_replaced_and_new', COUNT(*), 0 FROM #joined WHERE old_and_new=1;
SELECT check_name, actual, expected, IIF(actual=expected,'PASS','FAIL') AS result FROM @r;
SELECT YEAR(period_start) AS yr, COUNT(*) AS months, COUNT(m1_electric_terms) AS months_with_terms FROM #joined GROUP BY YEAR(period_start) ORDER BY yr;
IF EXISTS(SELECT 1 FROM @r WHERE actual<>expected OR actual IS NULL) THROW 51200, 'Cross-dataset check failed', 1;""")
sys.stdout.buffer.write("\n".join(out).encode("utf-8"))
