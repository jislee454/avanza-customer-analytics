# Avanza_simulering – Kundanalysprojekt (simulerad data)

Detta projekt bygger på simulerad data och är inspirerat av verkliga kundresor i en bankmiljö. Syftet är att visa min förståelse för SQL-analys, segmentering, transaktionsbeteende och visualisering av kunddata.

## Analysfrågor
Projektet fokuserar på följande:

- Hur många transaktioner kunder genomför (transaktionsintensitet)
- Hur lönsamhet varierar beroende på investeringstyp (fond, aktie eller båda)
- Segmentering av kunder längs investeringsbeteende
- Courtageintäkter per månad och kundsegment
- Intäkter specifikt från fondhandel

## Datakällor (simulerade)
- `transactions_sim`  
- `positions_hist`  
- `accounts_hist`  
- `customer_hist`

## Tekniker
- SQL (med `WITH`-strukturer och `JOINs`)
- SQLite via DB Browser
- Python för datagenerering
- Visualisering via matplotlib / Looker Studio

## Resultat
Projektet resulterade i flera insikter, bland annat:
- Lågintensiva kunder stod för majoriteten av fondcourtage
- Högintensiva segment genererade inte nödvändigtvis mest intäkter
- Genomsnittligt courtage varierade markant över tid

*Diagram:*
![Genomsnittligt courtage per segment]

Detta är ett exempel på hur jag arbetar med att kombinera dataanalys med affärslogik. 

Jag visar gärna mer innehåll om det är av intresse.
