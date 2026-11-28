import re
from typing import Protocol


class SQLExecutor(Protocol):
    def sql(self, query: str) -> object: ...


def ensure_catalog_structure(spark: SQLExecutor, catalog: str) -> None:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", catalog):
        raise ValueError(f"Invalid catalog identifier: {catalog!r}")

    quoted_catalog = f"`{catalog}`"
    spark.sql(f"CREATE CATALOG IF NOT EXISTS {quoted_catalog}")

    for schema in ("bronze", "silver", "gold"):
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS {quoted_catalog}.`{schema}`")

    spark.sql(
        f"CREATE VOLUME IF NOT EXISTS {quoted_catalog}.`bronze`.`raw`"
    )
