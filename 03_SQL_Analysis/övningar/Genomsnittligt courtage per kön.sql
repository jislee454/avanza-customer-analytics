SELECT 
  c.gender,
  COUNT(t.customer_id) AS antal_kunder,
  ROUND(SUM(t.commission_in_sek), 2) AS total_courtage,
  ROUND(AVG(t.commission_in_sek), 2) AS snitt_courtage
FROM transactions_sim t
JOIN customers_sim c ON t.customer_id = c.customer_id
WHERE t.commission_in_sek IS NOT NULL AND c.gender IS NOT NULL
GROUP BY c.gender;
