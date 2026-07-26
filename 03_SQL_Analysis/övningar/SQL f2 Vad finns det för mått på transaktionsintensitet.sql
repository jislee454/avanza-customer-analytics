SELECT
  c.customer_id,
  c.gender,
  c.age,
  COUNT(t.transaction_id) AS antal_transaktioner,
  SUM(t.amount_in_sek) AS total_volym
FROM transactions_sim t
JOIN customers_sim c ON t.customer_id = c.customer_id
WHERE c.gender IN ('man', 'kvinna')
GROUP BY c.customer_id, c.gender, c.age
ORDER BY antal_transaktioner DESC
LIMIT 20;
