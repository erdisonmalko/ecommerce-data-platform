# Databricks notebook source

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

from common.config import get_catalog, get_table_name
from common.delta import write_delta_table
from silver.transformations import transform_orders

catalog = get_catalog(dbutils)
source_table = get_table_name(catalog, "bronze", "orders")
customers_table = get_table_name(catalog, "silver", "customers")
products_table = get_table_name(catalog, "silver", "products")
target_table = get_table_name(catalog, "silver", "orders")
quarantine_table = get_table_name(catalog, "silver", "quarantine_orders")

# Read source and reference tables, then apply Silver rules
silver_df, quarantine_df = transform_orders(
    spark.table(source_table),
    spark.table(customers_table),
    spark.table(products_table),
)

# Write quarantined records
write_delta_table(quarantine_df, quarantine_table, mode="overwrite")

# Write clean Silver orders
write_delta_table(silver_df, target_table, mode="overwrite")