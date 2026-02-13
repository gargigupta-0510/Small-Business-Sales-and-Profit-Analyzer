import sqlite3
import os

# Always point to project root DB
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "sales.db")

conn = sqlite3.connect(DB_PATH)

'''
conn.execute("""
CREATE TABLE IF NOT EXISTS sales_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_name TEXT,
    business_type TEXT,
    month TEXT,
    product TEXT,
    quantity INTEGER,
    cost REAL,
    sale REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
'''

conn.execute("""
CREATE TABLE IF NOT EXISTS transactions_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_name TEXT,
    action TEXT,
    product TEXT,
    month TEXT,
    performed_by TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

conn.execute("""
CREATE TABLE IF NOT EXISTS expenses_records(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_name TEXT,
    month TEXT,
    category TEXT,
    amount REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

#conn.execute("DROP TABLE IF EXISTS sales_records")
#conn.execute("DELETE from transactions_log")

conn.execute("""
CREATE TABLE IF NOT EXISTS sales_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_name TEXT,
    business_type TEXT,
    month TEXT,
    product TEXT,
    quantity INTEGER,
    cost REAL,
    sale REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()

print(conn.execute("PRAGMA table_info(transactions_log)").fetchall())

# ---------------- ADD SUBCATEGORY COLUMN SAFELY ----------------

cursor = conn.cursor()

# Get existing columns of expenses_records
columns = cursor.execute(
    "PRAGMA table_info(expenses_records)"
).fetchall()

column_names = [col[1] for col in columns]

if "subcategory" not in column_names:
    cursor.execute(
        "ALTER TABLE expenses_records ADD COLUMN subcategory TEXT"
    )
    print("✅ 'subcategory' column added to expenses_records table")
else:
    print("ℹ️ 'subcategory' column already exists")

    

conn.execute("""
CREATE TABLE IF NOT EXISTS owners (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_name TEXT UNIQUE,
    owner_name TEXT,
    email TEXT
)
""")


conn.commit()
conn.close()

print("Database initialized successfully")
