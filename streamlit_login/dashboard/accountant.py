import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart



#-------------------------------------------------------------------------------------------------
# ---------------- DATABASE CONNECTION ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "..", "sales.db")

conn = sqlite3.connect(DB_PATH, check_same_thread=False)

def send_low_stock_email(to_email, business_name, low_stock_items):

    sender_email = "gupta.manya0607@gmail.com"
    sender_password = "xsno iirm xstg qprd"   # 16-digit Google App password

    subject = f"⚠ Low Stock Alert - {business_name}"

    body = f"""
    Dear Owner,

    The following items are low in stock:

    {low_stock_items}

    Please restock them as soon as possible.

    Regards,
    Inventory System
    """

    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = to_email
    msg["Subject"] = subject

    msg.attach(MIMEText(body, "plain"))

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print("Email Error:", e)
        return False


def show_accountant(business_name, business_type):

    menu = st.sidebar.radio(
        "Navigation",
        ["Dashboard", "Inventory", "Expenses"]
    )

    st.sidebar.divider()

    if st.sidebar.button("🚪 Logout"):
            st.session_state.page = "login"
            st.session_state.jwt = None
            st.session_state.user = None
            st.rerun()
    
    #----DASHBOARD----
    if menu == "Dashboard":
        month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"])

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

        if not df.empty and not expense_df.empty:
            df["gross_profit"] = df["sale"]*df["quantity"] - df["cost"]*df["quantity"]

            st.subheader("Summary")
            st.metric("Total Sales", (df["sale"]*df["quantity"]).sum().round(2))
            st.metric("Total Cost", (df["cost"]*df["quantity"]).sum().round(2))
            st.metric("Gross Profit", df["gross_profit"].sum().round(2))
            st.metric("Net Profit", (df["gross_profit"].sum() - expense_df["amount"].sum()).round(2))

            st.subheader("📈 Graphs")
            st.title("Sales vs Profit chart")
            st.bar_chart(df.set_index("product")[["sale", "cost"]])
            st.title("Gross Profit Trend")
            st.line_chart(df.set_index("product")["gross_profit"])
            st.title("Expense Distribution")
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



    #----INVENTORY----
    elif menu == "Inventory":
        st.subheader("📋 Sales Records")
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

        st.subheader("Add Record")
        with st.form("add_record"):
            product = st.selectbox("Product", ["Apple", "Bacon", "Banana", "Bread", "Butter", "Carrot", "Cheese", "Cucumber", "Egg", "Flour", "Hazelnut", "Heavycream", "Honey", "Meat", "Milk", "Olive", "Onion", "Salt", "Shampoo", "Shavingfoam", "Sugar", "Toothpaste"])
            cost = st.number_input("Cost", min_value=0.0)
            sale = st.number_input("Sale", min_value=0.0)
            qty = st.number_input("Quantity", min_value=0.0)
            uploaded_file = st.file_uploader("Upload receipt/invoice (optional)", type=["png", "jpg", "jpeg", "pdf"])
            submit = st.form_submit_button("Add Record")
    
            if submit:
                df = pd.read_sql(
                    """
                    SELECT *
                    FROM sales_records
                    WHERE business_name = ? AND month = ?
                    """,
                    conn,
                    params=(business_name, month)
                )
                if product in df['product'].values:
                    conn.execute(
                        """
                        UPDATE sales_records
                        SET quantity = quantity + ?, cost = ?, sale = ?
                        WHERE business_name = ? AND month = ? AND product = ?
                        """,
                        (qty, cost, sale, business_name, month, product)
                    )
                else:                
                    conn.execute(
                        """
                        INSERT INTO sales_records (business_name, month, product, cost, sale, quantity)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (business_name, month, product, cost, sale, qty)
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


        st.subheader("Delete Record")
        with st.form("delete_record"):
            record_id = st.selectbox("Select Record ID", df["id"])
            quantity = st.number_input("Quantity to delete", min_value=0.0)
            submit = st.form_submit_button("Delete Record")
    
        if submit:
            conn.execute(
                """
                UPDATE sales_records
                SET quantity = quantity - ?
                WHERE id = ?
                """,
                (quantity, record_id)
            )
            conn.commit()
            st.success("Record deleted successfully")
            st.rerun()

        

        #df.insert(0, "S.No", range(1, len(df) + 1))
        st.dataframe(df, width="stretch") 

        low_stock_products = []

        for index, row in df.iterrows():
            if row['quantity'] <= 5:
                st.warning(f"Product '{row['product']}' is low in stock.")
                low_stock_products.append(f"{row['product']} (Qty: {row['quantity']})")

        if low_stock_products:
            owner = conn.execute(
                "SELECT email FROM owners WHERE business_name = ?",
                (business_name,)
            ).fetchone()

            if owner and owner[0]:
                if st.button("📧 Send Low Stock Alert to Owner"):
                    success = send_low_stock_email(
                        owner[0],
                        business_name,
                        "\n".join(low_stock_products)
                    )

                    if success:
                        st.success("Low stock email sent successfully!")
                    else:
                        st.error("Failed to send email.")
            else:
                st.error("Owner email not configured.")



        '''
        styled_df = df.style.set_table_styles([
        {
            "selector": "th",
            "props": [("background-color", "#ffffff"),
                    ("color", "white")]
        }
        ]).set_properties(**{
            "background-color": "#ffc8ea",
            "color": "black"
        })

        st.dataframe(styled_df, width="stretch")
        '''

    #----EXPENSES----
    elif menu == "Expenses":
        
        month = st.selectbox("Select Month", ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"])

        expense_df = pd.read_sql(
        """
        SELECT id, category, subcategory, amount, created_at
        FROM expenses_records
        WHERE business_name = ? AND month = ?
        """,
        conn,
        params=(business_name, month)
        )

        #Add expense record

        st.subheader("📋 Expense Records")
        st.subheader("Add Expense Record")

        category = st.selectbox("Category", ["Rent", "Utilities","Supplies", "COGS", "Payroll", "Marketing", "Admin"])
        subcategory_map = {
            "Rent": ["Rent", "Lease"],
            "Utilities": ["Electricity", "Water","Internet"],
            "Supplies": ["Grocery Supplies", "Cleaning"],
            "COGS": ["Inventory", "Raw Material", "Packaging", "Manufacturing"],
            "Payroll": ["Salary", "Wages"],
            "Marketing": ["Advertising", "Marketing", "Promotion"],
            "Admin": ["Accounting", "Legal", "Consulting", "Bank fee"]
        }

        subcategory = st.selectbox(
            "Subcategory",
            subcategory_map.get(category, []),
            key=f"subcategory_{category}"   # 🔥 THIS IS THE KEY FIX
        )
        with st.form("add_expense_record"):

            
            amount = st.number_input("Amount", min_value=0.0)
            submit = st.form_submit_button("Add Record")

            if submit:
                conn.execute(
                    """
                    INSERT INTO expenses_records
                    (business_name, month, category, subcategory, amount)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (business_name, month, category, subcategory, amount)
                )

                conn.commit()
                st.success("Expense record added successfully")
                st.rerun()

        #DELETE EXPENSE RECORD
        st.subheader("Delete Expense Record")

        if not expense_df.empty:
            with st.form("delete_expense_record"):
                expense_id = st.selectbox("Select Expense ID", expense_df["id"])
                submit = st.form_submit_button("Delete Record")
            if submit:
                conn.execute(
                    "DELETE FROM expenses_records WHERE id = ?",
                    (expense_id,)
                )
                conn.commit()
                st.success("Expense record deleted")
                st.rerun()

        st.dataframe(expense_df)