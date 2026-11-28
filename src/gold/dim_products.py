# Databricks notebook source



from pyspark.sql import functions as F
from pyspark.sql.window import Window

catalog = dbutils.widgets.get("catalog")

source_table = f"{catalog}.silver.products"
target_table = f"{catalog}.gold.dim_products"

products_df = spark.table(source_table)

key_window = Window.orderBy("product_id")

dim_products_df = (
    products_df
    .select(
        "product_id",
        "product_name",
        "category",
        "price",
        "created_at"
    )
    .withColumn("product_key", F.row_number().over(key_window))
    .select(
        "product_key",
        "product_id",
        "product_name",
        "category",
        "price",
        "created_at"
    )
)

(
    dim_products_df.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(target_table)
)
