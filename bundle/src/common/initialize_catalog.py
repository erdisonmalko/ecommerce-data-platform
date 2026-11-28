# Databricks notebook source

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

from common.catalog import ensure_catalog_structure

catalog = dbutils.widgets.get("catalog")
ensure_catalog_structure(spark, catalog)
