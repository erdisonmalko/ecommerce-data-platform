# Customer Data Contract

## Source

The source file is `data/raw/customers.json`.

## Bronze Contract

| Column | Type | Required | Description |
|---|---|---:|---|
| `customer_id` | Integer | Yes | Source customer identifier |
| `first_name` | String | Yes | Customer first name |
| `last_name` | String | Yes | Customer last name |
| `email` | String | Yes | Customer email address |
| `country` | String | Yes | Customer country |
| `created_at` | Timestamp | No | Source account creation time |

## Bronze Metadata

| Column | Type | Description |
|---|---|---|
| `_ingestion_timestamp` | Timestamp | Time at which the ingestion job read the source |
| `_source_file` | String | Unity Catalog volume path for the source JSON |

## Silver Rules

- Trim and lowercase `email`.
- Trim and uppercase `country`.
- Quarantine rows with missing required fields.
- Deduplicate by `customer_id`.
- Preserve the record with the newest `_ingestion_timestamp`.

## Outputs

| Output | Table |
|---|---|
| Valid records | `silver.customers` |
| Invalid records | `silver.quarantine_customers` |
