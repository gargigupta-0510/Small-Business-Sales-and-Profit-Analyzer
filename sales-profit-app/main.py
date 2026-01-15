import streamlit as st
import pandas as pd
st.title("Sales and Profit Calculator")
uploaded_file = st.file_uploader("Upload your CSV file (must contain cost and sales columns)",type=["csv"])
if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file)
        # Normalize column names
        df.columns = df.columns.str.lower()
        if "cost" not in df.columns or "sale" not in df.columns:
            st.error("CSV must contain 'cost' and 'sale' columns")
        else:
            # Calculate profit
            df["profit"] = df["sale"] - df["cost"]
            st.subheader("Product Data")
            st.dataframe(df)
            total_sale = df["sale"].sum()
            total_cost = df["cost"].sum()
            total_profit = df["profit"].sum()

            st.markdown("### Summary")
            col1, col2, col3 = st.columns(3)

            col1.metric("Total Sale", f"₹ {total_sale:,.2f}")
            col2.metric("Total Cost", f"₹ {total_cost:,.2f}")
            col3.metric("Total Profit", f"₹ {total_profit:,.2f}")

    except Exception as e:
        st.error(f"Error reading file: {e}")
else:
    st.info("Please upload a CSV file to continue.")

