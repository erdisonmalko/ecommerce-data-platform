# Databricks notebook source

from pyspark.sql import functions as F
from pyspark.sql.window import Window


catalog = dbutils.widgets.get("catalog")

source_table = f"{catalog}.bronze.products"

target_table = f"{catalog}.silver.products"

quarantine_table = f"{catalog}.silver.quarantine_products"


# Read Bronze
df = spark.table(source_table)


# Normalize fields
normalized_df = (
    df
    .withColumn(
        "product_name",
        F.trim(F.col("product_name"))
    )
    .withColumn(
        "category",
        F.upper(F.trim(F.col("category")))
    )
)


# Identify invalid records
invalid_condition = (
    F.col("product_id").isNull()
    | F.col("product_name").isNull()
    | (F.trim(F.col("product_name")) == "")
    | F.col("category").isNull()
    | (F.trim(F.col("category")) == "")
    | F.col("price").isNull()
    | (F.col("price") <= 0)
)


# Quarantine invalid records
quarantine_df = (
    normalized_df
    .filter(invalid_condition)
    .withColumn(
        "_quarantine_reason",
        F.when(
            F.col("product_id").isNull(),
            F.lit("Missing product_id")
        )
        .when(
            F.col("product_name").isNull()
            | (F.trim(F.col("product_name")) == ""),
            F.lit("Missing product_name")
        )
        .when(
            F.col("category").isNull()
            | (F.trim(F.col("category")) == ""),
            F.lit("Missing category")
        )
        .when(
            F.col("price").isNull(),
            F.lit("Missing price")
        )
        .when(
            F.col("price") <= 0,
            F.lit("Invalid price")
        )
    )
)


# Keep valid records
valid_df = normalized_df.filter(
    ~invalid_condition
)


# Deduplicate by product_id.
#
# If multiple records exist for the same product,
# keep the most recently ingested record.
dedup_window = (
    Window
    .partitionBy("product_id")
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


# Write clean Silver records
(
    silver_df.write
    .format("delta")
    .mode("overwrite")
    .saveAsTable(target_table)
)