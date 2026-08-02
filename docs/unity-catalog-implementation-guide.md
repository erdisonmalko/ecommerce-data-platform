# Unity Catalog Table Ownership & Permissions - Complete Implementation Guide

**Goal:** Prevent business users from dropping production tables while allowing developers to read/write data.

**Architecture:** Service Principal owns all tables → Jobs create tables → Automated script grants permissions → Shared cluster for all users

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Prerequisites](#prerequisites)
- [Step 1: Service Principal Setup](#step-1-service-principal-setup)
- [Step 2: Grant Service Principal Ownership](#step-2-grant-service-principal-ownership)
- [Step 3: Set Up Base Schema Permissions](#step-3-set-up-base-schema-permissions)
- [Step 4: Create Shared Cluster](#step-4-create-shared-cluster)
- [Step 5: Store Service Principal Credentials](#step-5-store-service-principal-credentials)
- [Step 6: Permission Management Script](#step-6-permission-management-script)
- [Step 7: Table Creation Job](#step-7-table-creation-job)
- [Step 8: Automated Workflow](#step-8-automated-workflow)
- [Testing & Verification](#testing--verification)
- [Monitoring & Auditing](#monitoring--auditing)
- [Troubleshooting](#troubleshooting)

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│ PRODUCTION WORKFLOW                                      │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  1. JOB (Run as: service_principal_prod)                │
│     └─> Creates/overwrites tables                       │
│     └─> Owner: service_principal_prod ✅                │
│                                                          │
│  2. PERMISSION SCRIPT (Run as: service_principal_prod)  │
│     └─> Authenticates with Client ID + Secret           │
│     └─> Grants SELECT to business_users_group           │
│     └─> Grants SELECT + MODIFY to developers_group      │
│                                                          │
│  3. SHARED CLUSTER (for developers/analysts)            │
│     └─> Access Mode: Shared                             │
│     └─> Users: developers_group, business_users_group   │
│     └─> Users query/analyze data (no table creation)    │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

### Security Model

| User Type | Compute Access | Table Permissions | Can Drop Tables? |
|---|---|---|---|
| Business Users | Shared cluster | SELECT only | ❌ NO |
| Developers | Shared cluster | SELECT + MODIFY | ❌ NO (not owners) |
| Service Principal | Job clusters | ALL (owner) | ✅ YES (automated only) |

## Prerequisites

**Required:**
- Databricks workspace with Unity Catalog enabled
- Admin access to create service principal and grant initial permissions
- Access to create jobs and clusters
- Databricks CLI installed (optional, for secret management)

**Configuration Variables:**

```bash
# Update these with your actual values
CATALOG_NAME="production_catalog"
SCHEMA_NAME="analytics"
SERVICE_PRINCIPAL_NAME="service_principal_prod"
DEVELOPERS_GROUP="developers_group"
BUSINESS_USERS_GROUP="business_users_group"
```

## Step 1: Service Principal Setup

### 1.1 Create Service Principal (Admin Required)

**Via Databricks UI:**
1. Go to Settings → Identity and access → Service principals
2. Click Add service principal
3. Enter name: `service_principal_prod`
4. Click Add
5. Copy the Application ID (this is your CLIENT_ID)

**Via Databricks CLI:**

```bash
databricks service-principals create --display-name "service_principal_prod"
```

### 1.2 Generate OAuth Secret (Admin Required)

**Via Databricks UI:**
1. Open the service principal you just created
2. Go to OAuth secrets tab
3. Click Generate secret
4. Copy both:
   - Client ID (Application ID)
   - Client Secret (shown only once!)

**Via Databricks CLI:**

```bash
databricks service-principals create-secret <service-principal-id>
```

**Save these values securely:**

```bash
CLIENT_ID="<your-application-id>"
CLIENT_SECRET="<your-secret-value>"
```

### 1.3 Add Service Principal to Workspace (Admin Required)

**Via Databricks UI:**
1. Go to Settings → Identity and access → Users
2. Click Add user
3. Select Service principal
4. Choose `service_principal_prod`
5. Click Add

## Step 2: Grant Service Principal Ownership

Run these SQL commands as an admin user:

```sql
-- Grant catalog ownership to service principal
ALTER CATALOG production_catalog 
  OWNER TO `<service-principal-app-id>`;

-- Grant schema ownership
ALTER SCHEMA production_catalog.analytics 
  OWNER TO `<service-principal-app-id>`;

-- Grant the service principal ability to create tables
GRANT CREATE TABLE ON SCHEMA production_catalog.analytics 
  TO `<service-principal-app-id>`;

-- Verify ownership
DESCRIBE CATALOG production_catalog;
DESCRIBE SCHEMA production_catalog.analytics;
```

## Step 3: Set Up Base Schema Permissions

Run these SQL commands as an admin user:

```sql
-- Grant USE privileges to groups (prerequisite for data access)
GRANT USE CATALOG ON CATALOG production_catalog 
  TO `developers_group`;

GRANT USE CATALOG ON CATALOG production_catalog 
  TO `business_users_group`;

GRANT USE SCHEMA ON SCHEMA production_catalog.analytics 
  TO `developers_group`;

GRANT USE SCHEMA ON SCHEMA production_catalog.analytics 
  TO `business_users_group`;

-- Default SELECT on schema for business users (applies to all tables)
GRANT SELECT ON SCHEMA production_catalog.analytics 
  TO `business_users_group`;

-- Default SELECT + MODIFY on schema for developers
GRANT SELECT, MODIFY ON SCHEMA production_catalog.analytics 
  TO `developers_group`;

-- Verify permissions
SHOW GRANTS ON CATALOG production_catalog;
SHOW GRANTS ON SCHEMA production_catalog.analytics;
```

> **Important:** These schema-level grants apply to all current and future tables in the schema. You can override per-table if needed.

## Step 4: Create Shared Cluster

### 4.1 Cluster Configuration

**Via Databricks UI:**
1. Go to Compute → Create compute
2. Configure:
   - Cluster name: `shared-analytics-cluster`
   - Access mode: Shared
   - Unity Catalog: Enabled
   - Databricks Runtime: 14.3 LTS or later
   - Autoscaling: Enabled (2-8 workers)
   - Auto Termination: 30 minutes
3. Click Create compute

### 4.2 Grant Cluster Permissions

1. Open the cluster
2. Go to Permissions tab
3. Add:
   - `developers_group` → Can Attach To
   - `business_users_group` → Can Attach To

**Via Databricks CLI:**

```bash
databricks clusters create --json '{
  "cluster_name": "shared-analytics-cluster",
  "spark_version": "14.3.x-scala2.12",
  "node_type_id": "i3.xlarge",
  "autoscale": {
    "min_workers": 2,
    "max_workers": 8
  },
  "auto_termination_minutes": 30,
  "data_security_mode": "USER_ISOLATION"
}'
```

## Step 5: Store Service Principal Credentials

### 5.1 Create Secret Scope

**Via Databricks CLI:**

```bash
# Create a secret scope
databricks secrets create-scope service-principals

# Verify scope was created
databricks secrets list-scopes
```

**Via Databricks UI:**
1. Go to `https://<workspace-url>/#secrets/createScope`
2. Scope name: `service-principals`
3. Manage Principal: All Users (or restrict as needed)
4. Click Create

### 5.2 Store Credentials

**Via Databricks CLI:**

```bash
# Store client ID
databricks secrets put-secret service-principals prod-sp-client-id
# Paste the client ID when prompted, then press Enter and Ctrl+D

# Store client secret
databricks secrets put-secret service-principals prod-sp-client-secret
# Paste the client secret when prompted, then press Enter and Ctrl+D

# Verify secrets were created (values are hidden)
databricks secrets list-secrets service-principals
```

**Via Databricks UI:**

```bash
# Use CLI for secrets - UI doesn't support secret creation
```

## Step 6: Permission Management Script

### 6.1 Create Notebook: `/Shared/scripts/grant_table_permissions`

**Language:** Python

**Code:**

```python
"""
Grant table permissions using service principal authentication
This script authenticates as a service principal and grants permissions on tables.
"""

import requests
import os
from typing import List, Optional

# ============================================================================
# CONFIGURATION
# ============================================================================

# Service Principal credentials (from Databricks Secrets)
CLIENT_ID = dbutils.secrets.get(scope="service-principals", key="prod-sp-client-id")
CLIENT_SECRET = dbutils.secrets.get(scope="service-principals", key="prod-sp-client-secret")

# Workspace URL
WORKSPACE_URL = spark.conf.get("spark.databricks.workspaceUrl")
WORKSPACE_HOST = f"https://{WORKSPACE_URL}"

# Catalog and schema
CATALOG = "production_catalog"
SCHEMA = "analytics"

# User groups
DEVELOPERS_GROUP = "developers_group"
BUSINESS_USERS_GROUP = "business_users_group"

# ============================================================================
# AUTHENTICATION
# ============================================================================

def get_service_principal_token(client_id: str, client_secret: str, workspace_host: str) -> str:
    """
    Authenticate as service principal and get OAuth token
    Uses OAuth 2.0 Client Credentials flow (M2M)
    """
    token_url = f"{workspace_host}/oidc/v1/token"
    
    response = requests.post(
        token_url,
        data={
            "grant_type": "client_credentials",
            "scope": "all-apis"
        },
        auth=(client_id, client_secret),
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    if response.status_code != 200:
        raise Exception(f"Failed to get token: {response.status_code} - {response.text}")
    
    token_data = response.json()
    return token_data["access_token"]


# ============================================================================
# PERMISSION MANAGEMENT
# ============================================================================

def grant_table_permissions(
    table_name: str,
    token: str,
    workspace_host: str,
    developers_group: str,
    business_users_group: str,
    additional_users: Optional[List[str]] = None
):
    """
    Grant permissions on a table using Unity Catalog API
    
    Args:
        table_name: Full table name (catalog.schema.table)
        token: OAuth access token
        workspace_host: Databricks workspace URL
        developers_group: Group to grant SELECT + MODIFY
        business_users_group: Group to grant SELECT only
        additional_users: Optional list of specific users to grant MODIFY
    """
    
    api_url = f"{workspace_host}/api/2.1/unity-catalog/permissions/table/{table_name}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Build permission changes
    changes = [
        # Business users: SELECT only (READ ONLY)
        {
            "principal": business_users_group,
            "add": ["SELECT"]
        },
        # Developers: SELECT + MODIFY (can insert/update/delete, but NOT drop)
        {
            "principal": developers_group,
            "add": ["SELECT", "MODIFY"]
        }
    ]
    
    # Add specific users if provided
    if additional_users:
        for user_email in additional_users:
            changes.append({
                "principal": user_email,
                "add": ["SELECT", "MODIFY"]
            })
    
    # Apply permissions
    response = requests.patch(
        api_url,
        headers=headers,
        json={"changes": changes}
    )
    
    if response.status_code not in [200, 201]:
        raise Exception(f"Failed to grant permissions: {response.status_code} - {response.text}")
    
    print(f"✅ Permissions granted on {table_name}")
    return response.json()


def revoke_dangerous_permissions(
    table_name: str,
    token: str,
    workspace_host: str,
    business_users_group: str
):
    """
    Explicitly revoke dangerous permissions from business users
    This ensures they cannot drop or alter tables
    """
    
    api_url = f"{workspace_host}/api/2.1/unity-catalog/permissions/table/{table_name}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Revoke dangerous privileges
    changes = [
        {
            "principal": business_users_group,
            "remove": ["MODIFY", "ALL_PRIVILEGES", "MANAGE"]
        }
    ]
    
    response = requests.patch(
        api_url,
        headers=headers,
        json={"changes": changes}
    )
    
    if response.status_code not in [200, 201]:
        print(f"⚠️  Warning: Could not revoke permissions (may not exist): {response.text}")
    else:
        print(f"✅ Dangerous permissions revoked from {business_users_group}")


def list_table_permissions(table_name: str, token: str, workspace_host: str):
    """
    List current permissions on a table (for verification)
    """
    
    api_url = f"{workspace_host}/api/2.1/unity-catalog/permissions/table/{table_name}"
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.get(api_url, headers=headers)
    
    if response.status_code != 200:
        raise Exception(f"Failed to list permissions: {response.status_code} - {response.text}")
    
    return response.json()


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main(table_name: str, additional_users: Optional[List[str]] = None):
    """
    Main function to grant permissions on a table
    
    Args:
        table_name: Full table name (catalog.schema.table)
        additional_users: Optional list of specific users to grant MODIFY
    """
    
    print(f"🔐 Authenticating as service principal...")
    token = get_service_principal_token(CLIENT_ID, CLIENT_SECRET, WORKSPACE_HOST)
    print(f"✅ Authentication successful")
    
    print(f"\n📋 Granting permissions on {table_name}...")
    
    # Step 1: Revoke dangerous permissions from business users (safety check)
    revoke_dangerous_permissions(
        table_name=table_name,
        token=token,
        workspace_host=WORKSPACE_HOST,
        business_users_group=BUSINESS_USERS_GROUP
    )
    
    # Step 2: Grant appropriate permissions
    grant_table_permissions(
        table_name=table_name,
        token=token,
        workspace_host=WORKSPACE_HOST,
        developers_group=DEVELOPERS_GROUP,
        business_users_group=BUSINESS_USERS_GROUP,
        additional_users=additional_users
    )
    
    # Step 3: Verify permissions
    print(f"\n🔍 Verifying permissions...")
    permissions = list_table_permissions(table_name, token, WORKSPACE_HOST)
    
    print(f"\n✅ Current permissions on {table_name}:")
    for privilege_assignment in permissions.get("privilege_assignments", []):
        principal = privilege_assignment.get("principal")
        privileges = privilege_assignment.get("privileges", [])
        print(f"  - {principal}: {', '.join(privileges)}")
    
    print(f"\n🎉 Permission configuration complete!")


# ============================================================================
# NOTEBOOK EXECUTION
# ============================================================================

# Create widgets for parameters
dbutils.widgets.text("table_name", "", "Full Table Name (catalog.schema.table)")
dbutils.widgets.text("additional_users", "", "Additional Users (comma-separated emails)")

# Get parameters
table_name = dbutils.widgets.get("table_name")
additional_users_str = dbutils.widgets.get("additional_users")

# Parse additional users
additional_users = None
if additional_users_str:
    additional_users = [u.strip() for u in additional_users_str.split(",")]

# Execute
if not table_name:
    raise ValueError("table_name parameter is required")

main(table_name=table_name, additional_users=additional_users)
```

## Step 7: Table Creation Job

### 7.1 Create Notebook: `/Shared/jobs/create_tables_job`

**Language:** Python

**Code:**

```python
"""
Job to create tables with service principal ownership
This job runs as the service principal, so all tables created are owned by the SP.
"""

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

# ============================================================================
# CONFIGURATION
# ============================================================================

CATALOG = "production_catalog"
SCHEMA = "analytics"

# ============================================================================
# TABLE CREATION
# ============================================================================

def create_customer_metrics_table():
    """
    Example: Create customer metrics table
    Since job runs as service principal, SP becomes the owner automatically
    """
    
    print("📊 Creating customer_metrics table...")
    
    spark.sql(f"""
      CREATE OR REPLACE TABLE {CATALOG}.{SCHEMA}.customer_metrics AS
      SELECT 
        customer_id,
        COUNT(*) as order_count,
        SUM(revenue) as total_revenue,
        MAX(order_date) as last_order_date
      FROM {CATALOG}.raw.orders
      GROUP BY customer_id
    """)
    
    print("✅ Table created. Owner: service_principal_prod")
    
    return f"{CATALOG}.{SCHEMA}.customer_metrics"


def create_product_sales_table():
    """
    Example: Create product sales table
    """
    
    print("📊 Creating product_sales table...")
    
    spark.sql(f"""
      CREATE OR REPLACE TABLE {CATALOG}.{SCHEMA}.product_sales AS
      SELECT 
        product_id,
        DATE_TRUNC('month', order_date) as month,
        COUNT(*) as order_count,
        SUM(quantity) as total_quantity,
        SUM(revenue) as total_revenue
      FROM {CATALOG}.raw.orders
      GROUP BY product_id, DATE_TRUNC('month', order_date)
    """)
    
    print("✅ Table created. Owner: service_principal_prod")
    
    return f"{CATALOG}.{SCHEMA}.product_sales"


# ============================================================================
# MAIN EXECUTION
# ============================================================================

# Create tables
tables_created = []

try:
    table_name = create_customer_metrics_table()
    tables_created.append(table_name)
except Exception as e:
    print(f"❌ Error creating customer_metrics: {e}")

try:
    table_name = create_product_sales_table()
    tables_created.append(table_name)
except Exception as e:
    print(f"❌ Error creating product_sales: {e}")

# Store table names for next task
dbutils.jobs.taskValues.set(key="tables_created", value=",".join(tables_created))

print(f"\n✅ Created {len(tables_created)} tables:")
for table in tables_created:
    print(f"  - {table}")
```

### 7.2 Create Notebook: `/Shared/jobs/grant_permissions_wrapper`

**Language:** Python

**Code:**

```python
"""
Wrapper to call the permission script for multiple tables
"""

# Get tables created from previous task
tables_str = dbutils.jobs.taskValues.get(taskKey="create_tables", key="tables_created", default="")

if not tables_str:
    print("⚠️  No tables to process")
    dbutils.notebook.exit("No tables created")

tables = tables_str.split(",")

print(f"📋 Processing {len(tables)} tables...")

# Grant permissions for each table
for table_name in tables:
    print(f"\n{'='*60}")
    print(f"Processing: {table_name}")
    print(f"{'='*60}")
    
    try:
        dbutils.notebook.run(
            "/Shared/scripts/grant_table_permissions",
            timeout_seconds=300,
            arguments={
                "table_name": table_name,
                "additional_users": ""
            }
        )
        print(f"✅ Permissions granted for {table_name}")
    except Exception as e:
        print(f"❌ Error granting permissions for {table_name}: {e}")

print(f"\n🎉 Permission grant process complete!")
```

## Step 8: Automated Workflow

### 8.1 Create Databricks Job

**Via Databricks UI:**
1. Go to Workflows → Create Job
2. Configure:
   - Job name: `Create Tables and Grant Permissions`
   - Run as: `service_principal_prod`
3. Add Task 1:
   - Task name: `create_tables`
   - Type: Notebook
   - Notebook path: `/Shared/jobs/create_tables_job`
   - Cluster: New job cluster (or serverless)
   - Cluster configuration:
     - Runtime: 14.3 LTS or later
     - Node type: i3.xlarge
     - Workers: 2-8 (autoscaling)
4. Add Task 2:
   - Task name: `grant_permissions`
   - Type: Notebook
   - Notebook path: `/Shared/jobs/grant_permissions_wrapper`
   - Cluster: Reuse cluster from create_tables
   - Depends on: `create_tables`
5. Schedule (optional):
   - Trigger: Scheduled
   - Schedule: Daily at 2:00 AM UTC
   - Timezone: UTC
6. Click Create

### 8.2 Job Configuration JSON (Alternative)

```json
{
  "name": "Create Tables and Grant Permissions",
  "run_as": {
    "service_principal_name": "service_principal_prod"
  },
  "tasks": [
    {
      "task_key": "create_tables",
      "notebook_task": {
        "notebook_path": "/Shared/jobs/create_tables_job",
        "source": "WORKSPACE"
      },
      "new_cluster": {
        "spark_version": "14.3.x-scala2.12",
        "node_type_id": "i3.xlarge",
        "autoscale": {
          "min_workers": 2,
          "max_workers": 8
        },
        "data_security_mode": "SINGLE_USER"
      }
    },
    {
      "task_key": "grant_permissions",
      "depends_on": [
        {
          "task_key": "create_tables"
        }
      ],
      "notebook_task": {
        "notebook_path": "/Shared/jobs/grant_permissions_wrapper",
        "source": "WORKSPACE"
      },
      "existing_cluster_id": "{{tasks.create_tables.cluster_id}}"
    }
  ],
  "schedule": {
    "quartz_cron_expression": "0 0 2 * * ?",
    "timezone_id": "UTC"
  }
}
```

## Testing & Verification

### Test 1: Verify Service Principal Ownership

```sql
-- Check catalog ownership
DESCRIBE CATALOG production_catalog;
-- Expected: owner = <service-principal-app-id>

-- Check schema ownership
DESCRIBE SCHEMA production_catalog.analytics;
-- Expected: owner = <service-principal-app-id>
```

### Test 2: Run Job Manually

1. Go to Workflows → Select your job
2. Click Run now
3. Monitor the run:
   - Task 1 should create tables
   - Task 2 should grant permissions
   - Check for errors in logs

### Test 3: Verify Table Ownership

```sql
-- Check table ownership
DESCRIBE TABLE EXTENDED production_catalog.analytics.customer_metrics;
-- Look for: Owner = <service-principal-app-id>

-- Check table permissions
SHOW GRANTS ON TABLE production_catalog.analytics.customer_metrics;
-- Expected:
--   - business_users_group: SELECT
--   - developers_group: SELECT, MODIFY
```

### Test 4: Developer Access (on Shared Cluster)

```python
# As a developer user on the shared cluster

# ✅ Should work: Query data
df = spark.sql("SELECT * FROM production_catalog.analytics.customer_metrics LIMIT 10")
display(df)

# ✅ Should work: Insert data
spark.sql("""
  INSERT INTO production_catalog.analytics.customer_metrics
  VALUES (99999, 5, 1000.00, '2026-08-02')
""")

# ❌ Should FAIL: Drop table
spark.sql("DROP TABLE production_catalog.analytics.customer_metrics")
# Expected error: User does not have MANAGE privilege
```

### Test 5: Business User Access (on Shared Cluster)

```python
# As a business user on the shared cluster

# ✅ Should work: Query data
df = spark.sql("SELECT * FROM production_catalog.analytics.customer_metrics LIMIT 10")
display(df)

# ❌ Should FAIL: Insert data
spark.sql("""
  INSERT INTO production_catalog.analytics.customer_metrics
  VALUES (99999, 5, 1000.00, '2026-08-02')
""")
# Expected error: User does not have MODIFY privilege

# ❌ Should FAIL: Drop table
spark.sql("DROP TABLE production_catalog.analytics.customer_metrics")
# Expected error: User does not have MANAGE privilege
```

### Test 6: Verify Permission Script

```python
# Run the permission script manually
dbutils.notebook.run(
    "/Shared/scripts/grant_table_permissions",
    timeout_seconds=300,
    arguments={
        "table_name": "production_catalog.analytics.customer_metrics",
        "additional_users": "your.email@company.com"
    }
)

# Check output for:
# ✅ Authentication successful
# ✅ Permissions granted
# ✅ Current permissions listed
```

## Monitoring & Auditing

### Monitor Table Access

```sql
-- View who's accessing tables
SELECT 
  event_time,
  user_identity.email,
  request_params.full_name_arg as table_name,
  action_name,
  response.status_code
FROM system.access.audit
WHERE 
  service_name = 'unityCatalog'
  AND catalog_name = 'production_catalog'
  AND event_date >= current_date() - INTERVAL 7 DAYS
ORDER BY event_time DESC
LIMIT 100;
```

### Monitor Failed DROP Attempts

```sql
-- Track unauthorized DROP attempts
SELECT 
  event_time,
  user_identity.email,
  request_params.full_name_arg as table_name,
  action_name,
  response.status_code,
  response.error_message
FROM system.access.audit
WHERE 
  service_name = 'unityCatalog'
  AND action_name = 'deleteTable'
  AND response.status_code != 200
  AND event_date >= current_date() - INTERVAL 7 DAYS
ORDER BY event_time DESC;
```

### Monitor Permission Changes

```sql
-- Track permission grants/revokes
SELECT 
  event_time,
  user_identity.email,
  request_params.securable_full_name as object_name,
  action_name,
  request_params.changes
FROM system.access.audit
WHERE 
  service_name = 'unityCatalog'
  AND action_name IN ('updatePermissions', 'grantPermission', 'revokePermission')
  AND event_date >= current_date() - INTERVAL 7 DAYS
ORDER BY event_time DESC;
```

### Monitor Job Runs

```sql
-- View job run history
SELECT 
  run_id,
  job_id,
  start_time,
  end_time,
  result_state,
  run_duration
FROM system.lakeflow.job_run_timeline
WHERE 
  job_name = 'Create Tables and Grant Permissions'
  AND start_time >= current_date() - INTERVAL 7 DAYS
ORDER BY start_time DESC;
```

## Troubleshooting

### Issue 1: "Failed to get token" Error

**Symptoms:**

```
Failed to get token: 401 - Unauthorized
```

**Solutions:**

1. Verify client ID and secret are correct:

```python
# Test retrieval
client_id = dbutils.secrets.get(scope="service-principals", key="prod-sp-client-id")
print(f"Client ID length: {len(client_id)}")
# Should be 36 characters (UUID format)
```

2. Regenerate OAuth secret if needed (admin required)
3. Check service principal is active:

```sql
-- As admin
SELECT * FROM system.access.service_principals 
WHERE application_id = '<your-client-id>';
```

### Issue 2: "Permission denied" When Granting Permissions

**Symptoms:**

```
Failed to grant permissions: 403 - Permission denied
```

**Solutions:**

1. Verify service principal owns the table:

```sql
DESCRIBE TABLE EXTENDED production_catalog.analytics.customer_metrics;
```

2. Verify service principal has necessary privileges:

```sql
SHOW GRANTS ON CATALOG production_catalog;
SHOW GRANTS ON SCHEMA production_catalog.analytics;
```

3. Check if service principal is added to workspace

### Issue 3: Users Can't See Tables

**Symptoms:**
- Users get "Table not found" error
- Tables don't appear in Catalog Explorer

**Solutions:**

1. Grant USE CATALOG and USE SCHEMA:

```sql
GRANT USE CATALOG ON CATALOG production_catalog TO `<user-or-group>`;
GRANT USE SCHEMA ON SCHEMA production_catalog.analytics TO `<user-or-group>`;
```

2. Grant SELECT permission:

```sql
GRANT SELECT ON TABLE production_catalog.analytics.customer_metrics TO `<user-or-group>`;
```

3. Verify user is in the correct group:

```sql
-- As admin
SHOW GROUPS;
```

### Issue 4: Job Fails with "Cluster not found"

**Symptoms:**

```
Cluster <cluster-id> not found
```

**Solutions:**
1. Use job cluster instead of existing cluster
2. Ensure cluster configuration is valid
3. Check service principal has permission to create clusters

### Issue 5: "Table already exists" Error

**Symptoms:**

```
Table production_catalog.analytics.customer_metrics already exists
```

**Solutions:**
1. Use `CREATE OR REPLACE TABLE` instead of `CREATE TABLE`
2. Or drop table first (as service principal):

```sql
DROP TABLE IF EXISTS production_catalog.analytics.customer_metrics;
```

### Issue 6: Shared Cluster Access Denied

**Symptoms:**
- Users can't attach to shared cluster
- "Access denied" when starting cluster

**Solutions:**
1. Go to cluster → Permissions
2. Grant cluster permissions:
   - Add group with "Can Attach To" permission
3. Verify cluster access mode is "Shared"
4. Check Unity Catalog is enabled on cluster

## Quick Reference

### Key SQL Commands

```sql
-- Check ownership
DESCRIBE CATALOG <catalog>;
DESCRIBE SCHEMA <catalog>.<schema>;
DESCRIBE TABLE EXTENDED <catalog>.<schema>.<table>;

-- Check permissions
SHOW GRANTS ON CATALOG <catalog>;
SHOW GRANTS ON SCHEMA <catalog>.<schema>;
SHOW GRANTS ON TABLE <catalog>.<schema>.<table>;

-- Transfer ownership
ALTER CATALOG <catalog> OWNER TO `<principal>`;
ALTER SCHEMA <catalog>.<schema> OWNER TO `<principal>`;
ALTER TABLE <catalog>.<schema>.<table> OWNER TO `<principal>`;

-- Grant permissions
GRANT <privilege> ON <object-type> <object-name> TO `<principal>`;

-- Revoke permissions
REVOKE <privilege> ON <object-type> <object-name> FROM `<principal>`;
```

### Common Privileges

| Privilege | Description | Allows DROP? |
|---|---|---|
| SELECT | Read data | ❌ No |
| MODIFY | Insert/Update/Delete data | ❌ No |
| ALL PRIVILEGES | All operations except MANAGE | ❌ No |
| MANAGE | Grant/revoke permissions | ❌ No |
| Owner | Full control | ✅ Yes |

### Service Principal Token Generation (Manual)

```bash
# Get token via curl
curl -X POST https://<workspace-url>/oidc/v1/token \
  -u "<client-id>:<client-secret>" \
  -d "grant_type=client_credentials&scope=all-apis"
```

### Databricks CLI Commands

```bash
# List service principals
databricks service-principals list

# List secrets in scope
databricks secrets list-secrets service-principals

# List jobs
databricks jobs list

# Run job
databricks jobs run-now --job-id <job-id>

# Get job run status
databricks jobs get-run --run-id <run-id>
```

## Cost Optimization

### Estimated Monthly Costs

**Shared Cluster (8 hours/day, 20 days/month):**

```
1 cluster × $2/DBU × 8 hours/day × 20 days × 4 DBU/hour
= $1,280/month
```

**Job Cluster (1 hour/day, 30 days/month):**

```
1 cluster × $2/DBU × 1 hour/day × 30 days × 2 DBU/hour
= $120/month
```

**Total:** ~$1,400/month

### Cost Savings Tips

1. Use serverless compute for jobs (if available)
2. Enable autoscaling on shared cluster
3. Set auto-termination to 30 minutes
4. Use spot instances for non-critical workloads
5. Schedule jobs during off-peak hours

## Security Best Practices

- ✅ Never hardcode credentials — Always use Databricks Secrets
- ✅ Use service principals for automation — Not user accounts
- ✅ Grant least privilege — Only what's needed
- ✅ Use groups, not individual users — Easier to manage
- ✅ Monitor audit logs regularly — Detect unauthorized access
- ✅ Rotate service principal secrets — Every 90 days
- ✅ Document ownership — Who owns what
- ✅ Test permissions regularly — Verify access controls work

## Next Steps

- ✅ Complete all setup steps (1-8)
- ✅ Run tests to verify configuration
- ✅ Train developers on new workflow
- ✅ Set up monitoring dashboards
- ✅ Document any custom modifications
- ✅ Schedule regular permission audits
- ✅ Plan for service principal secret rotation

## Support & Resources

- Databricks Documentation: https://docs.databricks.com/
- Unity Catalog Best Practices: https://docs.databricks.com/data-governance/unity-catalog/best-practices.html
- Service Principal Authentication: https://docs.databricks.com/dev-tools/auth/oauth-m2m.html
- Audit Logs Reference: https://docs.databricks.com/admin/account-settings/audit-logs.html

---

**Document Version:** 1.0

**Last Updated:** 2026-08-02

**Author:** Databricks Implementation Team