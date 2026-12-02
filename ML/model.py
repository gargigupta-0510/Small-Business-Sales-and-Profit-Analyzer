'''
import pandas as pd
import numpy as np
import pickle
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression


#-------CONFIG-------
DATA_PATH = r"C:/Users/Anshika Gupta/OneDrive/Documents/Gargi python/Small-Business-Sales-and-Profit-Analyzer/data/transactions.csv"
MODEL_PATH = "model.pkl"
USD_to_INR = 91.59


#-------LOAD DATA-------
df = pd.read_csv(DATA_PATH)
print("Initial Shape:", df.shape)


#-------DATA CLEANING-------

#drop columns
cols_drop = ['TransactionID', 'Is_Paday', 'Is_Weekend', 'YearMonth']
df.drop(columns=cols_drop, inplace=True, errors='ignore')
print("Shape after cleaning:", df.shape)

#remove duplicate rows
df.drop_duplicates(inplace=True)

#handle missing values
df.dropna(inplace=True)

#convert date to datetime
df["Date"] = pd.to_datetime(df["Date"], errors='coerce')
df.dropna(subset=["Date"], inplace=True)

#convert numeric columns safely
numeric_cols = ["Quantity", "Price"]
for col in numeric_cols:
    df[col] = pd.to_numeric(df[col], errors='coerce')

df.dropna(subset=numeric_cols, inplace=True)

#remove invalid value
df = df[(df["Quantity"] > 0) & (df["Price"] > 0)]

#standardize product names
df["Product"] = df["Product"].str.strip().str.title()

print("Shape after cleaning:", df.shape)


#----------FEATURE ENGINEER-------

#convert usd to inr
df["Price_INR"] = df["Price"] * USD_to_INR

#sales, cost, profit
df["Sales"] = df["Quantity"] * df["Price_INR"]
df["Cost"] = df["Sales"] * 0.70
df["Profit"] = df["Sales"] - df["Cost"]

#date features
df["Day"] = df["Date"].dt.day
df["Month"] = df["Date"].dt.month
df["Year"] = df["Date"].dt.year

#product price list
product_price_list = (df.groupby("Product")["Price_INR"].mean().round(2))
product_cost_list = (df.groupby("Product")["Price_INR"].mean().mul(0.70).round(2))
print(product_price_list)
print(product_cost_list)


# -------------MODEL TRAINING-------------

X = df[["Quantity", "Price_INR", "Day", "Month"]]
y = df["Profit"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

model = LinearRegression()
model.fit(X_train, y_train)

print("\nModel trained successfully ✅")



# -------------SAVE MODEL-------------------
with open(MODEL_PATH, "wb") as f:
    pickle.dump(model, f)

print(f"Model saved at {MODEL_PATH}")

'''



"""
RetailRadar - ML Module
=======================
Drop-in replacement for ML/model.py.

What it does
  1. Loads + cleans the transactions dataset
  2. Engineers Sales / Cost / Profit features
  3. Trains and COMPARES four regression models (with MAE, RMSE, R2, CV score)
  4. Saves the best model as model.pkl  (same file + same input columns that
     dashboard/owner.py already uses, so owner.py needs NO change)
  5. Saves the comparison table and graphs to ML/ml_outputs/

Run (from the project root or the ML folder):
    python ML/model.py
"""

import os
import time
import pickle
import numpy as np
import pandas as pd

from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# ------------------------------------------------------------------ CONFIG
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "..", "data", "transactions.csv")
MODEL_PATH = os.path.join(BASE_DIR, "model.pkl")
OUT_DIR = os.path.join(BASE_DIR, "ml_outputs")
os.makedirs(OUT_DIR, exist_ok=True)

USD_TO_INR = 91.59
# The dataset has selling price only (no purchase cost), so cost is ASSUMED
# to be 70% of the selling price, i.e. a 30% gross margin.
COST_RATIO = 0.70
RANDOM_STATE = 42

FEATURES = ["Quantity", "Price_INR", "Day", "Month"]   # must match owner.py
TARGET = "Profit"


# ------------------------------------------------------------ 1. LOAD DATA
print("=" * 60)
print(" RETAILRADAR - MODEL TRAINING & EVALUATION")
print("=" * 60)

df = pd.read_csv(DATA_PATH)
print(f"\n[1] Loaded dataset            : {df.shape[0]:,} rows, {df.shape[1]} columns")


# --------------------------------------------------------- 2. CLEAN DATA
rows_before = len(df)
# Remove duplicates BEFORE dropping TransactionID, otherwise genuine repeat
# sales (same product, qty and price in different transactions) get deleted.
df.drop_duplicates(inplace=True)
df.drop(columns=["TransactionID", "Is_Payday", "Is_Weekend", "YearMonth"],
        inplace=True, errors="ignore")
df.dropna(inplace=True)

df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
df.dropna(subset=["Date"], inplace=True)

