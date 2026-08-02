# Databricks notebook source

from pyspark.sql import functions as F


source_path = "/Volumes/ecommerce_dev/bronze/raw/customers.json"

target_table = "ecommerce_dev.bronze.customers"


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
        F.input_file_name()
    )
)


(
    bronze_df.write
    .format("delta")
    .mode("append")
    .saveAsTable(target_table)
)