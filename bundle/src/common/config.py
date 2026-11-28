BRONZE_RAW_VOLUME = "/Volumes/{catalog}/bronze/raw"


def get_catalog(dbutils):
    return dbutils.widgets.get("catalog")


def get_table_name(catalog: str, schema: str, table: str) -> str:
    return f"{catalog}.{schema}.{table}"


def get_bronze_source_path(filename: str, dbutils) -> str:
    catalog = get_catalog(dbutils)
    return f"{BRONZE_RAW_VOLUME.format(catalog=catalog)}/{filename}"