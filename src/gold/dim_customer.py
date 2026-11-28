# Databricks notebook source



from pyspark.sql import functions as F
from pyspark.sql.window import Window

catalog = dbutils.widgets.get("catalog")

source_table = f"{catalog}.silver.customers"
target_table = f"{catalog}.gold.dim_customers"

# Read Silver customers
customers_df = spark.table(source_table)

# Generate deterministic surrogate keys
key_window = Window.orderBy("customer_id")

dim_customers_df = (
    customers_df
    .select(
        "customer_id",
        "first_name",
        "last_name",
        "email",
        "country"
    )
    .withColumn(
        "customer_key",
        F.row_number().over(key_window)
    )
    .select(
        "customer_key",
        "customer_id",
        "first_name",
        "last_name",
        "email",
        "country"
    )
)

# Write Gold dimension
(
    dim_customers_df.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(target_table)
)
