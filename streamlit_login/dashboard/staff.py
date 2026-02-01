import streamlit as st
import sqlite3
import pandas as pd

conn = sqlite3.connect("sales.db", check_same_thread=False)

def show_staff(business_name, business_type):


    month = st.selectbox("Select Month",["2026-01", "2026-02", "2026-03"])

    if st.sidebar.button("🚪 Logout"):
            st.session_state.page = "login"
            st.session_state.jwt = None
            st.session_state.user = None
            st.rerun()

    df = pd.read_sql(
        """
        SELECT product, sale
        FROM sales_records
        WHERE business_name = ? AND month = ?
        """,
        conn,
        params=(business_name, month)
    )

    st.subheader("📋 Monthly Sales Data")
    df.insert(0, "S.No", range(1, len(df) + 1))
    st.dataframe(df)
