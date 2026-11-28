# Product Data Contract

## Source

The source file is `data/raw/products.json`.

## Bronze Contract

| Column | Type | Required | Description |
|---|---|---:|---|
| `product_id` | Integer | Yes | Source product identifier |
| `product_name` | String | Yes | Product display name |
| `category` | String | Yes | Product category |
| `price` | Double | Yes | Catalog price |
| `created_at` | Timestamp | No | Source catalog creation time |

## Bronze Metadata

| Column | Type | Description |
|---|---|---|
| `_ingestion_timestamp` | Timestamp | Time at which the ingestion job read the source |
| `_source_file` | String | Unity Catalog volume path for the source JSON |

## Silver Rules

- Trim `product_name`.
- Trim and uppercase `category`.
- Quarantine missing names/categories and prices that are null or non-positive.
- Deduplicate by `product_id`.
- Preserve the record with the newest `_ingestion_timestamp`.

## Outputs

| Output | Table |
|---|---|
| Valid records | `silver.products` |
| Invalid records | `silver.quarantine_products` |
