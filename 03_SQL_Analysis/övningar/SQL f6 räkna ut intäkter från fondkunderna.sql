SELECT
  instrument_type,
  COUNT(*) AS antal_transaktioner,
  SUM(commission_in_sek) AS total_courtage,
  ROUND(AVG(commission_in_sek), 2) AS snitt_courtage
FROM transactions_sim
WHERE instrument_type = 'FUND'
GROUP BY instrument_type;
