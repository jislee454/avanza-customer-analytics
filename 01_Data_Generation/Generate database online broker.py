# ===============================================================
# Lägg in följande högst upp i Jupyter-cellen så att plotar visas inline:
# %matplotlib inline
# ===============================================================

import os
import pandas as pd
import numpy as np
import random
import matplotlib.pyplot as plt
import sqlite3

# ===============================================================
# 0) Läs in instrumenthistorik och bygg 'instruments'-DataFrame
# ===============================================================
print("1/9: Läser in instrumenthistorik…")
filename = "Instruments.csv"
file_path = os.path.join(os.getcwd(), filename)

if not os.path.isfile(file_path):
    raise FileNotFoundError(f"{filename} hittades inte i arbetskatalogen ({os.getcwd()}).")

df_history = pd.read_csv(file_path, parse_dates=["dt_date", "last_price_date"])
earliest_date = df_history["dt_date"].min()
sim_date = earliest_date
print(f"   → Använder {sim_date.date()} som startdatum (sim_date).")

print("   Bygger 'instruments'-tabell med senaste pris per ISIN…")
latest_per_isin = (
    df_history
    .sort_values("dt_date")
    .groupby("instrument_isin", as_index=False)
    .last()
)

def get_exchange_rate(cur):
    return 10 if cur in ["USD", "EUR"] else 1

instruments = pd.DataFrame({
    "instrument_isin":       latest_per_isin["instrument_isin"],
    "instrument_short_name": latest_per_isin["instrument_short_name"],
    "instrument_currency":   latest_per_isin["instrument_currency"],
    "dt_date":               latest_per_isin["dt_date"],
    "instrument_type":       latest_per_isin["instrument_type"],
    "last_price":            latest_per_isin["last_price_value"],
    "fund_fee":              latest_per_isin["fund_management_fee"],
    "popularity":            latest_per_isin["popularity"]
})
instruments["fund_kickback"] = instruments["fund_fee"] * 0.4
instruments["fund_kickback"] = instruments["fund_kickback"].where(instruments["fund_fee"].notna())
instruments["price_sek"] = instruments["last_price"] * instruments["instrument_currency"].apply(get_exchange_rate)
print(f"   → 'instruments' klar: {len(instruments)} rader")

# ===============================================================
# 1) Generera 20 000 kunder (customers_sim) med justerad ålder och kapital
# ===============================================================
print("2/9: Genererar 20 000 kunder (customers_sim)…")
n_customers = 5000
np.random.seed(42)
random.seed(42)

customer_ids = np.arange(1, n_customers + 1)
n_men       = int(0.52 * n_customers)
n_women     = int(0.46 * n_customers)
n_companies = n_customers - n_men - n_women

genders = ["man"] * n_men + ["kvinna"] * n_women + ["company"] * n_companies
np.random.shuffle(genders)
customer_types = ["privatperson" if g in ["man", "kvinna"] else "ftg" for g in genders]

ages = np.empty(n_customers, dtype=float)
ages[:] = np.nan
privat_indices = [i for i, ct in enumerate(customer_types) if ct == "privatperson"]
num_priv = len(privat_indices)
n_seniora = int(0.30 * num_priv)
senior_indices = random.sample(privat_indices, k=n_seniora)
ages_senior = np.random.randint(60, 91, size=n_seniora)
for idx, a in zip(senior_indices, ages_senior):
    ages[idx] = a
junior_indices = [i for i in privat_indices if i not in senior_indices]
sampled_ages = []
while len(sampled_ages) < len(junior_indices):
    draws = np.random.normal(loc=38, scale=12, size=(len(junior_indices)*2))
    valid = [int(round(x)) for x in draws if 18 <= x <= 59]
    sampled_ages.extend(valid)
sampled_ages = sampled_ages[:len(junior_indices)]
for idx, a in zip(junior_indices, sampled_ages):
    ages[idx] = a

start_date = pd.to_datetime("2015-01-01")
end_date   = sim_date
days_range = (end_date - start_date).days
rand_days  = np.random.randint(0, days_range + 1, size=n_customers)
registration_dates = start_date + pd.to_timedelta(rand_days, unit="D")

intensity_levels      = ["låg", "medel", "hög"]
intensity_probs       = [0.6, 0.3, 0.1]
transaction_intensity = np.random.choice(intensity_levels, size=n_customers, p=intensity_probs)

risk_profiles = ["konservativ", "balanserad", "aggressiv"]
risk_probs    = [0.4, 0.4, 0.2]
risk_profile  = np.random.choice(risk_profiles, size=n_customers, p=risk_probs)

asset_preferences     = ["aktier", "fonder", "blandat"]
asset_probs           = [0.5, 0.3, 0.2]
preferred_asset_class = np.random.choice(asset_preferences, size=n_customers, p=asset_probs)

num_positions = np.random.randint(0, 21, size=n_customers)

mu_val    = 11.2599
sigma_val = 1.0
vals_raw  = np.random.lognormal(mean=mu_val, sigma=sigma_val, size=n_customers)
values_clipped = np.clip(vals_raw, 100, 2_000_000)

