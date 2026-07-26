# Avanza_simulering – Kundanalysprojekt (simulerad data)

Det här projektet bygger på simulerad data från en nätbanksmiljö. Syftet var att öva på SQL och analysera kunders investeringsbeteende genom att arbeta med data från flera tabeller.

## Analysfrågor

I projektet undersökte jag bland annat:

- Hur många transaktioner kunder genomför
- Hur lönsamheten skiljer sig mellan fondkunder, aktiekunder och kunder som handlar båda
- Hur kunder kan delas in utifrån sitt investeringsbeteende
- Hur courtageintäkter varierar mellan månader och kundsegment
- Hur stor del av intäkterna som kommer från fondhandel

## Datakällor (simulerade)

- `transactions_sim`
- `positions_hist`
- `accounts_hist`
- `customer_hist`

## Tekniker

- SQL (`WITH`, `JOIN` och aggregeringar)
- SQLite (DB Browser)
- Python för att skapa simulerad data
- Matplotlib för visualisering

## Resultat

Analysen visade bland annat att:

- Kunder med låg transaktionsaktivitet stod för en stor del av fondcourtaget.
- Fler transaktioner innebar inte alltid högre intäkter.
- Det genomsnittliga courtaget varierade mellan olika perioder.

### Exempel på visualisering

![Genomsnittligt courtage per segment]

Det här projektet gav mig praktisk erfarenhet av att arbeta med SQL, analysera data och presentera resultaten på ett tydligt sätt.
