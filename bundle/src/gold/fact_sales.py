# Databricks notebook source

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

from common.config import get_catalog, get_table_name
from common.delta import write_delta_table
from gold.transformations import build_fact_sales

catalog = get_catalog(dbutils)

fact_sales_df = build_fact_sales(
    spark.table(get_table_name(catalog, "silver", "orders")),
    spark.table(get_table_name(catalog, "gold", "dim_customers")),
    spark.table(get_table_name(catalog, "gold", "dim_products")),
    spark.table(get_table_name(catalog, "gold", "dim_date")),
)

write_delta_table(
    fact_sales_df,
    get_table_name(catalog, "gold", "fact_sales"),
    mode="overwrite",
    overwrite_schema=True,
)