customers_sim = pd.DataFrame({
    "customer_id":           customer_ids,
    "customer_type":         customer_types,
    "gender":                genders,
    "age":                   ages,
    "registration_date":     registration_dates,
    "transaction_intensity": transaction_intensity,
    "risk_profile":          risk_profile,
    "preferred_asset_class": preferred_asset_class,
    "num_positions":         num_positions,
    "start_position_value":  values_clipped,
    "dt_date":               sim_date
})
print(f"   → customers_sim klart: {len(customers_sim)} rader")

# ===============================================================
# 2) Skapa 1–3 konton per kund (accounts_sim)
# ===============================================================
print("3/9: Skapar 1–3 konton per kund (accounts_sim)…")
account_records    = []
account_id_counter = 1
customer_accounts  = {}

for _, cust in customers_sim.iterrows():
    cust_id   = cust["customer_id"]
    cust_type = cust["customer_type"]
    num_accounts = np.random.randint(1, 4)
    if cust_type == "ftg":
        types = ["KF_FTG"] * num_accounts
    else:
        types = ["ISK"]
        remaining   = num_accounts - 1
        other_types = ["AFK", "KF_Privat"]
        if remaining > 0:
            chosen_types = random.sample(other_types, k=min(remaining, len(other_types)))
            types += chosen_types
            if len(types) < num_accounts:
                types += ["AFK"] * (num_accounts - len(types))
    total_value = cust["start_position_value"]
    weights     = np.random.rand(num_accounts)
    weights    /= weights.sum()
    cust_acc_ids = []
    for acc_type, w in zip(types, weights):
        cap = w * total_value
        account_records.append({
            "account_id":        account_id_counter,
            "dt_date":           sim_date,
            "account_type":      acc_type,
            "customer_id":       cust_id,
            "capital_deposited": cap,
            "account_balance":   cap,
            "cash_balance":      0.0
        })
        cust_acc_ids.append(account_id_counter)
        account_id_counter += 1
    customer_accounts[cust_id] = cust_acc_ids

accounts_sim = pd.DataFrame(account_records)
print(f"   → accounts_sim klart: {len(accounts_sim)} rader")

# ===============================================================
# 3) Generera startpositioner (positions_sim_int)
# ===============================================================
print("4/9: Genererar startpositioner (positions_sim_int)…")
funds_pool  = instruments[instruments["instrument_type"] == "FUND"][[
    "instrument_isin", "price_sek", "instrument_short_name", "instrument_currency", "popularity"
]].reset_index(drop=True)
shares_pool = instruments[instruments["instrument_type"] == "SHARE"][[
    "instrument_isin", "price_sek", "instrument_short_name", "instrument_currency", "popularity"
]].reset_index(drop=True)

positions_records     = []
num_no_positions     = int(0.01 * len(customers_sim))
no_positions_customers = set(random.sample(list(customers_sim["customer_id"]), k=num_no_positions))

max_rank = instruments["popularity"].max()

for i, cust in enumerate(customers_sim.itertuples(index=False), start=1):
    cust_id = cust.customer_id
    if cust_id in no_positions_customers:
        continue
    total_value = cust.start_position_value
    k = int(cust.num_positions)
    if k == 0:
        continue
    age    = cust.age
    gender = cust.gender
    if cust.customer_type == "ftg":
        fund_prob = 0.5
    else:
        base       = 0.5 + (0.15 if gender == "kvinna" else -0.15)
        age_factor = ((age - 18) / (90 - 18)) * 0.2
        fund_prob  = np.clip(base + age_factor, 0.1, 0.9)
    num_funds  = np.random.binomial(k, fund_prob)
    num_shares = k - num_funds

    fund_list = [
        (f.instrument_isin, f.price_sek, f.instrument_short_name, f.instrument_currency, f.popularity)
        for f in funds_pool.itertuples(index=False)
        if f.price_sek <= total_value
    ]
    share_list = [
        (s.instrument_isin, s.price_sek, s.instrument_short_name, s.instrument_currency, s.popularity)
        for s in shares_pool.itertuples(index=False)
        if s.price_sek <= total_value
    ]

    num_funds  = min(num_funds,  len(fund_list))
    num_shares = min(num_shares, len(share_list))
    k = num_funds + num_shares
    if k == 0:
        continue

    chosen = []
    if num_funds > 0:
        pop_array = np.array([item[4] for item in fund_list])
        weights   = (max_rank + 1 - pop_array).astype(float)
        probs     = weights / weights.sum()
        idxs      = np.arange(len(fund_list))
        chosen_idxs = np.random.choice(idxs, size=num_funds, replace=False, p=probs)
        chosen += [fund_list[j] for j in chosen_idxs]
    if num_shares > 0:
        pop_array = np.array([item[4] for item in share_list])
        weights   = (max_rank + 1 - pop_array).astype(float)
        probs     = weights / weights.sum()
        idxs      = np.arange(len(share_list))
        chosen_idxs = np.random.choice(idxs, size=num_shares, replace=False, p=probs)
        chosen += [share_list[j] for j in chosen_idxs]

    prices_sorted = sorted([c[1] for c in chosen])
    while k > 0 and sum(prices_sorted[:k]) > total_value:
        k -= 1
        if k == 0:
            break
        chosen     = sorted(chosen, key=lambda x: x[1])[:k]
        prices_sorted = prices_sorted[:k]
    if k == 0:
        continue

    chosen = chosen[:k]
    prices = [c[1] for c in chosen]

    quantities = [1] * k
    remaining_value = total_value - sum(prices)
    indices   = list(range(k))
    random.shuffle(indices)
    for idx in indices:
        if prices[idx] <= remaining_value:
            quantities[idx] += 1
            remaining_value -= prices[idx]

    final_values = [q * p for q, p in zip(quantities, prices)]
    cust_acc_ids = customer_accounts[cust_id]
    acc_data     = accounts_sim[accounts_sim["customer_id"] == cust_id][["account_id", "capital_deposited"]]
    total_cap    = acc_data["capital_deposited"].sum()
    acc_probs    = acc_data["capital_deposited"] / total_cap

    for (isin, price, short_name, currency, pop), qty, val in zip(chosen, quantities, final_values):
        inst_type = "FUND" if (isin in funds_pool["instrument_isin"].values) else "SHARE"
        acc_id    = random.choices(cust_acc_ids, weights=acc_probs, k=1)[0]
        positions_records.append({
            "customer_id":           cust_id,
            "account_id":            acc_id,
            "dt_date":               sim_date,
            "instrument_type":       inst_type,
            "instrument_isin":       isin,
            "instrument_short_name": short_name,
            "instrument_currency":   currency,
            "quantity":              int(qty),
            "value_in_sek":          float(val)
        })

    if i % 2000 == 0:
        print(f"   → Bearbetat {i} / {n_customers} kunder i startpositioner…")

