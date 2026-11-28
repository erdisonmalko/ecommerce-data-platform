# Databricks notebook source


from pyspark.sql import functions as F

catalog = dbutils.widgets.get("catalog")

orders_df = spark.table(f"{catalog}.silver.orders").alias("o")
customers_df = spark.table(f"{catalog}.gold.dim_customers").alias("c")
products_df = spark.table(f"{catalog}.gold.dim_products").alias("p")
dates_df = spark.table(f"{catalog}.gold.dim_date").alias("d")

fact_sales_df = (
    orders_df
    .join(
        customers_df,
        F.col("o.customer_id") == F.col("c.customer_id"),
        "inner"
    )
    .join(
        products_df,
        F.col("o.product_id") == F.col("p.product_id"),
        "inner"
    )
    .join(
        dates_df,
        F.col("o.order_date") == F.col("d.date"),
        "inner"
    )
    .select(
        F.col("o.order_id"),
        F.col("c.customer_key"),
        F.col("p.product_key"),
        F.col("d.date_key"),
        F.col("o.quantity"),
        F.col("o.unit_price"),
        F.round(
            F.col("o.quantity") * F.col("o.unit_price"), 2
        ).alias("total_amount")
    )
)

(
    fact_sales_df.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{catalog}.gold.fact_sales")
)
