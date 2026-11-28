# Databricks notebook source

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

from common.config import get_catalog, get_table_name
from common.delta import write_delta_table
from gold.transformations import build_product_dimension

catalog = get_catalog(dbutils)
source_table = get_table_name(catalog, "silver", "products")
target_table = get_table_name(catalog, "gold", "dim_products")

dim_products_df = build_product_dimension(spark.table(source_table))

write_delta_table(
    dim_products_df,
    target_table,
    mode="overwrite",
    overwrite_schema=True,
)
