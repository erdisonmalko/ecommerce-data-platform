from pyspark.sql import DataFrame

from common.logger import get_logger


logger = get_logger(__name__)


def write_delta_table(
    df: DataFrame,
    table_name: str,
    mode: str,
    overwrite_schema: bool = False,
) -> None:
    logger.info("Writing Delta table %s with mode %s", table_name, mode)
    writer = df.write.format("delta").mode(mode)
    if overwrite_schema:
        writer = writer.option("overwriteSchema", "true")
    writer.saveAsTable(table_name)
    logger.info("Wrote Delta table %s", table_name)