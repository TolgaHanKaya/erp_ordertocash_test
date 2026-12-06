from database import init_db
from erp_logic import create_customer, create_product, create_sales_order, ship_order

def run_simulation():
    print("--- STARTING ERP ORDER-TO-CASH (O2C) SIMULATION ---\n")

    # Step 1: Initialize Database
    init_db()

    # Step 2: Create Master Data
    create_customer("CUST-01", "Acme Manufacturing", credit_limit=10000.0)
    create_customer("CUST-02", "Beta Robotics", credit_limit=1500.0)
    create_product("PROD-101", "Industrial Servo Motor", unit_price=100.0, initial_stock=100)

    print("-" * 50)

    # Scenario 1: Happy Path (60 units = $6,000 -> Fits stock & credit limit)
    so1 = create_sales_order("CUST-01", "PROD-101", order_qty=60)

    # Scenario 2: ATP Failure (Physical stock is 100, but 60 is reserved -> Only 40 available)
    so2 = create_sales_order("CUST-01", "PROD-101", order_qty=50)

    # Scenario 3: Credit Limit Hold (Stock 40 is enough for 20 units, but $2,000 > $1,500 limit)
    so3 = create_sales_order("CUST-02", "PROD-101", order_qty=20)

    print("-" * 50)

    # Scenario 4: Shipment & Negative Gate Test
    ship_order(so3)  # Should fail (Status is CREDIT_HOLD)
    ship_order(so1)  # Should succeed (Deducts physical & reserved stock, updates CUST-01 balance)

if __name__ == "__main__":
    run_simulation()