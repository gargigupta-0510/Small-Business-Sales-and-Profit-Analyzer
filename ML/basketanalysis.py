"""
RetailRadar - Market Basket Analysis ("Frequently Bought Together")
===================================================================
Finds which products customers tend to buy in the same transaction,
using association-rule metrics (support, confidence, lift).
Pure pandas/numpy - no extra library needed.

Run:  python ML/basket_analysis.py
Output: ML/ml_outputs/basket_rules.csv
"""

import os
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "..", "data", "transactions.csv")
OUT_DIR = os.path.join(BASE_DIR, "ml_outputs")
os.makedirs(OUT_DIR, exist_ok=True)

MIN_SUPPORT = 0.01      # pair must appear in at least 1% of baskets
MIN_LIFT = 1.0          # lift > 1 means bought together MORE than by chance

df = pd.read_csv(DATA_PATH, usecols=["TransactionID", "Product"])
df["Product"] = df["Product"].str.strip().str.title()

# basket x product matrix (1 = product present in that transaction)
basket = (pd.crosstab(df["TransactionID"], df["Product"]) > 0).astype(int)
n_baskets = len(basket)
print(f"Baskets analysed: {n_baskets:,}   Products: {basket.shape[1]}")

B = basket.values
co = B.T @ B                                  # co-occurrence counts
item_count = np.diag(co).astype(float)
products = list(basket.columns)

rows = []
for i, a in enumerate(products):
    for j, b in enumerate(products):
        if i == j:
            continue
        support = co[i, j] / n_baskets
        if support < MIN_SUPPORT:
            continue
        confidence = co[i, j] / item_count[i]            # P(b | a)
        lift = confidence / (item_count[j] / n_baskets)  # vs. chance
        if lift >= MIN_LIFT:
            rows.append({"If customer buys": a, "They also buy": b,
                         "Support (%)": round(support * 100, 2),
                         "Confidence (%)": round(confidence * 100, 2),
                         "Lift": round(lift, 2)})

rules = (pd.DataFrame(rows)
           .sort_values(["Lift", "Confidence (%)"], ascending=False)
           .reset_index(drop=True))
rules.to_csv(os.path.join(OUT_DIR, "basket_rules.csv"), index=False)

print(f"\nRules found (support >= {MIN_SUPPORT:.0%}, lift >= {MIN_LIFT}): {len(rules)}")
print("\nTop 10 'frequently bought together' rules:\n")
print(rules.head(10).to_string(index=False))