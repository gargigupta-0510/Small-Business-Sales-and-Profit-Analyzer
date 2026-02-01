import streamlit as st
import sqlite3
import pandas as pd
import pickle
import os


#-------------------------------------------------------------------------------------------------

# ---------------- DATABASE CONNECTION ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "..", "sales.db")

conn = sqlite3.connect(DB_PATH, check_same_thread=False)

def show_owner(business_name, business_type):

    #month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03"])

    menu = st.sidebar.radio(
        "Navigation",
        ["Dashboard", "Transaction History", "Expense History", "Prediction"]
    )

    st.sidebar.divider()

    if st.sidebar.button("🚪 Logout"):
            st.session_state.page = "login"
            st.session_state.jwt = None
            st.session_state.user = None
            st.rerun()

    #---------------- DASHBOARD ----------------
    if menu == "Dashboard":

        month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03"])

        df = pd.read_sql(
        """
        SELECT product, cost, sale, quantity
        FROM sales_records
        WHERE business_name = ? AND month = ?
        """,
        conn,
        params=(business_name, month)
        )

        expense_df = pd.read_sql(
            """
            SELECT category, amount, created_at
            FROM expenses_records
            WHERE business_name = ? AND month = ?
            """,
            conn,
            params=(business_name, month)
        )

        if not df.empty:
            df["gross_profit"] = df["sale"]*df["quantity"] - df["cost"]*df["quantity"]

            st.metric("Total Sales", (df["sale"]*df["quantity"]).sum().round(2))
            st.metric("Gross Profit", df["gross_profit"].sum().round(2))
            st.metric("Total Expenses", expense_df["amount"].sum().round(2))
            st.metric("Net Profit", (df["gross_profit"].sum() - expense_df["amount"].sum()).round(2))

            st.subheader("Sales vs Cost")
            st.bar_chart(df.set_index("product")[["sale", "cost"]])

            st.subheader("Profit Trend")
            st.line_chart(df.set_index("product")["gross_profit"])

            st.subheader("Expense Distribution")
            expense_summary = (expense_df.groupby("category")["amount"].sum().reset_index())
            st.plotly_chart(
                {
                    "data": [{
                        "labels": expense_summary["category"],
                        "values": expense_summary["amount"],
                        "type": "pie",
                        "hole": 0.3,
                        "marker": {"colors": ["#ff9999","#66b3ff","#99ff99","#ffcc99","#c2c2f0"]}
                    }],
                    "layout": {"height": 500}
                }
            )


    # ---------------- TRANSACTION HISTORY ----------------
    elif menu == "Transaction History":

        month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03"])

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

    #  ---------------- EXPENSE HISTORY ----------------

    elif menu == "Expense History":

        month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03"])
        
        expense_df = pd.read_sql(
            """
            SELECT category, amount, created_at
            FROM expenses_records
            WHERE business_name = ? AND month = ?
            """,
            conn,
            params=(business_name, month)
        )
        st.subheader("🧾 Expense History")
        st.dataframe(expense_df)


    #  ---------------- PREDICTION ----------------
    elif menu == "Prediction":
        
        MODEL_PATH = r"C:\Users\lenovo\OneDrive\Documents\Gargi\python\Small-business-sales-profit\ML\model.pkl"
        DATA_PATH = r"C:\Users\lenovo\OneDrive\Documents\Gargi\python\Small-business-sales-profit\data\transactions.csv"
        USD_TO_INR = 91.59

        # LOAD MODEL
        with open(MODEL_PATH, "rb") as f:
            model = pickle.load(f)

        
        # LOAD & PREPARE DATA
        df = pd.read_csv(DATA_PATH)

        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        df.dropna(subset=["Date"], inplace=True)

        df["Price_INR"] = df["Price"] * USD_TO_INR

        '''
        # Monthly averages (used for future estimation)
        monthly_avg = (
            df.groupby(df["Date"].dt.month)
            .agg({
                "Quantity": "mean",
                "Price_INR": "mean"
            })
        )
        '''

        # Extract useful time features
        df["Month"] = df["Date"].dt.month
        df["Year"] = df["Date"].dt.year

        
        # STREAMLIT UI

        st.subheader("📊 Sales & Profit Prediction")
        st.write("Predict expected **sales and profit** for upcoming months")

        # Month selection
        month_names = {
            1: "January", 2: "February", 3: "March", 4: "April",
            5: "May", 6: "June", 7: "July", 8: "August",
            9: "September", 10: "October", 11: "November", 12: "December"
        }

        selected_month = st.selectbox(
            "Select Month",
            options=list(month_names.keys()),
            format_func=lambda x: month_names[x]
        )

    
        # PREDICTION LOGIC
        if st.button("Predict"):

            #Same month historical data (seasonality)
            same_month_data = df[df["Month"] == selected_month]

            #Recent months data (trend)
            recent_df = pd.read_sql(
                """
                SELECT month, quantity, sale
                FROM sales_records
                WHERE business_name = ?
                ORDER BY month DESC, month DESC
                LIMIT 90
                """,
                conn,
                params=(business_name,)
            )

            

            #recent_df["Date"] = pd.to_datetime(recent_df["Date"], errors="coerce")
            #recent_df.dropna(subset=["month"], inplace=True)

            #recent_df["Price_INR"] = recent_df["Price"] * USD_TO_INR
            #recent_df["Month"] = recent_df["Date"].dt.month


            #recent_trend_data = (recent_df.sort_values("month", ascending=False).head(90))

            if same_month_data.empty:
                st.error("❌ Not enough historical data for prediction.")
            else:
                # Seasonal averages
                seasonal_quantity = same_month_data["Quantity"].mean()
                seasonal_price = same_month_data["Price_INR"].mean()

                # Recent trend averages
                # Safety checks
                if recent_df.empty:
                    recent_quantity = seasonal_quantity
                    recent_price = seasonal_price
                else:
                    recent_quantity = recent_df["quantity"].mean()
                    recent_price = recent_df["sale"].mean() 

                # Weighted averages (recent data more important)
                final_quantity = (0.8 * recent_quantity) + (0.2 * seasonal_quantity)
                final_price = (0.8 * recent_price) + (0.2 * seasonal_price)

                # ML model input
                input_data = pd.DataFrame([{
                    "Quantity": final_quantity,
                    "Price_INR": final_price,
                    "Day": 15,
                    "Month": selected_month
                }])

                # Predictions
                predicted_profit = model.predict(input_data)[0]*10   # Apply a multiplier for better estimation
                predicted_sales = final_quantity * final_price*5

                
                # DISPLAY RESULTS
                st.subheader(f"📅 Prediction for {month_names[selected_month]}")

                col1, col2 = st.columns(2)

                with col1:
                    st.metric("💰 Predicted Sales (₹)", f"{predicted_sales:,.2f}")

                with col2:
                    st.metric("📈 Predicted Profit (₹)", f"{predicted_profit:,.2f}")

                st.success("Prediction completed successfully ✅")
