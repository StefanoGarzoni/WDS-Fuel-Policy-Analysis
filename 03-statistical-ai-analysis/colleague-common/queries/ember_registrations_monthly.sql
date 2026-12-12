-- Ember monthly flows, ITA/DEU/FRA/ESP, one vintage (parameter: snapshot sha prefix).
SELECT iso3, period_start, drivetrain, registrations, source_snapshot_sha256
FROM wds.ev_registrations
WHERE frequency='Monthly' AND iso3 IN ('ITA','DEU','FRA','ESP')
  AND period_start >= '20190101' AND period_start < '20260101'
  AND drivetrain IN ('Battery electric','Plug-in hybrid','All drivetrains','Electric vehicle (BEV+PHEV)')
  AND source_snapshot_sha256 LIKE ?;
