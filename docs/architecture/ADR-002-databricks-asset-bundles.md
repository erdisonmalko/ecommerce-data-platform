# ADR-002: Databricks Asset Bundles

- **Status:** Accepted
- **Scope:** Deployment and orchestration

## Context

The project needs reproducible deployments across development and production workspaces
without manual notebook and job configuration.

## Decision

Manage Databricks resources with a Databricks Asset Bundle. The main bundle includes
resources from `resources/*.yml`, and exposes the Unity Catalog name and execution
identity as deployment variables.

| Target | Catalog | Purpose |
|---|---|---|
| `dev` | `ecommerce_dev` | Development and validation |
| `prod` | `ecommerce_prod` | Production execution |

Deployments use GitHub Actions:

1. Install the Databricks CLI.
2. Authenticate with an OAuth service principal.
3. Select `prod` for `main` or `dev` for other branches.
4. Run `databricks bundle validate`.
5. Run `databricks bundle deploy`.

## Consequences

- Infrastructure and job definitions are version controlled.
- Development and production catalogs remain isolated.
- The workspace path and service principal are target-specific.
- Bundle validation can fail before a deployment reaches the workspace.

## Alternatives Considered

Manual workspace configuration was rejected because it is difficult to reproduce,
review, and promote consistently.
