import re
from typing import Protocol

from common.logger import get_logger


logger = get_logger(__name__)

SHARED_OWNER_SECRET_SCOPE = "ecommerce_scope"
SHARED_OWNER_SECRET_KEY = "shared_owner"


class SQLExecutor(Protocol):
    def sql(self, query: str) -> object: ...


class SecretStore(Protocol):
    def get(self, scope: str, key: str) -> str: ...


class DatabricksUtils(Protocol):
    secrets: SecretStore


def get_shared_owner(dbutils: DatabricksUtils) -> str | None:
    try:
        shared_owner = dbutils.secrets.get(
            scope=SHARED_OWNER_SECRET_SCOPE,
            key=SHARED_OWNER_SECRET_KEY,
        )
    except Exception:
        logger.exception(
            "Could not read the shared owner from secret scope %s, key %s; "
            "skipping catalog grant",
            SHARED_OWNER_SECRET_SCOPE,
            SHARED_OWNER_SECRET_KEY,
        )
        return None

    if shared_owner:
        logger.info(
            "Retrieved shared owner from secret scope %s",
            SHARED_OWNER_SECRET_SCOPE,
        )
    else:
        logger.info("Shared-owner secret is empty; skipping catalog grant")
    return shared_owner


def ensure_catalog_structure(
    spark: SQLExecutor,
    catalog: str,
    shared_owner: str | None = None,
) -> None:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", catalog):
        raise ValueError(f"Invalid catalog identifier: {catalog!r}")

    quoted_catalog = f"`{catalog}`"
    spark.sql(f"CREATE CATALOG IF NOT EXISTS {quoted_catalog}")

    for schema in ("bronze", "silver", "gold"):
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS {quoted_catalog}.`{schema}`")

    spark.sql(
        f"CREATE VOLUME IF NOT EXISTS {quoted_catalog}.`bronze`.`raw`"
    )

    principal = (shared_owner or "").strip()
    if not principal:
        logger.info("Shared owner is not configured; skipping catalog grant")
        return
    if "\n" in principal or "\r" in principal:
        logger.warning(
            "Shared owner contains a line break; skipping catalog grant"
        )
        return

    quoted_principal = f"`{principal.replace('`', '``')}`"
    grants = (
        (
            "ALL PRIVILEGES",
            f"GRANT ALL PRIVILEGES ON CATALOG {quoted_catalog} TO {quoted_principal}",
        ),
        (
            "schema and volume access",
            f"GRANT USE SCHEMA, READ VOLUME, WRITE VOLUME ON CATALOG "
            f"{quoted_catalog} TO {quoted_principal}",
        ),
    )
    for grant_name, statement in grants:
        logger.info("Attempting to grant %s on catalog %s", grant_name, catalog)
        try:
            spark.sql(statement)
        except Exception:
            logger.exception(
                "Grant of %s on catalog %s failed; continuing without this grant",
                grant_name,
                catalog,
            )
        else:
            logger.info("Granted %s on catalog %s", grant_name, catalog)
