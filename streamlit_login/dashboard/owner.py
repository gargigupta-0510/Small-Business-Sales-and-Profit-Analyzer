import streamlit as st
import sqlite3
import pandas as pd

conn = sqlite3.connect("sales.db", check_same_thread=False)

def show_owner(business_name, business_type):


    month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03"])

    df = pd.read_sql(
        """
        SELECT product, cost, sale
        FROM sales_records
        WHERE business_name = ? AND month = ?
        """,
        conn,
        params=(business_name, month)
    )

    if not df.empty:
        df["profit"] = df["sale"] - df["cost"]

        st.metric("Total Sales", df["sale"].sum())
        st.metric("Total Profit", df["profit"].sum())

        st.subheader("Sales vs Cost")
        st.bar_chart(df.set_index("product")[["sale", "cost"]])

        st.subheader("Profit Trend")
        st.line_chart(df.set_index("product")["profit"])

    # ---------------- TRANSACTION HISTORY ----------------
    if st.button("📜 Transaction History"):
        logs = pd.read_sql(
            """
            SELECT action, product, month, performed_by, timestamp
            FROM transactions_log
            WHERE business_name = ? and month=?
            ORDER BY timestamp DESC
            """,
            conn,
            params=(business_name, month)
        )

        st.subheader("🧾 Transaction History")
        st.dataframe(logs)
