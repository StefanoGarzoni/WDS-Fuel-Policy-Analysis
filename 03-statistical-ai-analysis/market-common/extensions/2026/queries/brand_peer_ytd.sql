WITH cells AS (
 SELECT period_start,province_source,fuel_family,is_self,
        CONVERT(varbinary(320),brand_source) AS brand_key,
        SUM(CONVERT(bigint,eligible_count)) AS n,
        SUM(CONVERT(decimal(38,0),eligible_sum_milli)) AS s
 FROM wds.fuel_prices_province_weekly_brand
 WHERE period_start IN ('20250113','20250120','20250127','20250203','20250210','20250217','20250224','20250303','20250310','20250317','20250324','20250331','20250407','20250414','20250421','20250428','20250505','20250512','20250519','20250526','20250602','20250609','20250616','20250623','20250630','20250707','20250714','20250721','20250728','20250804','20250811','20250818','20250825','20250908','20250915','20250922','20260112','20260119','20260126','20260202','20260209','20260216','20260223','20260302','20260309','20260316','20260323','20260330','20260406','20260413','20260420','20260427','20260504','20260511','20260518','20260525','20260601','20260608','20260615','20260622','20260629','20260706','20260713','20260720','20260727','20260803','20260810','20260817','20260824','20260907','20260914','20260921')
 AND province_state='MATCHED' AND province_source<>N'NULL'
 AND LEN(brand_source)>0 AND ((fuel_family='petrol' AND fuel_label=N'Benzina') OR (fuel_family='diesel' AND fuel_label=N'Gasolio')) AND price_unit='L'
 GROUP BY period_start,province_source,fuel_family,is_self,CONVERT(varbinary(320),brand_source)
 HAVING SUM(CONVERT(bigint,eligible_count))>=30
), ranks AS (
 SELECT TOP (12) brand_key,SUM(n) AS total_n
 FROM cells GROUP BY brand_key ORDER BY SUM(n) DESC,brand_key
), peers AS (
 SELECT *,SUM(n) OVER (PARTITION BY period_start,province_source,fuel_family,is_self) AS peer_n,
 SUM(s) OVER (PARTITION BY period_start,province_source,fuel_family,is_self) AS peer_s
 FROM cells
)
SELECT YEAR(p.period_start) AS year,p.fuel_family,p.is_self,CONVERT(nvarchar(160),p.brand_key) AS brand_source,
       COUNT_BIG(*) AS matched_cells,SUM(p.n) AS eligible_count,
       SUM(CONVERT(float,p.n)*(CONVERT(float,p.s)/p.n-CONVERT(float,p.peer_s-p.s)/NULLIF(p.peer_n-p.n,0)))/SUM(CONVERT(float,p.n))/10.0 AS peer_gap_cent_l,
       SUM(CONVERT(float,p.s))/SUM(CONVERT(float,p.n))/1000.0 AS mean_eur_l
FROM peers p JOIN ranks r ON r.brand_key=p.brand_key
WHERE p.peer_n-p.n>=30
GROUP BY YEAR(p.period_start),p.fuel_family,p.is_self,p.brand_key
ORDER BY year,fuel_family,is_self,brand_source
