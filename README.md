# ERP Order-to-Cash (O2C) Logic Test

A lightweight, headless **Python & SQLite** test prototype validating core ERP sales order workflows, **Available-to-Promise (ATP)** inventory reservation, customer **Credit Limit** gating, and post-goods-issue balance updates.

## Data Model & Process Flow

```mermaid
erDiagram
    CUSTOMERS ||--o{ SALES_ORDERS : "1:N"
    PRODUCTS ||--o{ SALES_ORDERS : "1:N"
    SALES_ORDERS ||--o{ DELIVERY_LOGS : "1:N"

    CUSTOMERS {
        string customer_id PK
        string name
        float credit_limit
        float open_balance
    }
    PRODUCTS {
        string product_id PK
        string name
        float unit_price
        float physical_stock
        float reserved_stock
    }
    SALES_ORDERS {
        int so_id PK
        string customer_id FK
        string product_id FK
        float order_qty
        float total_amount
        string status
    }
    DELIVERY_LOGS {
        int delivery_id PK
        int so_id FK
        string product_id
        float shipped_qty
    }
```

```mermaid
flowchart LR
    Start([Start]) --> A[Create Sales Order]
    A --> B{Order Qty <= Available Stock?}
    B -- No --> C([Status: BACKORDER])
    B -- Yes --> D{Balance + Total <= Credit Limit?}
    D -- No --> E([Status: CREDIT_HOLD])
    D -- Yes --> F[Reserve Stock & Confirm SO]
    F --> G[Ship Order / Goods Issue]
    G --> H[Deduct Stock & Update Balance]
    H --> End([End])
```

## Validated Business Rules
- **Available-to-Promise (ATP) Check:** Prevents overselling by evaluating unreserved stock before order confirmation:
  $$\text{Available Stock} = \text{Physical Stock} - \text{Reserved Stock}$$
- **Credit Limit Gate:** Blocks orders exceeding the customer's remaining credit without locking inventory (`CREDIT_HOLD`):
  $$\text{Open Balance} + \text{Order Total} \le \text{Credit Limit}$$
- **Shipment & Accounts Receivable Sync:** Only `CONFIRMED` orders can be shipped; dispatch simultaneously deducts `physical_stock` and `reserved_stock` while increasing the customer's `open_balance`.
- **ERP Reference:** Maps to standard O2C workflows (e.g., SAP SD / FI-AR: `BP`/`MM01` $\rightarrow$ `VA01` $\rightarrow$ `VL01N`/`MIGO 601`).

## Files & Usage
- `database.py` — Creates the 4-table relational SQLite schema.
- `erp_logic.py` — Core ATP reservation, credit hold validation, and shipment logic.
- `main.py` — Runs a test scenario covering order confirmation, ATP backorder, credit hold, blocked shipment, and successful goods issue.

```bash
python main.py
```