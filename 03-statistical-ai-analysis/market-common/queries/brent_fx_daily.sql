SELECT source_id,source_snapshot_sha256,observation_date,ecb_snapshot_sha256,
       brent_usd_per_barrel,usd_per_eur,brent_eur_per_barrel
FROM wds.v_brent_eur_daily
WHERE observation_date >= '19990101' AND observation_date < '20270101'
ORDER BY observation_date
