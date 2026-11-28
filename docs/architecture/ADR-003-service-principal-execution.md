# ADR-003: Service Principal Execution

- **Status:** Accepted
- **Scope:** CI/CD authentication and job ownership

## Context

Production deployments and jobs should not depend on an individual user's identity.
An individual account can become unavailable or change permissions over time.

## Decision

Use a Databricks service principal for:

- OAuth authentication in GitHub Actions.
- Production bundle deployment.
- Job execution through `run_as`.
- Ownership of the resources and data created by jobs.

Credentials are stored as GitHub Actions secrets:

- `DATABRICKS_HOST`
- `CLIENT_ID`
- `CLIENT_SECRET`

The service principal application ID is supplied through the `service_principal_id`
bundle variable.

## Workspace Isolation

Development deployments use the current workspace user's path. Production deployments
use a service-principal-owned bundle path.

```text
/Workspace/Users/<user>/.../.bundles/ecommerce-data-platform/dev
/Workspace/Users/<service-principal-id>/.../.bundles/ecommerce-data-platform/prod
```

## Consequences

- Production ownership is independent of an employee account.
- Deployment identity is auditable.
- CI/CD credentials must be rotated and scoped with least privilege.
- Service-principal permissions must be granted before deployment and execution.

## Alternatives Considered

User-account deployment was rejected because it couples production operations to a
person and reduces auditability.