positions_sim_int = pd.DataFrame(positions_records)
print(f"   → positions_sim_int klart: {len(positions_sim_int)} rader")

# ===============================================================
# 4) Tilldela cash_balance till konton
# ===============================================================
print("5/9: Lägger till cash_balance på varje konto…")
pos_sum = positions_sim_int.groupby("customer_id")["value_in_sek"] \
    .sum().reindex(customers_sim["customer_id"], fill_value=0)

ratios = pd.Series(
    np.where(pos_sum > 0,
             np.random.uniform(0.01, 0.7, size=len(pos_sum)),
             1.0),
    index=pos_sum.index
)
cash_totals = ratios * pos_sum
no_pos_idx = pos_sum[pos_sum == 0].index
cash_totals.loc[no_pos_idx] = customers_sim.loc[no_pos_idx, "start_position_value"]

accounts_sim["cash_balance"] = 0.0
for cust_id, group in accounts_sim.groupby("customer_id"):
    total_cap = group["capital_deposited"].sum()
    if total_cap == 0:
        continue
    cash_to_dist = cash_totals.loc[cust_id]
    weights = group["capital_deposited"] / total_cap
    accounts_sim.loc[group.index, "cash_balance"] = weights * cash_to_dist

print("   → cash_balance tillagd på konton.")

# ===============================================================
# 5) Deskriptiv statistik & diagram
# ===============================================================
print("6/9: Genererar deskriptiv statistik och diagram…")
cust_type_counts = customers_sim["customer_type"].value_counts(normalize=True)
ages_data = customers_sim.loc[customers_sim["customer_type"] == "privatperson", "age"].dropna()
capital_data = customers_sim["start_position_value"]
avg_holdings = customers_sim.groupby("customer_type")["num_positions"].mean()

print("\n--- Deskriptiv statistik ---")
print("Kundtyp (andelar):")
print(cust_type_counts.to_string())
print("\nÅlder (privatpersoner) – medel & median:")
print(ages_data.describe()[["mean", "50%"]].to_string())
print("\nKapitalfördelning – medel & median:")
print(capital_data.describe()[["mean", "50%"]].to_string())
print("\nGenomsnittligt antal innehav per kundtyp:")
print(avg_holdings.to_string())



# ===============================================================
# 6) Lägg till courtage_class i customers_sim (ska baseras på intensitet)
# ===============================================================
print("7/9: Lägger till courtage_class i customers_sim…")
# Tilldela så att flest kunder får dyraste klass (C), de med hög transaktionsintensitet får lägst (A)
def assign_courtage_class(intensity):
    if intensity == "hög":
        return "A"   # billigast courtage
    elif intensity == "medel":
        return "B"   # medel courtage
    else:
        return "C"   # dyraste courtage

customers_sim["courtage_class"] = customers_sim["transaction_intensity"].apply(assign_courtage_class)

# Uppdaterade courtage-parametrar: enbart procentsats, inga minimibelopp
courtage_params = {
    "A": {"pct": 0.0005},   # 0,05%
    "B": {"pct": 0.0010},   # 0,10%
    "C": {"pct": 0.0025}    # 0,25%
}
print("   → courtage_class tillagd baserat på transaktionsintensitet.")

# ===============================================================
# 7) Beräkna fondandel (fund_ratio) per kund och välj inaktiva kunder
# ===============================================================
print("8/9: Beräknar fondandel (fund_ratio) och väljer inaktiva…")
pos_sum_all = positions_sim_int.groupby("customer_id")["value_in_sek"] \
    .sum().reindex(customers_sim["customer_id"], fill_value=0)
fund_pos = positions_sim_int[positions_sim_int["instrument_type"] == "FUND"]
pos_sum_fund = fund_pos.groupby("customer_id")["value_in_sek"] \
    .sum().reindex(customers_sim["customer_id"], fill_value=0)
fund_ratio = (pos_sum_fund / pos_sum_all.replace(0, np.nan)).fillna(0)
customers_sim["fund_ratio"] = fund_ratio.values

