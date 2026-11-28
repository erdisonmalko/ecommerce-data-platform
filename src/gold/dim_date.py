# Databricks notebook source


from pyspark.sql import functions as F

catalog = dbutils.widgets.get("catalog")

source_table = f"{catalog}.silver.orders"
target_table = f"{catalog}.gold.dim_date"

orders_df = spark.table(source_table)

date_bounds = orders_df.agg(
    F.min("order_date").alias("min_date"),
    F.max("order_date").alias("max_date")
)

dim_date_df = (
    date_bounds
    .select(
        F.explode(
            F.sequence(
                F.make_date(F.year("min_date"), F.lit(1), F.lit(1)),
                F.make_date(F.year("max_date"), F.lit(12), F.lit(31))
            )
        ).alias("date")
    )
    .withColumn("date_key", F.date_format("date", "yyyyMMdd").cast("int"))
    .withColumn("day", F.dayofmonth("date"))
    .withColumn("month", F.month("date"))
    .withColumn("month_name", F.date_format("date", "MMMM"))
    .withColumn("quarter", F.quarter("date"))
    .withColumn("year", F.year("date"))
    .withColumn("day_of_week", F.date_format("date", "EEEE"))
    .select(
        "date_key",
        "date",
        "day",
        "month",
        "month_name",
        "quarter",
        "year",
        "day_of_week"
    )
)

(
    dim_date_df.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(target_table)
)
