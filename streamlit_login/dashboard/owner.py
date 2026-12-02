import streamlit as st
import sqlite3
import pandas as pd
import pickle
import os
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import pagesizes
from dashboard.ml_insights import show_ml_insights
from io import BytesIO



#-------------------------------------------------------------------------------------------------

# ---------------- DATABASE CONNECTION ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "..", "sales.db")

conn = sqlite3.connect(DB_PATH, check_same_thread=False)

def show_owner(business_name, business_type):

    #month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03"])

    menu = st.sidebar.radio(
        "Navigation",
        ["Dashboard", "Transaction History", "Expense History", "Sales Prediction", "ML Insights", "Report"]
    )

    st.sidebar.divider()

    if st.sidebar.button("🚪 Logout"):
            st.session_state.page = "login"
            st.session_state.jwt = None
            st.session_state.user = None
            st.rerun()

    #---------------- DASHBOARD ----------------
    if menu == "Dashboard":

        st.subheader("Owner Email Configuration")

        owner_email = st.text_input("Enter Owner Email")

        if st.button("Save Email"):
            conn.execute("""
                INSERT INTO owners (business_name, owner_name, email)
                VALUES (?, ?, ?)
                ON CONFLICT(business_name)
                DO UPDATE SET email=excluded.email
            """, (business_name, st.session_state.user["username"], owner_email))
            conn.commit()
            st.success("Owner email saved successfully!")


        month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"])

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

        month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"])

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

        month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"])
        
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
    elif menu == "Sales Prediction":
        
        MODEL_PATH = r"C:/Users/Anshika Gupta/OneDrive\Documents/Gargi python/Small-Business-Sales-and-Profit-Analyzer/ML/model.pkl"
        DATA_PATH = r"C:/Users/Anshika Gupta/OneDrive/Documents/Gargi python/Small-Business-Sales-and-Profit-Analyzer/data/transactions.csv"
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


    #ML Insights
    elif menu == "ML Insights":
        show_ml_insights()


    #report generation
    elif menu == "Report":
        st.subheader("📑 Generate Monthly Report")
        month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03"])

        df = pd.read_sql(
            """
            SELECT id, product, quantity, cost, sale
            FROM sales_records
            WHERE business_name = ? AND month = ?
            """,
            conn,
            params=(business_name, month)
        )

        expense_df = pd.read_sql(
            """
            SELECT id, category, amount, created_at
            FROM expenses_records
            WHERE business_name = ? AND month = ?
            """,
            conn,
            params=(business_name, month)
        )

        df["gross_profit"] = df["sale"]*df["quantity"] - df["cost"]*df["quantity"]

        total_sales = (df["sale"] * df["quantity"]).sum()
        total_profit = df["gross_profit"].sum()
        total_expenses = expense_df["amount"].sum()
        net_profit = total_profit - total_expenses

        # Create summary dataframe
        report_df = pd.DataFrame({
            "Metric": ["Total Sales", "Gross Profit", "Total Expenses", "Net Profit"],
            "Amount": [
                round(total_sales, 2),
                round(total_profit, 2),
                round(total_expenses, 2),
                round(net_profit, 2)
            ]
        })

        # Combine into one CSV file (multi-section)
        from io import StringIO

        csv_buffer = StringIO()

        csv_buffer.write(f"{business_name} - Monthly Report ({month})\n\n")

        csv_buffer.write("SUMMARY\n")
        report_df.to_csv(csv_buffer, index=False)

        csv_buffer.write("\n\nSALES DATA\n")
        df.to_csv(csv_buffer, index=False)

        csv_buffer.write("\n\nEXPENSE DATA\n")
        expense_df.to_csv(csv_buffer, index=False)

        # ---------------- CSV DOWNLOAD ----------------  
        # csv = report_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="📥 Download Report as CSV",
            data=csv_buffer.getvalue(),
            file_name=f"{business_name}_{month}_report.csv",
            mime="text/csv"
        )

        # ---------------- PDF GENERATION ----------------

        def generate_pdf():

            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=pagesizes.A4)
            elements = []
            styles = getSampleStyleSheet()

            # -------- TITLE --------
            elements.append(Paragraph(
                f"{business_name} - Monthly Report ({month})",
                styles["Title"]
            ))
            elements.append(Spacer(1, 20))

            # -------- SUMMARY --------
            elements.append(Paragraph("Summary", styles["Heading2"]))
            elements.append(Spacer(1, 10))

            summary_data = [report_df.columns.tolist()] + report_df.values.tolist()

            summary_table = Table(summary_data)
            summary_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("GRID", (0, 0), (-1, -1), 1, colors.black),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ]))

            elements.append(summary_table)
            elements.append(PageBreak())

            # -------- SALES TABLE --------
            elements.append(Paragraph("Sales Data", styles["Heading2"]))
            elements.append(Spacer(1, 10))

            sales_data = [df.columns.tolist()] + df.values.tolist()
            sales_table = Table(sales_data, repeatRows=1)
            sales_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ]))

            elements.append(sales_table)
            elements.append(PageBreak())

            # -------- EXPENSE TABLE --------
            elements.append(Paragraph("Expense Data", styles["Heading2"]))
            elements.append(Spacer(1, 10))

            expense_data = [expense_df.columns.tolist()] + expense_df.values.tolist()
            expense_table = Table(expense_data, repeatRows=1)
            expense_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgreen),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ]))

            elements.append(expense_table)

            doc.build(elements)
            buffer.seek(0)
            return buffer


        pdf_file = generate_pdf()

        st.download_button(
            label="📄 Download Full Report (PDF)",
            data=pdf_file,
            file_name=f"{business_name}_{month}_full_report.pdf",
            mime="application/pdf"
        )