WITH månad_per_kund AS (
  SELECT 
    t.customer_id,
    strftime('%Y-%m', t.dt_date) AS månad,
    c.transaction_intensity AS segment_typ,
    ROUND(AVG(t.commission_in_sek), 2) AS snitt_courtage
  FROM transactions_sim t
  JOIN customers_sim c ON t.customer_id = c.customer_id
  WHERE t.commission_in_sek IS NOT NULL AND c.transaction_intensity IS NOT NULL
  GROUP BY t.customer_id, månad, c.transaction_intensity
)

SELECT 
  månad,
  segment_typ,
  ROUND(AVG(snitt_courtage), 2) AS snitt_per_segment_per_månad
FROM månad_per_kund
GROUP BY månad, segment_typ
ORDER BY månad, segment_typ;
