SELECT
    c.customer_id,
    c.gender,
    c.age,
    COUNT(t.transaction_id) AS antal_transaktioner,
    SUM(t.commission_in_sek) AS total_courtage,
    ROUND(AVG(t.commission_in_sek), 2) AS snitt_per_affär
FROM transactions_sim t
JOIN customers_sim c ON t.customer_id = c.customer_id
WHERE c.gender IN ('man', 'kvinna')
GROUP BY c.customer_id, c.gender, c.age
ORDER BY total_courtage DESC
LIMIT 20;
