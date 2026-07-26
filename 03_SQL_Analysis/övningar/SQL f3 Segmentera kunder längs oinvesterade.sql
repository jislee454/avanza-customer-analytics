SELECT
    c.customer_id,
    COUNT(DISTINCT t.instrument_type) AS antal_instrumenttyper,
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
  GROUP BY c.customer_id;