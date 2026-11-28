# Databricks notebook source

from pyspark.sql import functions as F
from pyspark.sql.window import Window


catalog = dbutils.widgets.get("catalog")

source_table = f"{catalog}.bronze.orders"

customers_table = f"{catalog}.silver.customers"

products_table = f"{catalog}.silver.products"

target_table = f"{catalog}.silver.orders"

quarantine_table = f"{catalog}.silver.quarantine_orders"


# Read Bronze orders
orders_df = spark.table(source_table)


# Read Silver reference tables
customers_df = (
    spark.table(customers_table)
    .select(
        F.col("customer_id").alias("_customer_id")
    )
    .dropDuplicates()
)


products_df = (
    spark.table(products_table)
    .select(
        F.col("product_id").alias("_product_id")
    )
    .dropDuplicates()
)


# Normalize order fields
normalized_df = (
    orders_df
    .withColumn(
        "order_date",
        F.to_date(F.col("order_date"))
    )
)


# Referential integrity checks
validated_df = (
    normalized_df
    .join(
        customers_df,
        normalized_df.customer_id == customers_df._customer_id,
        "left"
    )
    .join(
        products_df,
        normalized_df.product_id == products_df._product_id,
        "left"
    )
)


# Identify invalid records
invalid_condition = (
    F.col("order_id").isNull()
    | F.col("customer_id").isNull()
    | F.col("product_id").isNull()
    | F.col("quantity").isNull()
    | (F.col("quantity") <= 0)
    | F.col("order_date").isNull()
    | F.col("_customer_id").isNull()
    | F.col("_product_id").isNull()
)


# Quarantine invalid orders
quarantine_df = (
    validated_df
    .filter(invalid_condition)
    .withColumn(
        "_quarantine_reason",
        F.when(
            F.col("order_id").isNull(),
            F.lit("Missing order_id")
        )
        .when(
            F.col("customer_id").isNull(),
            F.lit("Missing customer_id")
        )
        .when(
            F.col("product_id").isNull(),
            F.lit("Missing product_id")
        )
        .when(
            F.col("quantity").isNull(),
            F.lit("Missing quantity")
        )
        .when(
            F.col("quantity") <= 0,
            F.lit("Invalid quantity")
        )
        .when(
            F.col("order_date").isNull(),
            F.lit("Missing or invalid order_date")
        )
        .when(
            F.col("_customer_id").isNull(),
            F.lit("Customer does not exist")
        )
        .when(
            F.col("_product_id").isNull(),
            F.lit("Product does not exist")
        )
    )
    .drop(
        "_customer_id",
        "_product_id"
    )
)


# Keep valid orders
valid_df = (
    validated_df
    .filter(~invalid_condition)
    .drop(
        "_customer_id",
        "_product_id"
    )
)


# Deduplicate by order_id
dedup_window = (
    Window
    .partitionBy("order_id")
    .orderBy(
        F.col("_ingestion_timestamp").desc()
    )
)


silver_df = (
    valid_df
    .withColumn(
        "_row_number",
        F.row_number().over(dedup_window)
    )
    .filter(
        F.col("_row_number") == 1
    )
    .drop("_row_number")
)


# Write quarantined records
(
    quarantine_df.write
    .format("delta")
    .mode("overwrite")
    .saveAsTable(quarantine_table)
)


# Write clean Silver orders
(
    silver_df.write
    .format("delta")
    .mode("overwrite")
    .saveAsTable(target_table)
)