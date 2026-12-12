-- Published combined EV share (BEV+PHEV) for cross-checking computed shares; one vintage.
SELECT iso3, period_start, ev_registrations, total_registrations, ev_share_pct
FROM wds.v_ember_monthly_ev_share
WHERE iso3 IN ('ITA','DEU','FRA','ESP') AND period_start >= '20190101' AND period_start < '20260101'
  AND source_snapshot_sha256 LIKE ?;
