# Databricks notebook source

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

from common.config import get_bronze_source_path, get_catalog, get_table_name
from common.delta import write_delta_table
from common.spark import read_json_with_metadata

catalog = get_catalog(dbutils)
source_path = get_bronze_source_path("customers.json", dbutils)
target_table = get_table_name(catalog, "bronze", "customers")
bronze_df = read_json_with_metadata(spark, source_path)

write_delta_table(bronze_df, target_table, mode="append")