import sqlite3
import pandas as pd

# 1. Koppla till databasen
conn = sqlite3.connect("simulation.db")

# 2. Skriv din SQL-fråga
query = "SELECT * FROM customers_sim LIMIT 10;"

# 3. Kör frågan och visa som DataFrame
df = pd.read_sql_query(query, conn)
print(df)

# 4. Stäng anslutningen
conn.close()
