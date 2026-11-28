# Databricks notebook source

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

from common.config import get_catalog, get_table_name
from common.delta import write_delta_table
from silver.transformations import transform_products

catalog = get_catalog(dbutils)
source_table = get_table_name(catalog, "bronze", "products")
target_table = get_table_name(catalog, "silver", "products")
quarantine_table = get_table_name(catalog, "silver", "quarantine_products")

# Read Bronze and apply Silver rules
silver_df, quarantine_df = transform_products(spark.table(source_table))

# Write quarantined records
write_delta_table(quarantine_df, quarantine_table, mode="overwrite")

# Write clean Silver records
write_delta_table(silver_df, target_table, mode="overwrite")