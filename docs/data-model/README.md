# E-Commerce Data Model

## Overview

This document describes the conceptual data model for the E-Commerce Data Platform.

The purpose of this model is to define the business entities, relationships, and rules that will drive the data engineering pipelines.

The model represents a simplified e-commerce ecosystem containing customers, products, orders, payments, inventory, shipping, and customer feedback.

The conceptual model will later be translated into:

* Bronze Delta tables for raw ingestion
* Silver Delta tables for cleaned and standardized data
* Gold Delta tables for analytics and business consumption

---

# Business Domains

The platform is organized around the following business domains:

| Domain    | Description                                       |
| --------- | ------------------------------------------------- |
| Customer  | Customer profiles and customer-related activities |
| Product   | Product catalog and product classification        |
| Order     | Customer purchases and transaction lifecycle      |
| Payment   | Payment processing and transaction status         |
| Inventory | Product availability and stock management         |
| Shipping  | Order fulfillment and delivery tracking           |
| Reviews   | Customer feedback and product ratings             |

---

# Core Entities

## Customer

Represents a customer registered in the e-commerce platform.

### Attributes

| Attribute   | Description                |
| ----------- | -------------------------- |
| customer_id | Unique customer identifier |
| first_name  | Customer first name        |
| last_name   | Customer last name         |
| email       | Customer email address     |
| phone       | Customer phone number      |
| country     | Customer country           |
| city        | Customer city              |
| created_at  | Account creation timestamp |

### Relationships

A customer:

* Can create multiple orders.
* Can submit multiple reviews.

---

# Product

Represents an item available for purchase.

### Attributes

| Attribute   | Description                |
| ----------- | -------------------------- |
| product_id  | Unique product identifier  |
| category_id | Product category reference |
| name        | Product name               |
| brand       | Product brand              |
| price       | Current product price      |
| cost        | Product acquisition cost   |
| created_at  | Product creation timestamp |

### Relationships

A product:

* Belongs to one category.
* Can appear in multiple order items.
* Can have multiple reviews.
* Has inventory records.

---

# Category

Represents product classification.

Examples:

* Electronics
* Clothing
* Home
* Sports

### Attributes

| Attribute     | Description                |
| ------------- | -------------------------- |
| category_id   | Unique category identifier |
| category_name | Category name              |

### Relationships

A category:

* Contains multiple products.

---

# Order

Represents a customer purchase transaction.

### Attributes

| Attribute    | Description              |
| ------------ | ------------------------ |
| order_id     | Unique order identifier  |
| customer_id  | Customer reference       |
| order_date   | Order creation timestamp |
| status       | Current order status     |
| total_amount | Total order value        |

Example statuses:

* CREATED
* PAID
* SHIPPED
* DELIVERED
* CANCELLED

### Relationships

An order:

* Belongs to one customer.
* Contains one or more order items.
* Has one or more payment records.
* Can have shipment information.

---

# Order Item

Represents individual products purchased within an order.

This entity exists because an order can contain multiple products.

Example:

Order:

```
Order ID: 1001
```

Contains:

| Product | Quantity |
| ------- | -------- |
| Laptop  | 1        |
| Mouse   | 2        |

Instead of storing multiple products inside the order table, each product purchase becomes its own record.

### Attributes

| Attribute     | Description            |
| ------------- | ---------------------- |
| order_item_id | Unique identifier      |
| order_id      | Order reference        |
| product_id    | Product reference      |
| quantity      | Quantity purchased     |
| unit_price    | Price at purchase time |

### Important Design Decision

The purchase price is stored at order time.

Reason:

Product prices can change.

Example:

```
January:
Laptop = $1000

March:
Laptop = $1200
```

Historical orders must preserve the original purchase price.

---

# Payment

Represents financial transactions related to orders.

### Attributes

| Attribute      | Description               |
| -------------- | ------------------------- |
| payment_id     | Unique payment identifier |
| order_id       | Order reference           |
| payment_method | Payment type              |
| payment_status | Payment state             |
| amount         | Paid amount               |
| payment_date   | Payment timestamp         |

Examples:

Payment methods:

* Credit Card
* Bank Transfer
* PayPal

---

# Inventory

Represents product stock availability.

### Attributes

| Attribute          | Description             |
| ------------------ | ----------------------- |
| inventory_id       | Unique inventory record |
| product_id         | Product reference       |
| warehouse_id       | Warehouse reference     |
| quantity_available | Current stock quantity  |
| updated_at         | Last update timestamp   |

### Relationships

A product can exist in multiple warehouses.

---

# Shipment

Represents order fulfillment and delivery.

### Attributes

| Attribute      | Description                |
| -------------- | -------------------------- |
| shipment_id    | Unique shipment identifier |
| order_id       | Order reference            |
| carrier        | Delivery provider          |
| status         | Shipment status            |
| shipped_date   | Shipping timestamp         |
| delivered_date | Delivery timestamp         |

---

# Review

Represents customer feedback.

### Attributes

| Attribute   | Description              |
| ----------- | ------------------------ |
| review_id   | Unique review identifier |
| customer_id | Customer reference       |
| product_id  | Product reference        |
| rating      | Product rating           |
| comment     | Customer feedback        |
| created_at  | Review timestamp         |

---

# Entity Relationships

High-level relationship model:

```
                 Category
                    |
                    |
                 Product
                    |
        ------------------------
        |                      |
   Inventory              Order Item
                              |
                              |
Customer ------------------ Order
                              |
                    ----------------
                    |              |
                Payment        Shipment


Customer
    |
    |
 Review
    |
 Product
```

---

# Data Modeling Considerations

## Historical Accuracy

Business data often changes over time.

Examples:

* Product prices change.
* Customer information changes.
* Inventory levels fluctuate.

The platform must preserve historical information instead of only storing the current state.

Future implementations will include:

* Slowly Changing Dimensions (SCD)
* Historical snapshots
* Effective dating

---

## Transactional vs Analytical Data

The source model represents operational transactions.

For analytics consumption, the data will later be transformed into analytical structures:

### Dimensions

Examples:

```
dim_customer

dim_product

dim_date
```

### Facts

Examples:

```
fact_sales

fact_payments

fact_inventory
```

---

# Future Evolution

This conceptual model will evolve as additional requirements are introduced.

Potential future additions:

* Suppliers
* Promotions
* Discounts
* Returns
* Fraud detection
* Customer segmentation
* Recommendation data

The current model intentionally focuses on the core e-commerce lifecycle while leaving room for future expansion.
