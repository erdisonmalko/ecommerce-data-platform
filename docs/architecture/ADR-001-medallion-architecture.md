# ADR-001: Medallion Architecture

- **Status:** Accepted
- **Scope:** Bronze, Silver, and Gold data layers

## Context

The platform must preserve source data, apply repeatable quality rules, and produce
analytics-ready datasets. Combining ingestion, cleansing, and reporting logic in one
pipeline would make failures harder to diagnose and changes harder to audit.

## Decision

Use three logical Medallion layers.

| Layer | Responsibility | Tables |
|---|---|---|
| Bronze | Preserve source records and ingestion metadata | `bronze.customers`, `bronze.products`, `bronze.orders` |
| Silver | Normalize, validate, deduplicate, and quarantine records | `silver.customers`, `silver.products`, `silver.orders` |
| Gold | Model analytical facts and dimensions | `gold.dim_customers`, `gold.dim_products`, `gold.dim_date`, `gold.fact_orders` |

```mermaid
flowchart LR
    Source["Source JSON"] --> Bronze["Bronze<br/>raw Delta tables"]
    Bronze --> Silver["Silver<br/>trusted entities"]
    Silver --> Gold["Gold<br/>star schema"]
```

## Consequences

- Source records remain available for replay and investigation.
- Quality rules and quarantines are isolated from ingestion.
- Downstream jobs consume stable, documented entities.
- Additional storage and pipeline orchestration are required.

## Alternatives Considered

A single analytical table was rejected because it conflates raw ingestion, data
quality, and reporting concerns.
