-- SQLite
SELECT
    CASE
      WHEN age BETWEEN 1 AND 25 THEN '1-25'
      WHEN age BETWEEN 26 AND 35 THEN '26-35'
      WHEN age BETWEEN 36 AND 45 THEN '36-45'
      WHEN age BETWEEN 46 AND 55 THEN '46-55'
      WHEN age >= 56 THEN '56+'
    END AS Age_Range,
    c.gender,
    COUNT(t.transaction_id) AS transactioner
FROM transactions_sim t
JOIN customers_sim c ON t.customer_id = c.customer_id
WHERE c.gender IN ('man','kvinna')
GROUP BY Age_Range, c.gender
ORDER BY Age_Range;