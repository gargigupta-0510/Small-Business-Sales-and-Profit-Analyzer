import pandas as pd
import numpy as np
import pickle
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression


#-------CONFIG-------
DATA_PATH = r"C:\Users\lenovo\OneDrive\Documents\Gargi\python\Small-business-sales-profit\data\transactions.csv"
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


'''
# -------------SAVE MODEL-------------------
with open(MODEL_PATH, "wb") as f:
    pickle.dump(model, f)

print(f"Model saved at {MODEL_PATH}")

'''