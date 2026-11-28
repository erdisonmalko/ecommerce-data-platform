# Unity Catalog Guide

## Catalog and Schema Layout

The platform uses environment-specific catalogs.

| Target | Catalog |
|---|---|
| Development | `ecommerce_dev` |
| Production | `ecommerce_prod` |

Each catalog contains the following schemas:

```text
<catalog>.bronze
<catalog>.silver
<catalog>.gold
```

## Initialize the Development Catalog

[catalog_setup.sql](../scripts/sql/catalog_setup.sql) creates the development catalog,
schemas, and raw volume.

```sql
CREATE CATALOG IF NOT EXISTS ecommerce_dev;
CREATE SCHEMA IF NOT EXISTS ecommerce_dev.bronze;
CREATE SCHEMA IF NOT EXISTS ecommerce_dev.silver;
CREATE SCHEMA IF NOT EXISTS ecommerce_dev.gold;
CREATE VOLUME IF NOT EXISTS ecommerce_dev.bronze.raw;
```

## Source Volume

Generated JSON files are read from Unity Catalog Volumes:

```text
/Volumes/ecommerce_dev/bronze/raw/customers.json
/Volumes/ecommerce_dev/bronze/raw/products.json
/Volumes/ecommerce_dev/bronze/raw/orders.json
```

The Bronze notebooks receive `catalog` as a job parameter. Source volume paths should
use the same selected catalog before production deployments are enabled.

## Table Naming

Use fully qualified names throughout the pipelines:

```text
<catalog>.<schema>.<table>
```

Examples:

```text
ecommerce_dev.bronze.customers
ecommerce_dev.silver.orders
ecommerce_prod.gold.fact_orders
```

## Ownership Model

Use a service principal for bundle deployment and job execution. The service principal
owns or has create/modify privileges on its catalog schemas.

Recommended environment roles:

| Principal | Intended access |
|---|---|
| Service principal | Deploy and run pipelines; create and update tables |
| Developers | Query and develop against development resources |
| Analysts | Read Silver and Gold tables |

Grant the minimum required privileges for each environment:

```sql
GRANT USE CATALOG ON CATALOG ecommerce_prod TO `analysts`;
GRANT USE SCHEMA ON SCHEMA ecommerce_prod.silver TO `analysts`;
GRANT USE SCHEMA ON SCHEMA ecommerce_prod.gold TO `analysts`;
GRANT SELECT ON SCHEMA ecommerce_prod.silver TO `analysts`;
GRANT SELECT ON SCHEMA ecommerce_prod.gold TO `analysts`;
```

## Operational Checks

```sql
SHOW SCHEMAS IN ecommerce_dev;
SHOW TABLES IN ecommerce_dev.bronze;
SHOW TABLES IN ecommerce_dev.silver;
DESCRIBE TABLE EXTENDED ecommerce_dev.bronze.orders;
```
