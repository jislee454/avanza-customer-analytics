import sqlite3
import pandas as pd
import matplotlib.pyplot as plt

# Anslut till databasen
conn = sqlite3.connect("simulation.db")

# Läs in SQL-frågan
query = open("ytd_avkastning_handelsdagar_per_kon_och_alder.sql", "r", encoding="utf-8").read()
df = pd.read_sql_query(query, conn)

# Skapa sorteringshjälp (prefix) och ren etikett
age_order_raw = ['18-22', '23-27', '28-32', '33-37', '38-42', '43-47', '48-52', '53-57', '58-64', '65+']
df["age_group"] = pd.Categorical(df["age_group"], categories=age_order_raw, ordered=True)

# Skapa numerisk kod för x-axeln (0,1,2,...,9)
df["x_pos"] = df["age_group"].cat.codes
label_dict = dict(enumerate(age_order_raw))  # {0: '18-22', ..., 9: '65+'}

# Färgkoder
colors = {"man": "#FF6600", "kvinna": "#FFCC33", "company": "black"}

# Rita linje
plt.figure(figsize=(10, 6))
for gender in df["gender"].unique():
    sub = df[df["gender"] == gender].copy()
    plt.plot(
        sub["x_pos"],
        sub["median_ytd_avkastning"],
        marker='o',
        label=gender.upper(),
        color=colors.get(gender, "gray")
    )

    for _, row in sub.iterrows():
        plt.text(
            row["x_pos"],
            row["median_ytd_avkastning"],
            label_dict[row["x_pos"]],
            fontsize=7,
            rotation=45,
            ha='center',
            va='bottom'
        )

# Anpassa axlar
plt.xticks(ticks=range(len(age_order_raw)), labels=age_order_raw)
plt.axhline(y=0, color='gray', linestyle='--')
plt.title("YTD-avkastning vs Handelsdagar (per kön och åldersgrupp)")
plt.xlabel("Åldersgrupp")
plt.ylabel("Median YTD-avkastning (%)")
plt.legend(title="Kön")
plt.tight_layout()

# Spara och visa
plt.savefig("ytd_vs_handelsdagar.pdf")
plt.show()
