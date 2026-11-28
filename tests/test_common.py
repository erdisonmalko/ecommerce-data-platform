from io import StringIO
from types import SimpleNamespace

import pytest

from common import catalog as catalog_module
from common.catalog import ensure_catalog_structure, get_shared_owner
from common.config import get_bronze_source_path, get_catalog, get_table_name
from common.logger import get_logger


def test_ensure_catalog_structure_creates_catalog_schemas_and_volume():
    statements = []
    spark = SimpleNamespace(sql=statements.append)

    ensure_catalog_structure(spark, "ecommerce_dev")

    assert statements == [
        "CREATE CATALOG IF NOT EXISTS `ecommerce_dev`",
        "CREATE SCHEMA IF NOT EXISTS `ecommerce_dev`.`bronze`",
        "CREATE SCHEMA IF NOT EXISTS `ecommerce_dev`.`silver`",
        "CREATE SCHEMA IF NOT EXISTS `ecommerce_dev`.`gold`",
        "CREATE VOLUME IF NOT EXISTS `ecommerce_dev`.`bronze`.`raw`",
    ]


def test_ensure_catalog_structure_rejects_invalid_catalog_identifier():
    spark = SimpleNamespace(sql=lambda query: None)

    with pytest.raises(ValueError, match="Invalid catalog identifier"):
        ensure_catalog_structure(spark, "ecommerce_dev; DROP CATALOG")


def test_get_shared_owner_reads_databricks_secret(monkeypatch):
    requests = []
    logger = SimpleNamespace(info=lambda message, *args: None)
    monkeypatch.setattr(catalog_module, "logger", logger)

    def get_secret(scope, key):
        requests.append((scope, key))
        return "owner@example.com"

    dbutils = SimpleNamespace(secrets=SimpleNamespace(get=get_secret))

    assert get_shared_owner(dbutils) == "owner@example.com"
    assert requests == [("ecommerce_scope", "shared_owner")]


def test_get_shared_owner_logs_and_skips_when_secret_is_unavailable(monkeypatch):
    error_messages = []
    logger = SimpleNamespace(
        exception=lambda message, *args: error_messages.append(message),
    )
    monkeypatch.setattr(catalog_module, "logger", logger)

    def get_secret(scope, key):
        raise KeyError("secret not found")

    dbutils = SimpleNamespace(secrets=SimpleNamespace(get=get_secret))

    assert get_shared_owner(dbutils) is None
    assert "skipping catalog grant" in error_messages[-1]


def test_ensure_catalog_structure_grants_catalog_to_shared_owner(monkeypatch):
    statements = []
    info_messages = []
    logger = SimpleNamespace(
        info=lambda message, *args: info_messages.append(
            message % args if args else message
        ),
    )
    monkeypatch.setattr(catalog_module, "logger", logger)
    spark = SimpleNamespace(sql=statements.append)

    ensure_catalog_structure(spark, "ecommerce_prod", "owner@example.com")

    assert statements[-2:] == [
        "GRANT ALL PRIVILEGES ON CATALOG `ecommerce_prod` TO `owner@example.com`",
        "GRANT USE SCHEMA, READ VOLUME, WRITE VOLUME ON CATALOG "
        "`ecommerce_prod` TO `owner@example.com`",
    ]
    assert "Granted ALL PRIVILEGES" in info_messages[1]
    assert "Granted schema and volume access" in info_messages[-1]


def test_ensure_catalog_structure_logs_when_shared_owner_is_not_configured(
    monkeypatch,
):
    log_messages = []
    logger = SimpleNamespace(
        info=lambda message, *args: log_messages.append(message),
    )
    monkeypatch.setattr(catalog_module, "logger", logger)

    ensure_catalog_structure(SimpleNamespace(sql=lambda query: None), "ecommerce_dev")

    assert "skipping catalog grant" in log_messages[-1]


def test_ensure_catalog_structure_continues_when_catalog_grant_fails(monkeypatch):
    statements = []
    error_messages = []
    logger = SimpleNamespace(
        info=lambda message, *args: None,
        exception=lambda message, *args: error_messages.append(message),
    )
    monkeypatch.setattr(catalog_module, "logger", logger)

    def execute(query):
        statements.append(query)
        if query.startswith("GRANT"):
            raise RuntimeError("grant denied")

    spark = SimpleNamespace(sql=execute)

    ensure_catalog_structure(spark, "ecommerce_prod", "owner@example.com")

    assert len(statements) == 7
    assert statements[-2].startswith("GRANT ALL PRIVILEGES")
    assert statements[-1].startswith("GRANT USE SCHEMA, READ VOLUME, WRITE VOLUME")
    assert len(error_messages) == 2
    assert "continuing without this grant" in error_messages[-1]


def test_get_catalog_reads_catalog_widget():
    requested_names = []

    def get_widget(name):
        requested_names.append(name)
        return "ecommerce_dev"

    dbutils = SimpleNamespace(widgets=SimpleNamespace(get=get_widget))

    assert get_catalog(dbutils) == "ecommerce_dev"
    assert requested_names == ["catalog"]


def test_get_bronze_source_path_uses_catalog_widget():
    dbutils = SimpleNamespace(
        widgets=SimpleNamespace(get=lambda name: "ecommerce_dev")
    )

    assert get_bronze_source_path("orders.json", dbutils) == (
        "/Volumes/ecommerce_dev/bronze/raw/orders.json"
    )


def test_get_table_name_builds_fully_qualified_name():
    assert get_table_name("ecommerce_prod", "gold", "fact_sales") == (
        "ecommerce_prod.gold.fact_sales"
    )


def test_get_logger_emits_info_and_reuses_handler():
    logger = get_logger("tests.common.logger")
    handler = logger.handlers[0]
    original_stream = handler.stream
    output = StringIO()

    handler.setStream(output)
    try:
        logger.info("unit test message")
        assert "INFO tests.common.logger - unit test message" in output.getvalue()
        assert get_logger("tests.common.logger") is logger
        assert len(logger.handlers) == 1
    finally:
        handler.setStream(original_stream)
