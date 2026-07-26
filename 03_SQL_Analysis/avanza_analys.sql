-- Avanza_simulering: Fråga 1–6
-- Datakällor : transactions_sim, positions_hist, accounts_hist, customer_hist

WITH
-- 1. Grundläggande kundinformation (utan gender och birth_year)
kunddata AS (
  SELECT 
    customer_id
  FROM customer_hist
  WHERE DATE(dt_date) = DATE('2025-06-03') -- ✨ SELECT MAX(dt_date) FROM customer_hist
),

-- 2. Total transaktionsaktivitet per kund
transaktion_aktivitet AS (
  SELECT 
    customer_id,
    COUNT(*) AS transaktioner,
    SUM(amount_in_sek) AS total_belopp,
    SUM(commission_in_sek) AS total_courtage
  FROM transactions_sim
  GROUP BY customer_id
),

-- 3. Transaktionsintensitet per kund (förenklad version)
intensitet_per_grupp AS (
  SELECT 
    customer_id,
    COUNT(*) AS antal_transaktioner
  FROM transactions_sim
  GROUP BY customer_id
),

-- 4. Typ av investering: fond / aktie / båda
investerings_typ AS (
  SELECT 
    customer_id,
    MAX(CASE WHEN instrument_type = 'FUND' THEN 1 ELSE 0 END) AS har_fond,
    MAX(CASE WHEN instrument_type = 'SHARE' THEN 1 ELSE 0 END) AS har_aktie
  FROM transactions_sim
  GROUP BY customer_id
),

-- 5. Segmentetiketter baserat på investeringstyp
segmentetikett AS (
  SELECT 
    customer_id,
    CASE 
      WHEN har_fond = 1 AND har_aktie = 1 THEN 'Både och'
      WHEN har_fond = 1 AND har_aktie = 0 THEN 'Bara fonder'
      WHEN har_fond = 0 AND har_aktie = 1 THEN 'Bara aktier'
      ELSE 'Oinvesterad'
    END AS segment_typ
  FROM investerings_typ
),

-- 6. Lönsamhet per kund
kundlonsamhet AS (
  SELECT 
    customer_id,
    SUM(commission_in_sek) AS total_courtage,
    COUNT(*) AS affarer,
    ROUND(AVG(commission_in_sek), 2) AS snitt_courtage
  FROM transactions_sim
  GROUP BY customer_id
),

-- 7. Lönsamhet per segmenttyp
lonsamhet_per_segment AS (
  SELECT 
    s.segment_typ,
    COUNT(l.customer_id) AS antal_kunder,
    SUM(l.total_courtage) AS total_courtage,
    ROUND(AVG(l.total_courtage), 2) AS snitt_per_kund
  FROM kundlonsamhet l
  JOIN segmentetikett s ON l.customer_id = s.customer_id
  JOIN kunddata k ON l.customer_id = k.customer_id -- ✨ Lägg till den för att filtrera på rätt datum
  GROUP BY s.segment_typ
),

-- 8. Fondintäkter
fondintakter AS (
  SELECT 
    t.customer_id,
    COUNT(*) AS antal_fondaffarer,
    SUM(commission_in_sek) AS fondcourtage
  FROM transactions_sim t
  JOIN kunddata k ON t.customer_id = k.customer_id -- ✨ Lägg till den för att endast räkna kunder från rätt datum
  WHERE instrument_type = 'FUND'
  GROUP BY t.customer_id
)

-- Välj vilken fråga du vill se
-- SELECT * FROM lonsamhet_per_segment;
-- SELECT * FROM transaktion_aktivitet; 
-- SELECT * FROM intensitet_per_grupp;
-- SELECT * FROM segmentetikett;
-- SELECT * FROM kundlonsamhet;
SELECT * FROM fondintakter;
