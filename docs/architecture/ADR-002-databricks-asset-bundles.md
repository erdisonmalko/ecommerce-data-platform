# ADR-002: Databricks Asset Bundles

- **Status:** Accepted
- **Scope:** Deployment and orchestration

## Context

The project needs reproducible deployments across development and production workspaces
without manual notebook and job configuration.

## Decision

Manage Databricks resources with a Databricks Asset Bundle rooted at
`bundle/databricks.yml`. The bundle includes job definitions from
`bundle/resources/*.yml`, exposes the Unity Catalog name and execution identity as
deployment variables, and syncs only `bundle/src/` to the workspace.

The [`ecommerce-medallion-pipeline`](../../bundle/resources/ecommerce_pipeline.yml)
job runs the existing Bronze ingestion, Silver transformation, and Gold
transformation jobs in sequence. Each layer job remains independently
runnable; Gold dimensions still run in parallel before the fact table.
The Bronze job first creates the target catalog, medallion schemas, and raw
volume if needed. Delta tables are created on their first write. If the optional
`shared_owner` key exists in the `ecommerce_scope` Databricks secret scope, setup
attempts to grant that principal `ALL PRIVILEGES` on the selected catalog. Secret
lookup or grant failures are logged and do not stop the job; the run-as service
principal needs `READ` permission on the scope.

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

Pull requests targeting `main` run tests without deployment. Pushes to `develop`
run tests, validate, and deploy to `dev`; pushes to `main` validate and deploy
to `prod`. Manual runs use the selected branch.

## Local Spark Testing

The [Dockerfile](../../docker/Dockerfile) provides Python 3.12, Java 17, and
the dependencies in [requirements.txt](../../requirements.txt) for running
the local Spark test suite in a container. See the
[test instructions](../../README.md#run-tests) for build and run commands.

## Consequences

- Infrastructure and job definitions are version controlled.
- Development and production catalogs remain isolated.
- The run-as service principal needs catalog, schema, and volume creation privileges for first-time setup.
- The workspace path and service principal are target-specific.
- Bundle validation can fail before a deployment reaches the workspace.

## Alternatives Considered

Manual workspace configuration was rejected because it is difficult to reproduce,
review, and promote consistently.
