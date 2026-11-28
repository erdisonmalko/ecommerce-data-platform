from pyspark.sql import DataFrame, functions as F
from pyspark.sql.window import Window


def build_customer_dimension(customers_df: DataFrame) -> DataFrame:
    key_window = Window.orderBy("customer_id")
    return (
        customers_df
        .select("customer_id", "first_name", "last_name", "email", "country")
        .withColumn("customer_key", F.row_number().over(key_window))
        .select(
            "customer_key",
            "customer_id",
            "first_name",
            "last_name",
            "email",
            "country",
        )
    )


def build_product_dimension(products_df: DataFrame) -> DataFrame:
    key_window = Window.orderBy("product_id")
    return (
        products_df
        .select(
            "product_id",
            "product_name",
            "category",
            "price",
            "created_at",
        )
        .withColumn("product_key", F.row_number().over(key_window))
        .select(
            "product_key",
            "product_id",
            "product_name",
            "category",
            "price",
            "created_at",
        )
    )


def build_date_dimension(orders_df: DataFrame) -> DataFrame:
    date_bounds = orders_df.agg(
        F.min("order_date").alias("min_date"),
        F.max("order_date").alias("max_date"),
    )
    return (
        date_bounds
        .select(
            F.explode(
                F.sequence(
                    F.make_date(F.year("min_date"), F.lit(1), F.lit(1)),
                    F.make_date(F.year("max_date"), F.lit(12), F.lit(31)),
                )
            ).alias("date")
        )
        .withColumn("date_key", F.date_format("date", "yyyyMMdd").cast("int"))
        .withColumn("day", F.dayofmonth("date"))
        .withColumn("month", F.month("date"))
        .withColumn("month_name", F.date_format("date", "MMMM"))
        .withColumn("quarter", F.quarter("date"))
        .withColumn("year", F.year("date"))
        .withColumn("day_of_week", F.date_format("date", "EEEE"))
        .select(
            "date_key",
            "date",
            "day",
            "month",
            "month_name",
            "quarter",
            "year",
            "day_of_week",
        )
    )


def build_fact_sales(
    orders_df: DataFrame,
    customers_df: DataFrame,
    products_df: DataFrame,
    dates_df: DataFrame,
) -> DataFrame:
    orders_df = orders_df.alias("o")
    customers_df = customers_df.alias("c")
    products_df = products_df.alias("p")
    dates_df = dates_df.alias("d")
    return (
        orders_df
        .join(customers_df, F.col("o.customer_id") == F.col("c.customer_id"), "inner")
        .join(products_df, F.col("o.product_id") == F.col("p.product_id"), "inner")
        .join(dates_df, F.col("o.order_date") == F.col("d.date"), "inner")
        .select(
            F.col("o.order_id"),
            F.col("c.customer_key"),
            F.col("p.product_key"),
            F.col("d.date_key"),
            F.col("o.quantity"),
            F.col("o.unit_price"),
            F.round(F.col("o.quantity") * F.col("o.unit_price"), 2).alias(
                "total_amount"
            ),
        )
    )
