from io import StringIO
from types import SimpleNamespace

import pytest

from common.catalog import ensure_catalog_structure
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
