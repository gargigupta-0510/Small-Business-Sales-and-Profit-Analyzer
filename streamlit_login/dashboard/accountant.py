import streamlit as st
import sqlite3
import pandas as pd

conn = sqlite3.connect("sales.db", check_same_thread=False)

def show_accountant(business_name, business_type):


    month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03"])

    # ---------------- VIEW RECORDS ----------------
    df = pd.read_sql(
        """
        SELECT id, product, cost, sale
        FROM sales_records
        WHERE business_name = ? AND month = ?
        """,
        conn,
        params=(business_name, month)
    )

    st.subheader("📋 Sales Records")
    df.insert(0, "S.No", range(1, len(df) + 1))
    st.dataframe(df)

    # ---------------- ADD RECORD ----------------
    st.subheader("➕ Add New Record")

    with st.form("add_record"):
        product = st.text_input("Product")
        cost = st.number_input("Cost", min_value=0.0)
        sale = st.number_input("Sale", min_value=0.0)
        submit = st.form_submit_button("Add Record")

        if submit:
            conn.execute(
                """
                INSERT INTO sales_records
                (business_name, business_type, month, product, cost, sale)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (business_name, business_type, month, product, cost, sale)
            )

            conn.execute(
                """
                INSERT INTO transactions_log
                (business_name, action, product, month, performed_by)
                VALUES (?, 'ADD', ?, ?, ?)
                """,
                (business_name, product, month, st.session_state.user["username"])
            )

            conn.commit()
            st.success("Record added successfully")
            st.rerun()

    # ---------------- DELETE RECORD ----------------
    st.subheader("❌ Delete Record")

    if not df.empty:
        record_id = st.selectbox("Select Record ID", df["id"])
        if st.button("Delete"):
            conn.execute(
                "DELETE FROM sales_records WHERE id = ?",
                (record_id,)
            )

            conn.execute(
                """
                INSERT INTO transactions_log
                (business_name, action, product, month, performed_by)
                VALUES (?, 'DELETE', 'Record ID ' || ?, ?, ?)
                """,
                (business_name, record_id, month, st.session_state.user["username"])
            )

            conn.commit()
            st.success("Record deleted")
            st.rerun()

    # ---------------- SUMMARY ----------------
    if not df.empty:
        df["profit"] = df["sale"] - df["cost"]

        st.subheader("Summary")
        st.metric("Total Sales", df["sale"].sum())
        st.metric("Total Cost", df["cost"].sum())
        st.metric("Total Profit", df["profit"].sum())

        st.subheader("📈 Graphs")
        st.bar_chart(df.set_index("product")[["sale", "cost"]])
        st.line_chart(df.set_index("product")["profit"])