for col in ["Quantity", "Price"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")
df.dropna(subset=["Quantity", "Price"], inplace=True)

df = df[(df["Quantity"] > 0) & (df["Price"] > 0)]
df["Product"] = df["Product"].str.strip().str.title()
print(f"[2] After cleaning            : {len(df):,} rows "
      f"({rows_before - len(df):,} removed)")


# ------------------------------------------------- 3. FEATURE ENGINEERING
df["Price_INR"] = df["Price"] * USD_TO_INR
df["Sales"] = df["Quantity"] * df["Price_INR"]
df["Cost"] = df["Sales"] * COST_RATIO
df["Profit"] = df["Sales"] - df["Cost"]
df["Day"] = df["Date"].dt.day
df["Month"] = df["Date"].dt.month
df["Year"] = df["Date"].dt.year
print(f"[3] Features engineered       : {FEATURES} -> {TARGET}")
print(f"    Assumed cost ratio        : {COST_RATIO:.0%} of selling price")


# ----------------------------------------------------- 4. TRAIN / TEST SPLIT
X = df[FEATURES]
y = df[TARGET]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=RANDOM_STATE)
print(f"[4] Train / Test split (80:20): {len(X_train):,} / {len(X_test):,}")


# ------------------------------------------------- 5. COMPARE FOUR MODELS
# NOTE: tree models cannot predict outside the range they were trained on.
# owner.py can pass larger quantities/prices than the dataset contains, so
# the interaction (polynomial) regression - which extrapolates smoothly like
# the original Linear Regression - is included and usually wins.
models = {
    "Linear Regression (baseline)": LinearRegression(),
    "Linear Regression + Interaction Terms": make_pipeline(
        PolynomialFeatures(degree=2, interaction_only=True, include_bias=False),
        LinearRegression()),
    "Random Forest": RandomForestRegressor(
        n_estimators=60, max_depth=12, n_jobs=-1, random_state=RANDOM_STATE),
    "Gradient Boosting": HistGradientBoostingRegressor(
        max_iter=150, random_state=RANDOM_STATE),
}

print("\n[5] Training and evaluating models ...")
results, fitted = [], {}
# use a sample for cross-validation so it stays fast
cv_idx = X_train.sample(n=min(60000, len(X_train)), random_state=RANDOM_STATE).index

for name, mdl in models.items():
    t0 = time.time()
    mdl.fit(X_train, y_train)
    train_time = time.time() - t0

    pred = mdl.predict(X_test)
    cv_r2 = cross_val_score(mdl, X_train.loc[cv_idx], y_train.loc[cv_idx],
                            cv=3, scoring="r2", n_jobs=1).mean()
    results.append({
        "Model": name,
        "MAE (Rs)": round(mean_absolute_error(y_test, pred), 3),
        "RMSE (Rs)": round(float(np.sqrt(mean_squared_error(y_test, pred))), 3),
        "R2 Score": round(r2_score(y_test, pred), 4),
        "CV R2 (3-fold)": round(cv_r2, 4),
        "Train Time (s)": round(train_time, 2),
    })
    fitted[name] = mdl

res_df = pd.DataFrame(results)
print("\n" + res_df.to_string(index=False))
res_df.to_csv(os.path.join(OUT_DIR, "model_comparison.csv"), index=False)


# ------------------------------------------------------- 6. PICK + SAVE BEST
best_row = res_df.sort_values(["RMSE (Rs)", "Train Time (s)"]).iloc[0]
best_name = best_row["Model"]
best_model = fitted[best_name]
print(f"\n[6] Best model (lowest RMSE)  : {best_name}")
print(f"    R2 = {best_row['R2 Score']}, MAE = Rs {best_row['MAE (Rs)']}, "
      f"RMSE = Rs {best_row['RMSE (Rs)']}")

with open(MODEL_PATH, "wb") as f:
    pickle.dump(best_model, f)
print(f"    Saved -> {MODEL_PATH}")

# quick sanity check: exactly how owner.py calls the model
sample_input = pd.DataFrame([{"Quantity": 3, "Price_INR": 250.0, "Day": 15, "Month": 6}])
print(f"    owner.py-style test predict: Rs {best_model.predict(sample_input)[0]:.2f}  "
      f"(expected approx Rs {3 * 250.0 * (1 - COST_RATIO):.2f})")


# ------------------------------------------------------------- 7. GRAPHS
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # (a) model comparison
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.barh(res_df["Model"], res_df["RMSE (Rs)"], color="#028090")
    ax.set_xlabel("RMSE (Rs) - lower is better")
    ax.set_title("Model Comparison")
    for i, v in enumerate(res_df["RMSE (Rs)"]):
        ax.text(v, i, f" {v}", va="center", fontsize=9)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "model_comparison.png"), dpi=200)
    plt.close()

    # (b) actual vs predicted (best model)
    idx = X_test.sample(n=min(3000, len(X_test)), random_state=1).index
    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    ax.scatter(y_test.loc[idx], best_model.predict(X_test.loc[idx]),
               s=6, alpha=0.4, color="#00A896")
    lim = [0, float(y_test.loc[idx].max())]
    ax.plot(lim, lim, "r--", lw=1)
    ax.set_xlabel("Actual Profit (Rs)")
    ax.set_ylabel("Predicted Profit (Rs)")
    ax.set_title(f"Actual vs Predicted - {best_name}", fontsize=10)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "actual_vs_predicted.png"), dpi=200)
    plt.close()

    print(f"\n[7] Graphs saved to {OUT_DIR}")
except ImportError:
    print("\n[7] matplotlib not installed - skipped graphs (pip install matplotlib)")

print("\nDone.")