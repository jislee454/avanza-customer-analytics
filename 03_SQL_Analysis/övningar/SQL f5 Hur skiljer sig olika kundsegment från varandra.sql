WITH lönsamhet_per_kund AS (
  SELECT
    c.customer_id,
    SUM(t.commission_in_sek) AS total_courtage
  FROM transactions_sim t
  JOIN customers_sim c ON t.customer_id = c.customer_id
  WHERE c.gender IN ('man', 'kvinna')
  GROUP BY c.customer_id
),
segmentering AS (
  SELECT
    c.customer_id,
    CASE
      WHEN COUNT(DISTINCT t.instrument_type) = 0 THEN 'oinvesterad'
      WHEN COUNT(DISTINCT t.instrument_type) = 1 THEN
        CASE MAX(t.instrument_type)
          WHEN 'FUND' THEN 'bara fonder'
          WHEN 'SHARE' THEN 'bara aktier'
          ELSE 'annat'
        END
      ELSE 'både och'
    END AS segment
  FROM customers_sim c
  LEFT JOIN transactions_sim t ON c.customer_id = t.customer_id
  WHERE c.gender IN ('man', 'kvinna')
  GROUP BY c.customer_id
)
SELECT
  s.segment,
  COUNT(l.customer_id) AS antal_kunder,
  ROUND(AVG(l.total_courtage), 2) AS snitt_courtage_per_kund,
  SUM(l.total_courtage) AS total_courtage
FROM lönsamhet_per_kund l
JOIN segmentering s ON l.customer_id = s.customer_id
GROUP BY s.segment
ORDER BY snitt_courtage_per_kund DESC;
