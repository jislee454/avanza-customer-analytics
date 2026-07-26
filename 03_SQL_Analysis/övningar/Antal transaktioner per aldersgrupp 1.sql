-- Graf: Antal transaktioner per åldersgrupp
-- Nödvändiga fält:
-- Kund-ID
-- Åldersgrupp (åldersgrupp)
-- Antal transaktioner (antal_transaktioner)

SELECT 
  t.customer_id,
  CAST((c.age / 10) AS INTEGER) * 10 AS age_group,
  COUNT(*) AS antal_transaktioner
FROM transactions_sim t
JOIN customers_sim c ON t.customer_id = c.customer_id
GROUP BY t.customer_id, age_group;
