import sqlite3

def get_connection():
    return sqlite3.connect("erp_o2c.db")

# 1. Create Customer Master Data
def create_customer(customer_id, name, credit_limit):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO customers (customer_id, name, credit_limit) VALUES (?, ?, ?)",
            (customer_id, name, credit_limit)
        )
        conn.commit()
        print(f"[MASTER DATA] Customer created: {customer_id} - {name} | Credit Limit: ${credit_limit}")
    except sqlite3.IntegrityError:
        print(f"[ERROR] Customer {customer_id} already exists!")
    finally:
        conn.close()

# 2. Create Product Master Data
def create_product(product_id, name, unit_price, initial_stock):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO products (product_id, name, unit_price, physical_stock) VALUES (?, ?, ?, ?)",
            (product_id, name, unit_price, initial_stock)
        )
        conn.commit()
        print(f"[MASTER DATA] Product created: {product_id} - {name} | Price: ${unit_price} | Stock: {initial_stock}")
    except sqlite3.IntegrityError:
        print(f"[ERROR] Product {product_id} already exists!")
    finally:
        conn.close()

# 3. Create Sales Order (ATP Check + Credit Limit Gate)
def create_sales_order(customer_id, product_id, order_qty):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT credit_limit, open_balance FROM customers WHERE customer_id = ?", (customer_id,))
    customer = cursor.fetchone()
    if not customer:
        print(f"[ERROR] Customer {customer_id} not found.")
        conn.close()
        return None

    cursor.execute("SELECT unit_price, physical_stock, reserved_stock FROM products WHERE product_id = ?", (product_id,))
    product = cursor.fetchone()
    if not product:
        print(f"[ERROR] Product {product_id} not found.")
        conn.close()
        return None

    credit_limit, open_balance = customer
    unit_price, physical_stock, reserved_stock = product
    total_amount = order_qty * unit_price
    available_stock = physical_stock - reserved_stock

    # BUSINESS RULE 1: Available-to-Promise (ATP) Inventory Check
    if order_qty > available_stock:
        cursor.execute(
            "INSERT INTO sales_orders (customer_id, product_id, order_qty, total_amount, status) VALUES (?, ?, ?, ?, 'BACKORDER')",
            (customer_id, product_id, order_qty, total_amount)
        )
        so_id = cursor.lastrowid
        conn.commit()
        conn.close()
        print(f"[ATP REJECTED] SO No: {so_id} | Requested: {order_qty}, Available (Unreserved): {available_stock} -> Status: BACKORDER")
        return so_id

    # BUSINESS RULE 2: Customer Credit Limit Check (Do not reserve stock if blocked)
    if (open_balance + total_amount) > credit_limit:
        cursor.execute(
            "INSERT INTO sales_orders (customer_id, product_id, order_qty, total_amount, status) VALUES (?, ?, ?, ?, 'CREDIT_HOLD')",
            (customer_id, product_id, order_qty, total_amount)
        )
        so_id = cursor.lastrowid
        conn.commit()
        conn.close()
        print(f"[CREDIT HOLD] SO No: {so_id} | Amount: ${total_amount} exceeds remaining credit (${credit_limit - open_balance}) -> Status: CREDIT_HOLD")
        return so_id

    # HAPPY PATH: Reserve Stock & Confirm Order
    new_reserved = reserved_stock + order_qty
    cursor.execute(
        "UPDATE products SET reserved_stock = ? WHERE product_id = ?",
        (new_reserved, product_id)
    )
    cursor.execute(
        "INSERT INTO sales_orders (customer_id, product_id, order_qty, total_amount, status) VALUES (?, ?, ?, ?, 'CONFIRMED')",
        (customer_id, product_id, order_qty, total_amount)
    )
    so_id = cursor.lastrowid
    conn.commit()
    conn.close()
    print(f"[SALES ORDER] Confirmed SO No: {so_id} | Qty: {order_qty} | Total: ${total_amount} | Reserved Stock: {new_reserved}")
    return so_id

# 4. Ship Order (Goods Issue & Customer Balance Update)
def ship_order(so_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT customer_id, product_id, order_qty, total_amount, status FROM sales_orders WHERE so_id = ?", (so_id,))
    order = cursor.fetchone()

    if not order:
        print(f"[ERROR] Sales Order {so_id} not found.")
        conn.close()
        return

    customer_id, product_id, order_qty, total_amount, status = order

    # BUSINESS RULE 3: Only CONFIRMED orders can be shipped
    if status != 'CONFIRMED':
        print(f"[SHIPMENT BLOCKED] SO No: {so_id} cannot be shipped (Current Status: {status}).")
        conn.close()
        return

    # Deduct both Physical and Reserved Stock
    cursor.execute(
        "UPDATE products SET physical_stock = physical_stock - ?, reserved_stock = reserved_stock - ? WHERE product_id = ?",
        (order_qty, order_qty, product_id)
    )

    # Increase Customer Open Balance (Accounts Receivable)
    cursor.execute(
        "UPDATE customers SET open_balance = open_balance + ? WHERE customer_id = ?",
        (total_amount, customer_id)
    )

    # Update Sales Order Status & Log Delivery
    cursor.execute("UPDATE sales_orders SET status = 'SHIPPED' WHERE so_id = ?", (so_id,))
    cursor.execute(
        "INSERT INTO delivery_logs (so_id, product_id, shipped_qty) VALUES (?, ?, ?)",
        (so_id, product_id, order_qty)
    )

    cursor.execute("SELECT physical_stock, reserved_stock FROM products WHERE product_id = ?", (product_id,))
    rem_physical, rem_reserved = cursor.fetchone()

    cursor.execute("SELECT open_balance FROM customers WHERE customer_id = ?", (customer_id,))
    new_balance = cursor.fetchone()[0]

    conn.commit()
    conn.close()
    print(f"[SHIPMENT] SO No: {so_id} shipped ({order_qty} units). Physical Stock: {rem_physical} | Reserved: {rem_reserved} | Customer Balance: ${new_balance}")