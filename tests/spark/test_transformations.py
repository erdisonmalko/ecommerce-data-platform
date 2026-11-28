import json
from datetime import date, datetime

from common.spark import read_json_with_metadata
from gold.transformations import (
    build_customer_dimension,
    build_date_dimension,
    build_fact_sales,
    build_product_dimension,
)
from pyspark.sql import functions as F
from silver.transformations import (
    transform_customers,
    transform_orders,
    transform_products,
)


def test_read_json_with_metadata(spark, tmp_path):
    source_path = tmp_path / "customers.json"
    source_path.write_text(json.dumps([{"customer_id": 7, "name": "Ada"}]))

    record = read_json_with_metadata(spark, str(source_path)).first()

    assert record["customer_id"] == 7
    assert record["_source_file"] == str(source_path)
    assert record["_ingestion_timestamp"] is not None


def test_transform_customers_normalizes_quarantines_and_deduplicates(spark):
    rows = [
        (1, "Old", "Name", "OLD@example.com", "us", datetime(2026, 1, 1)),
        (1, "New", "Name", "NEW@example.com", "ca", datetime(2026, 1, 2)),
        (2, "No", "Email", None, "gb", datetime(2026, 1, 3)),
    ]
    schema = (
        "customer_id long, first_name string, last_name string, email string, "
        "country string, _ingestion_timestamp timestamp"
    )

    customers_df, quarantined_df = transform_customers(
        spark.createDataFrame(rows, schema)
    )

    customer = customers_df.first()
    assert customer["customer_id"] == 1
    assert customer["first_name"] == "New"
    assert customer["email"] == "new@example.com"
    assert customer["country"] == "CA"

    quarantined = quarantined_df.first()
    assert quarantined["customer_id"] == 2
    assert quarantined["_quarantine_reason"] == "Missing email"


def test_transform_products_normalizes_and_quarantines_invalid_products(spark):
    rows = [
        (1, " Old name ", "electronics", 10.0, "2026-01-01", datetime(2026, 1, 1)),
        (1, " New name ", " home ", 12.0, "2026-01-01", datetime(2026, 1, 2)),
        (2, " ", "books", 5.0, "2026-01-01", datetime(2026, 1, 3)),
        (3, "Broken price", "books", -1.0, "2026-01-01", datetime(2026, 1, 4)),
    ]
    schema = (
        "product_id long, product_name string, category string, price double, "
        "created_at string, _ingestion_timestamp timestamp"
    )

    products_df, quarantined_df = transform_products(spark.createDataFrame(rows, schema))

    product = products_df.first()
    assert product["product_id"] == 1
    assert product["product_name"] == "New name"
    assert product["category"] == "HOME"

    reasons = {
        row["product_id"]: row["_quarantine_reason"]
        for row in quarantined_df.collect()
    }
    assert reasons == {2: "Missing product_name", 3: "Invalid price"}


def test_transform_orders_checks_references_and_quarantines_invalid_rows(spark):
    order_rows = [
        (1, 10, 100, 2, "2025-01-02", 12.5, datetime(2026, 1, 1)),
        (2, 99, 100, 1, "2025-01-02", 12.5, datetime(2026, 1, 2)),
        (3, 10, 100, 0, "2025-01-02", 12.5, datetime(2026, 1, 3)),
        (4, 10, 100, 1, "2025-01-02", -1.0, datetime(2026, 1, 4)),
        (5, 10, 100, 1, "not-a-date", 12.5, datetime(2026, 1, 5)),
    ]
    order_schema = (
        "order_id long, customer_id long, product_id long, quantity long, "
        "order_date string, unit_price double, _ingestion_timestamp timestamp"
    )
    customers_df = spark.createDataFrame([(10,)], "customer_id long")
    products_df = spark.createDataFrame([(100,)], "product_id long")

    orders_df, quarantined_df = transform_orders(
        spark.createDataFrame(order_rows, order_schema),
        customers_df,
        products_df,
    )

    assert [row["order_id"] for row in orders_df.collect()] == [1]
    reasons = {
        row["order_id"]: row["_quarantine_reason"]
        for row in quarantined_df.collect()
    }
    assert reasons == {
        2: "Customer does not exist",
        3: "Invalid quantity",
        4: "Invalid unit_price",
        5: "Missing or invalid order_date",
    }


def test_gold_dimensions_and_fact(spark):
    customers_df = spark.createDataFrame(
        [
            (2, "Bea", "Two", "bea@example.com", "CA"),
            (1, "Ada", "One", "ada@example.com", "US"),
        ],
        "customer_id long, first_name string, last_name string, email string, country string",
    )
    products_df = spark.createDataFrame(
        [
            (20, "Keyboard", "Electronics", 25.0, datetime(2024, 1, 1)),
            (10, "Mouse", "Electronics", 10.0, datetime(2024, 1, 1)),
        ],
        "product_id long, product_name string, category string, price double, created_at timestamp",
    )
    orders_df = spark.createDataFrame(
        [(100, 1, 10, 2, date(2024, 2, 29), 9.99)],
        "order_id long, customer_id long, product_id long, quantity long, "
        "order_date date, unit_price double",
    )

    dim_customers_df = build_customer_dimension(customers_df)
    dim_products_df = build_product_dimension(products_df)
    dim_date_df = build_date_dimension(orders_df)
    fact_df = build_fact_sales(
        orders_df,
        dim_customers_df,
        dim_products_df,
        dim_date_df,
    )

    customer_keys = {
        row["customer_id"]: row["customer_key"]
        for row in dim_customers_df.collect()
    }
    product_keys = {
        row["product_id"]: row["product_key"]
        for row in dim_products_df.collect()
    }
    assert customer_keys == {1: 1, 2: 2}
    assert product_keys == {10: 1, 20: 2}

    leap_day = dim_date_df.filter(F.col("date") == date(2024, 2, 29)).first()
    assert leap_day["date_key"] == 20240229
    assert leap_day["day"] == 29
    assert leap_day["quarter"] == 1
    assert leap_day["year"] == 2024
    assert dim_date_df.count() == 366

    fact = fact_df.first()
    assert fact["order_id"] == 100
    assert fact["customer_key"] == customer_keys[1]
    assert fact["product_key"] == product_keys[10]
    assert fact["date_key"] == 20240229
    assert fact["total_amount"] == 19.98
