# E-Commerce Data Platform

A production-inspired e-commerce data platform built with **Databricks**, **PySpark**,
**Delta Lake**, and **Unity Catalog**. The project uses Databricks Asset Bundles (DAB)
and GitHub Actions to deploy a Medallion Architecture across development and production.

## Current Status

| Component | Status |
|---|---|
| Synthetic customer, product, and order data | Implemented |
| Bronze ingestion jobs | Implemented |
| Silver cleansing and quarantine jobs | Implemented |
| Development and production bundle targets | Implemented |
| GitHub Actions deployment workflow | Implemented |
| Gold dimensions and fact table | Planned |
| Automated PySpark tests | Planned |

## Architecture

```mermaid
flowchart LR
    Source["Synthetic JSON data"] --> Bronze["Bronze<br/>customer · product · order"]
    Bronze --> Silver["Silver<br/>clean · validate · deduplicate · quarantine"]
    Silver --> Gold["Gold<br/>dim_customer · dim_product · dim_date · fact_order"]
```

The platform separates raw ingestion, trusted transformation, and analytical modeling:

- **Bronze:** append source records to Delta tables and add ingestion metadata.
- **Silver:** normalize fields, validate required values and relationships, quarantine
  invalid records, and keep one record per business key.
- **Gold:** planned star-schema dimensions and fact table for analytics.

See [Architecture](docs/architecture/README.md) and
[Data model](docs/data-model/README.md) for details.

## Technology Stack

| Area | Technology |
|---|---|
| Processing | PySpark |
| Storage | Delta Lake |
| Governance | Unity Catalog |
| Orchestration | Databricks Jobs |
| Deployment | Databricks Asset Bundles |
| CI/CD | GitHub Actions |
| Source generation | Python and Faker |
| Testing | pytest |

## Repository Structure

```text
ecommerce-data-platform/
├── data/raw/                     # Generated JSON source files
├── docs/                         # Architecture, data model, and contracts
├── resources/                    # Bronze, Silver, and Gold job definitions
├── scripts/
│   ├── python/                   # Synthetic data generators
│   └── sql/                      # Unity Catalog setup
├── src/
│   ├── bronze/                   # Raw ingestion notebooks
│   ├── silver/                   # Cleansing and validation notebooks
│   ├── gold/                     # Planned dimensional modeling
│   └── common/                   # Shared modules
├── tests/                        # Test location
├── .github/workflows/            # Databricks deployment workflow
├── databricks.yml                # Bundle configuration
└── README.md
```

## Data Flow

### Bronze

- Reads JSON source files from Unity Catalog volumes.
- Adds `_ingestion_timestamp` and `_source_file`.
- Appends records to Delta tables under the selected catalog:
  - `bronze.customers`
  - `bronze.products`
  - `bronze.orders`

### Silver

- Normalizes customer and product attributes.
- Validates required fields and business rules.
- Deduplicates by business key, retaining the newest ingestion.
- Writes invalid records to quarantine tables.
- Checks order references against Silver customers and products.

### Gold

The planned star schema is:

- `gold.dim_customers`
- `gold.dim_products`
- `gold.dim_date`
- `gold.fact_orders`

Gold job definitions and transformations are not implemented yet.

## Environments

| Target | Catalog | Purpose |
|---|---|---|
| `dev` | `ecommerce_dev` | Development and validation |
| `prod` | `ecommerce_prod` | Production deployment |

Jobs run as the service principal configured in `databricks.yml`.

## Generate Source Data

Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Generate the sample datasets:

```bash
python scripts/python/generate_customers.py
python scripts/python/generate_products.py
python scripts/python/generate_orders.py
```

## Deploy the Bundle

Validate and deploy to the development target:

```bash
databricks bundle validate --target dev
databricks bundle deploy --target dev
```

Validate and deploy to production:

```bash
databricks bundle validate --target prod
databricks bundle deploy --target prod
```

GitHub Actions selects `prod` for pushes to `main` and `dev` for other branches.

## Documentation

- [Documentation index](docs/README.md)
- [Architecture ADRs](docs/architecture/README.md)
- [Data model](docs/data-model/README.md)
- [Unity Catalog guide](docs/unity-catalog-implementation-guide.md)
- [Customer contract](docs/data-contracts/customers.md)
- [Product contract](docs/data-contracts/products.md)
- [Order contract](docs/data-contracts/orders.md)
