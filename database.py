import sqlite3

def init_db():
    conn = sqlite3.connect("erp_o2c.db")
    cursor = conn.cursor()

    # 1. Customer Master Table (Credit Management)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        customer_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        credit_limit REAL NOT NULL,
        open_balance REAL DEFAULT 0
    )
    """)

    # 2. Product Master Table (Physical vs. Reserved Stock)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        product_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        unit_price REAL NOT NULL,
        physical_stock REAL DEFAULT 0,
        reserved_stock REAL DEFAULT 0
    )
    """)

    # 3. Sales Orders Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sales_orders (
        so_id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id TEXT NOT NULL,
        product_id TEXT NOT NULL,
        order_qty REAL NOT NULL,
        total_amount REAL NOT NULL,
        status TEXT DEFAULT 'PENDING',
        FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id)
    )
    """)

    # 4. Delivery Logs Table (Goods Issue)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS delivery_logs (
        delivery_id INTEGER PRIMARY KEY AUTOINCREMENT,
        so_id INTEGER NOT NULL,
        product_id TEXT NOT NULL,
        shipped_qty REAL NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (so_id) REFERENCES sales_orders(so_id)
    )
    """)

    conn.commit()
    conn.close()
    print("[DB] ERP Order-to-Cash Database (erp_o2c.db) initialized successfully.")

if __name__ == "__main__":
    init_db()