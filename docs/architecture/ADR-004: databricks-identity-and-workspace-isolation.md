# ADR-004: Databricks Deployment Identity and Workspace Isolation

## Status

Accepted

## Context

Databricks deployments require a consistent identity model.

Using individual developer accounts for production deployments creates ownership and maintenance issues.

The project created a Service Principal to represent the platform deployment identity.

## Decision

The platform will use a Service Principal for Databricks job ownership and execution.

The Service Principal identifier will be configured through bundle variables:

```yaml
service_principal_id
```

Jobs will define their execution identity using the Service Principal.

Example:

```yaml
run_as:
  service_principal_name: ${var.service_principal_id}
```

## Workspace Path Strategy

Deployment artifacts will not be stored in shared workspace locations.

Production deployments will use a Service Principal-owned workspace path:

```
/Workspace/Users/<service-principal-id>/.bundles/
    ecommerce-data-platform/
        prod/
```

Development deployments may use the current authenticated user path:

```
/Workspace/Users/<user>/.bundles/
    ecommerce-data-platform/
        dev/
```

## Rationale

This provides:

* ownership independent from individual developers
* reduced risk of accidental access
* clear separation between environments
* compatibility with CI/CD deployments

## Alternatives Considered

### Shared Workspace Deployment

Rejected because shared locations expose deployment artifacts to broader workspace users.

### Individual User Production Deployment

Rejected because production ownership should not depend on a human account.
