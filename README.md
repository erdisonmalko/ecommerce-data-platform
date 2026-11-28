# E-Commerce Data Platform

A production-inspired e-commerce data platform built with **Databricks**, **PySpark**, **Delta Lake**, and **Unity Catalog**.

The project uses Databricks Asset Bundles (DAB) and GitHub Actions to deploy and orchestrate a Medallion Architecture across development and production environments.

## Current Status

| Component | Status |
|---|---|
| Synthetic customer, product, and order data | Implemented |
| Bronze ingestion jobs | Implemented |
| Silver cleansing, validation, and quarantine jobs | Implemented |
| Gold dimensional model and fact table | Implemented |
| Gold business-level validation queries | Validated |
| Development and production bundle targets | Implemented |
| GitHub Actions deployment workflow | Implemented |
| Automated unit and Spark transformation tests | Implemented (CI configured) |

## Architecture

```mermaid
flowchart LR
    Source["Synthetic JSON data"] --> Bronze["Bronze<br/>Raw ingestion"]
    Bronze --> Silver["Silver<br/>Clean · Validate · Deduplicate · Quarantine"]
    Silver --> Gold["Gold<br/>Dimensional model"]

    Gold --> DC["dim_customers"]
    Gold --> DP["dim_products"]
    Gold --> DD["dim_date"]
    Gold --> FS["fact_sales"]

    DC --> FS
    DP --> FS
    DD --> FS
```

The platform separates raw ingestion, trusted transformation, and analytical modeling:

- **Bronze:** appends source records to Delta tables and adds ingestion metadata.
- **Silver:** normalizes fields, validates required values and relationships, quarantines invalid records, and deduplicates by business key.
- **Gold:** builds a star schema with customer, product, and date dimensions connected to a sales fact table.

See [Architecture](docs/architecture/README.md) and [Data model](docs/data-model/README.md) for details.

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
├── docs/                         # Architecture, data model, and contracts
├── bundle/
│   ├── resources/                # Bronze, Silver, and Gold job definitions
│   ├── src/                      # Bronze, Silver, Gold, and shared notebooks
│   └── databricks.yml            # Bundle configuration
├── data/raw/                     # Generated JSON source files
├── scripts/
│   ├── python/                   # Synthetic data generators
│   └── sql/                      # Unity Catalog setup
├── tests/                        # Automated test location
├── .github/workflows/            # Databricks deployment workflow
├── requirements.txt              # Local Python dependencies
└── README.md
```

## Data Flow

### Bronze

- Creates the selected catalog, Bronze/Silver/Gold schemas, and `bronze.raw` volume if they do not exist.
- Reads JSON source files from Unity Catalog volumes.
- Adds `_ingestion_timestamp` and `_source_file`.
- Appends records to Delta tables under the selected catalog:
  - `bronze.customers`
  - `bronze.products`
  - `bronze.orders`

Delta tables are created automatically on their first `saveAsTable` write. The
run-as service principal needs privileges to create catalogs, schemas, and volumes.
The setup task creates the raw volume but does not upload source JSON files into it.
Optionally add your Unity Catalog principal (for example, your workspace login) as
the `shared_owner` key in the `ecommerce_scope` Databricks secret scope. The setup
task attempts to grant that principal `ALL PRIVILEGES` on the selected catalog. If
the secret is unavailable or the grant fails, the task logs the outcome and
continues without the grant. The job's run-as service principal needs `READ`
permission on the secret scope.

### Silver

- Normalizes customer and product attributes.
- Validates required fields and business rules.
- Deduplicates by business key, retaining the newest ingestion.
- Writes invalid records to quarantine tables.
- Checks order references against Silver customers and products.

### Gold

The Gold layer implements a star schema:

| Table | Description |
|---|---|
| `gold.dim_customers` | Customer dimension with surrogate keys |
| `gold.dim_products` | Product dimension with surrogate keys |
| `gold.dim_date` | Calendar dimension |
| `gold.fact_sales` | Sales fact table with dimension keys and measures |

The fact table has a grain of **one row per order**.

It includes:
- `order_id`
- `customer_key`
- `product_key`
- `date_key`
- `quantity`
- `unit_price`
- `total_amount`

The order-level `unit_price` is retained as a transaction-time snapshot, allowing historical sales amounts to remain independent of subsequent product price changes.

The `ecommerce-medallion-pipeline` job runs the Bronze, Silver, and Gold jobs in sequence. Each layer can still be run independently. Within Gold, the three dimensions execute in parallel, followed by the fact table.

## Gold Validation Results

The development environment was validated using the generated dataset.

| Gold table | Records |
|---|---:|
| `dim_customers` | 98,995 |
| `dim_products` | 4,952 |
| `dim_date` | 365 |
| `fact_sales` | 486,656 |

Business-level validation includes:

- Revenue aggregation by product category.
- Monthly sales performance.
- Top 10 customers by revenue.
- Revenue reconciliation between category aggregations and the fact table.

**Validated total revenue: 1,800,210,384.78**

Category-level revenue reconciles with fact-table revenue, with a difference of zero.

## Environments

| Target | Catalog | Purpose |
|---|---|---|
| `dev` | `ecommerce_dev` | Development and validation |
| `prod` | `ecommerce_prod` | Production deployment |

Jobs use the service principal configured in `bundle/databricks.yml`.
GitHub Actions reads the Databricks host and OAuth credentials from repository
secrets. The `CLIENT_ID` secret also supplies the bundle's service-principal ID.
For local bundle commands, provide Databricks CLI authentication and set
`BUNDLE_VAR_service_principal_id` to the service principal application ID.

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
cd bundle
databricks bundle validate --target dev
databricks bundle deploy --target dev
```

Validate and deploy to production:

```bash
cd bundle
databricks bundle validate --target prod
databricks bundle deploy --target prod
```

GitHub Actions runs tests for pull requests targeting `main` without deploying. Pushes
to `develop` run tests and deploy to `dev`; pushes to `main` validate and deploy to
`prod`. Manual runs use the selected branch. Automatic runs are limited to bundle,
test, dependency, and workflow changes.

## License

This project is available under the [MIT License](LICENSE).

## Run Tests

For local Make targets, install dependencies from the repository root:

```bash
pip install -r requirements.txt
```

Run the Spark-free unit tests with:

```bash
make test-unit
```

Run both test suites directly with `make test` (requires Java 17 and the dependencies
from `requirements.txt`). To run the full suite in Docker without setting up Spark
on the host:

```bash
make test-docker
```

`make docker-build` builds the image separately. The Docker image includes Java 17
and the pinned dependencies from `requirements.txt`. Run only the Spark tests with:

```bash
make test-spark
```

The Docker image is built automatically by `make test-docker`.

GitHub Actions runs both test suites before deploying the bundle.

## Documentation

- [Documentation index](docs/README.md)
- [Architecture ADRs](docs/architecture/README.md)
- [Data model](docs/data-model/README.md)
- [Unity Catalog guide](docs/unity-catalog-implementation-guide.md)
- [Customer contract](docs/data-contracts/customers.md)
- [Product contract](docs/data-contracts/products.md)
- [Order contract](docs/data-contracts/orders.md)
