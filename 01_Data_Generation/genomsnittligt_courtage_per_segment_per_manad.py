import sqlite3
import pandas as pd
import matplotlib.pyplot as plt

# Anslut till databasen (gå upp en nivå i mappstrukturen)
conn = sqlite3.connect("../simulation.db")

# Läs in SQL-frågan från fil
query = open("månatligt genomsnittligt courtage per kundsegment3.sql", "r", encoding="utf-8").read()
df = pd.read_sql_query(query, conn)

# Konvertera månad till datetime för att kunna sortera korrekt
df["månad"] = pd.to_datetime(df["månad"], format="%Y-%m")
df = df.sort_values("månad")

# Konvertera tillbaka till strängformat för x-axeln
df["månad"] = df["månad"].dt.strftime("%Y-%m")

# Färger för varje kundsegment
colors = {
    "låg": "#FFA07A",    # ljus orange
    "medel": "#FFD700",  # guld
    "hög": "#90EE90"     # ljusgrön
}

# Skapa linjediagram
plt.figure(figsize=(10, 6))
for segment in df["segment_typ"].unique():
    sub = df[df["segment_typ"] == segment]
    plt.plot(
        sub["månad"],
        sub["snitt_per_segment_per_månad"],
        marker='o',
        label=segment,
        color=colors.get(segment, "gray")
    )

# Lägg till titel, axel-etiketter och layout
plt.title("Månadsvis genomsnittligt courtage per kundsegment")
plt.xlabel("Månad")
plt.ylabel("Genomsnittligt courtage (SEK)")
plt.xticks(rotation=45)
plt.legend(title="Segmenttyp")
plt.tight_layout()

# Spara som PDF och visa graf
plt.savefig("genomsnittligt_courtage_per_segment_per_manad.pdf")
plt.show()
