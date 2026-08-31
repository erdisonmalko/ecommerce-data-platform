# Databricks notebook source

from pyspark.sql import functions as F


source_path = "/Volumes/ecommerce_dev/bronze/raw/customers.json"

catalog = dbutils.widgets.get("catalog")

target_table = f"{catalog}.bronze.customers"


df = (
    spark.read
    .option("multiLine", "true")
    .json(source_path)
)


bronze_df = (
    df
    .withColumn(
        "_ingestion_timestamp",
        F.current_timestamp()
    )
    .withColumn(
        "_source_file",
        F.lit(source_path)
    )
)


(
    bronze_df.write
    .format("delta")
    .mode("append")
    .saveAsTable(target_table)
)