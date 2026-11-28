# Repository instructions

## Project shape

- This is a personal showcase of Databricks Asset Bundles, CI/CD, and a Bronze/Silver/Gold medallion architecture. Prefer clear, working examples over extra frameworks or abstraction.
- The bundle root is `bundle/`. Run `databricks bundle` commands from that directory.
- Bundle jobs are in `bundle/resources/`; notebooks and shared Python modules are in `bundle/src/`. The bundle syncs only `src/**` to the workspace.
- `ecommerce-medallion-pipeline` runs Bronze, then Silver, then Gold. Layer jobs are also independently runnable.
- The Gold fact table is `gold.fact_sales`.

## Data and catalog behavior

- Users upload `customers.json`, `products.json`, and `orders.json` manually to `/Volumes/<catalog>/bronze/raw/`. The setup job creates the catalog, schemas, and volume; it does not upload data.
- Bronze intentionally appends source records. Preserve this behavior unless the user asks to change it; retries may append records again.
- Catalog setup optionally reads the principal from the `ecommerce_scope` Databricks secret scope, key `shared_owner`. The job's run-as service principal needs `READ` on that scope.
- Catalog grant failures are logged and do not stop setup. Never log the secret value.
- Do not commit generated JSON data or credentials.

## Tests and CI

- `make test-unit` runs Spark-free tests.
- `make test` runs unit and local Spark tests; local Spark requires Java 17.
- `make test-docker` builds and runs the full test suite in Docker.
- Tests import project code using `PYTHONPATH=bundle/src`; dependencies are in the root `requirements.txt`.
- CI runs tests on PRs to `main`, tests and deploys `develop` to `dev`, and validates/deploys `main` to `prod`. GitHub branch protection is configured separately.

Keep changes focused, preserve existing data semantics, and update directly related documentation when behavior changes.
