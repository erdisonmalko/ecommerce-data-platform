# ADR-001: Databricks as the Primary Execution Platform

**Status**

Accepted

---

# Context

This project aims to simulate the architecture and development practices of a modern enterprise Data Engineering platform rather than demonstrate isolated ETL scripts.

Several execution environments were considered, including local Apache Spark, Docker-based Spark clusters, and Databricks.

The platform requires support for:

* Distributed data processing
* Delta Lake
* Production job scheduling
* Unity Catalog
* CI/CD deployment
* Asset-based project management
* Scalable Spark execution

---

# Decision

Databricks has been selected as the primary execution environment.

Development will occur locally using Visual Studio Code and Databricks Asset Bundles (DABs).

Code will be version-controlled through GitHub and deployed automatically using GitHub Actions.

Databricks Jobs will execute the production pipelines.

The repository will remain source-controlled independently of the Databricks workspace.

---

# Rationale

This approach provides several advantages:

* Mirrors enterprise Data Engineering workflows.
* Separates development from execution.
* Supports Infrastructure as Code through DABs.
* Enables reproducible deployments.
* Integrates naturally with Delta Lake and Unity Catalog.
* Reduces manual deployment steps.

---

# Consequences

Positive:

* Production-oriented development workflow.
* Consistent deployments.
* Strong integration with Spark and Delta Lake.
* Repository remains portable and maintainable.

Trade-offs:

* Some features depend on Databricks.
* Local execution differs from production execution.
* Requires familiarity with Databricks Asset Bundles.

---

# Alternatives Considered

## Local Spark

Pros

* Fully open source.
* Easy local debugging.

Cons

* Does not reflect the intended production architecture.
* Additional effort required to reproduce enterprise workflows.

---

## Docker-based Spark Cluster

Pros

* Portable.
* Platform independent.

Cons

* Significant operational overhead.
* Infrastructure complexity does not contribute directly to the project's learning objectives.

---

## Notebook-Only Development

Pros

* Fast initial development.
* Familiar to many Databricks users.

Cons

* Poor code modularity.
* Difficult testing.
* Harder code reviews.
* Less maintainable than Python modules.