n_zero = int(0.30 * len(customers_sim))
epsilon = 1e-3
raw_weights = customers_sim["fund_ratio"].values + epsilon
weights = raw_weights / raw_weights.sum()
cust_ids = customers_sim["customer_id"].values
no_trans_customers = set(
    np.random.choice(cust_ids, size=n_zero, replace=False, p=weights)
)
print(f"   → Antal inaktiva kunder (0 transaktioner): {len(no_trans_customers)}")

# ===============================================================
# 8) Simulera transaktionshistorik för aktiva kunder
#    Endast vardagar och köp/sälj av fonder ger 0 kr i courtage
# ===============================================================
print("9/9: Simulerar transaktioner med progress…")
transactions_records = []
transaction_id_counter = 1

intensity_lambda = {"låg": 4, "medel": 12, "hög": 30}
funds_pool  = instruments[instruments["instrument_type"] == "FUND"][[
    "instrument_isin", "price_sek", "instrument_short_name", "instrument_currency", "popularity"
]].reset_index(drop=True)
shares_pool = instruments[instruments["instrument_type"] == "SHARE"][[
    "instrument_isin", "price_sek", "instrument_short_name", "instrument_currency", "popularity"
]].reset_index(drop=True)
max_popularity_rank = instruments["popularity"].max()

