CREATE OR ALTER VIEW wds.v_ember_monthly_ev_share AS
SELECT e.source_id,e.source_snapshot_sha256,e.area,e.iso3,e.area_type,e.period_start,
 e.registrations AS ev_registrations,t.registrations AS total_registrations,e.share_pct AS ev_share_pct
FROM wds.ev_registrations e
JOIN wds.ev_registrations t ON t.source_id=e.source_id AND t.source_snapshot_sha256=e.source_snapshot_sha256 AND t.area=e.area AND t.area_type=e.area_type AND t.frequency=e.frequency AND t.source_date=e.source_date
WHERE e.source_id='ELECTRIC_MOBILITY__EV_REGISTRATIONS' AND e.frequency='Monthly' AND e.drivetrain=N'Electric vehicle (BEV+PHEV)' AND t.drivetrain=N'All drivetrains';
