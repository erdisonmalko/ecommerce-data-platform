# E-Commerce Data Model

## Scope

The current implementation covers customers, products, and orders.

## Medallion Model

```mermaid
flowchart LR
    subgraph Bronze["Bronze: source-preserving Delta tables"]
        BC["bronze.customers"]
        BP["bronze.products"]
        BO["bronze.orders"]
    end

    subgraph Silver["Silver: cleansed business entities"]
        SC["silver.customers"]
        SP["silver.products"]
        SO["silver.orders"]
    end

    subgraph Gold["Gold: analytical star schema"]
        DC["dim_customers"]
        DP["dim_products"]
        DD["dim_date"]
        FO["fact_orders"]
    end

    BC --> SC
    BP --> SP
    BO --> SO
    SC --> DC
    SP --> DP
    SO --> FO
    SO -.-> DD
    DC --> FO
    DP --> FO
    DD --> FO
```

## Gold Star Schema

```mermaid
flowchart TD
    DC["dim_customers<br/>customer_key · customer_id · customer attributes"]
    DP["dim_products<br/>product_key · product_id · product attributes"]
    DD["dim_date<br/>date_key · date · day · month · quarter · year"]
    FO["fact_orders<br/>order_id · customer_key · product_key · date_key<br/><br/>quantity · unit_price · total_amount"]

    DC --> FO
    DP --> FO
    DD --> FO
```

The dimensions contain descriptive attributes and surrogate keys. `fact_orders`
contains the foreign keys to each dimension and additive order measures.

## Gold Table Contracts

| Table | Grain | Keys | Measures / attributes |
|---|---|---|---|
| `dim_customers` | One current customer | `customer_key`, `customer_id` | Name, email, country |
| `dim_products` | One current product | `product_key`, `product_id` | Name, category, price |
| `dim_date` | One date | `date_key`, `date` | Day, month, quarter, year |
| `fact_orders` | One order | `order_id`, customer/product/date keys | Quantity, unit price, total amount |

## Silver Table Contracts

| Table | Primary key | Required quality rules |
|---|---|---|
| `silver.customers` | `customer_id` | Required identity fields, email, and country |
| `silver.products` | `product_id` | Required name/category and positive price |
| `silver.orders` | `order_id` | Positive quantity, valid date, existing customer, and existing product |

## Quarantine Tables

| Quarantine table | Source |
|---|---|
| `silver.quarantine_customers` | Invalid or incomplete customers |
| `silver.quarantine_products` | Invalid or incomplete products |
| `silver.quarantine_orders` | Invalid orders or referential integrity failures |

Every quarantined row retains `_quarantine_reason` and the Bronze ingestion metadata.
