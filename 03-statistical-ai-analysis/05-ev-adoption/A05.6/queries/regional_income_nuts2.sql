-- Eurostat nama_10r_2hhinc: household disposable income (B6N, balance), Italian NUTS2 regions, 2019 onwards
SELECT geo,
       TRY_CAST(RTRIM(CAST(raw_period AS varchar(8))) AS int) AS year,
       CASE WHEN CAST(native_key AS varchar(200)) LIKE 'A,EUR[_]HAB,%' THEN 'income_eur_hab' ELSE 'income_mio_eur' END AS measure,
       projected AS value
FROM wds.v_cat4_euro_numeric_native
WHERE source_id = 'SOCIOECONOMIC_DEMAND__REGIONAL_INCOME' AND scope_code = 'nama_10r_2hhinc'
  AND geo LIKE 'IT[C-I][1-9]'
  AND (CAST(native_key AS varchar(200)) LIKE 'A,EUR[_]HAB,BAL,B6N,%' OR CAST(native_key AS varchar(200)) LIKE 'A,MIO[_]EUR,BAL,B6N,%')
  AND TRY_CAST(RTRIM(CAST(raw_period AS varchar(8))) AS int) >= 2019;
