# Databricks notebook source

from pyspark.sql import functions as F
from pyspark.sql.window import Window


catalog = dbutils.widgets.get("catalog")

source_table = f"{catalog}.bronze.customers"

target_table = f"{catalog}.silver.customers"

quarantine_table = f"{catalog}.silver.quarantine_customers"


# Read Bronze
df = spark.table(source_table)


# Normalize fields
normalized_df = (
    df
    .withColumn(
        "email",
        F.lower(F.trim(F.col("email")))
    )
    .withColumn(
        "country",
        F.upper(F.trim(F.col("country")))
    )
)


# Identify invalid records
invalid_condition = (
    F.col("customer_id").isNull()
    | F.col("first_name").isNull()
    | F.col("last_name").isNull()
    | F.col("email").isNull()
    | F.col("country").isNull()
)


quarantine_df = (
    normalized_df
    .filter(invalid_condition)
    .withColumn(
        "_quarantine_reason",
        F.when(
            F.col("customer_id").isNull(),
            F.lit("Missing customer_id")
        )
        .when(
            F.col("first_name").isNull(),
            F.lit("Missing first_name")
        )
        .when(
            F.col("last_name").isNull(),
            F.lit("Missing last_name")
        )
        .when(
            F.col("email").isNull(),
            F.lit("Missing email")
        )
        .when(
            F.col("country").isNull(),
            F.lit("Missing country")
        )
    )
)


# Keep only valid records
valid_df = normalized_df.filter(~invalid_condition)

# Deduplicate by customer_id.
#
# If multiple records exist for the same customer,
# keep the most recently ingested record.
dedup_window = Window.partitionBy(
    "customer_id"
).orderBy(
    F.col("_ingestion_timestamp").desc()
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