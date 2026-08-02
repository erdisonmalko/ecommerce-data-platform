# Customers Bronze Data Contract

## Source

customers.json

## Schema

| Column | Type |
|-|-|
| customer_id | integer |
| first_name | string |
| last_name | string |
| country | string |
| created_at | timestamp |

## Bronze Metadata

| Column | Purpose |
|-|-|
| _ingestion_timestamp | ingestion execution time |
| _source_file | landing source |