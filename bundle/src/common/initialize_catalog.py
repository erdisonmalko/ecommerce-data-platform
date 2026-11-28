# Databricks notebook source

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

from common.catalog import ensure_catalog_structure, get_shared_owner

catalog = dbutils.widgets.get("catalog")
shared_owner = get_shared_owner(dbutils)
ensure_catalog_structure(spark, catalog, shared_owner)
