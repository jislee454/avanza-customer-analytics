-- 📌 Analys: YTD-avkastning och handelsintensitet per kön och åldersgrupp

WITH kunddata AS (
  SELECT
    c.customer_id,
    c.gender,
    CASE 
      WHEN c.age BETWEEN 18 AND 22 THEN '18-22'
      WHEN c.age BETWEEN 23 AND 27 THEN '23-27'
      WHEN c.age BETWEEN 28 AND 32 THEN '28-32'
      WHEN c.age BETWEEN 33 AND 37 THEN '33-37'
      WHEN c.age BETWEEN 38 AND 42 THEN '38-42'
      WHEN c.age BETWEEN 43 AND 47 THEN '43-47'
      WHEN c.age BETWEEN 48 AND 52 THEN '48-52'
      WHEN c.age BETWEEN 53 AND 57 THEN '53-57'
      WHEN c.age BETWEEN 58 AND 64 THEN '58-64'
      ELSE '65+'
    END AS age_group
  FROM customers_sim c
),

handelsaktivitet AS (
  SELECT 
    customer_id,
    COUNT(DISTINCT DATE(dt_date)) AS antal_handelsdagar_90d
  FROM transactions_sim
  WHERE dt_date BETWEEN DATE('2025-06-03', '-90 days') AND DATE('2025-06-03')
  GROUP BY customer_id
),

ytd_utveckling AS (
  SELECT 
    customer_id,
    MAX(total_customer_value) AS slutvärde,
    MIN(total_customer_value) AS startvärde
  FROM customer_hist
  WHERE dt_date BETWEEN '2024-01-01' AND '2025-06-03'
  GROUP BY customer_id
),

sammanställt AS (
  SELECT 
    k.gender,
    k.age_group,
    h.antal_handelsdagar_90d,
    ROUND(100.0 * (y.slutvärde - y.startvärde) / NULLIF(y.startvärde, 0), 2) AS ytd_avkastning
  FROM kunddata k
  LEFT JOIN handelsaktivitet h ON k.customer_id = h.customer_id
  LEFT JOIN ytd_utveckling y ON k.customer_id = y.customer_id
  WHERE h.antal_handelsdagar_90d IS NOT NULL AND h.antal_handelsdagar_90d > 0
)

SELECT 
  gender,
  age_group,
  ROUND(AVG(antal_handelsdagar_90d), 2) AS genomsnittliga_handelsdagar,
  ROUND(AVG(ytd_avkastning), 2) AS median_ytd_avkastning
FROM (
  SELECT *,
    ROW_NUMBER() OVER (PARTITION BY gender, age_group ORDER BY ytd_avkastning) AS row_num,
    COUNT(*) OVER (PARTITION BY gender, age_group) AS total_rows
  FROM sammanställt
)
WHERE row_num = (total_rows + 1) / 2
GROUP BY gender, age_group
ORDER BY gender, age_group;
