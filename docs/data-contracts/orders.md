# Order Data Contract

## Source

The source file is `data/raw/orders.json`.

## Bronze Contract

| Column | Type | Required | Description |
|---|---|---:|---|
| `order_id` | Integer | Yes | Source order identifier |
| `customer_id` | Integer | Yes | Referenced customer |
| `product_id` | Integer | Yes | Referenced product |
| `quantity` | Integer | Yes | Units ordered |
| `order_date` | Date | Yes | Date of the order |

## Bronze Metadata

| Column | Type | Description |
|---|---|---|
| `_ingestion_timestamp` | Timestamp | Time at which the ingestion job read the source |
| `_source_file` | String | Unity Catalog volume path for the source JSON |

## Silver Rules

- Parse `order_date` as a date.
- Quarantine rows with missing keys or invalid quantities.
- Quarantine orders whose customer or product does not exist in Silver.
- Deduplicate by `order_id`.
- Preserve the record with the newest `_ingestion_timestamp`.

## Outputs

| Output | Table |
|---|---|
| Valid records | `silver.orders` |
| Invalid records | `silver.quarantine_orders` |