active_count = 0
for idx, cust in enumerate(customers_sim.itertuples(index=False), start=1):
    cust_id = cust.customer_id
    if cust_id in no_trans_customers:
        continue
    active_count += 1
    if active_count % 10 == 0:
        print(f"   → Processat {active_count} aktiva kunder…")

    base_lambda = intensity_lambda[cust.transaction_intensity]
    lam = base_lambda * (1.2 if cust.customer_type == "ftg" else 1.0)
    N = np.random.poisson(lam=lam)
    if N == 0:
        continue

    # Generera fler datum än N för att filtrera bort helger
    rand_offsets = np.random.randint(0, 365 * 2, size=N * 2)
    candidate_dates = pd.DatetimeIndex(sim_date + pd.to_timedelta(rand_offsets, unit="D"))
    candidate_dates = candidate_dates.sort_values()

    # Hämta de första N datum som är vardagar (måndag=0 ... fredag=4)
    trans_dates = []
    for d in candidate_dates:
        if d.weekday() < 5:
            trans_dates.append(d)
            if len(trans_dates) == N:
                break
    if len(trans_dates) == 0:
        continue  # inga vardagar, hoppa över

    for trans_date in trans_dates:
        # Välj Buy eller Sell
        if np.random.rand() < 0.6:
            trans_type = "Buy"
        else:
            trans_type = "Sell"

        if trans_type == "Buy":
            cust_accounts = accounts_sim[accounts_sim["customer_id"] == cust_id].copy()
            tot_cash = cust_accounts["cash_balance"].sum()
            if tot_cash <= 0:
                continue
            p = np.random.uniform(0.01, 0.10)
            budget = p * tot_cash

            # Välj instrument utifrån riskprofil
            if cust.risk_profile == "aggressiv":
                candidates = shares_pool[shares_pool["price_sek"] <= budget].copy()
                if candidates.empty:
                    candidates = funds_pool[funds_pool["price_sek"] <= budget].copy()
                if candidates.empty:
                    continue
                pop_array = candidates["popularity"].values
                weights_inst = pop_array.astype(float)
            elif cust.risk_profile == "konservativ":
                candidates = funds_pool[funds_pool["price_sek"] <= budget].copy()
                if candidates.empty:
                    candidates = shares_pool[shares_pool["price_sek"] <= budget].copy()
                if candidates.empty:
                    continue
                weights_inst = []
                for row in candidates.itertuples(index=False):
                    if row.instrument_isin in funds_pool["instrument_isin"].values:
                        weights_inst.append((max_popularity_rank + 1 - row.popularity) * 1.5)
                    else:
                        weights_inst.append((max_popularity_rank + 1 - row.popularity))
                weights_inst = np.array(weights_inst, dtype=float)
            else:
                candidates = instruments[instruments["price_sek"] <= budget].copy()
                if candidates.empty:
                    continue
                weights_inst = (max_popularity_rank + 1 - candidates["popularity"].values).astype(float)
                candidates = candidates[[
                    "instrument_isin", "price_sek", "instrument_short_name", "instrument_currency", "popularity"
                ]].copy()

            if candidates.empty:
                continue

            weights_inst /= weights_inst.sum()
            idxs_cand = np.arange(len(candidates))
            chosen_idx_c = np.random.choice(idxs_cand, p=weights_inst)
            chosen_row = candidates.iloc[chosen_idx_c]
            chosen_isin = chosen_row.instrument_isin
            chosen_price = chosen_row.price_sek
            chosen_currency = chosen_row.instrument_currency
            chosen_short = chosen_row.instrument_short_name

            max_qty = int(budget // chosen_price)
            if max_qty < 1:
                continue
            qty = max_qty
            amount_sek = qty * chosen_price

            # Köp och sälj av fonder ger 0 kr i courtage
            if chosen_row.instrument_isin in funds_pool["instrument_isin"].values:
                commission = 0.0
            else:
                cparams = courtage_params[cust.courtage_class]
                commission = round(cparams["pct"] * amount_sek, 2)

            # Välj konto med tillräcklig cash för köp + courtage
            cust_accounts = cust_accounts.sort_values("cash_balance", ascending=False)
            account_id_chosen = None
            for _, row_acc in cust_accounts.iterrows():
                if row_acc.cash_balance >= (amount_sek + commission):
                    account_id_chosen = row_acc.account_id
                    break
            if account_id_chosen is None:
                continue

            acc_idx = accounts_sim[
                (accounts_sim["customer_id"] == cust_id) &
                (accounts_sim["account_id"] == account_id_chosen)
            ].index
            accounts_sim.loc[acc_idx, "cash_balance"] -= (amount_sek + commission)

            existing = positions_sim_int[
                (positions_sim_int["customer_id"] == cust_id) &
                (positions_sim_int["instrument_isin"] == chosen_isin)
            ]
            if existing.empty:
                position_action = "New"
                new_row = {
                    "customer_id":           cust_id,
                    "account_id":            account_id_chosen,
                    "dt_date":               sim_date,
                    "instrument_type":       "FUND" if (chosen_isin in funds_pool["instrument_isin"].values) else "SHARE",
                    "instrument_isin":       chosen_isin,
                    "instrument_short_name": chosen_short,
                    "instrument_currency":   chosen_currency,
                    "quantity":              qty,
                    "value_in_sek":          float(qty * chosen_price)
                }
                positions_sim_int = pd.concat([positions_sim_int, pd.DataFrame([new_row])], ignore_index=True)
            else:
                position_action = "Increase"
                pos_idx = existing.index[0]
                new_qty = int(positions_sim_int.loc[pos_idx, "quantity"] + qty)
                positions_sim_int.loc[pos_idx, "quantity"] = new_qty
                positions_sim_int.loc[pos_idx, "value_in_sek"] = float(new_qty * chosen_price)

            transactions_records.append({
                "customer_id":           cust_id,
                "account_id":            account_id_chosen,
                "transaction_id":        transaction_id_counter,
                "dt_date":               trans_date,
                "courtage_class":        cust.courtage_class,
                "transaction_type":      "Buy",
                "instrument_isin":       chosen_isin,
                "instrument_short_name": chosen_short,
                "instrument_type":       "FUND" if (chosen_isin in funds_pool["instrument_isin"].values) else "SHARE",
                "instrument_currency":   chosen_currency,
                "quantity":              qty,
                "amount_in_sek":         float(amount_sek),
                "commission_in_sek":     commission,
                "position_action":       position_action
            })
            transaction_id_counter += 1

        else:
            # SELL
            positions_local = positions_sim_int[
                positions_sim_int["customer_id"] == cust_id
            ].copy()
            if positions_local.empty:
                continue

            if cust.risk_profile == "aggressiv":
                positions_local = positions_local.merge(
                    instruments[["instrument_isin", "popularity", "instrument_short_name"]],
                    on="instrument_isin", how="left"
                )
                positions_local["weight"] = (max_popularity_rank + 1 - positions_local["popularity"])
                if positions_local["weight"].sum() == 0:
                    positions_local["weight"] = 1
                probs = positions_local["weight"] / positions_local["weight"].sum()
                chosen_idx_local = np.random.choice(positions_local.index.values, p=probs.values)
            elif cust.risk_profile == "konservativ":
                funds_local = positions_local[positions_local["instrument_type"] == "FUND"]
                if not funds_local.empty:
                    chosen_idx_local = np.random.choice(funds_local.index.values)
                else:
                    tmp = positions_local[positions_local["instrument_type"] == "SHARE"].merge(
                        instruments[["instrument_isin", "popularity", "instrument_short_name"]],
                        on="instrument_isin", how="left"
                    )
                    if tmp.empty:
                        continue
                    tmp["weight"] = tmp["popularity"]
                    probs = tmp["weight"] / tmp["weight"].sum()
                    chosen_isins_tmp = tmp["instrument_isin"].values
                    chosen_isin = np.random.choice(chosen_isins_tmp, p=probs.values)
                    chosen_idx_local = positions_local[positions_local["instrument_isin"] == chosen_isin].index[0]
            else:
                positions_local["weight"] = positions_local["quantity"]
                probs = positions_local["weight"] / positions_local["weight"].sum()
                chosen_idx_local = np.random.choice(positions_local.index.values, p=probs.values)

            chosen_row = positions_local.loc[chosen_idx_local]
            chosen_isin = chosen_row.instrument_isin
            chosen_short = instruments.loc[
                instruments["instrument_isin"] == chosen_isin, "instrument_short_name"
            ].iloc[0]
            chosen_price = instruments.loc[instruments["instrument_isin"] == chosen_isin, "price_sek"].iloc[0]

            existing_qty = int(chosen_row.quantity)
            q = np.random.uniform(0.10, 0.20)
            qty_to_sell = max(1, int(np.floor(q * existing_qty)))
            if qty_to_sell > existing_qty:
                qty_to_sell = existing_qty

            amount_sek = qty_to_sell * chosen_price
            # Köp och sälj av fonder ger 0 kr i courtage
            if chosen_row.instrument_type == "FUND":
                commission = 0.0
            else:
                cparams = courtage_params[cust.courtage_class]
                commission = round(cparams["pct"] * amount_sek, 2)

            account_id_chosen = int(chosen_row.account_id)

            pos_idx_global = positions_sim_int[
                (positions_sim_int["customer_id"] == cust_id) &
                (positions_sim_int["instrument_isin"] == chosen_isin)
            ].index[0]
            if qty_to_sell < existing_qty:
                position_action = "Partial Sell"
                new_qty = existing_qty - qty_to_sell
                positions_sim_int.loc[pos_idx_global, "quantity"] = new_qty
                positions_sim_int.loc[pos_idx_global, "value_in_sek"] = float(new_qty * chosen_price)
            else:
                position_action = "Full Sell"
                positions_sim_int.drop(pos_idx_global, inplace=True)

            acc_idx = accounts_sim[
                (accounts_sim["customer_id"] == cust_id) &
                (accounts_sim["account_id"] == account_id_chosen)
            ].index
            accounts_sim.loc[acc_idx, "cash_balance"] += (amount_sek - commission)

            transactions_records.append({
                "customer_id":           cust_id,
                "account_id":            account_id_chosen,
                "transaction_id":        transaction_id_counter,
                "dt_date":               trans_date,
                "courtage_class":        cust.courtage_class,
                "transaction_type":      "Sell",
                "instrument_isin":       chosen_isin,
                "instrument_short_name": chosen_short,
                "instrument_type":       chosen_row.instrument_type,
                "instrument_currency":   chosen_row.instrument_currency,
                "quantity":              qty_to_sell,
                "amount_in_sek":         float(amount_sek),
                "commission_in_sek":     commission,
                "position_action":       position_action
            })
            transaction_id_counter += 1

transactions_sim = pd.DataFrame(transactions_records)
print(f"   → transactions_sim klart: {len(transactions_sim)} rader")

# ===============================================================
# Summera och visa statistik
# ===============================================================
print("\n--- Summering ---")
print(f"Totalt kunder:               {len(customers_sim)}")
print(f"Kunder utan transaktioner:   {len(no_trans_customers)}")
print(f"Kunder med ≥1 transaktioner: {len(customers_sim) - len(no_trans_customers)}")
print(f"Totalt transaktioner:        {len(transactions_sim)}")
print("Fördelning Buy/Sell:")
print(transactions_sim["transaction_type"].value_counts(normalize=True).to_string())

print("\nExempel på transaktioner:")
print(transactions_sim.head().to_string(index=False))
# ===============================================================
# Lägg till kundnivå-aggregat: cash_balance och account_balance
# ===============================================================

# 1) Summor per kund i 'accounts_sim'
cash_per_customer = accounts_sim.groupby("customer_id")["cash_balance"].sum()
accbal_per_customer = accounts_sim.groupby("customer_id")["account_balance"].sum()

# 2) Skapa två nya kolumner i customers_sim genom att mappa värdena
customers_sim["total_cash_balance"] = customers_sim["customer_id"].map(cash_per_customer).fillna(0.0)
customers_sim["total_account_balance"] = customers_sim["customer_id"].map(accbal_per_customer).fillna(0.0)

# 3) (Valfritt) Verifiering, t.ex. skriva ut några rader för kontroll
print(customers_sim[["customer_id", "total_cash_balance", "total_account_balance"]].head())
# ===============================================================
print("customers_sim.columns:", customers_sim.columns.tolist())
print("accounts_sim.columns:", accounts_sim.columns.tolist())
print("positions_sim_int.columns:", positions_sim_int.columns.tolist())
print("transactions_sim.columns:", transactions_sim.columns.tolist())

# ===============================================================
# Bygg daglig historik för positioner per konto, instrument och datum
# (inkluderar account_id och printout av progress)
# ===============================================================


# 1) Definiera datumintervall från sim_date till 2025-06-03
start_date = sim_date
end_date   = pd.to_datetime("2025-06-03")
all_dates  = pd.date_range(start_date, end_date, freq="D")

# 2) Bygg upp prisserie per instrument:
price_hist = df_history[["instrument_isin", "dt_date", "last_price_value"]].copy()
all_isins = price_hist["instrument_isin"].unique()

# För varje ISIN: skapa en Serie (index=all_dates → pris på det datumet, framåt-fyll)
price_lookup = {}
for isin in all_isins:
    ph = price_hist[price_hist["instrument_isin"] == isin][["dt_date", "last_price_value"]]
    ph = ph.set_index("dt_date").sort_index()
    # Reindex till all_dates och framåt-fyll
    series = ph.reindex(all_dates).ffill()["last_price_value"]
    price_lookup[isin] = series

# 3) Hämta initiala positioner per konto och instrument vid sim_date
#    positions_sim_int innehåller kolumner: customer_id, account_id, dt_date, instrument_isin, quantity, value_in_sek, ...
initial = positions_sim_int[positions_sim_int["dt_date"] == sim_date][
    ["account_id", "instrument_isin", "quantity"]
].rename(columns={"quantity": "initial_quantity"})

# 4) Beräkna daglig kvantitetsändring från transaktioner per konto
transactions_sim["qty_change"] = np.where(
    transactions_sim["transaction_type"] == "Buy",
    transactions_sim["quantity"],
    -transactions_sim["quantity"]
)
net_trans = (
    transactions_sim[["account_id", "dt_date", "instrument_isin", "qty_change"]]
    .groupby(["account_id", "dt_date", "instrument_isin"], as_index=False)
    .sum()
    .rename(columns={"qty_change": "daily_change"})
)

# 5) Identifiera alla konto×instrument-kombinationer som behöver beräknas
acct_inits = initial[["account_id", "instrument_isin"]].drop_duplicates()
acct_trans = transactions_sim[["account_id", "instrument_isin"]].drop_duplicates()
pairs = pd.concat([acct_inits, acct_trans], ignore_index=True).drop_duplicates()

total_pairs = len(pairs)
pair_counter = 0

# 6) Lista som samlar historikrader
records = []

# 7) Iterera över varje konto×instrument-kombination
for _, row in pairs.iterrows():
    account = row["account_id"]
    isin    = row["instrument_isin"]
    pair_counter += 1

    # 7.1) Hämta initial kvantitet (eller 0 om saknas)
    q_init_series = initial[
        (initial["account_id"] == account) &
        (initial["instrument_isin"] == isin)
    ]["initial_quantity"]
    current_qty = float(q_init_series.iloc[0]) if not q_init_series.empty else 0.0

    # 7.2) Filtrera nettopåverkan för denna kombination (datum → change)
    nt = net_trans[
        (net_trans["account_id"] == account) &
        (net_trans["instrument_isin"] == isin)
    ][["dt_date", "daily_change"]]
    change_dict = dict(zip(nt["dt_date"], nt["daily_change"]))

    # 7.3) Stega dag för dag
    for date in all_dates:
        if date == start_date:
            qty = current_qty
        else:
            delta = change_dict.get(date, 0)
            current_qty = current_qty + delta
            qty = current_qty

        # Hämta pris (om ISIN saknas i price_lookup, pris=NaN → värde=0)
        if isin in price_lookup:
            price = price_lookup[isin].get(date, np.nan)
        else:
            price = np.nan

        val = qty * price if not np.isnan(price) else 0.0

        records.append({
            "account_id":      account,
            "instrument_isin": isin,
            "dt_date":         date,
            "quantity":        qty,
            "value":           val
        })

    # 7.4) Printa progress var 1000:e eller sista kombinationen
    if pair_counter % 500 == 0 or pair_counter == total_pairs:
        print(f"Uppdaterat {pair_counter}/{total_pairs} konto×instrument-positioner")

# 8) Konvertera records till DataFrame
positions_hist = pd.DataFrame(records)

# 9) Lägg till customer_id genom att slå in från accounts_sim
positions_hist = positions_hist.merge(
    accounts_sim[["account_id", "customer_id"]].drop_duplicates(),
    on="account_id",
    how="left"
)

# 10) Visa exempelrader
print("\nExempel på historiska positioner (första 20 rader):")
print(positions_hist.head(20))

# ===============================================================
# 1) Aggregera positionens värde per konto och datum (positions_agg)
#    (här borde positions_agg redan vara definierad, annars generera den först)
# ===============================================================
print("1/4: Aggregera positionens värde per konto och datum…")
positions_agg = (
    positions_hist
    .groupby(["account_id", "dt_date"], as_index=False)["value"]
    .sum()
    .rename(columns={"value": "position_value"})
)
print(f"   → Antal rader i positions_agg: {len(positions_agg)}\n")

# ===============================================================
# 2) Bygg daglig cash-historik för varje konto (accounts_hist)
#    Om du redan har en historiserad accounts_hist, hoppa direkt till steg 3.
# ===============================================================
print("2/4: Skapar cash-historik per konto dag för dag…")

# 2.a) Beräkna nettopåverkan på cash per konto/datum från transactions_sim
transactions_sim["net_cash_change"] = np.where(
    transactions_sim["transaction_type"] == "Sell",
    transactions_sim["amount_in_sek"] - transactions_sim["commission_in_sek"],
    -(transactions_sim["amount_in_sek"] + transactions_sim["commission_in_sek"])
)
net_changes = (
    transactions_sim
    .groupby(["account_id", "dt_date"], as_index=False)["net_cash_change"]
    .sum()
    .rename(columns={"net_cash_change": "net_change"})
)

# 2.b) Skapa datumintervall
start_date   = sim_date           # samma sim_date som tidigare
end_date     = pd.to_datetime("2025-06-03")
all_dates    = pd.date_range(start_date, end_date, freq="D")

# 2.c) Skapa MultiIndex för alla kombinationer: account_id × dt_date
account_ids  = accounts_sim["account_id"].unique()
idx_accounts = pd.MultiIndex.from_product(
    [account_ids, all_dates],
    names=["account_id", "dt_date"]
)
accounts_hist = pd.DataFrame(index=idx_accounts).reset_index()

# 2.d) Slå in initiala cash_balance för varje konto just på sim_date
#     (kontrollera att i 'accounts_sim' finns kolumnen 'cash_balance' på dt_date=sim_date)
initial_cash = accounts_sim[["account_id", "dt_date", "cash_balance"]].copy()
#      Här byter vi namn eftersom vi bara vill slå in just initialvärdet
initial_cash = initial_cash.rename(columns={"cash_balance": "cash_initial"})
accounts_hist = accounts_hist.merge(
    initial_cash,
    on=["account_id", "dt_date"],
    how="left"
)
#      Skapa kolumnen 'cash_balance' och sätt initial där sim_date; övriga dagar NaN
accounts_hist["cash_balance"] = accounts_hist["cash_initial"]
accounts_hist.drop(columns=["cash_initial"], inplace=True)

# 2.e) Slå in nettopåverkan (net_change) per konto och dag, fyll 0 om ingen transaktion
accounts_hist = accounts_hist.merge(
    net_changes,
    on=["account_id", "dt_date"],
    how="left"
).fillna({"net_change": 0})

# 2.f) Sortera så att vi kan ackumulera per konto
accounts_hist = accounts_hist.sort_values(["account_id", "dt_date"]).reset_index(drop=True)

# 2.g) Ackumulera 'cash_balance' dag för dag för varje konto
def accumulate_cash(group):
    current = 0.0
    for idx, row in group.iterrows():
        if pd.notna(row["cash_balance"]):
            # Om det finns ett initialt värde (alltså på sim_date): använd det
            current = row["cash_balance"]
        else:
            # Annars: ärva gårdagens värde + dagens nettoförändring
            current = current + row["net_change"]
        group.at[idx, "cash_balance"] = current
    return group

accounts_hist = accounts_hist.groupby("account_id", group_keys=False).apply(accumulate_cash)
accounts_hist.drop(columns=["net_change"], inplace=True)

print(f"   → Cash-historik skapad: {len(accounts_hist)} rader\n")

# ===============================================================
# 3) Slå ihop position_value med cash_balance (ska ge dagligt totalvärde)
# ===============================================================
print("3/4: Slår ihop position_value med cash_balance …")
accounts_hist = accounts_hist.merge(
    positions_agg,
    on=["account_id", "dt_date"],
    how="left"
).fillna({"position_value": 0.0})
print(f"   → Efter merge: {len(accounts_hist)} rader\n")

# ===============================================================
# 4) Beräkna total_account_value = cash_balance + position_value
# ===============================================================
print("4/4: Beräknar total_account_value …")
accounts_hist["total_account_value"] = accounts_hist["cash_balance"] + accounts_hist["position_value"]

# Visa exempel på de första 20 raderna
print("\nExempel på accounts_hist (första 20 rader):")
print(accounts_hist.head(20))

# ===============================================================
# 5) Bygg daglig historik för customers baserat på accounts_hist
# ===============================================================

import pandas as pd

# 5.1) Se till att accounts_hist och accounts_sim finns
#      accounts_hist: account_id | dt_date | cash_balance | position_value | total_account_value
#      accounts_sim:   account_id | customer_id | … (statisk info)

print("5/5: Bygger daglig historik för customers…")

# 5.2) Slå in customer_id i accounts_hist
accounts_hist = accounts_hist.merge(
    accounts_sim[["account_id", "customer_id"]].drop_duplicates(),
    on="account_id",
    how="left"
)

# 5.3) Gruppera per customer_id och dt_date, summera cash och positioner
customer_hist = (
    accounts_hist
    .groupby(["customer_id", "dt_date"], as_index=False)
    .agg({
        "cash_balance":        "sum",
        "position_value":      "sum",
        "total_account_value": "sum"
    })
    .rename(columns={
        "cash_balance":        "total_cash_balance",
        "position_value":      "total_position_value",
        "total_account_value": "total_customer_value"
    })
)

# 5.4) Visa exempelrader för kontroll
print("\nExempel på customer_hist (första 20 rader):")
print(customer_hist.head(20))

# ===============================================================
# 6) Spara samtliga tabeller i en SQLite‐databas
# ===============================================================


# 6.1) Namn på SQLite‐filen
db_filename = "simulation.db"

# 6.2) Skapa (eller öppna) databasen
conn = sqlite3.connect(db_filename)

# 6.3) Skriv varje DataFrame som en tabell med chunksize
customers_sim.to_sql("customers_sim", conn, index=False, if_exists="replace", chunksize=1000)
accounts_sim.to_sql("accounts_sim", conn, index=False, if_exists="replace", chunksize=1000)
positions_sim_int.to_sql("positions_sim_int", conn, index=False, if_exists="replace", chunksize=1000)
transactions_sim.to_sql("transactions_sim", conn, index=False, if_exists="replace", chunksize=1000)
positions_hist.to_sql("positions_hist", conn, index=False, if_exists="replace", chunksize=1000)
accounts_hist.to_sql("accounts_hist", conn, index=False, if_exists="replace", chunksize=1000)
customer_hist.to_sql("customer_hist", conn, index=False, if_exists="replace", chunksize=1000)

# 6.4) Stäng anslutningen
conn.close()

print(f"   → Alla tabeller har skrivits till SQLite‐databasen '{db_filename}'.")

# 6.2) Skapa (eller öppna) databasen
conn = sqlite3.connect(db_filename)

# 6.3) Skriv varje DataFrame som en tabell med chunksize
customers_sim.to_sql("customers_sim", conn, index=False, if_exists="replace", chunksize=1000)
accounts_sim.to_sql("accounts_sim", conn, index=False, if_exists="replace", chunksize=1000)
positions_sim_int.to_sql("positions_sim_int", conn, index=False, if_exists="replace", chunksize=1000)
transactions_sim.to_sql("transactions_sim", conn, index=False, if_exists="replace", chunksize=1000)
positions_hist.to_sql("positions_hist", conn, index=False, if_exists="replace", chunksize=1000)
accounts_hist.to_sql("accounts_hist", conn, index=False, if_exists="replace", chunksize=1000)
customer_hist.to_sql("customer_hist", conn, index=False, if_exists="replace", chunksize=1000)

# 6.4) Stäng anslutningen
conn.close()

print(f"   → Alla tabeller har skrivits till SQLite‐databasen '{db_filename}'.")


