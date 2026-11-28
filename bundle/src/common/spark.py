from pyspark.sql import Column, DataFrame, functions as F
from pyspark.sql.window import Window

from common.logger import get_logger


logger = get_logger(__name__)


def read_json_with_metadata(spark, source_path: str) -> DataFrame:
    logger.info("Preparing JSON DataFrame from %s", source_path)
    return (
        spark.read
        .option("multiLine", "true")
        .json(source_path)
        .withColumn("_ingestion_timestamp", F.current_timestamp())
        .withColumn("_source_file", F.lit(source_path))
    )


def split_valid_and_quarantined(
    df: DataFrame,
    invalid_condition: Column,
    quarantine_reason: Column,
) -> tuple[DataFrame, DataFrame]:
    valid_df = df.filter(~invalid_condition)
    quarantine_df = df.filter(invalid_condition).withColumn(
        "_quarantine_reason",
        quarantine_reason,
    )
    return valid_df, quarantine_df


def deduplicate_latest(
    df: DataFrame,
    key_column: str,
    timestamp_column: str = "_ingestion_timestamp",
) -> DataFrame:
    dedup_window = Window.partitionBy(key_column).orderBy(
        F.col(timestamp_column).desc()
    )
    return (
        df
        .withColumn("_row_number", F.row_number().over(dedup_window))
        .filter(F.col("_row_number") == 1)
        .drop("_row_number")
    )